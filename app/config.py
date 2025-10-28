"""
Configuration module for Legal Case Management System
Handles environment variables, AI service configuration, and system constants
"""

import os
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Environment Variables - API Keys and Service Configuration
GOOGLE_API_KEY: Optional[str] = os.getenv("GOOGLE_API_KEY")
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# AI Model Configuration with Fallback System
AI_CONFIG = {
    "primary": {
        "provider": "gemini",
        "model": "gemini-pro",
        "embedding_model": "text-embedding-004",
        "api_key_required": True
    },
    "fallback": {
        "provider": "ollama", 
        "model": "llama3.1",
        "embedding_model": "nomic-embed-text",
        "api_key_required": False
    }
}

# System Constants - Data Directory and Storage Configuration
DATA_DIR: str = "./data"
STORAGE_LEVELS: List[str] = ["raw", "json", "vectors"]

# ChromaDB Configuration
CHROMADB_CONFIG = {
    "persist_directory": os.path.join(DATA_DIR, "chromadb"),
    "collection_metadata": {"hnsw:space": "cosine"}
}

# Legal Process Stages Hierarchy
LEGAL_STAGES: Dict[str, List[str]] = {
    "Traba de Litis": [
        "demanda", 
        "contestación", 
        "réplica", 
        "dúplica", 
        "reconvención", 
        "contestación reconvención"
    ],
    "Medidas Cautelares": [
        "tipo_medida"
    ],
    "Prueba": [
        "documental", 
        "informativa", 
        "pericial", 
        "testimonial",
        "impugnaciones_testimonios", 
        "impugnaciones_pericias", 
        "confesional"
    ],
    "Alegatos": [
        "actora", 
        "demandada"
    ],
    "Sentencia": [],
    "Apelación": [
        "actora", 
        "demandada"
    ],
    "Ejecución de Sentencia": []
}

# Document Processing Configuration
DOCUMENT_CONFIG = {
    "max_file_size_mb": 50,
    "supported_formats": [".pdf"],
    "chunk_size": 1000,
    "chunk_overlap": 200,
    "max_chunks_per_document": 500
}

# AI Service Timeout and Retry Configuration
AI_SERVICE_CONFIG = {
    "request_timeout": 30,
    "max_retries": 3,
    "retry_delay": 1,
    "fallback_threshold": 2  # Number of failures before switching to fallback
}

def validate_configuration() -> Dict[str, bool]:
    """
    Validate system configuration and return status of each component
    
    Returns:
        Dict with validation status for each configuration component
    """
    validation_status = {
        "google_api_key": GOOGLE_API_KEY is not None and len(GOOGLE_API_KEY.strip()) > 0,
        "data_directory": os.path.exists(DATA_DIR) or _create_data_directory(),
        "legal_stages": len(LEGAL_STAGES) > 0,
        "ai_config": "primary" in AI_CONFIG and "fallback" in AI_CONFIG
    }
    
    return validation_status

def _create_data_directory() -> bool:
    """
    Create data directory structure if it doesn't exist
    
    Returns:
        True if directory was created or already exists, False otherwise
    """
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        return True
    except Exception:
        return False

def get_ai_service_config(use_fallback: bool = False) -> Dict:
    """
    Get AI service configuration based on availability
    
    Args:
        use_fallback: Whether to use fallback configuration
        
    Returns:
        AI service configuration dictionary
    """
    if use_fallback or not GOOGLE_API_KEY:
        return AI_CONFIG["fallback"]
    else:
        return AI_CONFIG["primary"]

def get_case_directory(case_name: str) -> str:
    """
    Get the full path for a case directory
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Full path to case directory
    """
    return os.path.join(DATA_DIR, case_name)

def get_storage_path(case_name: str, storage_level: str) -> str:
    """
    Get the full path for a specific storage level within a case
    
    Args:
        case_name: Name of the legal case
        storage_level: Storage level (raw, json, vectors)
        
    Returns:
        Full path to storage level directory
    """
    if storage_level not in STORAGE_LEVELS:
        raise ValueError(f"Invalid storage level: {storage_level}")
    
    return os.path.join(get_case_directory(case_name), storage_level)

# Export commonly used configurations
__all__ = [
    "GOOGLE_API_KEY",
    "OLLAMA_BASE_URL", 
    "AI_CONFIG",
    "DATA_DIR",
    "STORAGE_LEVELS",
    "CHROMADB_CONFIG",
    "LEGAL_STAGES",
    "DOCUMENT_CONFIG",
    "AI_SERVICE_CONFIG",
    "validate_configuration",
    "get_ai_service_config",
    "get_case_directory",
    "get_storage_path"
]