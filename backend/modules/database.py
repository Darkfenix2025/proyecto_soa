# backend/modules/database.py
"""
Database models and connection management for La Máquina de Ganar Casos.
Provides PostgreSQL schema for analysis results and job tracking.
"""

import os
import json
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from enum import Enum

from sqlalchemy import (
    create_engine, Column, String, Integer, Float, DateTime, 
    Text, JSON, Boolean, ForeignKey, Index
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.dialects.postgresql import UUID
from pydantic import BaseModel

from .config import config

Base = declarative_base()

class JobStatus(str, Enum):
    """Job processing status enumeration."""
    PENDING = "pending"
    MAPPING = "mapping"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class AnalysisJob(Base):
    """Analysis job tracking table."""
    __tablename__ = "analysis_jobs"
    
    job_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(String(20), nullable=False, default=JobStatus.PENDING)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc))
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Document information
    filename = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    processing_time_seconds = Column(Float, nullable=True)
    
    # Processing metadata
    error_message = Column(Text, nullable=True)
    progress_log = Column(JSON, nullable=True, default=list)
    
    # Relationships
    document_mapping = relationship("DocumentMapping", back_populates="job", uselist=False)
    analysis_results = relationship("AnalysisResult", back_populates="job")
    chat_messages = relationship("ChatMessage", back_populates="job")
    
    # Indexes
    __table_args__ = (
        Index('idx_job_status', 'status'),
        Index('idx_job_created', 'created_at'),
        Index('idx_job_filename', 'filename'),
    )

class DocumentMapping(Base):
    """Document structure mapping table."""
    __tablename__ = "document_mappings"
    
    mapping_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey('analysis_jobs.job_id'), nullable=False)
    
    # Mapping results
    stages_identified = Column(JSON, nullable=False)  # List of stage names
    stage_boundaries = Column(JSON, nullable=False)   # Dict of stage: {start, end}
    mapping_confidence = Column(Float, nullable=False, default=0.0)
    total_stages = Column(Integer, nullable=False, default=0)
    
    # Processing metadata
    mapping_time_seconds = Column(Float, nullable=True)
    chunk_size_used = Column(Integer, nullable=False)
    
    # Relationships
    job = relationship("AnalysisJob", back_populates="document_mapping")
    
    # Indexes
    __table_args__ = (
        Index('idx_mapping_job', 'job_id'),
        Index('idx_mapping_confidence', 'mapping_confidence'),
    )

class AnalysisResult(Base):
    """Analysis results table for each processing stage."""
    __tablename__ = "analysis_results"
    
    result_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey('analysis_jobs.job_id'), nullable=False)
    
    # Stage information
    stage_name = Column(String(50), nullable=False)  # litis, prueba, decision, etc.
    agent_name = Column(String(100), nullable=False)  # specific agent within stage
    
    # Analysis content
    analysis_data = Column(JSON, nullable=False)     # Structured analysis results
    raw_output = Column(Text, nullable=True)         # Raw agent output
    
    # Processing metadata
    processing_time_seconds = Column(Float, nullable=True)
    ai_model_used = Column(String(100), nullable=True)
    success = Column(Boolean, nullable=False, default=True)
    error_details = Column(Text, nullable=True)
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc))
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    job = relationship("AnalysisJob", back_populates="analysis_results")
    
    # Indexes
    __table_args__ = (
        Index('idx_result_job', 'job_id'),
        Index('idx_result_stage', 'stage_name'),
        Index('idx_result_success', 'success'),
        Index('idx_result_completed', 'completed_at'),
    )

class ChatMessage(Base):
    """Chat interaction history table."""
    __tablename__ = "chat_messages"
    
    message_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey('analysis_jobs.job_id'), nullable=False)
    
    # Message content
    user_query = Column(Text, nullable=False)
    system_response = Column(Text, nullable=False)
    
    # RAG metadata
    retrieved_sources = Column(JSON, nullable=True)  # List of source chunks
    relevance_scores = Column(JSON, nullable=True)   # Corresponding relevance scores
    
    # Processing metadata
    response_time_seconds = Column(Float, nullable=True)
    vector_search_time = Column(Float, nullable=True)
    llm_generation_time = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc))
    
    # Relationships
    job = relationship("AnalysisJob", back_populates="chat_messages")
    
    # Indexes
    __table_args__ = (
        Index('idx_chat_job', 'job_id'),
        Index('idx_chat_created', 'created_at'),
    )

class VectorCollection(Base):
    """Vector collection metadata table."""
    __tablename__ = "vector_collections"
    
    collection_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey('analysis_jobs.job_id'), nullable=False)
    
    # Collection information
    collection_name = Column(String(255), nullable=False, unique=True)
    embedding_model = Column(String(100), nullable=False)
    chunk_count = Column(Integer, nullable=False, default=0)
    
    # Processing metadata
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc))
    last_updated = Column(DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc))
    
    # Indexes
    __table_args__ = (
        Index('idx_collection_job', 'job_id'),
        Index('idx_collection_name', 'collection_name'),
    )

# Pydantic models for API responses
class JobStatusResponse(BaseModel):
    """Response model for job status queries."""
    job_id: str
    status: JobStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    filename: str
    file_size_bytes: int
    processing_time_seconds: Optional[float] = None
    progress_log: List[Dict[str, Any]] = []
    error_message: Optional[str] = None

class AnalysisResultResponse(BaseModel):
    """Response model for analysis results."""
    job_id: str
    status: JobStatus
    document_info: Dict[str, Any]
    document_mapping: Optional[Dict[str, Any]] = None
    analysis_results: Dict[str, Any] = {}
    chat_enabled: bool = False
    vector_collection_id: Optional[str] = None

class DatabaseManager:
    """Database connection and session management."""
    
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize database connection."""
        database_url = config.db_config.postgresql_url
        
        # Try PostgreSQL first, fallback to SQLite if connection fails
        if database_url:
            try:
                self.engine = create_engine(
                    database_url,
                    echo=config.api_config.debug,
                    pool_pre_ping=True,
                    pool_recycle=300
                )
                # Test connection
                with self.engine.connect() as conn:
                    conn.execute("SELECT 1")
            except Exception:
                # Fallback to SQLite
                database_url = "sqlite:///./la_maquina_casos.db"
                self.engine = create_engine(
                    database_url,
                    echo=config.api_config.debug
                )
        else:
            # Use SQLite as fallback for development
            database_url = "sqlite:///./la_maquina_casos.db"
            self.engine = create_engine(
                database_url,
                echo=config.api_config.debug
            )
        
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
    
    def create_tables(self):
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self) -> Session:
        """Get database session."""
        return self.SessionLocal()
    
    def health_check(self) -> bool:
        """Check database connectivity."""
        try:
            with self.get_session() as session:
                session.execute("SELECT 1")
                return True
        except Exception:
            return False

# Global database manager instance
db_manager = DatabaseManager()

def get_db_session():
    """Dependency for getting database session."""
    session = db_manager.get_session()
    try:
        yield session
    finally:
        session.close()