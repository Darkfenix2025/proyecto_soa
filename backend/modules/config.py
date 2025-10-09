# backend/modules/config.py
import os
from typing import Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class AIProviderConfig:
    """Configuration for AI providers."""
    ollama_model_rapido: str
    ollama_model_potente: str
    ollama_base_url: str
    gemini_api_key: Optional[str]
    embedding_model: str

@dataclass
class DatabaseConfig:
    """Configuration for databases."""
    postgresql_url: Optional[str]
    chroma_persist_directory: str
    vector_collection_prefix: str

@dataclass
class ProcessingConfig:
    """Configuration for document processing."""
    chunk_size_bytes: int
    max_file_size_mb: int
    supported_encodings: list
    timeout_seconds: int

@dataclass
class APIConfig:
    """Configuration for API server."""
    host: str
    port: int
    debug: bool
    cors_origins: list

class ConfigManager:
    """Manages application configuration."""
    
    def __init__(self):
        self.ai_config = self._load_ai_config()
        self.db_config = self._load_db_config()
        self.processing_config = self._load_processing_config()
        self.api_config = self._load_api_config()
    
    def _load_ai_config(self) -> AIProviderConfig:
        """Load AI provider configuration."""
        return AIProviderConfig(
            ollama_model_rapido=os.getenv("OLLAMA_MODEL_RAPIDO", "gemma3:4b-it-qat"),
            ollama_model_potente=os.getenv("OLLAMA_MODEL_POTENTE", "gemma3:27b-it-qat"),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            gemini_api_key=os.getenv("GEMINI_API_KEY"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "google/embeddinggemma-300m")
        )
    
    def _load_db_config(self) -> DatabaseConfig:
        """Load database configuration."""
        return DatabaseConfig(
            postgresql_url=os.getenv("DATABASE_URL"),
            chroma_persist_directory=os.getenv("CHROMA_DB_PATH", "./chroma_db"),
            vector_collection_prefix=os.getenv("VECTOR_COLLECTION_PREFIX", "expediente")
        )
    
    def _load_processing_config(self) -> ProcessingConfig:
        """Load processing configuration."""
        return ProcessingConfig(
            chunk_size_bytes=int(os.getenv("CHUNK_SIZE_BYTES", "8192")),
            max_file_size_mb=int(os.getenv("MAX_FILE_SIZE_MB", "100")),
            supported_encodings=["utf-8", "latin-1", "cp1252"],
            timeout_seconds=int(os.getenv("PROCESSING_TIMEOUT", "300"))
        )
    
    def _load_api_config(self) -> APIConfig:
        """Load API server configuration."""
        return APIConfig(
            host=os.getenv("API_HOST", "localhost"),
            port=int(os.getenv("API_PORT", "8000")),
            debug=os.getenv("API_DEBUG", "false").lower() == "true",
            cors_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
        )
    
    def get_config_dict(self) -> Dict[str, Any]:
        """Get all configuration as dictionary."""
        return {
            "ai": self.ai_config.__dict__,
            "database": self.db_config.__dict__,
            "processing": self.processing_config.__dict__,
            "api": self.api_config.__dict__
        }
    
    def validate_config(self) -> tuple[bool, list[str]]:
        """Validate configuration and return any errors."""
        errors = []
        
        # Validate AI configuration
        if not self.ai_config.ollama_model_rapido:
            errors.append("OLLAMA_MODEL_RAPIDO not configured")
        
        if not self.ai_config.ollama_model_potente:
            errors.append("OLLAMA_MODEL_POTENTE not configured")
        
        # Validate processing limits
        if self.processing_config.max_file_size_mb <= 0:
            errors.append("MAX_FILE_SIZE_MB must be positive")
        
        if self.processing_config.chunk_size_bytes <= 0:
            errors.append("CHUNK_SIZE_BYTES must be positive")
        
        # Validate API configuration
        if not (1 <= self.api_config.port <= 65535):
            errors.append("API_PORT must be between 1 and 65535")
        
        return len(errors) == 0, errors

# Global configuration instance
config = ConfigManager()