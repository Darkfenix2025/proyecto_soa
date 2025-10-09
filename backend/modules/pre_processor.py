# backend/modules/pre_processor.py
import re
import os
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import chardet
from .document_interfaces import (
    IPreProcessor, 
    EtapaProcesal, 
    SeccionDocumento, 
    MapaDocumento
)
from .config import config

class PreProcessorHeuristico(IPreProcessor):
    """
    Memory-efficient document pre-processor that maps legal document structure
    without loading the entire file into memory.
    """
    
    def __init__(self):
        self.chunk_size = config.processing_config.chunk_size_bytes
        self.max_file_size = config.processing_config.max_file_size_mb * 1024 * 1024
        
        # Patrones regex para identificar hitos procesales
        self.patrones_hitos = {
            EtapaProcesal.DEMANDA: [
                r'(?i)(INICIA\s+DEMANDA|PROMUEVE\s+DEMANDA|PARTE\s+ACTORA\s+ALEGA)',
                r'(?i)(DEMANDA\s+LABORAL|DEMANDA\s+POR)',
                r'(?i)(ACTOR\s*:.*DEMANDA)',
                r'(?i)(SOLICITA\s+SE\s+CONDENE)'
            ],
            EtapaProcesal.CONTESTACION: [
                r'(?i)(CONTESTA\s+DEMANDA|RESPONDE\s+TRASLADO)',
                r'(?i)(CONTESTACIÓN\s+DE\s+DEMANDA)',
                r'(?i)(DEMANDADO\s*:.*CONTESTA)',
                r'(?i)(NIEGA\s+CATEGÓRICAMENTE)'
            ],
            EtapaProcesal.REPLICA: [
                r'(?i)(CONTESTA\s+TRASLADO.*DOCUMENTAL|EVACUA\s+TRASLADO)',
                r'(?i)(RÉPLICA|PARTE\s+ACTORA\s+ALEGA)',
                r'(?i)(RATIFICA\s+SU\s+DEMANDA)',
                r'(?i)(RECHAZA\s+LAS\s+DEFENSAS)'
            ],
            EtapaProcesal.ETAPA_PROBATORIA: [
                r'(?i)(APERTURA\s+A\s+PRUEBA|ETAPA\s+PROBATORIA)',
                r'(?i)(PRODUCCIÓN\s+DE\s+PRUEBA)',
                r'(?i)(TESTIMONIAL|PERICIAL|DOCUMENTAL)',
                r'(?i)(DECLARA\s+EL\s+TESTIGO|PERITO\s+INFORMA)'
            ],
            EtapaProcesal.ALEGATOS: [
                r'(?i)(ALEGATOS|ALEGATO\s+DE\s+BIEN\s+PROBADO)',
                r'(?i)(CONCLUSIONES\s+FINALES)',
                r'(?i)(SOLICITA\s+SE\s+HAGA\s+LUGAR)',
                r'(?i)(ARGUMENTOS\s+FINALES)'
            ],
            EtapaProcesal.SENTENCIA: [
                r'(?i)(SENTENCIA|FALLO|RESUELVE)',
                r'(?i)(CONSIDERANDO|VISTOS\s+Y\s+CONSIDERANDO)',
                r'(?i)(POR\s+ELLO\s+FALLO|SE\s+RESUELVE)',
                r'(?i)(HACE\s+LUGAR\s+A\s+LA\s+DEMANDA|RECHAZA\s+LA\s+DEMANDA)'
            ],
            EtapaProcesal.APELACION: [
                r'(?i)(RECURSO\s+DE\s+APELACIÓN|APELA)',
                r'(?i)(EXPRESA\s+AGRAVIOS|FUNDAMENTOS\s+DEL\s+RECURSO)',
                r'(?i)(SE\s+AGRAVIA|CONSIDERA\s+ERRÓNEA)',
                r'(?i)(SOLICITA\s+SE\s+REVOQUE)'
            ],
            EtapaProcesal.EJECUCION: [
                r'(?i)(EJECUCIÓN\s+DE\s+SENTENCIA|EJECUTA\s+SENTENCIA)',
                r'(?i)(LIQUIDACIÓN|PLANILLA\s+DE\s+LIQUIDACIÓN)',
                r'(?i)(EMBARGO|INTIMACIÓN\s+DE\s+PAGO)',
                r'(?i)(SUBASTA|REMATE)'
            ]
        }
    
    async def mapear_expediente(self, ruta_archivo: str) -> MapaDocumento:
        """
        Maps a legal document to identify procedural stages without loading
        the entire file into memory.
        """
        # Validate file first
        is_valid, error_msg = self.validar_archivo(ruta_archivo)
        if not is_valid:
            raise ValueError(f"Invalid file: {error_msg}")
        
        file_size = os.path.getsize(ruta_archivo)
        encoding = self._detect_encoding(ruta_archivo)
        
        print(f"INFO: [PreProcessor] Mapping document: {os.path.basename(ruta_archivo)}")
        print(f"INFO: [PreProcessor] File size: {file_size:,} bytes, Encoding: {encoding}")
        
        # Find all procedural stage boundaries
        secciones = await self._buscar_patrones_hitos(ruta_archivo, encoding)
        
        # Calculate confidence based on number of stages found
        confianza_global = self._calcular_confianza_global(secciones, file_size)
        
        mapa = MapaDocumento(
            ruta_archivo=ruta_archivo,
            tamaño_bytes=file_size,
            secciones=secciones,
            timestamp_mapeo=datetime.now().isoformat(),
            confianza_global=confianza_global
        )
        
        print(f"INFO: [PreProcessor] Mapping completed. Found {len(secciones)} stages")
        print(f"INFO: [PreProcessor] Global confidence: {confianza_global:.2f}")
        
        return mapa
    
    def validar_archivo(self, ruta_archivo: str) -> Tuple[bool, str]:
        """Validates if a file can be processed."""
        if not os.path.exists(ruta_archivo):
            return False, "File does not exist"
        
        if not os.path.isfile(ruta_archivo):
            return False, "Path is not a file"
        
        file_size = os.path.getsize(ruta_archivo)
        if file_size == 0:
            return False, "File is empty"
        
        if file_size > self.max_file_size:
            return False, f"File too large ({file_size:,} bytes > {self.max_file_size:,} bytes)"
        
        # Check file extension
        _, ext = os.path.splitext(ruta_archivo.lower())
        if ext not in ['.txt', '.doc', '.docx']:
            return False, f"Unsupported file type: {ext}"
        
        # Try to detect encoding
        try:
            self._detect_encoding(ruta_archivo)
        except Exception as e:
            return False, f"Cannot detect file encoding: {str(e)}"
        
        return True, "File is valid"
    
    def _detect_encoding(self, ruta_archivo: str) -> str:
        """Detects file encoding by reading a sample."""
        with open(ruta_archivo, 'rb') as f:
            # Read first 10KB to detect encoding
            sample = f.read(10240)
            result = chardet.detect(sample)
            
            if result['confidence'] > 0.7:
                return result['encoding']
            
            # Fallback to common encodings
            for encoding in config.processing_config.supported_encodings:
                try:
                    sample.decode(encoding)
                    return encoding
                except UnicodeDecodeError:
                    continue
            
            # Last resort
            return 'utf-8'
    
    async def _buscar_patrones_hitos(self, ruta_archivo: str, encoding: str) -> List[SeccionDocumento]:
        """
        Searches for procedural stage patterns by reading the file in chunks.
        """
        secciones = []
        posicion_actual = 0
        buffer_overlap = 1024  # Overlap to catch patterns at chunk boundaries
        
        with open(ruta_archivo, 'r', encoding=encoding, errors='ignore') as f:
            while True:
                # Read chunk with overlap
                if posicion_actual > 0:
                    f.seek(max(0, posicion_actual - buffer_overlap))
                    overlap_text = f.read(buffer_overlap)
                else:
                    overlap_text = ""
                
                f.seek(posicion_actual)
                chunk = f.read(self.chunk_size)
                
                if not chunk:
                    break
                
                # Combine overlap with current chunk
                text_to_analyze = overlap_text + chunk
                
                # Find patterns in this chunk
                chunk_matches = self._encontrar_patrones_en_texto(
                    text_to_analyze, 
                    posicion_actual - len(overlap_text)
                )
                
                # Add matches, avoiding duplicates from overlap
                for match in chunk_matches:
                    if not any(abs(match.inicio_byte - s.inicio_byte) < buffer_overlap 
                             for s in secciones):
                        secciones.append(match)
                
                posicion_actual += self.chunk_size
        
        # Sort sections by position and calculate end positions
        secciones.sort(key=lambda x: x.inicio_byte)
        
        # Calculate end positions for each section
        for i, seccion in enumerate(secciones):
            if i < len(secciones) - 1:
                seccion.fin_byte = secciones[i + 1].inicio_byte - 1
            else:
                # Last section goes to end of file
                seccion.fin_byte = os.path.getsize(ruta_archivo) - 1
        
        return secciones
    
    def _encontrar_patrones_en_texto(self, texto: str, offset_bytes: int) -> List[SeccionDocumento]:
        """Finds procedural stage patterns in a text chunk."""
        matches = []
        
        for etapa, patrones in self.patrones_hitos.items():
            for patron in patrones:
                for match in re.finditer(patron, texto, re.MULTILINE | re.IGNORECASE):
                    # Calculate confidence based on pattern specificity
                    confianza = self._calcular_confianza_patron(patron, match.group())
                    
                    seccion = SeccionDocumento(
                        etapa=etapa,
                        inicio_byte=offset_bytes + match.start(),
                        fin_byte=0,  # Will be calculated later
                        confianza=confianza,
                        metadatos={
                            "patron_matched": patron,
                            "texto_matched": match.group().strip(),
                            "posicion_en_chunk": match.start()
                        }
                    )
                    matches.append(seccion)
        
        return matches
    
    def _calcular_confianza_patron(self, patron: str, texto_matched: str) -> float:
        """Calculates confidence score for a pattern match."""
        base_confidence = 0.7
        
        # Boost confidence for more specific patterns
        if len(patron) > 30:
            base_confidence += 0.1
        
        # Boost for exact legal terminology
        legal_terms = ['DEMANDA', 'SENTENCIA', 'FALLO', 'CONTESTA', 'APELACIÓN']
        if any(term in texto_matched.upper() for term in legal_terms):
            base_confidence += 0.1
        
        # Reduce confidence for very short matches
        if len(texto_matched.strip()) < 10:
            base_confidence -= 0.2
        
        return min(1.0, max(0.1, base_confidence))
    
    def _calcular_confianza_global(self, secciones: List[SeccionDocumento], file_size: int) -> float:
        """Calculates global confidence for the document mapping."""
        if not secciones:
            return 0.0
        
        # Base confidence from individual sections
        avg_confidence = sum(s.confianza for s in secciones) / len(secciones)
        
        # Boost for having multiple stages (more complete case)
        stage_bonus = min(0.3, len(secciones) * 0.05)
        
        # Boost for having key stages
        key_stages = {EtapaProcesal.DEMANDA, EtapaProcesal.CONTESTACION, EtapaProcesal.SENTENCIA}
        found_key_stages = {s.etapa for s in secciones}
        key_stage_bonus = len(key_stages.intersection(found_key_stages)) * 0.1
        
        # Penalty for very large gaps between sections (might indicate missing content)
        gap_penalty = 0.0
        if len(secciones) > 1:
            total_covered = sum(s.fin_byte - s.inicio_byte for s in secciones if s.fin_byte > s.inicio_byte)
            coverage_ratio = total_covered / file_size
            if coverage_ratio < 0.5:
                gap_penalty = 0.2
        
        final_confidence = avg_confidence + stage_bonus + key_stage_bonus - gap_penalty
        return min(1.0, max(0.0, final_confidence))