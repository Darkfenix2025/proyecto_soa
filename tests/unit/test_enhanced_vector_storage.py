# tests/unit/test_enhanced_vector_storage.py
"""
Unit tests for enhanced vector storage functionality.
"""

import pytest
import tempfile
import shutil
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from backend.modules.vector_storage import VectorStorageManager

@pytest.fixture
def temp_chroma_dir():
    """Create temporary directory for ChromaDB."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)

@pytest.fixture
def mock_config(temp_chroma_dir):
    """Mock configuration for testing."""
    config_mock = Mock()
    config_mock.db_config.chroma_persist_directory = temp_chroma_dir
    config_mock.db_config.vector_collection_prefix = "test_expediente"
    config_mock.ai_config.embedding_model = "all-MiniLM-L6-v2"
    return config_mock

@pytest.fixture
def vector_manager(mock_config):
    """Create vector storage manager with mocked config."""
    with patch('backend.modules.vector_storage.config', mock_config):
        with patch('backend.modules.vector_storage.SentenceTransformer') as mock_transformer:
            # Mock the embedding model
            mock_model = Mock()
            mock_model.encode.return_value = [[0.1] * 384]  # Mock embedding vector
            mock_transformer.return_value = mock_model
            
            manager = VectorStorageManager()
            return manager

@pytest.fixture
def sample_document_mapping():
    """Sample document mapping data."""
    return {
        "stages_identified": ["demanda", "contestacion", "replica"],
        "stage_boundaries": {
            "demanda": {"start": 0, "end": 1000},
            "contestacion": {"start": 1001, "end": 2000},
            "replica": {"start": 2001, "end": 3000}
        }
    }

@pytest.fixture
def sample_analysis_results():
    """Sample analysis results data."""
    return {
        "demanda": {
            "demanda_agent": {
                "success": True,
                "analysis_data": {
                    "resumen": "Demanda por despido injustificado",
                    "pretensiones": ["Reintegro laboral", "Pago de salarios caídos"],
                    "hechos_relevantes": "El trabajador fue despedido sin justa causa"
                },
                "raw_output": "Análisis completo de la demanda laboral...",
                "processing_time": 15.2,
                "ai_model_used": "gemma3:4b-it-qat"
            }
        },
        "contestacion": {
            "contestacion_agent": {
                "success": True,
                "analysis_data": {
                    "resumen": "Contestación negando los hechos",
                    "defensas": ["Justa causa", "Procedimiento disciplinario"],
                    "excepciones": "Falta de legitimación en la causa"
                },
                "raw_output": "Análisis de la contestación de la demanda...",
                "processing_time": 12.8,
                "ai_model_used": "gemma3:4b-it-qat"
            }
        }
    }

class TestEnhancedVectorStorage:
    """Test enhanced vector storage functionality."""
    
    @pytest.mark.asyncio
    async def test_store_document_with_mapping(self, vector_manager, sample_document_mapping, sample_analysis_results):
        """Test storing document with enhanced mapping."""
        job_id = "test_job_123"
        
        with patch('backend.modules.vector_storage.get_db_session') as mock_db_session:
            mock_session = Mock()
            mock_db_session.return_value.__enter__.return_value = mock_session
            
            with patch('backend.modules.vector_storage.VectorCollectionDAO') as mock_dao:
                mock_dao.create_collection.return_value = Mock()
                
                collection_name = await vector_manager.store_document_with_mapping(
                    job_id, sample_document_mapping, sample_analysis_results
                )
                
                assert collection_name == f"test_expediente_{job_id}"
                mock_dao.create_collection.assert_called_once()
    
    def test_extract_enhanced_content(self, vector_manager, sample_analysis_results):
        """Test enhanced content extraction."""
        stage_result = sample_analysis_results["demanda"]
        content = vector_manager._extract_enhanced_content(stage_result, "demanda")
        
        assert "Análisis por demanda_agent" in content
        assert "Demanda por despido injustificado" in content
        assert "Reintegro laboral" in content
        assert "Análisis completo de la demanda laboral" in content
    
    def test_create_chunks(self, vector_manager):
        """Test content chunking functionality."""
        # Test short content (no chunking needed)
        short_content = "This is a short piece of content."
        chunks = vector_manager._create_chunks(short_content)
        assert len(chunks) == 1
        assert chunks[0] == short_content
        
        # Test long content (chunking needed)
        long_content = "A" * 2000  # 2000 characters
        vector_manager.chunk_size = 500
        vector_manager.chunk_overlap = 100
        
        chunks = vector_manager._create_chunks(long_content)
        assert len(chunks) > 1
        assert all(len(chunk) <= 500 for chunk in chunks)
    
    @pytest.mark.asyncio
    async def test_search_similar_content(self, vector_manager):
        """Test similarity search functionality."""
        job_id = "test_job_search"
        
        # Mock ChromaDB collection
        mock_collection = Mock()
        mock_collection.query.return_value = {
            "documents": [["Sample document content", "Another document"]],
            "metadatas": [[
                {"job_id": job_id, "etapa_procesal": "demanda", "chunk_id": "chunk_1"},
                {"job_id": job_id, "etapa_procesal": "contestacion", "chunk_id": "chunk_2"}
            ]],
            "distances": [[0.2, 0.4]]
        }
        
        vector_manager.chroma_client.get_collection.return_value = mock_collection
        
        results = await vector_manager.search_similar_content(job_id, "test query", limit=2)
        
        assert len(results) == 2
        assert results[0]["content"] == "Sample document content"
        assert results[0]["similarity_score"] == 0.8  # 1 - 0.2
        assert results[0]["stage"] == "demanda"
        assert results[1]["similarity_score"] == 0.6  # 1 - 0.4
    
    @pytest.mark.asyncio
    async def test_search_with_stage_filter(self, vector_manager):
        """Test similarity search with stage filtering."""
        job_id = "test_job_filter"
        
        mock_collection = Mock()
        mock_collection.query.return_value = {
            "documents": [["Filtered content"]],
            "metadatas": [[{"job_id": job_id, "etapa_procesal": "demanda", "chunk_id": "chunk_1"}]],
            "distances": [[0.1]]
        }
        
        vector_manager.chroma_client.get_collection.return_value = mock_collection
        
        results = await vector_manager.search_similar_content(
            job_id, "test query", stage_filter="demanda", limit=5
        )
        
        # Verify the where clause was used correctly
        mock_collection.query.assert_called_once()
        call_args = mock_collection.query.call_args
        assert call_args[1]["where"]["etapa_procesal"] == "demanda"
        assert call_args[1]["where"]["job_id"] == job_id
    
    def test_get_collection_stages(self, vector_manager):
        """Test getting available stages for a collection."""
        job_id = "test_job_stages"
        
        mock_collection = Mock()
        mock_collection.get.return_value = {
            "metadatas": [
                {"etapa_procesal": "demanda"},
                {"etapa_procesal": "contestacion"},
                {"etapa_procesal": "demanda"},  # Duplicate
                {"etapa_procesal": "replica"}
            ]
        }
        
        vector_manager.chroma_client.get_collection.return_value = mock_collection
        
        stages = vector_manager.get_collection_stages(job_id)
        
        assert len(stages) == 3  # Unique stages only
        assert "contestacion" in stages
        assert "demanda" in stages
        assert "replica" in stages
        assert stages == sorted(stages)  # Should be sorted
    
    def test_get_collection_info(self, vector_manager):
        """Test getting collection information."""
        job_id = "test_job_info"
        
        mock_collection = Mock()
        mock_collection.count.return_value = 25
        mock_collection.get.return_value = {
            "metadatas": [
                {"etapa_procesal": "demanda"},
                {"etapa_procesal": "contestacion"},
                {"etapa_procesal": "demanda"}
            ]
        }
        
        vector_manager.chroma_client.get_collection.return_value = mock_collection
        
        info = vector_manager.get_collection_info(job_id)
        
        assert info["job_id"] == job_id
        assert info["total_chunks"] == 25
        assert info["status"] == "available"
        assert "demanda" in info["etapas_disponibles"]
        assert "contestacion" in info["etapas_disponibles"]
        assert info["chunk_distribution"]["demanda"] == 2
        assert info["chunk_distribution"]["contestacion"] == 1
    
    def test_get_collection_info_not_found(self, vector_manager):
        """Test getting info for non-existent collection."""
        job_id = "nonexistent_job"
        
        vector_manager.chroma_client.get_collection.side_effect = Exception("Collection not found")
        
        info = vector_manager.get_collection_info(job_id)
        
        assert info["job_id"] == job_id
        assert info["status"] == "not_found"
        assert "error" in info
    
    def test_update_collection_metadata(self, vector_manager):
        """Test updating collection metadata."""
        job_id = "test_job_update"
        
        mock_collection = Mock()
        mock_collection.metadata = {"existing_key": "existing_value"}
        mock_collection.count.return_value = 30
        
        vector_manager.chroma_client.get_collection.return_value = mock_collection
        
        with patch('backend.modules.vector_storage.get_db_session') as mock_db_session:
            mock_session = Mock()
            mock_db_session.return_value.__enter__.return_value = mock_session
            
            with patch('backend.modules.vector_storage.VectorCollectionDAO') as mock_dao:
                new_metadata = {"new_key": "new_value"}
                result = vector_manager.update_collection_metadata(job_id, new_metadata)
                
                assert result is True
                mock_collection.modify.assert_called_once()
                
                # Check that metadata was merged correctly
                call_args = mock_collection.modify.call_args[1]
                updated_metadata = call_args["metadata"]
                assert updated_metadata["existing_key"] == "existing_value"
                assert updated_metadata["new_key"] == "new_value"
                assert "last_updated" in updated_metadata
    
    def test_delete_collection(self, vector_manager):
        """Test collection deletion."""
        job_id = "test_job_delete"
        
        result = vector_manager.delete_collection(job_id)
        
        assert result is True
        vector_manager.chroma_client.delete_collection.assert_called_once_with(
            name=f"test_expediente_{job_id}"
        )
    
    def test_delete_collection_error(self, vector_manager):
        """Test collection deletion with error."""
        job_id = "test_job_delete_error"
        
        vector_manager.chroma_client.delete_collection.side_effect = Exception("Delete failed")
        
        result = vector_manager.delete_collection(job_id)
        
        assert result is False
    
    def test_list_available_collections(self, vector_manager):
        """Test listing available collections."""
        # Mock collections
        mock_collection1 = Mock()
        mock_collection1.name = "test_expediente_job1"
        mock_collection2 = Mock()
        mock_collection2.name = "test_expediente_job2"
        mock_collection3 = Mock()
        mock_collection3.name = "other_collection"  # Should be filtered out
        
        vector_manager.chroma_client.list_collections.return_value = [
            mock_collection1, mock_collection2, mock_collection3
        ]
        
        # Mock get_collection_info for the relevant collections
        def mock_get_info(job_id):
            return {"job_id": job_id, "status": "available", "total_chunks": 10}
        
        vector_manager.get_collection_info = mock_get_info
        
        collections = vector_manager.list_available_collections()
        
        assert len(collections) == 2
        assert collections[0]["job_id"] == "job1"
        assert collections[1]["job_id"] == "job2"
    
    def test_cleanup_old_collections(self, vector_manager):
        """Test cleanup of old collections."""
        # Mock old collection
        old_collection = Mock()
        old_collection.name = "test_expediente_old_job"
        old_collection.metadata = {
            "created_at": "2023-01-01T00:00:00"  # Very old date
        }
        
        # Mock recent collection
        recent_collection = Mock()
        recent_collection.name = "test_expediente_recent_job"
        recent_collection.metadata = {
            "created_at": datetime.now().isoformat()  # Recent date
        }
        
        vector_manager.chroma_client.list_collections.return_value = [
            old_collection, recent_collection
        ]
        
        # Mock delete_collection to return True
        vector_manager.delete_collection = Mock(return_value=True)
        
        deleted_count = vector_manager.cleanup_old_collections(retention_days=1)
        
        assert deleted_count == 1
        vector_manager.delete_collection.assert_called_once_with("old_job")

class TestLegacyCompatibility:
    """Test legacy compatibility methods."""
    
    @pytest.mark.asyncio
    async def test_legacy_store_document_analysis(self, vector_manager):
        """Test legacy compatibility method."""
        job_id = "legacy_test_job"
        
        # Mock old format objects
        mock_etapa = Mock()
        mock_etapa.value = "demanda"
        
        mock_seccion = Mock()
        mock_seccion.etapa = mock_etapa
        mock_seccion.inicio_byte = 0
        mock_seccion.fin_byte = 1000
        
        mock_mapa_documento = Mock()
        mock_mapa_documento.secciones = [mock_seccion]
        
        resultados_etapas = {"demanda": {"test": "data"}}
        
        # Mock the new method
        vector_manager.store_document_with_mapping = Mock(return_value="test_collection")
        
        result = await vector_manager.store_document_analysis(
            job_id, mock_mapa_documento, resultados_etapas
        )
        
        assert result == "test_collection"
        
        # Verify the new method was called with converted format
        vector_manager.store_document_with_mapping.assert_called_once()
        call_args = vector_manager.store_document_with_mapping.call_args[0]
        
        assert call_args[0] == job_id  # job_id
        assert "demanda" in call_args[1]["stages_identified"]  # document_mapping
        assert call_args[1]["stage_boundaries"]["demanda"]["start"] == 0
        assert call_args[1]["stage_boundaries"]["demanda"]["end"] == 1000
        assert call_args[2] == resultados_etapas  # analysis_results