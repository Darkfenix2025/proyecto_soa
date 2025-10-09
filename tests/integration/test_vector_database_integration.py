# tests/integration/test_vector_database_integration.py
"""
Integration tests for vector database with database persistence.
"""

import pytest
import tempfile
import shutil
from unittest.mock import Mock, patch
from datetime import datetime

from backend.modules.vector_storage import VectorStorageManager

class TestVectorDatabaseIntegration:
    """Test vector database integration with database persistence."""
    
    def test_content_extraction_logic(self):
        """Test the enhanced content extraction logic."""
        # Create a mock vector manager to test content extraction
        with patch('backend.modules.vector_storage.chromadb'):
            with patch('backend.modules.vector_storage.SentenceTransformer'):
                manager = VectorStorageManager()
                
                # Test data matching the expected structure
                stage_result = {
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
                }
                
                content = manager._extract_enhanced_content(stage_result, "demanda")
                
                # Verify content extraction
                assert "Análisis por demanda_agent" in content
                assert "Demanda por despido injustificado" in content
                assert "Reintegro laboral; Pago de salarios caídos" in content
                assert "El trabajador fue despedido sin justa causa" in content
                assert "Análisis completo de la demanda laboral" in content
    
    def test_chunk_creation_logic(self):
        """Test content chunking functionality."""
        with patch('backend.modules.vector_storage.chromadb'):
            with patch('backend.modules.vector_storage.SentenceTransformer'):
                manager = VectorStorageManager()
                
                # Test short content (no chunking needed)
                short_content = "This is a short piece of content."
                chunks = manager._create_chunks(short_content)
                assert len(chunks) == 1
                assert chunks[0] == short_content
                
                # Test long content (chunking needed)
                long_content = "A" * 2000  # 2000 characters
                manager.chunk_size = 500
                manager.chunk_overlap = 100
                
                chunks = manager._create_chunks(long_content)
                assert len(chunks) > 1
                assert all(len(chunk) <= 500 for chunk in chunks)
                
                # Test sentence boundary detection
                sentence_content = "First sentence. " * 50 + "Last sentence."
                manager.chunk_size = 200
                manager.chunk_overlap = 50
                
                chunks = manager._create_chunks(sentence_content)
                # Should break at sentence boundaries when possible
                assert len(chunks) > 1
    
    def test_database_integration_mocking(self):
        """Test database integration with proper mocking."""
        with patch('backend.modules.vector_storage.chromadb'):
            with patch('backend.modules.vector_storage.SentenceTransformer'):
                with patch('backend.modules.vector_storage.get_db_session') as mock_db_session:
                    with patch('backend.modules.vector_storage.VectorCollectionDAO') as mock_dao:
                        
                        # Setup mocks
                        mock_session = Mock()
                        mock_db_session.return_value.__enter__.return_value = mock_session
                        mock_dao.create_collection.return_value = Mock()
                        
                        manager = VectorStorageManager()
                        
                        # Test the database registration method
                        import asyncio
                        
                        async def test_register():
                            await manager._register_collection_in_db("test_job", "test_collection", 25)
                            
                            # Verify database call was made (check that it was called, not exact args)
                            mock_dao.create_collection.assert_called_once()
                            
                            # Verify the call arguments separately
                            call_args = mock_dao.create_collection.call_args[0]
                            assert call_args[1] == "test_job"  # job_id
                            assert call_args[2] == "test_collection"  # collection_name
                            assert call_args[4] == 25  # chunk_count
                        
                        # Run the async test
                        asyncio.run(test_register())
    
    def test_legacy_compatibility_conversion(self):
        """Test legacy format conversion."""
        with patch('backend.modules.vector_storage.chromadb'):
            with patch('backend.modules.vector_storage.SentenceTransformer'):
                manager = VectorStorageManager()
                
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
                
                # Mock the new method to capture the converted format
                converted_mapping = None
                
                async def mock_store_with_mapping(job_id, document_mapping, analysis_results):
                    nonlocal converted_mapping
                    converted_mapping = document_mapping
                    return "test_collection"
                
                manager.store_document_with_mapping = mock_store_with_mapping
                
                # Test the conversion
                import asyncio
                
                async def test_conversion():
                    result = await manager.store_document_analysis(
                        "test_job", mock_mapa_documento, resultados_etapas
                    )
                    
                    assert result == "test_collection"
                    assert converted_mapping is not None
                    assert "demanda" in converted_mapping["stages_identified"]
                    assert converted_mapping["stage_boundaries"]["demanda"]["start"] == 0
                    assert converted_mapping["stage_boundaries"]["demanda"]["end"] == 1000
                
                asyncio.run(test_conversion())
    
    def test_collection_name_generation(self):
        """Test collection name generation logic."""
        with patch('backend.modules.vector_storage.chromadb'):
            with patch('backend.modules.vector_storage.SentenceTransformer'):
                with patch('backend.modules.vector_storage.config') as mock_config:
                    mock_config.db_config.vector_collection_prefix = "test_prefix"
                    
                    manager = VectorStorageManager()
                    
                    # Test collection info method logic
                    job_id = "test_job_123"
                    expected_collection_name = f"test_prefix_{job_id}"
                    
                    # Mock ChromaDB client
                    mock_collection = Mock()
                    mock_collection.count.return_value = 42
                    mock_collection.get.return_value = {
                        "metadatas": [
                            {"etapa_procesal": "demanda"},
                            {"etapa_procesal": "contestacion"}
                        ]
                    }
                    
                    manager.chroma_client = Mock()
                    manager.chroma_client.get_collection.return_value = mock_collection
                    
                    info = manager.get_collection_info(job_id)
                    
                    assert info["collection_name"] == expected_collection_name
                    assert info["job_id"] == job_id
                    assert info["total_chunks"] == 42
                    assert "demanda" in info["etapas_disponibles"]
                    assert "contestacion" in info["etapas_disponibles"]

@pytest.mark.asyncio
async def test_enhanced_vector_storage_workflow():
    """Test the complete enhanced vector storage workflow."""
    with patch('backend.modules.vector_storage.chromadb'):
        with patch('backend.modules.vector_storage.SentenceTransformer') as mock_transformer:
            with patch('backend.modules.vector_storage.get_db_session') as mock_db_session:
                with patch('backend.modules.vector_storage.VectorCollectionDAO') as mock_dao:
                    
                    # Setup mocks
                    mock_model = Mock()
                    mock_model.encode.return_value = [[0.1] * 384]  # Mock embedding
                    mock_transformer.return_value = mock_model
                    
                    mock_session = Mock()
                    mock_db_session.return_value.__enter__.return_value = mock_session
                    mock_dao.create_collection.return_value = Mock()
                    
                    # Create manager
                    manager = VectorStorageManager()
                    
                    # Mock ChromaDB operations
                    mock_collection = Mock()
                    manager.chroma_client = Mock()
                    manager.chroma_client.get_collection.side_effect = Exception("Not found")
                    manager.chroma_client.create_collection.return_value = mock_collection
                    
                    # Test data
                    job_id = "workflow_test_job"
                    document_mapping = {
                        "stages_identified": ["demanda", "contestacion"],
                        "stage_boundaries": {
                            "demanda": {"start": 0, "end": 1000},
                            "contestacion": {"start": 1001, "end": 2000}
                        }
                    }
                    analysis_results = {
                        "demanda": {
                            "demanda_agent": {
                                "success": True,
                                "analysis_data": {
                                    "resumen": "Test demanda analysis with sufficient content for chunking and storage",
                                    "pretensiones": ["Test pretension 1", "Test pretension 2"]
                                },
                                "raw_output": "Complete analysis output for testing purposes"
                            }
                        }
                    }
                    
                    # Execute workflow
                    collection_name = await manager.store_document_with_mapping(
                        job_id, document_mapping, analysis_results
                    )
                    
                    # Verify results
                    assert collection_name == f"expediente_{job_id}"
                    
                    # Verify ChromaDB operations
                    manager.chroma_client.create_collection.assert_called_once()
                    mock_collection.add.assert_called_once()
                    
                    # Verify database registration
                    mock_dao.create_collection.assert_called_once()
                    
                    # Verify content was processed
                    add_call_args = mock_collection.add.call_args[1]
                    assert len(add_call_args["ids"]) > 0
                    assert len(add_call_args["documents"]) > 0
                    assert len(add_call_args["embeddings"]) > 0
                    assert len(add_call_args["metadatas"]) > 0
                    
                    # Verify metadata structure
                    metadata = add_call_args["metadatas"][0]
                    assert metadata["job_id"] == job_id
                    assert metadata["etapa_procesal"] == "demanda"
                    assert "chunk_id" in metadata
                    assert "created_at" in metadata