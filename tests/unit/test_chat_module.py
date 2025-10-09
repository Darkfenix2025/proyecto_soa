# tests/unit/test_chat_module.py
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from backend.modules.chat_module import ChatModule

class TestChatModule:
    """Test suite for ChatModule."""
    
    def setup_method(self):
        """Set up test fixtures."""
        with patch('backend.modules.chat_module.chromadb.PersistentClient'), \
             patch('backend.modules.chat_module.SentenceTransformer'):
            self.chat_module = ChatModule()
    
    def test_init(self):
        """Test enhanced chat module initialization."""
        assert self.chat_module.max_context_length == 4000
        assert self.chat_module.similarity_threshold == 0.7
        assert hasattr(self.chat_module, 'conversation_history')
        assert isinstance(self.chat_module.conversation_history, dict)
    
    def test_vectorize_question(self):
        """Test question vectorization."""
        import numpy as np
        mock_embedding = np.array([[0.1, 0.2, 0.3, 0.4]])
        self.chat_module.embedding_model.encode = MagicMock(return_value=mock_embedding)
        
        result = self.chat_module._vectorize_question("¿Cuál es el estado del caso?")
        
        assert result == [0.1, 0.2, 0.3, 0.4]
        self.chat_module.embedding_model.encode.assert_called_once_with(["¿Cuál es el estado del caso?"])
    
    def test_vectorize_question_error(self):
        """Test question vectorization with error."""
        self.chat_module.embedding_model.encode = MagicMock(side_effect=Exception("Encoding failed"))
        
        with pytest.raises(Exception, match="Encoding failed"):
            self.chat_module._vectorize_question("test question")
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_chunks_success(self):
        """Test successful chunk retrieval."""
        # Mock collection
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "documents": [["Document 1", "Document 2"]],
            "metadatas": [[{"etapa_procesal": "demanda"}, {"etapa_procesal": "contestacion"}]],
            "distances": [[0.2, 0.3]]  # High similarity (low distance)
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        
        question_embedding = [0.1, 0.2, 0.3]
        chunks = await self.chat_module._retrieve_relevant_chunks(
            question_embedding, "test_expediente", 5
        )
        
        assert len(chunks) == 2
        assert chunks[0]["content"] == "Document 1"
        assert chunks[0]["similarity"] == 0.8  # 1 - 0.2
        assert chunks[1]["content"] == "Document 2"
        assert chunks[1]["similarity"] == 0.7  # 1 - 0.3
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_chunks_with_stage_filter(self):
        """Test chunk retrieval with stage filtering."""
        # Mock collection
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "documents": [["Demanda document"]],
            "metadatas": [[{"etapa_procesal": "demanda"}]],
            "distances": [[0.2]]
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        
        question_embedding = [0.1, 0.2, 0.3]
        chunks = await self.chat_module._retrieve_relevant_chunks(
            question_embedding, "test_expediente", 5, stage_filter="demanda"
        )
        
        assert len(chunks) == 1
        assert chunks[0]["content"] == "Demanda document"
        
        # Verify that query was called with where clause
        mock_collection.query.assert_called_once()
        call_args = mock_collection.query.call_args[1]
        assert "where" in call_args
        assert call_args["where"] == {"etapa_procesal": "demanda"}
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_chunks_collection_not_found(self):
        """Test chunk retrieval when collection doesn't exist."""
        self.chat_module.chroma_client.get_collection = MagicMock(
            side_effect=Exception("Collection not found")
        )
        
        question_embedding = [0.1, 0.2, 0.3]
        chunks = await self.chat_module._retrieve_relevant_chunks(
            question_embedding, "nonexistent_expediente", 5
        )
        
        assert chunks == []
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_chunks_low_similarity(self):
        """Test chunk retrieval with low similarity results."""
        # Mock collection with low similarity results
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "documents": [["Document 1", "Document 2"]],
            "metadatas": [[{"etapa_procesal": "demanda"}, {"etapa_procesal": "contestacion"}]],
            "distances": [[0.5, 0.6]]  # Low similarity (high distance)
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        
        question_embedding = [0.1, 0.2, 0.3]
        chunks = await self.chat_module._retrieve_relevant_chunks(
            question_embedding, "test_expediente", 5
        )
        
        # Should filter out low similarity results (below 0.7 threshold)
        assert chunks == []
    
    def test_build_context_from_chunks(self):
        """Test context building from chunks."""
        chunks = [
            {
                "content": "This is the first document content",
                "metadata": {"etapa_procesal": "demanda"},
                "similarity": 0.9
            },
            {
                "content": "This is the second document content",
                "metadata": {"etapa_procesal": "contestacion"},
                "similarity": 0.8
            }
        ]
        
        context = self.chat_module._build_context_from_chunks(chunks)
        
        assert "demanda" in context
        assert "contestacion" in context
        assert "first document content" in context
        assert "second document content" in context
        assert "Relevancia: 0.90" in context
        assert "Relevancia: 0.80" in context
    
    def test_build_context_from_chunks_max_length(self):
        """Test context building with max length limit."""
        # Create a chunk that would exceed max length
        long_content = "A" * 5000  # Longer than max_context_length
        chunks = [
            {
                "content": long_content,
                "metadata": {"etapa_procesal": "demanda"},
                "similarity": 0.9
            }
        ]
        
        # Set a small max length for testing
        original_max_length = self.chat_module.max_context_length
        self.chat_module.max_context_length = 100
        
        try:
            context = self.chat_module._build_context_from_chunks(chunks)
            assert len(context) <= 100
        finally:
            self.chat_module.max_context_length = original_max_length
    
    @pytest.mark.asyncio
    async def test_generate_response_success(self):
        """Test successful response generation."""
        with patch('backend.modules.chat_module.agent_invoker.invocar_agente_async') as mock_invoker:
            mock_invoker.return_value = {"respuesta": "Esta es la respuesta del agente"}
            
            response = await self.chat_module._generate_response(
                "¿Cuál es el estado?", "Context here", "Ollama"
            )
            
            assert response == "Esta es la respuesta del agente"
            mock_invoker.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_response_string_result(self):
        """Test response generation with string result."""
        with patch('backend.modules.chat_module.agent_invoker.invocar_agente_async') as mock_invoker:
            mock_invoker.return_value = "Direct string response"
            
            response = await self.chat_module._generate_response(
                "¿Cuál es el estado?", "Context here", "Ollama"
            )
            
            assert response == "Direct string response"
    
    @pytest.mark.asyncio
    async def test_generate_response_error(self):
        """Test response generation with error."""
        with patch('backend.modules.chat_module.agent_invoker.invocar_agente_async') as mock_invoker:
            mock_invoker.side_effect = Exception("AI service failed")
            
            response = await self.chat_module._generate_response(
                "¿Cuál es el estado?", "Context here", "Ollama"
            )
            
            assert "Error generando respuesta" in response
    
    def test_format_sources(self):
        """Test source formatting."""
        chunks = [
            {
                "content": "This is a long content that should be truncated because it exceeds 200 characters. " * 3,
                "metadata": {"etapa_procesal": "demanda", "chunk_id": "chunk_1"},
                "similarity": 0.9
            },
            {
                "content": "Short content",
                "metadata": {"etapa_procesal": "contestacion", "chunk_id": "chunk_2"},
                "similarity": 0.8
            }
        ]
        
        sources = self.chat_module._format_sources(chunks)
        
        assert len(sources) == 2
        assert sources[0]["etapa_procesal"] == "demanda"
        assert sources[0]["relevancia"] == 0.9
        assert sources[0]["fragmento"].endswith("...")  # Should be truncated
        assert sources[1]["etapa_procesal"] == "contestacion"
        assert sources[1]["relevancia"] == 0.8
        assert not sources[1]["fragmento"].endswith("...")  # Should not be truncated
    
    def test_calculate_confidence(self):
        """Test confidence calculation."""
        # Test very high confidence
        high_chunks = [{"similarity": 0.95}, {"similarity": 0.92}]
        assert self.chat_module._calculate_confidence(high_chunks) == "muy_alta"
        
        # Test high confidence
        high_chunks = [{"similarity": 0.85}, {"similarity": 0.82}]
        assert self.chat_module._calculate_confidence(high_chunks) == "alta"
        
        # Test medium confidence
        medium_chunks = [{"similarity": 0.75}, {"similarity": 0.72}]
        assert self.chat_module._calculate_confidence(medium_chunks) == "media"
        
        # Test low confidence
        low_chunks = [{"similarity": 0.65}, {"similarity": 0.62}]
        assert self.chat_module._calculate_confidence(low_chunks) == "baja"
        
        # Test empty chunks
        assert self.chat_module._calculate_confidence([]) == "muy_baja"
    
    def test_get_available_expedientes(self):
        """Test getting available expedientes."""
        mock_collection1 = MagicMock()
        mock_collection1.name = "expediente_case1"
        mock_collection2 = MagicMock()
        mock_collection2.name = "expediente_case2"
        mock_collection3 = MagicMock()
        mock_collection3.name = "other_collection"
        
        mock_collections = [mock_collection1, mock_collection2, mock_collection3]
        
        self.chat_module.chroma_client.list_collections = MagicMock(return_value=mock_collections)
        
        with patch('backend.modules.chat_module.config') as mock_config:
            mock_config.db_config.vector_collection_prefix = "expediente"
            
            expedientes = self.chat_module.get_available_expedientes()
            
            assert "case1" in expedientes
            assert "case2" in expedientes
            assert len(expedientes) == 2  # Should exclude "other_collection"
    
    def test_get_expediente_info_success(self):
        """Test getting expediente information."""
        mock_collection = MagicMock()
        mock_collection.count.return_value = 50
        mock_collection.get.return_value = {
            "metadatas": [
                {"etapa_procesal": "demanda"},
                {"etapa_procesal": "contestacion"},
                {"etapa_procesal": "demanda"}
            ]
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        
        with patch('backend.modules.chat_module.config') as mock_config:
            mock_config.db_config.vector_collection_prefix = "expediente"
            
            info = self.chat_module.get_expediente_info("test_case")
            
            assert info["expediente_id"] == "test_case"
            assert info["total_chunks"] == 50
            assert "demanda" in info["etapas_disponibles"]
            assert "contestacion" in info["etapas_disponibles"]
            assert len(info["etapas_disponibles"]) == 2  # Should deduplicate
    
    def test_get_expediente_info_error(self):
        """Test getting expediente information with error."""
        self.chat_module.chroma_client.get_collection = MagicMock(
            side_effect=Exception("Collection not found")
        )
        
        info = self.chat_module.get_expediente_info("nonexistent_case")
        
        assert "error" in info
        assert "Collection not found" in info["error"]
    
    @pytest.mark.asyncio
    async def test_chatear_con_expediente_success(self):
        """Test successful chat interaction."""
        # Mock all the methods
        self.chat_module._vectorize_question = MagicMock(return_value=[0.1, 0.2, 0.3])
        self.chat_module._retrieve_relevant_chunks = AsyncMock(return_value=[
            {
                "content": "Relevant content",
                "metadata": {"etapa_procesal": "demanda"},
                "similarity": 0.9
            }
        ])
        self.chat_module._build_context_from_chunks = MagicMock(return_value="Context")
        self.chat_module._generate_response = AsyncMock(return_value="AI response")
        self.chat_module._format_sources = MagicMock(return_value=[{"source": "info"}])
        self.chat_module._calculate_confidence = MagicMock(return_value="alta")
        
        result = await self.chat_module.chatear_con_expediente(
            "¿Cuál es el estado?", "test_expediente", "Ollama", 5
        )
        
        assert result["respuesta"] == "AI response"
        assert result["fuentes"] == [{"source": "info"}]
        assert result["confianza"] == "alta"
        assert result["chunks_utilizados"] == 1
    
    @pytest.mark.asyncio
    async def test_chatear_con_expediente_no_relevant_chunks(self):
        """Test chat interaction with no relevant chunks."""
        self.chat_module._vectorize_question = MagicMock(return_value=[0.1, 0.2, 0.3])
        self.chat_module._retrieve_relevant_chunks = AsyncMock(return_value=[])
        
        result = await self.chat_module.chatear_con_expediente(
            "¿Cuál es el estado?", "test_expediente", "Ollama", 5
        )
        
        assert "No encontré información relevante" in result["respuesta"]
        assert result["fuentes"] == []
        assert result["confianza"] == "baja"
    
    def test_store_conversation_context(self):
        """Test storing conversation context."""
        conversation_id = "test_conv_1"
        
        self.chat_module._store_conversation_context(conversation_id, "Question 1", "Answer 1")
        self.chat_module._store_conversation_context(conversation_id, "Question 2", "Answer 2")
        
        assert conversation_id in self.chat_module.conversation_history
        assert len(self.chat_module.conversation_history[conversation_id]) == 4
        assert self.chat_module.conversation_history[conversation_id] == ["Question 1", "Answer 1", "Question 2", "Answer 2"]
    
    def test_store_conversation_context_limit(self):
        """Test conversation context storage limit."""
        conversation_id = "test_conv_limit"
        
        # Add more than 10 exchanges (20 items)
        for i in range(15):
            self.chat_module._store_conversation_context(conversation_id, f"Question {i}", f"Answer {i}")
        
        # Should keep only last 10 exchanges (20 items)
        assert len(self.chat_module.conversation_history[conversation_id]) == 20
        # Should start from Question 5, Answer 5
        assert self.chat_module.conversation_history[conversation_id][0] == "Question 5"
        assert self.chat_module.conversation_history[conversation_id][-1] == "Answer 14"
    
    def test_add_conversation_context(self):
        """Test adding conversation context to current context."""
        conversation_id = "test_conv_context"
        self.chat_module.conversation_history[conversation_id] = [
            "Previous question", "Previous answer", "Another question", "Another answer"
        ]
        
        current_context = "Current document context"
        enhanced_context = self.chat_module._add_conversation_context(current_context, conversation_id)
        
        assert "CONTEXTO DE CONVERSACIÓN PREVIA" in enhanced_context
        assert "Previous question" in enhanced_context
        assert "Previous answer" in enhanced_context
        assert "Current document context" in enhanced_context
    
    def test_add_conversation_context_no_history(self):
        """Test adding conversation context when no history exists."""
        conversation_id = "nonexistent_conv"
        current_context = "Current document context"
        
        enhanced_context = self.chat_module._add_conversation_context(current_context, conversation_id)
        
        assert enhanced_context == current_context
    
    def test_clear_conversation_history_specific(self):
        """Test clearing specific conversation history."""
        self.chat_module.conversation_history["conv1"] = ["q1", "a1"]
        self.chat_module.conversation_history["conv2"] = ["q2", "a2"]
        
        self.chat_module.clear_conversation_history("conv1")
        
        assert "conv1" not in self.chat_module.conversation_history
        assert "conv2" in self.chat_module.conversation_history
    
    def test_clear_conversation_history_all(self):
        """Test clearing all conversation history."""
        self.chat_module.conversation_history["conv1"] = ["q1", "a1"]
        self.chat_module.conversation_history["conv2"] = ["q2", "a2"]
        
        self.chat_module.clear_conversation_history()
        
        assert len(self.chat_module.conversation_history) == 0
    
    def test_get_conversation_history(self):
        """Test getting formatted conversation history."""
        conversation_id = "test_history"
        self.chat_module.conversation_history[conversation_id] = [
            "Question 1", "Answer 1", "Question 2", "Answer 2"
        ]
        
        history = self.chat_module.get_conversation_history(conversation_id)
        
        assert len(history) == 2
        assert history[0]["question"] == "Question 1"
        assert history[0]["answer"] == "Answer 1"
        assert history[1]["question"] == "Question 2"
        assert history[1]["answer"] == "Answer 2"
    
    def test_get_conversation_history_empty(self):
        """Test getting conversation history for non-existent conversation."""
        history = self.chat_module.get_conversation_history("nonexistent")
        assert history == []
    
    def test_search_by_stage(self):
        """Test searching content by specific stage."""
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            "documents": [["Stage-specific content"]],
            "metadatas": [[{"etapa_procesal": "demanda", "chunk_id": "chunk_1"}]],
            "distances": [[0.3]]
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        self.chat_module._vectorize_question = MagicMock(return_value=[0.1, 0.2, 0.3])
        
        with patch('backend.modules.chat_module.config') as mock_config:
            mock_config.db_config.vector_collection_prefix = "expediente"
            
            results = self.chat_module.search_by_stage("test_case", "demanda", "search query", 5)
            
            assert len(results) == 1
            assert results[0]["content"] == "Stage-specific content"
            assert results[0]["stage"] == "demanda"
            assert results[0]["similarity"] == 0.7  # 1 - 0.3
    
    def test_get_stage_summary(self):
        """Test getting stage summary information."""
        mock_collection = MagicMock()
        mock_collection.get.return_value = {
            "documents": ["Content 1", "Content 2 with more text"],
            "metadatas": [{"etapa_procesal": "demanda"}, {"etapa_procesal": "demanda"}]
        }
        
        self.chat_module.chroma_client.get_collection = MagicMock(return_value=mock_collection)
        
        with patch('backend.modules.chat_module.config') as mock_config:
            mock_config.db_config.vector_collection_prefix = "expediente"
            
            summary = self.chat_module.get_stage_summary("test_case", "demanda")
            
            assert summary["stage"] == "demanda"
            assert summary["total_chunks"] == 2
            assert summary["total_content_length"] == len("Content 1") + len("Content 2 with more text")
            assert summary["available"] is True
    
    @pytest.mark.asyncio
    async def test_chatear_con_expediente_with_conversation_context(self):
        """Test chat interaction with conversation context."""
        # Set up existing conversation history
        self.chat_module.conversation_history["conv_1"] = ["Previous question", "Previous answer"]
        
        # Mock all the methods
        self.chat_module._vectorize_question = MagicMock(return_value=[0.1, 0.2, 0.3])
        self.chat_module._retrieve_relevant_chunks = AsyncMock(return_value=[
            {
                "content": "Relevant content",
                "metadata": {"etapa_procesal": "demanda"},
                "similarity": 0.9
            }
        ])
        self.chat_module._build_context_from_chunks = MagicMock(return_value="Context")
        self.chat_module._add_conversation_context = MagicMock(return_value="Enhanced context")
        self.chat_module._generate_response = AsyncMock(return_value="AI response")
        self.chat_module._format_sources = MagicMock(return_value=[{"source": "info"}])
        self.chat_module._calculate_confidence = MagicMock(return_value="alta")
        self.chat_module._store_conversation_context = MagicMock()
        
        result = await self.chat_module.chatear_con_expediente(
            "¿Cuál es el estado?", "test_expediente", "Ollama", 5, 
            stage_filter="demanda", conversation_id="conv_1"
        )
        
        assert result["respuesta"] == "AI response"
        assert result["fuentes"] == [{"source": "info"}]
        assert result["confianza"] == "alta"
        assert result["chunks_utilizados"] == 1
        assert result["etapas_consultadas"] == ["demanda"]
        assert result["relevancia_promedio"] == 0.9
        assert result["conversation_id"] == "conv_1"
        
        # Verify conversation context methods were called
        self.chat_module._add_conversation_context.assert_called_once_with("Context", "conv_1")
        self.chat_module._store_conversation_context.assert_called_once_with("conv_1", "¿Cuál es el estado?", "AI response")

if __name__ == "__main__":
    pytest.main([__file__])