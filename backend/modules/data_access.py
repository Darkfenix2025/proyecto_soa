# backend/modules/data_access.py
"""
Data Access Layer for La Máquina de Ganar Casos.
Provides high-level database operations for analysis results and job tracking.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_

from .database import (
    AnalysisJob, DocumentMapping, AnalysisResult, ChatMessage, VectorCollection,
    JobStatus, JobStatusResponse, AnalysisResultResponse, get_db_session
)

class JobDAO:
    """Data Access Object for analysis jobs."""
    
    @staticmethod
    def create_job(
        session: Session,
        filename: str,
        file_path: str,
        file_size_bytes: int
    ) -> AnalysisJob:
        """Create a new analysis job."""
        job = AnalysisJob(
            filename=filename,
            file_path=file_path,
            file_size_bytes=file_size_bytes,
            status=JobStatus.PENDING,
            progress_log=[]
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        return job
    
    @staticmethod
    def get_job(session: Session, job_id: str) -> Optional[AnalysisJob]:
        """Get job by ID."""
        try:
            job_uuid = uuid.UUID(job_id)
            return session.query(AnalysisJob).filter(AnalysisJob.job_id == job_uuid).first()
        except ValueError:
            return None
    
    @staticmethod
    def update_job_status(
        session: Session,
        job_id: str,
        status: JobStatus,
        error_message: Optional[str] = None
    ) -> bool:
        """Update job status."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return False
        
        job.status = status
        if error_message:
            job.error_message = error_message
        
        # Update timestamps based on status
        now = datetime.now(timezone.utc)
        if status == JobStatus.PROCESSING and not job.started_at:
            job.started_at = now
        elif status in [JobStatus.COMPLETED, JobStatus.FAILED]:
            job.completed_at = now
            if job.started_at:
                # Ensure both datetimes are timezone-aware for calculation
                started_at = job.started_at
                if started_at.tzinfo is None:
                    started_at = started_at.replace(tzinfo=timezone.utc)
                job.processing_time_seconds = (now - started_at).total_seconds()
        
        session.commit()
        return True
    
    @staticmethod
    def add_progress_log(
        session: Session,
        job_id: str,
        stage: str,
        message: str,
        level: str = "info"
    ) -> bool:
        """Add progress log entry to job."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return False
        
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "stage": stage,
            "message": message,
            "level": level
        }
        
        if job.progress_log is None:
            job.progress_log = []
        
        # Create a new list to trigger SQLAlchemy change detection
        new_progress_log = list(job.progress_log)
        new_progress_log.append(log_entry)
        job.progress_log = new_progress_log
        
        session.commit()
        return True
    
    @staticmethod
    def get_recent_jobs(session: Session, limit: int = 10) -> List[AnalysisJob]:
        """Get recent analysis jobs."""
        return (
            session.query(AnalysisJob)
            .order_by(desc(AnalysisJob.created_at))
            .limit(limit)
            .all()
        )
    
    @staticmethod
    def get_jobs_by_status(session: Session, status: JobStatus) -> List[AnalysisJob]:
        """Get jobs by status."""
        return session.query(AnalysisJob).filter(AnalysisJob.status == status).all()

class DocumentMappingDAO:
    """Data Access Object for document mappings."""
    
    @staticmethod
    def create_mapping(
        session: Session,
        job_id: str,
        stages_identified: List[str],
        stage_boundaries: Dict[str, Dict[str, int]],
        mapping_confidence: float,
        chunk_size_used: int,
        mapping_time_seconds: Optional[float] = None
    ) -> Optional[DocumentMapping]:
        """Create document mapping record."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return None
        
        mapping = DocumentMapping(
            job_id=job.job_id,
            stages_identified=stages_identified,
            stage_boundaries=stage_boundaries,
            mapping_confidence=mapping_confidence,
            total_stages=len(stages_identified),
            chunk_size_used=chunk_size_used,
            mapping_time_seconds=mapping_time_seconds
        )
        
        session.add(mapping)
        session.commit()
        session.refresh(mapping)
        return mapping
    
    @staticmethod
    def get_mapping_by_job(session: Session, job_id: str) -> Optional[DocumentMapping]:
        """Get document mapping by job ID."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return None
        
        return session.query(DocumentMapping).filter(
            DocumentMapping.job_id == job.job_id
        ).first()

class AnalysisResultDAO:
    """Data Access Object for analysis results."""
    
    @staticmethod
    def create_result(
        session: Session,
        job_id: str,
        stage_name: str,
        agent_name: str,
        analysis_data: Dict[str, Any],
        raw_output: Optional[str] = None,
        ai_model_used: Optional[str] = None,
        processing_time_seconds: Optional[float] = None,
        success: bool = True,
        error_details: Optional[str] = None
    ) -> Optional[AnalysisResult]:
        """Create analysis result record."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return None
        
        result = AnalysisResult(
            job_id=job.job_id,
            stage_name=stage_name,
            agent_name=agent_name,
            analysis_data=analysis_data,
            raw_output=raw_output,
            ai_model_used=ai_model_used,
            processing_time_seconds=processing_time_seconds,
            success=success,
            error_details=error_details,
            completed_at=datetime.now(timezone.utc) if success else None
        )
        
        session.add(result)
        session.commit()
        session.refresh(result)
        return result
    
    @staticmethod
    def get_results_by_job(session: Session, job_id: str) -> List[AnalysisResult]:
        """Get all analysis results for a job."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return []
        
        return session.query(AnalysisResult).filter(
            AnalysisResult.job_id == job.job_id
        ).order_by(AnalysisResult.started_at).all()
    
    @staticmethod
    def get_results_by_stage(
        session: Session,
        job_id: str,
        stage_name: str
    ) -> List[AnalysisResult]:
        """Get analysis results for specific stage."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return []
        
        return session.query(AnalysisResult).filter(
            and_(
                AnalysisResult.job_id == job.job_id,
                AnalysisResult.stage_name == stage_name
            )
        ).all()
    
    @staticmethod
    def get_successful_results(session: Session, job_id: str) -> List[AnalysisResult]:
        """Get only successful analysis results for a job."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return []
        
        return session.query(AnalysisResult).filter(
            and_(
                AnalysisResult.job_id == job.job_id,
                AnalysisResult.success == True
            )
        ).all()

class ChatMessageDAO:
    """Data Access Object for chat messages."""
    
    @staticmethod
    def create_message(
        session: Session,
        job_id: str,
        user_query: str,
        system_response: str,
        retrieved_sources: Optional[List[Dict[str, Any]]] = None,
        relevance_scores: Optional[List[float]] = None,
        response_time_seconds: Optional[float] = None,
        vector_search_time: Optional[float] = None,
        llm_generation_time: Optional[float] = None
    ) -> Optional[ChatMessage]:
        """Create chat message record."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return None
        
        message = ChatMessage(
            job_id=job.job_id,
            user_query=user_query,
            system_response=system_response,
            retrieved_sources=retrieved_sources or [],
            relevance_scores=relevance_scores or [],
            response_time_seconds=response_time_seconds,
            vector_search_time=vector_search_time,
            llm_generation_time=llm_generation_time
        )
        
        session.add(message)
        session.commit()
        session.refresh(message)
        return message
    
    @staticmethod
    def get_messages_by_job(
        session: Session,
        job_id: str,
        limit: Optional[int] = None
    ) -> List[ChatMessage]:
        """Get chat messages for a job."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return []
        
        query = session.query(ChatMessage).filter(
            ChatMessage.job_id == job.job_id
        ).order_by(ChatMessage.created_at)
        
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    @staticmethod
    def get_recent_messages(
        session: Session,
        job_id: str,
        limit: int = 10
    ) -> List[ChatMessage]:
        """Get recent chat messages for a job."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return []
        
        return (
            session.query(ChatMessage)
            .filter(ChatMessage.job_id == job.job_id)
            .order_by(desc(ChatMessage.created_at))
            .limit(limit)
            .all()
        )

class VectorCollectionDAO:
    """Data Access Object for vector collections."""
    
    @staticmethod
    def create_collection(
        session: Session,
        job_id: str,
        collection_name: str,
        embedding_model: str,
        chunk_count: int = 0
    ) -> Optional[VectorCollection]:
        """Create vector collection record."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return None
        
        collection = VectorCollection(
            job_id=job.job_id,
            collection_name=collection_name,
            embedding_model=embedding_model,
            chunk_count=chunk_count
        )
        
        session.add(collection)
        session.commit()
        session.refresh(collection)
        return collection
    
    @staticmethod
    def get_collection_by_job(session: Session, job_id: str) -> Optional[VectorCollection]:
        """Get vector collection by job ID."""
        job = JobDAO.get_job(session, job_id)
        if not job:
            return None
        
        return session.query(VectorCollection).filter(
            VectorCollection.job_id == job.job_id
        ).first()
    
    @staticmethod
    def update_chunk_count(
        session: Session,
        collection_name: str,
        chunk_count: int
    ) -> bool:
        """Update chunk count for collection."""
        collection = session.query(VectorCollection).filter(
            VectorCollection.collection_name == collection_name
        ).first()
        
        if not collection:
            return False
        
        collection.chunk_count = chunk_count
        collection.last_updated = datetime.now(timezone.utc)
        session.commit()
        return True

class AnalysisService:
    """High-level service for analysis operations."""
    
    @staticmethod
    def get_job_status(job_id: str) -> Optional[JobStatusResponse]:
        """Get comprehensive job status."""
        with next(get_db_session()) as session:
            job = JobDAO.get_job(session, job_id)
            if not job:
                return None
            
            return JobStatusResponse(
                job_id=str(job.job_id),
                status=job.status,
                created_at=job.created_at,
                started_at=job.started_at,
                completed_at=job.completed_at,
                filename=job.filename,
                file_size_bytes=job.file_size_bytes,
                processing_time_seconds=job.processing_time_seconds,
                progress_log=job.progress_log or [],
                error_message=job.error_message
            )
    
    @staticmethod
    def get_analysis_results(job_id: str) -> Optional[AnalysisResultResponse]:
        """Get comprehensive analysis results."""
        with next(get_db_session()) as session:
            job = JobDAO.get_job(session, job_id)
            if not job:
                return None
            
            # Get document mapping
            mapping = DocumentMappingDAO.get_mapping_by_job(session, job_id)
            mapping_data = None
            if mapping:
                mapping_data = {
                    "stages_identified": mapping.stages_identified,
                    "stage_boundaries": mapping.stage_boundaries,
                    "mapping_confidence": mapping.mapping_confidence,
                    "total_stages": mapping.total_stages
                }
            
            # Get analysis results organized by stage
            results = AnalysisResultDAO.get_results_by_job(session, job_id)
            analysis_data = {}
            
            for result in results:
                if result.stage_name not in analysis_data:
                    analysis_data[result.stage_name] = {}
                
                analysis_data[result.stage_name][result.agent_name] = {
                    "success": result.success,
                    "analysis_data": result.analysis_data,
                    "processing_time": result.processing_time_seconds,
                    "ai_model_used": result.ai_model_used,
                    "error_details": result.error_details
                }
            
            # Check if chat is enabled (vector collection exists)
            vector_collection = VectorCollectionDAO.get_collection_by_job(session, job_id)
            chat_enabled = vector_collection is not None
            vector_collection_id = str(vector_collection.collection_id) if vector_collection else None
            
            return AnalysisResultResponse(
                job_id=str(job.job_id),
                status=job.status,
                document_info={
                    "filename": job.filename,
                    "file_path": job.file_path,
                    "size_bytes": job.file_size_bytes,
                    "processing_time_seconds": job.processing_time_seconds
                },
                document_mapping=mapping_data,
                analysis_results=analysis_data,
                chat_enabled=chat_enabled,
                vector_collection_id=vector_collection_id
            )
    
    @staticmethod
    def create_analysis_job(
        filename: str,
        file_path: str,
        file_size_bytes: int
    ) -> str:
        """Create new analysis job and return job ID."""
        with next(get_db_session()) as session:
            job = JobDAO.create_job(session, filename, file_path, file_size_bytes)
            return str(job.job_id)