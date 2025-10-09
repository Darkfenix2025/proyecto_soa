# backend/modules/document_interfaces.py
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class EtapaProcesal(Enum):
    """Enumeration of procedural stages in legal cases."""
    DEMANDA = "demanda"
    CONTESTACION = "contestacion"
    REPLICA = "replica"
    ETAPA_PROBATORIA = "etapa_probatoria"
    ALEGATOS = "alegatos"
    SENTENCIA = "sentencia"
    APELACION = "apelacion"
    EJECUCION = "ejecucion"

@dataclass
class SeccionDocumento:
    """Represents a section of a legal document."""
    etapa: EtapaProcesal
    inicio_byte: int
    fin_byte: int
    confianza: float
    metadatos: Optional[Dict[str, Any]] = None

@dataclass
class MapaDocumento:
    """Represents the complete mapping of a legal document."""
    ruta_archivo: str
    tamaño_bytes: int
    secciones: List[SeccionDocumento]
    timestamp_mapeo: str
    confianza_global: float

class IPreProcessor(ABC):
    """Interface for document pre-processing."""
    
    @abstractmethod
    async def mapear_expediente(self, ruta_archivo: str) -> MapaDocumento:
        """
        Maps a legal document to identify procedural stages.
        
        Args:
            ruta_archivo: Path to the legal document file
            
        Returns:
            MapaDocumento with identified sections and byte positions
        """
        pass
    
    @abstractmethod
    def validar_archivo(self, ruta_archivo: str) -> Tuple[bool, str]:
        """
        Validates if a file can be processed.
        
        Args:
            ruta_archivo: Path to the file to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        pass

class IFileReader(ABC):
    """Interface for selective file reading."""
    
    @abstractmethod
    async def leer_seccion(self, ruta_archivo: str, inicio: int, fin: int) -> str:
        """
        Reads a specific section of a file.
        
        Args:
            ruta_archivo: Path to the file
            inicio: Starting byte position
            fin: Ending byte position
            
        Returns:
            Content of the specified section
        """
        pass
    
    @abstractmethod
    def validar_codificacion(self, ruta_archivo: str) -> Tuple[bool, str]:
        """
        Validates file encoding.
        
        Args:
            ruta_archivo: Path to the file
            
        Returns:
            Tuple of (is_valid, encoding_detected)
        """
        pass

class IOrchestrator(ABC):
    """Interface for the master orchestrator."""
    
    @abstractmethod
    async def procesar_documento(self, ruta_archivo: str) -> Dict[str, Any]:
        """
        Processes a complete legal document.
        
        Args:
            ruta_archivo: Path to the legal document
            
        Returns:
            Complete analysis results
        """
        pass
    
    @abstractmethod
    async def obtener_estado_procesamiento(self, job_id: str) -> Dict[str, Any]:
        """
        Gets the current processing status.
        
        Args:
            job_id: Unique job identifier
            
        Returns:
            Current processing status and progress
        """
        pass

@dataclass
class ResultadoAnalisis:
    """Represents the complete analysis result."""
    job_id: str
    estado: str  # pending, mapping, processing, completed, failed
    ruta_archivo: str
    mapa_documento: Optional[MapaDocumento]
    resultados_enjambres: Dict[str, Any]
    tiempo_procesamiento: Optional[float]
    errores: List[str]
    timestamp_inicio: str
    timestamp_fin: Optional[str]