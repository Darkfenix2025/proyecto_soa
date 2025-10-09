# backend/modules/chat_module.py
import os
import sys
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import chromadb
from sentence_transformers import SentenceTransformer
import asyncio

# Add project root to path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from utils import agent_invoker
from .config import config

class ChatModule:
    """
    Enhanced RAG-based chat system for interacting with analyzed legal documents.
    Provides vector similarity search, context assembly, and source attribution.
    """
    
    def __init__(self):
        self.chroma_client = chromadb.PersistentClient(
            path=config.db_config.chroma_persist_directory
        )
        self.embedding_model = SentenceTransformer(config.ai_config.embedding_model)
        self.max_context_length = 4000  # Maximum context length for LLM
        self.similarity_threshold = 0.7  # Minimum similarity for relevant results
        self.conversation_history = {}  # Store conversation context per expediente
        
        print("INFO: [ChatModule] Enhanced RAG system initialized with ChromaDB and embedding model")
    
    async def chatear_con_expediente(self, pregunta_usuario: str, 
                                   expediente_id: str, 
                                   proveedor: str = "Ollama",
                                   max_results: int = 5,
                                   stage_filter: Optional[str] = None,
                                   conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Process a user question about a specific legal case using enhanced RAG with vector search.
        
        Args:
            pregunta_usuario: User's question
            expediente_id: Case/document identifier
            proveedor: AI provider to use
            max_results: Maximum number of relevant chunks to retrieve
            stage_filter: Optional filter by procedural stage
            conversation_id: Optional conversation ID for context continuity
            
        Returns:
            Dictionary with answer, source attribution, and relevance scoring
        """
        try:
            print(f"INFO: [ChatModule] Processing question for expediente: {expediente_id}")
            
            # Step 1: Vectorize the user question
            question_embedding = self._vectorize_question(pregunta_usuario)
            
            # Step 2: Retrieve relevant document chunks with optional stage filtering
            relevant_chunks = await self._retrieve_relevant_chunks(
                question_embedding, expediente_id, max_results, stage_filter
            )
            
            if not relevant_chunks:
                return {
                    "respuesta": "No encontré información relevante en el expediente para responder tu pregunta.",
                    "fuentes": [],
                    "confianza": "baja",
                    "timestamp": datetime.now().isoformat()
                }
            
            # Step 3: Build context from retrieved chunks with conversation history
            context = self._build_context_from_chunks(relevant_chunks)
            
            # Add conversation context if available
            if conversation_id and conversation_id in self.conversation_history:
                context = self._add_conversation_context(context, conversation_id)
            
            # Step 4: Generate response using LLM
            respuesta = await self._generate_response(
                pregunta_usuario, context, proveedor
            )
            
            # Step 5: Store conversation context and format response with enhanced sources
            if conversation_id:
                self._store_conversation_context(conversation_id, pregunta_usuario, respuesta)
            
            return {
                "respuesta": respuesta,
                "fuentes": self._format_sources(relevant_chunks),
                "confianza": self._calculate_confidence(relevant_chunks),
                "chunks_utilizados": len(relevant_chunks),
                "etapas_consultadas": list(set(chunk["metadata"].get("etapa_procesal", "unknown") for chunk in relevant_chunks)),
                "relevancia_promedio": round(sum(chunk["similarity"] for chunk in relevant_chunks) / len(relevant_chunks), 3) if relevant_chunks else 0,
                "conversation_id": conversation_id,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to process question: {str(e)}")
            return {
                "error": f"Error procesando pregunta: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    def _vectorize_question(self, question: str) -> List[float]:
        """Convert user question to embedding vector."""
        try:
            embedding = self.embedding_model.encode([question])
            return embedding[0].tolist()
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to vectorize question: {str(e)}")
            raise
    
    async def _retrieve_relevant_chunks(self, question_embedding: List[float], 
                                      expediente_id: str, 
                                      max_results: int,
                                      stage_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve relevant document chunks using enhanced vector similarity search with optional stage filtering."""
        try:
            # Get collection for this expediente
            collection_name = f"{config.db_config.vector_collection_prefix}_{expediente_id}"
            
            try:
                collection = self.chroma_client.get_collection(name=collection_name)
            except Exception:
                print(f"WARNING: [ChatModule] Collection not found: {collection_name}")
                return []
            
            # Perform similarity search with optional metadata filtering
            query_params = {
                "query_embeddings": [question_embedding],
                "n_results": max_results,
                "include": ["documents", "metadatas", "distances"]
            }
            
            # Add stage filter if specified
            if stage_filter:
                query_params["where"] = {"etapa_procesal": stage_filter}
            
            results = collection.query(**query_params)
            
            # Process results
            relevant_chunks = []
            if results["documents"] and results["documents"][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0]
                )):
                    # Convert distance to similarity score
                    similarity = 1 - distance
                    
                    # Filter by similarity threshold
                    if similarity >= self.similarity_threshold:
                        relevant_chunks.append({
                            "content": doc,
                            "metadata": metadata,
                            "similarity": similarity,
                            "rank": i + 1
                        })
            
            print(f"INFO: [ChatModule] Retrieved {len(relevant_chunks)} relevant chunks")
            return relevant_chunks
            
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to retrieve chunks: {str(e)}")
            return []
    
    def _build_context_from_chunks(self, chunks: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved chunks."""
        context_parts = []
        current_length = 0
        
        for chunk in chunks:
            content = chunk["content"]
            metadata = chunk["metadata"]
            
            # Add metadata context
            stage = metadata.get("etapa_procesal", "unknown")
            chunk_info = f"\n--- Fragmento de {stage} (Relevancia: {chunk['similarity']:.2f}) ---\n"
            chunk_text = chunk_info + content + "\n"
            
            # Check if adding this chunk would exceed max length
            if current_length + len(chunk_text) > self.max_context_length:
                break
            
            context_parts.append(chunk_text)
            current_length += len(chunk_text)
        
        return "\n".join(context_parts)
    
    async def _generate_response(self, question: str, context: str, proveedor: str) -> str:
        """Generate response using LLM with retrieved context."""
        try:
            # Build prompt for RAG
            prompt = self._build_rag_prompt(question, context)
            
            # Use agent invoker to get response
            contexto = {"contexto_documental_consolidado": context}
            
            resultado = await asyncio.create_task(
                agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
            )
            
            if resultado and isinstance(resultado, dict) and "respuesta" in resultado:
                return resultado["respuesta"]
            elif isinstance(resultado, str):
                return resultado
            else:
                return "No pude generar una respuesta adecuada con la información disponible."
                
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to generate response: {str(e)}")
            return f"Error generando respuesta: {str(e)}"
    
    def _build_rag_prompt(self, question: str, context: str) -> str:
        """Build RAG prompt for the LLM."""
        return f"""Eres un asistente legal especializado en derecho laboral argentino. Tu tarea es responder preguntas sobre expedientes judiciales basándote ÚNICAMENTE en la información proporcionada.

INSTRUCCIONES:
1. Responde SOLO basándote en la información del contexto proporcionado
2. Si la información no está en el contexto, di claramente que no tienes esa información
3. Cita las secciones relevantes cuando sea apropiado
4. Mantén un tono profesional y técnico
5. Si hay información contradictoria, señálalo
6. Sé preciso y conciso

PREGUNTA DEL USUARIO: {question}

CONTEXTO DEL EXPEDIENTE:
{context}

RESPUESTA:"""
    
    def _format_sources(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format source information for the response."""
        sources = []
        
        for chunk in chunks:
            metadata = chunk["metadata"]
            sources.append({
                "etapa_procesal": metadata.get("etapa_procesal", "unknown"),
                "chunk_id": metadata.get("chunk_id", "unknown"),
                "relevancia": round(chunk["similarity"], 3),
                "fragmento": chunk["content"][:200] + "..." if len(chunk["content"]) > 200 else chunk["content"]
            })
        
        return sources
    
    def _calculate_confidence(self, chunks: List[Dict[str, Any]]) -> str:
        """Calculate confidence level based on retrieved chunks."""
        if not chunks:
            return "muy_baja"
        
        avg_similarity = sum(chunk["similarity"] for chunk in chunks) / len(chunks)
        
        if avg_similarity >= 0.9:
            return "muy_alta"
        elif avg_similarity >= 0.8:
            return "alta"
        elif avg_similarity >= 0.7:
            return "media"
        else:
            return "baja"
    
    def _add_conversation_context(self, context: str, conversation_id: str) -> str:
        """Add conversation history to context for better continuity."""
        if conversation_id not in self.conversation_history:
            return context
        
        history = self.conversation_history[conversation_id]
        if not history:
            return context
        
        # Add recent conversation context (last 2 exchanges)
        recent_history = history[-4:]  # Last 2 Q&A pairs
        history_context = "\n--- CONTEXTO DE CONVERSACIÓN PREVIA ---\n"
        
        for i in range(0, len(recent_history), 2):
            if i + 1 < len(recent_history):
                history_context += f"Pregunta anterior: {recent_history[i]}\n"
                history_context += f"Respuesta anterior: {recent_history[i + 1]}\n\n"
        
        return history_context + context
    
    def _store_conversation_context(self, conversation_id: str, question: str, answer: str):
        """Store conversation context for continuity."""
        if conversation_id not in self.conversation_history:
            self.conversation_history[conversation_id] = []
        
        # Store question and answer
        self.conversation_history[conversation_id].extend([question, answer])
        
        # Keep only last 10 exchanges (20 items)
        if len(self.conversation_history[conversation_id]) > 20:
            self.conversation_history[conversation_id] = self.conversation_history[conversation_id][-20:]
    
    def get_available_expedientes(self) -> List[str]:
        """Get list of available expedientes for chat."""
        try:
            collections = self.chroma_client.list_collections()
            expediente_ids = []
            
            prefix = config.db_config.vector_collection_prefix
            for collection in collections:
                if collection.name.startswith(prefix):
                    # Extract expediente ID from collection name
                    expediente_id = collection.name[len(prefix) + 1:]  # +1 for underscore
                    expediente_ids.append(expediente_id)
            
            return expediente_ids
            
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to get available expedientes: {str(e)}")
            return []
    
    def get_expediente_info(self, expediente_id: str) -> Dict[str, Any]:
        """Get information about a specific expediente."""
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{expediente_id}"
            collection = self.chroma_client.get_collection(name=collection_name)
            
            # Get collection stats
            count = collection.count()
            
            # Get sample metadata to understand the expediente
            sample_results = collection.get(limit=5, include=["metadatas"])
            
            etapas_disponibles = set()
            if sample_results["metadatas"]:
                for metadata in sample_results["metadatas"]:
                    if "etapa_procesal" in metadata:
                        etapas_disponibles.add(metadata["etapa_procesal"])
            
            return {
                "expediente_id": expediente_id,
                "total_chunks": count,
                "etapas_disponibles": list(etapas_disponibles),
                "collection_name": collection_name
            }
            
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to get expediente info: {str(e)}")
            return {"error": str(e)}
    
    def search_by_stage(self, expediente_id: str, stage: str, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search for content within a specific procedural stage."""
        try:
            # Vectorize the query
            query_embedding = self._vectorize_question(query)
            
            # Get collection
            collection_name = f"{config.db_config.vector_collection_prefix}_{expediente_id}"
            collection = self.chroma_client.get_collection(name=collection_name)
            
            # Search with stage filter
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=max_results,
                where={"etapa_procesal": stage},
                include=["documents", "metadatas", "distances"]
            )
            
            # Process results
            chunks = []
            if results["documents"] and results["documents"][0]:
                for doc, metadata, distance in zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0]
                ):
                    similarity = 1 - distance
                    chunks.append({
                        "content": doc,
                        "metadata": metadata,
                        "similarity": similarity,
                        "stage": stage
                    })
            
            return chunks
            
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to search by stage: {str(e)}")
            return []
    
    def get_stage_summary(self, expediente_id: str, stage: str) -> Dict[str, Any]:
        """Get summary information about a specific procedural stage."""
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{expediente_id}"
            collection = self.chroma_client.get_collection(name=collection_name)
            
            # Get all chunks for this stage
            results = collection.get(
                where={"etapa_procesal": stage},
                include=["documents", "metadatas"]
            )
            
            if not results["documents"]:
                return {"error": f"No content found for stage: {stage}"}
            
            total_chunks = len(results["documents"])
            total_content_length = sum(len(doc) for doc in results["documents"])
            
            # Get sample content
            sample_content = results["documents"][0][:500] + "..." if results["documents"][0] else ""
            
            return {
                "stage": stage,
                "total_chunks": total_chunks,
                "total_content_length": total_content_length,
                "sample_content": sample_content,
                "available": True
            }
            
        except Exception as e:
            print(f"ERROR: [ChatModule] Failed to get stage summary: {str(e)}")
            return {"error": str(e), "available": False}
    
    def clear_conversation_history(self, conversation_id: Optional[str] = None):
        """Clear conversation history for a specific conversation or all conversations."""
        if conversation_id:
            if conversation_id in self.conversation_history:
                del self.conversation_history[conversation_id]
                print(f"INFO: [ChatModule] Cleared conversation history for: {conversation_id}")
        else:
            self.conversation_history.clear()
            print("INFO: [ChatModule] Cleared all conversation history")
    
    def get_conversation_history(self, conversation_id: str) -> List[Dict[str, str]]:
        """Get formatted conversation history for a specific conversation."""
        if conversation_id not in self.conversation_history:
            return []
        
        history = self.conversation_history[conversation_id]
        formatted_history = []
        
        for i in range(0, len(history), 2):
            if i + 1 < len(history):
                formatted_history.append({
                    "question": history[i],
                    "answer": history[i + 1],
                    "timestamp": datetime.now().isoformat()  # In real implementation, store actual timestamps
                })
        
        return formatted_history

# Global chat module instance
chat_module = ChatModule()