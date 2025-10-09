# tests/unit/test_api_server.py
import pytest
import tempfile
import os
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient

# Import the FastAPI app
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.api.server import app

class TestAPIServer:
    """Test suite for FastAPI server."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.client = TestClient(app)
    
    def test_root_endpoint(self):
        """Test root endpoint returns API information."""
        response = self.client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "La Máquina de Ganar Casos API"
        assert data["version"] == "1.0.0"
        assert data["status"] == "running"
        assert "endpoints" in data
    
    def test_health_check_endpoint(self):
        """Test health check endpoint."""
        response = self.client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert "config_valid" in data
        assert "orchestrator" in data
    
    @patch('backend.api.server.job_manager')
    @patch('backend.api.server.os.path.exists')
    def test_analyze_document_success(self, mock_exists, mock_job_manager):
        """Test successful document analysis initiation."""
        mock_exists.return_value = True
        mock_job_manager.create_job.return_value = "test-job-123"
        
        request_data = {
            "file_path": "/path/to/test.txt",
            "provider": "Ollama"
        }
        
        response = self.client.post("/analizar", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == "test-job-123"
        assert data["status"] == "pending"
        assert "Analysis started" in data["message"]
    
    @patch('backend.api.server.os.path.exists')
    def test_analyze_document_file_not_found(self, mock_exists):
        """Test analysis with non-existent file."""
        mock_exists.return_value = False
        
        request_data = {
            "file_path": "/path/to/nonexistent.txt",
            "provider": "Ollama"
        }
        
        response = self.client.post("/analizar", json=request_data)
        
        assert response.status_code == 404
        data = response.json()
        assert "File not found" in data["detail"]
    
    def test_analyze_document_invalid_provider(self):
        """Test analysis with invalid provider."""
        request_data = {
            "file_path": "/path/to/test.txt",
            "provider": "InvalidProvider"
        }
        
        response = self.client.post("/analizar", json=request_data)
        
        assert response.status_code == 400
        data = response.json()
        assert "Provider must be" in data["detail"]
    
    @patch('backend.api.server.job_manager')
    def test_get_analysis_status_success(self, mock_job_manager):
        """Test successful status retrieval."""
        mock_status = {
            "job_id": "test-job-123",
            "status": "processing",
            "progress_percentage": 50.0,
            "current_stage": "Analyzing demanda",
            "recent_logs": ["Log entry 1", "Log entry 2"]
        }
        mock_job_manager.get_job_status.return_value = mock_status
        
        response = self.client.get("/status/test-job-123")
        
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == "test-job-123"
        assert data["status"] == "processing"
        assert data["progress_percentage"] == 50.0
        assert data["current_stage"] == "Analyzing demanda"
    
    @patch('backend.api.server.job_manager')
    def test_get_analysis_status_not_found(self, mock_job_manager):
        """Test status retrieval for non-existent job."""
        mock_job_manager.get_job_status.return_value = None
        
        response = self.client.get("/status/nonexistent-job")
        
        assert response.status_code == 404
        data = response.json()
        assert "Job not found" in data["detail"]
    
    @patch('backend.api.server.job_manager')
    def test_get_analysis_results_success(self, mock_job_manager):
        """Test successful results retrieval."""
        mock_status = {
            "job_id": "test-job-123",
            "status": "completed",
            "progress_percentage": 100.0
        }
        mock_results = {
            "job_id": "test-job-123",
            "analysis_results": {"test": "data"},
            "completed_at": "2024-01-01T00:00:00"
        }
        
        mock_job_manager.get_job_status.return_value = mock_status
        mock_job_manager.get_job_results.return_value = mock_results
        
        response = self.client.get("/results/test-job-123")
        
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == "test-job-123"
        assert "analysis_results" in data
    
    @patch('backend.api.server.job_manager')
    def test_get_analysis_results_not_completed(self, mock_job_manager):
        """Test results retrieval for incomplete job."""
        mock_status = {
            "job_id": "test-job-123",
            "status": "processing",
            "progress_percentage": 50.0
        }
        mock_job_manager.get_job_status.return_value = mock_status
        
        response = self.client.get("/results/test-job-123")
        
        assert response.status_code == 202
        data = response.json()
        assert "not completed yet" in data["detail"]
    
    @patch('backend.api.server.job_manager')
    def test_get_analysis_results_not_found(self, mock_job_manager):
        """Test results retrieval for non-existent job."""
        mock_job_manager.get_job_status.return_value = None
        
        response = self.client.get("/results/nonexistent-job")
        
        assert response.status_code == 404
        data = response.json()
        assert "Job not found" in data["detail"]
    
    def test_upload_file_success(self):
        """Test successful file upload."""
        # Create a temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("Test content")
            temp_path = f.name
        
        try:
            with open(temp_path, 'rb') as f:
                response = self.client.post(
                    "/upload",
                    files={"file": ("test.txt", f, "text/plain")}
                )
            
            assert response.status_code == 200
            data = response.json()
            assert data["filename"] == "test.txt"
            assert "file_path" in data
            assert data["size_bytes"] > 0
            assert "upload_timestamp" in data
        finally:
            os.unlink(temp_path)
    
    def test_upload_file_invalid_type(self):
        """Test file upload with invalid file type."""
        # Create a temporary file with invalid extension
        with tempfile.NamedTemporaryFile(mode='w', suffix='.pdf', delete=False) as f:
            f.write("Test content")
            temp_path = f.name
        
        try:
            with open(temp_path, 'rb') as f:
                response = self.client.post(
                    "/upload",
                    files={"file": ("test.pdf", f, "application/pdf")}
                )
            
            assert response.status_code == 400
            data = response.json()
            assert "Only .txt, .doc, and .docx files are supported" in data["detail"]
        finally:
            os.unlink(temp_path)
    
    @patch('backend.api.server.job_manager')
    def test_delete_job_success(self, mock_job_manager):
        """Test successful job deletion."""
        mock_status = {
            "job_id": "test-job-123",
            "status": "completed"
        }
        mock_job_info = MagicMock()
        mock_job_info.results_path = None
        
        mock_job_manager.get_job_status.return_value = mock_status
        mock_job_manager.jobs = {"test-job-123": mock_job_info}
        mock_job_manager.job_logs = {"test-job-123": []}
        
        response = self.client.delete("/jobs/test-job-123")
        
        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == "test-job-123"
        assert "deleted successfully" in data["message"]
    
    @patch('backend.api.server.job_manager')
    def test_delete_job_not_found(self, mock_job_manager):
        """Test deletion of non-existent job."""
        mock_job_manager.get_job_status.return_value = None
        
        response = self.client.delete("/jobs/nonexistent-job")
        
        assert response.status_code == 404
        data = response.json()
        assert "Job not found" in data["detail"]
    
    @patch('backend.api.server.job_manager')
    def test_list_jobs_success(self, mock_job_manager):
        """Test successful job listing."""
        mock_jobs = {
            "job-1": MagicMock(),
            "job-2": MagicMock()
        }
        mock_status_1 = {
            "job_id": "job-1",
            "filename": "test1.txt",
            "status": "completed",
            "progress_percentage": 100.0,
            "created_at": "2024-01-01T00:00:00"
        }
        mock_status_2 = {
            "job_id": "job-2",
            "filename": "test2.txt",
            "status": "processing",
            "progress_percentage": 50.0,
            "created_at": "2024-01-01T01:00:00"
        }
        
        mock_job_manager.jobs.keys.return_value = ["job-1", "job-2"]
        mock_job_manager.get_job_status.side_effect = [mock_status_1, mock_status_2]
        
        response = self.client.get("/jobs")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_jobs"] == 2
        assert len(data["jobs"]) == 2
        assert data["jobs"][0]["job_id"] == "job-1"
        assert data["jobs"][1]["job_id"] == "job-2"
    
    @patch('backend.api.server.job_manager')
    def test_list_jobs_empty(self, mock_job_manager):
        """Test job listing when no jobs exist."""
        mock_job_manager.jobs.keys.return_value = []
        
        response = self.client.get("/jobs")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_jobs"] == 0
        assert len(data["jobs"]) == 0

if __name__ == "__main__":
    pytest.main([__file__])