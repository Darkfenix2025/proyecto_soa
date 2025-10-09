# tests/unit/test_database.py
"""
Unit tests for database models and data access layer.
"""

import pytest
import uuid
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.modules.database import (
    Base, AnalysisJob, DocumentMapping, AnalysisResult, 
    ChatMessage, VectorCollection, JobStatus
)
from backend.modules.data_access import (
    JobDAO, DocumentMappingDAO, AnalysisResultDAO, 
    ChatMessageDAO, VectorCollectionDAO, AnalysisService
)

@pytest.fixture
def test_db_session():
    """Create test database session."""
    # Use in-memory SQLite for testing
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    
    yield session
    
    session.close()

@pytest.fixture
def sample_job(test_db_session):
    """Create sample analysis job."""
    job = JobDAO.create_job(
        test_db_session,
        filename="test_expediente.txt",
        file_path="/path/to/test_expediente.txt",
        file_size_bytes=1024000
    )
    return job

class TestJobDAO:
    """Test JobDAO operations."""
    
    def test_create_job(self, test_db_session):
        """Test job creation."""
        job = JobDAO.create_job(
            test_db_session,
            filename="expediente.txt",
            file_path="/path/to/expediente.txt",
            file_size_bytes=500000
        )
        
        assert job.job_id is not None
        assert job.filename == "expediente.txt"
        assert job.file_path == "/path/to/expediente.txt"
        assert job.file_size_bytes == 500000
        assert job.status == JobStatus.PENDING
        assert job.progress_log == []
    
    def test_get_job(self, test_db_session, sample_job):
        """Test job retrieval."""
        job_id = str(sample_job.job_id)
        retrieved_job = JobDAO.get_job(test_db_session, job_id)
        
        assert retrieved_job is not None
        assert retrieved_job.job_id == sample_job.job_id
        assert retrieved_job.filename == sample_job.filename
    
    def test_get_job_invalid_id(self, test_db_session):
        """Test job retrieval with invalid ID."""
        job = JobDAO.get_job(test_db_session, "invalid-id")
        assert job is None
        
        job = JobDAO.get_job(test_db_session, str(uuid.uuid4()))
        assert job is None
    
    def test_update_job_status(self, test_db_session, sample_job):
        """Test job status updates."""
        job_id = str(sample_job.job_id)
        
        # Update to processing
        success = JobDAO.update_job_status(
            test_db_session, job_id, JobStatus.PROCESSING
        )
        assert success is True
        
        updated_job = JobDAO.get_job(test_db_session, job_id)
        assert updated_job.status == JobStatus.PROCESSING
        assert updated_job.started_at is not None
        
        # Update to completed
        success = JobDAO.update_job_status(
            test_db_session, job_id, JobStatus.COMPLETED
        )
        assert success is True
        
        updated_job = JobDAO.get_job(test_db_session, job_id)
        assert updated_job.status == JobStatus.COMPLETED
        assert updated_job.completed_at is not None
        assert updated_job.processing_time_seconds is not None
    
    def test_add_progress_log(self, test_db_session, sample_job):
        """Test progress log addition."""
        job_id = str(sample_job.job_id)
        
        success = JobDAO.add_progress_log(
            test_db_session, job_id, "mapping", "Starting document mapping"
        )
        assert success is True
        
        updated_job = JobDAO.get_job(test_db_session, job_id)
        assert len(updated_job.progress_log) == 1
        assert updated_job.progress_log[0]["stage"] == "mapping"
        assert updated_job.progress_log[0]["message"] == "Starting document mapping"
    
    def test_get_jobs_by_status(self, test_db_session):
        """Test filtering jobs by status."""
        # Create jobs with different statuses
        job1 = JobDAO.create_job(test_db_session, "file1.txt", "/path1", 1000)
        job2 = JobDAO.create_job(test_db_session, "file2.txt", "/path2", 2000)
        
        JobDAO.update_job_status(test_db_session, str(job1.job_id), JobStatus.PROCESSING)
        JobDAO.update_job_status(test_db_session, str(job2.job_id), JobStatus.COMPLETED)
        
        pending_jobs = JobDAO.get_jobs_by_status(test_db_session, JobStatus.PENDING)
        processing_jobs = JobDAO.get_jobs_by_status(test_db_session, JobStatus.PROCESSING)
        completed_jobs = JobDAO.get_jobs_by_status(test_db_session, JobStatus.COMPLETED)
        
        assert len(processing_jobs) == 1
        assert len(completed_jobs) == 1
        assert processing_jobs[0].job_id == job1.job_id
        assert completed_jobs[0].job_id == job2.job_id

class TestDocumentMappingDAO:
    """Test DocumentMappingDAO operations."""
    
    def test_create_mapping(self, test_db_session, sample_job):
        """Test document mapping creation."""
        job_id = str(sample_job.job_id)
        stages = ["demanda", "contestacion", "replica"]
        boundaries = {
            "demanda": {"start": 0, "end": 1000},
            "contestacion": {"start": 1001, "end": 2000},
            "replica": {"start": 2001, "end": 3000}
        }
        
        mapping = DocumentMappingDAO.create_mapping(
            test_db_session,
            job_id,
            stages,
            boundaries,
            0.95,
            8192,
            2.5
        )
        
        assert mapping is not None
        assert mapping.job_id == sample_job.job_id
        assert mapping.stages_identified == stages
        assert mapping.stage_boundaries == boundaries
        assert mapping.mapping_confidence == 0.95
        assert mapping.total_stages == 3
        assert mapping.chunk_size_used == 8192
        assert mapping.mapping_time_seconds == 2.5
    
    def test_get_mapping_by_job(self, test_db_session, sample_job):
        """Test mapping retrieval by job."""
        job_id = str(sample_job.job_id)
        
        # Create mapping
        stages = ["demanda", "contestacion"]
        boundaries = {
            "demanda": {"start": 0, "end": 1000},
            "contestacion": {"start": 1001, "end": 2000}
        }
        
        created_mapping = DocumentMappingDAO.create_mapping(
            test_db_session, job_id, stages, boundaries, 0.9, 4096
        )
        
        # Retrieve mapping
        retrieved_mapping = DocumentMappingDAO.get_mapping_by_job(test_db_session, job_id)
        
        assert retrieved_mapping is not None
        assert retrieved_mapping.mapping_id == created_mapping.mapping_id
        assert retrieved_mapping.stages_identified == stages

class TestAnalysisResultDAO:
    """Test AnalysisResultDAO operations."""
    
    def test_create_result(self, test_db_session, sample_job):
        """Test analysis result creation."""
        job_id = str(sample_job.job_id)
        analysis_data = {
            "summary": "Test analysis summary",
            "key_points": ["Point 1", "Point 2"],
            "confidence": 0.85
        }
        
        result = AnalysisResultDAO.create_result(
            test_db_session,
            job_id,
            "litis",
            "demanda_agent",
            analysis_data,
            raw_output="Raw agent output",
            ai_model_used="gemma3:4b-it-qat",
            processing_time_seconds=15.2,
            success=True
        )
        
        assert result is not None
        assert result.job_id == sample_job.job_id
        assert result.stage_name == "litis"
        assert result.agent_name == "demanda_agent"
        assert result.analysis_data == analysis_data
        assert result.success is True
        assert result.ai_model_used == "gemma3:4b-it-qat"
    
    def test_get_results_by_job(self, test_db_session, sample_job):
        """Test retrieving all results for a job."""
        job_id = str(sample_job.job_id)
        
        # Create multiple results
        AnalysisResultDAO.create_result(
            test_db_session, job_id, "litis", "demanda_agent", {"test": 1}
        )
        AnalysisResultDAO.create_result(
            test_db_session, job_id, "litis", "contestacion_agent", {"test": 2}
        )
        AnalysisResultDAO.create_result(
            test_db_session, job_id, "prueba", "testimonial_agent", {"test": 3}
        )
        
        results = AnalysisResultDAO.get_results_by_job(test_db_session, job_id)
        
        assert len(results) == 3
        assert results[0].stage_name == "litis"
        assert results[2].stage_name == "prueba"
    
    def test_get_results_by_stage(self, test_db_session, sample_job):
        """Test retrieving results by stage."""
        job_id = str(sample_job.job_id)
        
        # Create results for different stages
        AnalysisResultDAO.create_result(
            test_db_session, job_id, "litis", "demanda_agent", {"test": 1}
        )
        AnalysisResultDAO.create_result(
            test_db_session, job_id, "litis", "contestacion_agent", {"test": 2}
        )
        AnalysisResultDAO.create_result(
            test_db_session, job_id, "prueba", "testimonial_agent", {"test": 3}
        )
        
        litis_results = AnalysisResultDAO.get_results_by_stage(
            test_db_session, job_id, "litis"
        )
        prueba_results = AnalysisResultDAO.get_results_by_stage(
            test_db_session, job_id, "prueba"
        )
        
        assert len(litis_results) == 2
        assert len(prueba_results) == 1
        assert all(r.stage_name == "litis" for r in litis_results)
        assert prueba_results[0].stage_name == "prueba"

class TestChatMessageDAO:
    """Test ChatMessageDAO operations."""
    
    def test_create_message(self, test_db_session, sample_job):
        """Test chat message creation."""
        job_id = str(sample_job.job_id)
        retrieved_sources = [
            {
                "chunk_id": "chunk_1",
                "content": "Sample content",
                "stage": "demanda",
                "relevance_score": 0.85
            }
        ]
        
        message = ChatMessageDAO.create_message(
            test_db_session,
            job_id,
            "What is the main claim?",
            "The main claim is...",
            retrieved_sources,
            [0.85],
            2.5,
            1.2,
            1.3
        )
        
        assert message is not None
        assert message.job_id == sample_job.job_id
        assert message.user_query == "What is the main claim?"
        assert message.system_response == "The main claim is..."
        assert message.retrieved_sources == retrieved_sources
        assert message.response_time_seconds == 2.5
    
    def test_get_messages_by_job(self, test_db_session, sample_job):
        """Test retrieving messages by job."""
        job_id = str(sample_job.job_id)
        
        # Create multiple messages
        ChatMessageDAO.create_message(
            test_db_session, job_id, "Question 1", "Answer 1"
        )
        ChatMessageDAO.create_message(
            test_db_session, job_id, "Question 2", "Answer 2"
        )
        
        messages = ChatMessageDAO.get_messages_by_job(test_db_session, job_id)
        
        assert len(messages) == 2
        assert messages[0].user_query == "Question 1"
        assert messages[1].user_query == "Question 2"

class TestVectorCollectionDAO:
    """Test VectorCollectionDAO operations."""
    
    def test_create_collection(self, test_db_session, sample_job):
        """Test vector collection creation."""
        job_id = str(sample_job.job_id)
        
        collection = VectorCollectionDAO.create_collection(
            test_db_session,
            job_id,
            "expediente_test_collection",
            "google/embeddinggemma-300m",
            150
        )
        
        assert collection is not None
        assert collection.job_id == sample_job.job_id
        assert collection.collection_name == "expediente_test_collection"
        assert collection.embedding_model == "google/embeddinggemma-300m"
        assert collection.chunk_count == 150
    
    def test_get_collection_by_job(self, test_db_session, sample_job):
        """Test collection retrieval by job."""
        job_id = str(sample_job.job_id)
        
        created_collection = VectorCollectionDAO.create_collection(
            test_db_session, job_id, "test_collection", "embedding_model", 100
        )
        
        retrieved_collection = VectorCollectionDAO.get_collection_by_job(
            test_db_session, job_id
        )
        
        assert retrieved_collection is not None
        assert retrieved_collection.collection_id == created_collection.collection_id
        assert retrieved_collection.collection_name == "test_collection"
    
    def test_update_chunk_count(self, test_db_session, sample_job):
        """Test updating chunk count."""
        job_id = str(sample_job.job_id)
        
        collection = VectorCollectionDAO.create_collection(
            test_db_session, job_id, "update_test_collection", "model", 50
        )
        
        success = VectorCollectionDAO.update_chunk_count(
            test_db_session, "update_test_collection", 75
        )
        
        assert success is True
        
        updated_collection = VectorCollectionDAO.get_collection_by_job(
            test_db_session, job_id
        )
        assert updated_collection.chunk_count == 75

class TestAnalysisService:
    """Test high-level AnalysisService operations."""
    
    def test_create_analysis_job(self, test_db_session, monkeypatch):
        """Test job creation through service."""
        # Mock get_db_session to return our test session
        def mock_get_db_session():
            yield test_db_session
        
        monkeypatch.setattr(
            "backend.modules.data_access.get_db_session", 
            mock_get_db_session
        )
        
        job_id = AnalysisService.create_analysis_job(
            "service_test.txt",
            "/path/to/service_test.txt",
            2048000
        )
        
        assert job_id is not None
        assert isinstance(job_id, str)
        
        # Verify job was created
        job = JobDAO.get_job(test_db_session, job_id)
        assert job is not None
        assert job.filename == "service_test.txt"