# backend/modules/__init__.py
"""
Core backend modules for La Máquina de Ganar Casos.

This package contains the fundamental components for document processing,
job management, configuration, and base classes for AI agents.
"""

from .base_agent import BaseAgent, BaseEnjambre
from .document_interfaces import (
    EtapaProcesal, 
    SeccionDocumento, 
    MapaDocumento, 
    ResultadoAnalisis,
    IPreProcessor,
    IFileReader,
    IOrchestrator
)
from .config import ConfigManager, config
from .job_manager import JobManager, JobStatus, JobInfo, job_manager
from .pre_processor import PreProcessorHeuristico
from .file_reader import SelectiveFileReader
from .orchestrator import MasterOrchestrator
from .chat_module import ChatModule, chat_module

__all__ = [
    "BaseAgent",
    "BaseEnjambre", 
    "EtapaProcesal",
    "SeccionDocumento",
    "MapaDocumento",
    "ResultadoAnalisis",
    "IPreProcessor",
    "IFileReader", 
    "IOrchestrator",
    "ConfigManager",
    "config",
    "JobManager",
    "JobStatus",
    "JobInfo",
    "job_manager",
    "PreProcessorHeuristico",
    "SelectiveFileReader",
    "MasterOrchestrator",
    "ChatModule",
    "chat_module"
]