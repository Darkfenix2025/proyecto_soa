# tests/integration/test_chat_vector_integration.py
import pytest
import tempfile
import os
import asyncio
from unittest.mock import patch, MagicMock
from backend.modules.chat_module import ChatModule
from backend.modules.vector_storage import VectorStorageManager
from backend.modules.orchestrator import MasterOrchestrator
from backend.modules.document_interfaces import MapaDocumento, SeccionDocumento, EtapaProcesal

class TestChatVectorIntegration:
    """Integration tests for chat system with vector database."""
    
    @pytest.fixture
    def temp_file(self):
        """Create a temporary file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write("""
DEMANDA LABORAL

En la ciudad de Buenos Aires, a los 15 días del mes de marzo de 2024, comparece Juan Pérez, 
DNI 12.345.678, con domicilio en Av. Corrientes 1234, CABA, y por su propio derecho expone:

OBJETO: Vengo por la presente a promover demanda laboral contra EMPRESA XYZ S.A., 
CUIT 30-12345678-9, con domicilio en Av. Santa Fe 5678, CABA, por los conceptos que 
se detallan a continuación.

HECHOS: El actor se desempeñó como empleado administrativo en la demandada desde el 
1 de enero de 2020 hasta el 31 de diciembre de 2023, percibiendo una remuneración 
mensual de $500.000. El despido se produjo sin causa justificada.

DERECHO: Corresponde el pago de indemnización por despido sin causa, preaviso, 
integración del mes de despido, vacaciones no gozadas y aguinaldo proporcional.

CONTESTACIÓN DE DEMANDA

La demandada EMPRESA XYZ S.A. contesta la demanda interpuesta por Juan Pérez y expone:

HECHOS: Es falso que el despido haya sido sin causa. El actor incurrió en abandono 
de trabajo al ausentarse durante 15 días consecutivos sin justificación alguna.

DERECHO: El despido fue justificado por la causal de abandono de trabajo prevista 
en el art. 244 de la LCT. No corresponde indemnización alguna.

RÉPLICA

El actor replica la contestación de demanda y manifiesta:

Las ausencias se debieron a problemas de salud debidamente certificados por médico 
de cabecera. Se acompañan certificados médicos que justifican las inasistencias.
            """)
            temp_path = f.name
        
        yield temp_path
        
        # Cleanup
        if os.path.exists(temp_path):
            os.unlink(temp_path)
    
    @pytest.fixture
    def mock_mapa_documento(self, temp_file):
        """Create a mock document mapping."""
        return MapaDocumento(
            ruta_archivo=temp_file,
            tamaño_bytes=1500,
            timestamp_mapeo="2024-01-15T10:30:00",
            confianza_global=0.85,
            secciones=[
                SeccionDocumento(
                    etapa=EtapaProcesal.DEMANDA,
                    inicio_byte=0,
                    fin_byte=500,
                    confianza=0.9
                ),
                SeccionDocumento(
                    etapa=EtapaProcesal.CONTESTACION,
                    inicio_byte=501,
                    fin_byte=1000,
                    confianza=0.8
                ),
                SeccionDocumento(
                    etapa=EtapaProcesal.REPLICA,
                    inicio_byte=1001,
                    fin_byte=1500,
                    confianza=0.85
                )
            ]
        )
    
    @pytest.fixture
    def mock_resultados_etapas(self):
        """Create mock analysis results."""
        return {
            "demanda": {
                "preprocessing": {
                    "resumen": "Demanda laboral por despido sin causa de Juan Pérez contra EMPRESA XYZ S.A."
                },
                "analysis": {
                    "objeto_demanda": "Reclamo por despido sin causa justificada",
                    "actor": "Juan Pérez, DNI 12.345.678",
                    "demandada": "EMPRESA XYZ S.A., CUIT 30-12345678-9",
                    "periodo_laboral": "1 de enero de 2020 hasta 31 de diciembre de 2023",
                    "remuneracion": "$500.000 mensuales",
                    "conceptos_reclamados": "Indemnización por despido, preaviso, integración, vacaciones, aguinaldo"
                }
            },
            "contestacion": {
                "preprocessing": {
                    "resumen": "Contestación de demanda alegando despido justificado por abandono de trabajo"
                },
                "analysis": {
                    "defensa": "Despido justificado por abandono de trabajo",
                    "causal_invocada": "Art. 244 LCT - abandono de trabajo",
                    "hechos_alegados": "Ausencias injustificadas durante 15 días consecutivos",
                    "posicion": "No corresponde indemnización alguna"
                }
            },
            "replica": {
                "preprocessing": {
                    "resumen": "Réplica justificando las ausencias por problemas de salud certificados"
                },
                "analysis": {
                    "justificacion": "Ausencias por problemas de salud certificados",
                    "prueba_ofrecida": "Certificados médicos",
                    "refutacion": "Las ausencias estaban debidamente justificadas"
                }
            }
        }
    
    def setup_method(self):
        """Set up test fixtures."""
        # Mock the dependencies to avoid actual ChromaDB and model loading
        with patch('backend.modules.vector_storage.chromadb.PersistentClient'), \
             patch('backend.modules.vector_storage.SentenceTransformer'), \
             patch('backend.modules.chat_module.chromadb.PersistentClient'), \
             patch('backend.modules.chat_module.SentenceTransformer'):
            self.vector_storage = VectorStorageManager()
            self.chat_module = ChatModule()
    
    @pytest.mark.asyncio
    async def test_vector_storage_integration(self, mock_mapa_documento, mock_resultados_etapas):
        """Test vector storage integration with document mapping."""
        job_id = "test_job_123"
        
        # Mock the embedding model and collection
        mock_collection = MagicMock()
        self.vector_storage.chroma_client.create_collection = MagicMock(return_value=mock_collection)
        self.vector_storage.chroma_client.get_collection = MagicMock(side_effect=Exception("Not found"))
        import numpy as np
        self.vector_storage.embedding_model.encode = MagicMock(return_value=np.array([[0.1, 0.2, 0.3, 0.4]]))
        
        # Test storing document analysis
        collection_name = await self.vector_storage.store_document_analysis(
            job_id, mock_mapa_documento, mock_resultados_etapas
        )
        
        # Verify collection was created
        assert collection_name == f"expediente_{job_id}"
        self.vector_storage.chroma_client.create_collection.assert_called_once()
        
        # Verify chunks were added to collection
        mock_collection.add.assert_called()
        
        # Check that add was called with proper structure
        call_args = mock_collection.add.call_args[1]  # Get keyword arguments
        assert "ids" in call_args
        assert "documents" in call_args
        assert "embeddings" in call_args
        assert "metadatas" in call_args
        
        # Verify metadata structure
        metadatas = call_args["metadatas"]
        assert len(metadatas) > 0
        
        # Check that all stages are represented
        stages_in_metadata = set(meta["etapa_procesal"] for meta in metadatas)
        expected_stages = {"demanda", "contestacion", "replica"}
        # Note: Only stages with meaningful content will be stored
        assert len(stages_in_metadata) > 0
        assert stages_in_metadata.issubset(expected_stages)
    
    @pytest.mark.asyncio
    async def test_chat_with_stored_vectors(self, mock_mapa_documento, mock_resultados_etapas):
        """Test chat functionality with stored vectors."""
        job_id = "test_job_456"
        
        # Mock vector storage
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "documents": [["Demanda laboral por despido sin causa de Juan Pérez contra EMPRESA XYZ S.A."]],
            "metadatas": [[{"etapa_procesal": "demanda", "job_id": job_id}]],
            "distances": [[0.2]]  # High similarity
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        import numpy as np
        self.chat_module.embedding_model.encode = MagicMock(return_value=np.array([[0.1, 0.2, 0.3]]))
        
        # Mock the agent invoker for response generation
        with patch('backend.modules.chat_module.agent_invoker.invocar_agente_async') as mock_invoker:
            mock_invoker.return_value = {
                "respuesta": "Según el expediente, Juan Pérez demandó a EMPRESA XYZ S.A. por despido sin causa."
            }
            
            # Test chat interaction
            result = await self.chat_module.chatear_con_expediente(
                "¿Quién es el actor en este caso?",
                job_id,
                "Ollama"
            )
            
            # Verify response structure
            assert "respuesta" in result
            assert "fuentes" in result
            assert "confianza" in result
            assert result["chunks_utilizados"] == 1
            
            # Verify that vector search was performed
            mock_collection.query.assert_called_once()
            
            # Verify response content
            assert "Juan Pérez" in result["respuesta"]
            assert "EMPRESA XYZ" in result["respuesta"]
    
    @pytest.mark.asyncio
    async def test_stage_filtering_in_chat(self, mock_mapa_documento, mock_resultados_etapas):
        """Test chat with stage filtering functionality."""
        job_id = "test_job_789"
        
        # Mock vector storage with stage-specific results
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "documents": [["Contestación alegando despido justificado por abandono de trabajo"]],
            "metadatas": [[{"etapa_procesal": "contestacion", "job_id": job_id}]],
            "distances": [[0.15]]
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        import numpy as np
        self.chat_module.embedding_model.encode = MagicMock(return_value=np.array([[0.1, 0.2, 0.3]]))
        
        with patch('backend.modules.chat_module.agent_invoker.invocar_agente_async') as mock_invoker:
            mock_invoker.return_value = {
                "respuesta": "La demandada alega despido justificado por abandono de trabajo según el art. 244 LCT."
            }
            
            # Test chat with stage filter
            result = await self.chat_module.chatear_con_expediente(
                "¿Cuál es la defensa de la demandada?",
                job_id,
                "Ollama",
                stage_filter="contestacion"
            )
            
            # Verify that stage filter was applied
            call_args = mock_collection.query.call_args[1]
            assert "where" in call_args
            assert call_args["where"] == {"etapa_procesal": "contestacion"}
            
            # Verify response
            assert "abandono de trabajo" in result["respuesta"]
            assert result["etapas_consultadas"] == ["contestacion"]
    
    @pytest.mark.asyncio
    async def test_conversation_context_management(self):
        """Test conversation context management in chat."""
        job_id = "test_job_context"
        conversation_id = "conv_123"
        
        # Mock vector storage
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "documents": [["Información relevante del expediente"]],
            "metadatas": [[{"etapa_procesal": "demanda", "job_id": job_id}]],
            "distances": [[0.3]]
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        import numpy as np
        self.chat_module.embedding_model.encode = MagicMock(return_value=np.array([[0.1, 0.2, 0.3]]))
        
        with patch('backend.modules.chat_module.agent_invoker.invocar_agente_async') as mock_invoker:
            mock_invoker.return_value = {"respuesta": "Primera respuesta"}
            
            # First interaction
            result1 = await self.chat_module.chatear_con_expediente(
                "¿Cuál es el objeto de la demanda?",
                job_id,
                "Ollama",
                conversation_id=conversation_id
            )
            
            assert result1["conversation_id"] == conversation_id
            
            # Verify conversation history was stored
            assert conversation_id in self.chat_module.conversation_history
            assert len(self.chat_module.conversation_history[conversation_id]) == 2
            
            # Second interaction with context
            mock_invoker.return_value = {"respuesta": "Segunda respuesta con contexto"}
            
            result2 = await self.chat_module.chatear_con_expediente(
                "¿Y cuál es el monto reclamado?",
                job_id,
                "Ollama",
                conversation_id=conversation_id
            )
            
            # Verify conversation history was updated
            assert len(self.chat_module.conversation_history[conversation_id]) == 4
            
            # Test getting conversation history
            history = self.chat_module.get_conversation_history(conversation_id)
            assert len(history) == 2
            assert history[0]["question"] == "¿Cuál es el objeto de la demanda?"
            assert history[1]["question"] == "¿Y cuál es el monto reclamado?"
    
    def test_vector_storage_collection_info(self, mock_mapa_documento):
        """Test getting collection information."""
        job_id = "test_info_job"
        
        # Mock collection with metadata
        mock_collection = MagicMock()
        mock_collection.count.return_value = 15
        mock_collection.get.return_value = {
            "metadatas": [
                {"etapa_procesal": "demanda", "job_id": job_id},
                {"etapa_procesal": "contestacion", "job_id": job_id},
                {"etapa_procesal": "demanda", "job_id": job_id}
            ]
        }
        
        self.vector_storage.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        
        # Test getting collection info
        info = self.vector_storage.get_collection_info(job_id)
        
        assert info["job_id"] == job_id
        assert info["total_chunks"] == 15
        assert "demanda" in info["etapas_disponibles"]
        assert "contestacion" in info["etapas_disponibles"]
        assert info["status"] == "available"
    
    def test_vector_storage_collection_management(self):
        """Test collection creation and deletion."""
        job_id = "test_mgmt_job"
        
        # Test listing collections
        mock_collection1 = MagicMock()
        mock_collection1.name = f"expediente_{job_id}"
        mock_collection2 = MagicMock()
        mock_collection2.name = "other_collection"
        
        self.vector_storage.chroma_client.list_collections = MagicMock(
            return_value=[mock_collection1, mock_collection2]
        )
        
        # Mock get_collection_info for the expediente collection
        with patch.object(self.vector_storage, 'get_collection_info') as mock_get_info:
            mock_get_info.return_value = {"job_id": job_id, "status": "available"}
            
            collections = self.vector_storage.list_available_collections()
            
            assert len(collections) == 1
            assert collections[0]["job_id"] == job_id
        
        # Test deleting collection
        self.vector_storage.chroma_client.delete_collection = MagicMock()
        
        result = self.vector_storage.delete_collection(job_id)
        
        assert result is True
        self.vector_storage.chroma_client.delete_collection.assert_called_once_with(
            name=f"expediente_{job_id}"
        )
    
    @pytest.mark.asyncio
    async def test_end_to_end_integration(self, temp_file):
        """Test complete end-to-end integration."""
        # This test would require more complex mocking of the entire pipeline
        # For now, we'll test the key integration points
        
        with patch('backend.modules.orchestrator.PreProcessorHeuristico'), \
             patch('backend.modules.orchestrator.SelectiveFileReader'), \
             patch('backend.modules.orchestrator.job_manager'), \
             patch('backend.modules.orchestrator.vector_storage_manager') as mock_vector_storage:
            
            # Mock the vector storage manager
            mock_vector_storage.store_document_analysis = MagicMock(
                return_value="expediente_test_job"
            )
            
            orchestrator = MasterOrchestrator("Ollama")
            
            # Verify that vector storage is integrated
            assert orchestrator.vector_storage == mock_vector_storage
            
            # The actual processing would require more complex mocking
            # but we've verified the integration points exist

if __name__ == "__main__":
    pytest.main([__file__])