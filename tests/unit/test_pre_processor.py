# tests/unit/test_pre_processor.py
import pytest
import tempfile
import os
from unittest.mock import patch, MagicMock
from backend.modules.pre_processor import PreProcessorHeuristico
from backend.modules.document_interfaces import EtapaProcesal

class TestPreProcessorHeuristico:
    """Test suite for PreProcessorHeuristico."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = PreProcessorHeuristico()
    
    def test_validar_archivo_file_not_exists(self):
        """Test validation with non-existent file."""
        is_valid, error = self.processor.validar_archivo("nonexistent.txt")
        assert not is_valid
        assert "does not exist" in error
    
    def test_validar_archivo_empty_file(self):
        """Test validation with empty file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_path = f.name
        
        try:
            is_valid, error = self.processor.validar_archivo(temp_path)
            assert not is_valid
            assert "empty" in error
        finally:
            os.unlink(temp_path)
    
    def test_validar_archivo_unsupported_extension(self):
        """Test validation with unsupported file extension."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.pdf', delete=False) as f:
            f.write("Some content")
            temp_path = f.name
        
        try:
            is_valid, error = self.processor.validar_archivo(temp_path)
            assert not is_valid
            assert "Unsupported file type" in error
        finally:
            os.unlink(temp_path)
    
    def test_validar_archivo_valid_file(self):
        """Test validation with valid file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("This is a valid legal document with DEMANDA content.")
            temp_path = f.name
        
        try:
            is_valid, error = self.processor.validar_archivo(temp_path)
            assert is_valid
            assert error == "File is valid"
        finally:
            os.unlink(temp_path)
    
    def test_detect_encoding_utf8(self):
        """Test encoding detection for UTF-8 file."""
        content = "Contenido con acentos: ñáéíóú"
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.txt', delete=False) as f:
            f.write(content)
            temp_path = f.name
        
        try:
            encoding = self.processor._detect_encoding(temp_path)
            assert encoding.lower() in ['utf-8', 'utf8']
        finally:
            os.unlink(temp_path)
    
    def test_encontrar_patrones_demanda(self):
        """Test pattern finding for DEMANDA stage."""
        texto = """
        JUZGADO LABORAL
        
        INICIA DEMANDA LABORAL
        
        El actor solicita se condene al demandado...
        """
        
        matches = self.processor._encontrar_patrones_en_texto(texto, 0)
        
        # Should find DEMANDA pattern
        demanda_matches = [m for m in matches if m.etapa == EtapaProcesal.DEMANDA]
        assert len(demanda_matches) > 0
        assert demanda_matches[0].confianza > 0.5
    
    def test_encontrar_patrones_contestacion(self):
        """Test pattern finding for CONTESTACION stage."""
        texto = """
        CONTESTA DEMANDA
        
        El demandado niega categóricamente los hechos...
        """
        
        matches = self.processor._encontrar_patrones_en_texto(texto, 100)
        
        # Should find CONTESTACION pattern
        contestacion_matches = [m for m in matches if m.etapa == EtapaProcesal.CONTESTACION]
        assert len(contestacion_matches) > 0
        assert contestacion_matches[0].inicio_byte >= 100
    
    def test_calcular_confianza_patron_high_confidence(self):
        """Test confidence calculation for high-confidence patterns."""
        patron = r'(?i)(INICIA\s+DEMANDA|PROMUEVE\s+DEMANDA)'
        texto_matched = "INICIA DEMANDA LABORAL"
        
        confianza = self.processor._calcular_confianza_patron(patron, texto_matched)
        assert confianza > 0.7
    
    def test_calcular_confianza_patron_low_confidence(self):
        """Test confidence calculation for low-confidence patterns."""
        patron = r'(?i)(DE)'
        texto_matched = "DE"
        
        confianza = self.processor._calcular_confianza_patron(patron, texto_matched)
        assert confianza < 0.7
    
    def test_calcular_confianza_global_no_sections(self):
        """Test global confidence calculation with no sections."""
        confianza = self.processor._calcular_confianza_global([], 1000)
        assert confianza == 0.0
    
    def test_calcular_confianza_global_with_key_stages(self):
        """Test global confidence calculation with key stages."""
        from backend.modules.document_interfaces import SeccionDocumento
        
        secciones = [
            SeccionDocumento(EtapaProcesal.DEMANDA, 0, 500, 0.8),
            SeccionDocumento(EtapaProcesal.CONTESTACION, 500, 1000, 0.8),
            SeccionDocumento(EtapaProcesal.SENTENCIA, 1000, 1500, 0.8)
        ]
        
        confianza = self.processor._calcular_confianza_global(secciones, 1500)
        assert confianza > 0.8  # Should be high due to key stages
    
    @pytest.mark.asyncio
    async def test_mapear_expediente_invalid_file(self):
        """Test mapping with invalid file."""
        with pytest.raises(ValueError, match="Invalid file"):
            await self.processor.mapear_expediente("nonexistent.txt")
    
    @pytest.mark.asyncio
    async def test_mapear_expediente_valid_file(self):
        """Test mapping with valid legal document."""
        content = """
        JUZGADO LABORAL N° 1
        
        INICIA DEMANDA LABORAL
        
        El actor Juan Pérez solicita se condene al demandado...
        
        CONTESTA DEMANDA
        
        El demandado niega categóricamente los hechos...
        
        SENTENCIA
        
        VISTOS Y CONSIDERANDO:
        
        POR ELLO FALLO: Hacer lugar a la demanda...
        """
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            mapa = await self.processor.mapear_expediente(temp_path)
            
            assert mapa.ruta_archivo == temp_path
            assert mapa.tamaño_bytes > 0
            assert len(mapa.secciones) >= 2  # Should find at least DEMANDA and CONTESTACION
            assert mapa.confianza_global > 0.5
            
            # Check that sections are properly ordered
            for i in range(len(mapa.secciones) - 1):
                assert mapa.secciones[i].inicio_byte <= mapa.secciones[i + 1].inicio_byte
            
            # Check that end bytes are calculated
            for seccion in mapa.secciones:
                assert seccion.fin_byte > seccion.inicio_byte
        
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.asyncio
    async def test_buscar_patrones_hitos_chunk_processing(self):
        """Test pattern search with chunk-based processing."""
        # Create a large document that will require multiple chunks
        large_content = "INICIO DEL DOCUMENTO\n" * 100
        large_content += "INICIA DEMANDA LABORAL\n"
        large_content += "Contenido de la demanda\n" * 200
        large_content += "CONTESTA DEMANDA\n"
        large_content += "Contenido de la contestación\n" * 200
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(large_content)
            temp_path = f.name
        
        try:
            # Set small chunk size to force multiple chunks
            original_chunk_size = self.processor.chunk_size
            self.processor.chunk_size = 1024
            
            secciones = await self.processor._buscar_patrones_hitos(temp_path, 'utf-8')
            
            # Should find patterns across chunks
            etapas_encontradas = {s.etapa for s in secciones}
            assert EtapaProcesal.DEMANDA in etapas_encontradas
            assert EtapaProcesal.CONTESTACION in etapas_encontradas
            
            # Restore original chunk size
            self.processor.chunk_size = original_chunk_size
        
        finally:
            os.unlink(temp_path)

if __name__ == "__main__":
    pytest.main([__file__])