# backend/modules/vector_storage.py
import os
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime
import chromadb
from sentence_transformers import SentenceTransformer
import uuid
import json

# Add project root to path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from .config import config
from .data_access import VectorCollectionDAO, get_db_session

class VectorStorageManager:
    """
    Enhanced vector storage manager that integrates with document mapping structure,
    database persistence, and provides metadata filtering capabilities for the chat system.
    """
    
    def __init__(self):
        self.chroma_client = chromadb.PersistentClient(
            path=config.db_config.chroma_persist_directory
        )
        self.embedding_model = SentenceTransformer(config.ai_config.embedding_model)
        self.chunk_size = 1000  # Characters per chunk
        self.chunk_overlap = 200  # Overlap between chunks
        
        print("INFO: [VectorStorageManager] Enhanced vector storage initialized with ChromaDB and database integration")
    
    async def store_document_with_mapping(self, job_id: str, document_mapping: Dict[str, Any], 
                                        analysis_results: Dict[str, Any], 
                                        file_content: Optional[str] = None) -> str:
        """
        Store document analysis results in vector database with enhanced mapping integration.
        
        Args:
            job_id: Unique job identifier
            document_mapping: Document mapping with stage boundaries
            analysis_results: Analysis results for each stage
            file_content: Optional full file content for direct chunking
            
        Returns:
            Collection name for the stored document
        """
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{job_id}"
            
            # Create or get collection
            try:
                collection = self.chroma_client.get_collection(name=collection_name)
                # Clear existing data if collection exists
                collection.delete()
            except Exception:
                pass
            
            collection = self.chroma_client.create_collection(
                name=collection_name,
                metadata={
                    "job_id": job_id, 
                    "created_at": datetime.now().isoformat(),
                    "embedding_model": config.ai_config.embedding_model
                }
            )
            
            print(f"INFO: [VectorStorageManager] Created collection: {collection_name}")
            
            # Process each stage and store chunks
            total_chunks_stored = 0
            stages_identified = document_mapping.get("stages_identified", [])
            stage_boundaries = document_mapping.get("stage_boundaries", {})
            
            for stage_name in stages_identified:
                if stage_name in analysis_results:
                    stage_result = analysis_results[stage_name]
                    stage_boundary = stage_boundaries.get(stage_name, {})
                    
                    # Extract content from analysis results
                    content_to_store = self._extract_enhanced_content(stage_result, stage_name)
                    
                    if content_to_store:
                        chunks_stored = await self._store_enhanced_stage_content(
                            collection, content_to_store, stage_name, stage_boundary, job_id
                        )
                        total_chunks_stored += chunks_stored
                        
                        print(f"INFO: [VectorStorageManager] Stored {chunks_stored} chunks for {stage_name}")
            
            # Store collection metadata in database
            await self._register_collection_in_db(job_id, collection_name, total_chunks_stored)
            
            print(f"INFO: [VectorStorageManager] Total chunks stored: {total_chunks_stored}")
            return collection_name
            
        except Exception as e:
            print(f"ERROR: [VectorStorageManager] Failed to store document analysis: {str(e)}")
            raise
    
    def _extract_enhanced_content(self, stage_result: Dict[str, Any], stage_name: str) -> str:
        """Extract relevant content from stage analysis results for enhanced vector storage."""
        content_parts = []
        
        # Handle different agent result structures within a stage
        if isinstance(stage_result, dict):
            for agent_name, agent_result in stage_result.items():
                if isinstance(agent_result, dict) and agent_result.get("success", False):
                    analysis_data = agent_result.get("analysis_data", {})
                    
                    # Extract structured analysis content
                    if isinstance(analysis_data, dict):
                        # Add agent context
                        content_parts.append(f"=== Análisis por {agent_name} ===")
                        
                        # Extract key findings
                        for key, value in analysis_data.items():
                            if isinstance(value, str) and len(value) > 30:  # Lowered threshold
                                content_parts.append(f"{key}: {value}")
                            elif isinstance(value, list):
                                # Handle lists of findings
                                if value and isinstance(value[0], str):
                                    content_parts.append(f"{key}: {'; '.join(value)}")
                            elif isinstance(value, dict):
                                # Handle nested structures
                                for subkey, subvalue in value.items():
                                    if isinstance(subvalue, str) and len(subvalue) > 20:  # Lowered threshold
                                        content_parts.append(f"{key} - {subkey}: {subvalue}")
                    
                    # Also include raw output if available and meaningful
                    raw_output = agent_result.get("raw_output", "")
                    if raw_output and len(raw_output) > 20:  # Lowered threshold for testing
                        content_parts.append(f"Análisis completo de {agent_name}: {raw_output}")
        
        return "\n\n".join(content_parts)
    
    async def _store_enhanced_stage_content(self, collection, content: str, stage_name: str, 
                                          stage_boundary: Dict[str, int], job_id: str) -> int:
        """Store content chunks for a specific stage with enhanced metadata."""
        if not content or len(content.strip()) < 50:
            return 0
        
        # Split content into chunks
        chunks = self._create_chunks(content)
        
        if not chunks:
            return 0
        
        # Prepare data for batch insertion
        chunk_ids = []
        chunk_texts = []
        chunk_embeddings = []
        chunk_metadatas = []
        
        for i, chunk_text in enumerate(chunks):
            chunk_id = f"{job_id}_{stage_name}_{i}_{uuid.uuid4().hex[:8]}"
            
            # Generate embedding
            embedding_result = self.embedding_model.encode([chunk_text])
            if isinstance(embedding_result, list):
                embedding = embedding_result[0]
            else:
                embedding = embedding_result[0].tolist()
            
            # Create enhanced metadata
            metadata = {
                "job_id": job_id,
                "etapa_procesal": stage_name,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "start_byte": stage_boundary.get("start", 0),
                "end_byte": stage_boundary.get("end", 0),
                "chunk_id": chunk_id,
                "content_length": len(chunk_text),
                "created_at": datetime.now().isoformat(),
                "embedding_model": config.ai_config.embedding_model
            }
            
            chunk_ids.append(chunk_id)
            chunk_texts.append(chunk_text)
            chunk_embeddings.append(embedding)
            chunk_metadatas.append(metadata)
        
        # Batch insert into collection
        collection.add(
            ids=chunk_ids,
            documents=chunk_texts,
            embeddings=chunk_embeddings,
            metadatas=chunk_metadatas
        )
        
        return len(chunks)
    
    def _create_chunks(self, content: str) -> List[str]:
        """Split content into overlapping chunks for better retrieval."""
        if len(content) <= self.chunk_size:
            return [content]
        
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + self.chunk_size
            
            # If this is not the last chunk, try to break at a sentence boundary
            if end < len(content):
                # Look for sentence endings within the overlap region
                sentence_end = content.rfind('.', end - self.chunk_overlap, end)
                if sentence_end > start:
                    end = sentence_end + 1
            
            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - self.chunk_overlap
            
            # Prevent infinite loop
            if start >= len(content):
                break
        
        return chunks
    
    async def _register_collection_in_db(self, job_id: str, collection_name: str, chunk_count: int):
        """Register vector collection in database for tracking."""
        try:
            with next(get_db_session()) as session:
                VectorCollectionDAO.create_collection(
                    session,
                    job_id,
                    collection_name,
                    config.ai_config.embedding_model,
                    chunk_count
                )
                print(f"INFO: [VectorStorageManager] Registered collection {collection_name} in database")
        except Exception as e:
            print(f"WARNING: [VectorStorageManager] Failed to register collection in database: {e}")
    
    async def search_similar_content(self, job_id: str, query: str, 
                                   stage_filter: Optional[str] = None, 
                                   limit: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar content in the vector database with optional stage filtering.
        
        Args:
            job_id: Job identifier for the document collection
            query: Search query text
            stage_filter: Optional filter by procedural stage
            limit: Maximum number of results to return
            
        Returns:
            List of similar content chunks with metadata
        """
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{job_id}"
            collection = self.chroma_client.get_collection(name=collection_name)
            
            # Generate query embedding
            embedding_result = self.embedding_model.encode([query])
            if isinstance(embedding_result, list):
                query_embedding = embedding_result[0]
            else:
                query_embedding = embedding_result[0].tolist()
            
            # Prepare where clause for filtering
            where_clause = {"job_id": job_id}
            if stage_filter:
                where_clause["etapa_procesal"] = stage_filter
            
            # Perform similarity search
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            formatted_results = []
            if results["documents"] and results["documents"][0]:
                for i in range(len(results["documents"][0])):
                    formatted_results.append({
                        "content": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "similarity_score": 1 - results["distances"][0][i],  # Convert distance to similarity
                        "chunk_id": results["metadatas"][0][i].get("chunk_id", ""),
                        "stage": results["metadatas"][0][i].get("etapa_procesal", "")
                    })
            
            return formatted_results
            
        except Exception as e:
            print(f"ERROR: [VectorStorageManager] Search failed for job {job_id}: {str(e)}")
            return []
    
    def get_collection_stages(self, job_id: str) -> List[str]:
        """Get available procedural stages for a document collection."""
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{job_id}"
            collection = self.chroma_client.get_collection(name=collection_name)
            
            # Get all unique stages
            results = collection.get(include=["metadatas"])
            stages = set()
            
            if results["metadatas"]:
                for metadata in results["metadatas"]:
                    if "etapa_procesal" in metadata:
                        stages.add(metadata["etapa_procesal"])
            
            return sorted(list(stages))
            
        except Exception as e:
            print(f"ERROR: [VectorStorageManager] Failed to get stages for job {job_id}: {str(e)}")
            return []
    
    def update_collection_metadata(self, job_id: str, new_metadata: Dict[str, Any]) -> bool:
        """Update collection metadata."""
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{job_id}"
            collection = self.chroma_client.get_collection(name=collection_name)
            
            # Update collection metadata
            current_metadata = collection.metadata or {}
            current_metadata.update(new_metadata)
            current_metadata["last_updated"] = datetime.now().isoformat()
            
            collection.modify(metadata=current_metadata)
            
            # Update database record
            with next(get_db_session()) as session:
                VectorCollectionDAO.update_chunk_count(
                    session, 
                    collection_name, 
                    collection.count()
                )
            
            return True
            
        except Exception as e:
            print(f"ERROR: [VectorStorageManager] Failed to update metadata for job {job_id}: {str(e)}")
            return False
    
    def cleanup_old_collections(self, retention_days: int = 30) -> int:
        """Clean up old vector collections based on retention policy."""
        try:
            collections = self.chroma_client.list_collections()
            deleted_count = 0
            cutoff_date = datetime.now().timestamp() - (retention_days * 24 * 60 * 60)
            
            prefix = config.db_config.vector_collection_prefix
            for collection in collections:
                if collection.name.startswith(prefix):
                    metadata = collection.metadata or {}
                    created_at_str = metadata.get("created_at", "")
                    
                    try:
                        created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                        if created_at.timestamp() < cutoff_date:
                            job_id = collection.name[len(prefix) + 1:]
                            if self.delete_collection(job_id):
                                deleted_count += 1
                    except (ValueError, AttributeError):
                        # Skip collections with invalid timestamps
                        continue
            
            print(f"INFO: [VectorStorageManager] Cleaned up {deleted_count} old collections")
            return deleted_count
            
        except Exception as e:
            print(f"ERROR: [VectorStorageManager] Cleanup failed: {str(e)}")
            return 0
    
    # Legacy compatibility method
    async def store_document_analysis(self, job_id: str, mapa_documento, resultados_etapas: Dict[str, Any]) -> str:
        """Legacy compatibility method for existing code."""
        # Convert old format to new format
        document_mapping = {
            "stages_identified": [seccion.etapa.value for seccion in mapa_documento.secciones],
            "stage_boundaries": {
                seccion.etapa.value: {"start": seccion.inicio_byte, "end": seccion.fin_byte}
                for seccion in mapa_documento.secciones
            }
        }
        
        return await self.store_document_with_mapping(job_id, document_mapping, resultados_etapas)
    
    def get_collection_info(self, job_id: str) -> Dict[str, Any]:
        """Get information about a stored document collection."""
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{job_id}"
            collection = self.chroma_client.get_collection(name=collection_name)
            
            # Get collection stats
            count = collection.count()
            
            # Get sample metadata to understand the document structure
            sample_results = collection.get(limit=10, include=["metadatas"])
            
            etapas_disponibles = set()
            chunk_distribution = {}
            
            if sample_results["metadatas"]:
                for metadata in sample_results["metadatas"]:
                    if "etapa_procesal" in metadata:
                        etapa = metadata["etapa_procesal"]
                        etapas_disponibles.add(etapa)
                        chunk_distribution[etapa] = chunk_distribution.get(etapa, 0) + 1
            
            return {
                "collection_name": collection_name,
                "job_id": job_id,
                "total_chunks": count,
                "etapas_disponibles": list(etapas_disponibles),
                "chunk_distribution": chunk_distribution,
                "status": "available"
            }
            
        except Exception as e:
            return {
                "job_id": job_id,
                "error": str(e),
                "status": "not_found"
            }
    
    def delete_collection(self, job_id: str) -> bool:
        """Delete a document collection from vector storage."""
        try:
            collection_name = f"{config.db_config.vector_collection_prefix}_{job_id}"
            self.chroma_client.delete_collection(name=collection_name)
            print(f"INFO: [VectorStorageManager] Deleted collection: {collection_name}")
            return True
        except Exception as e:
            print(f"ERROR: [VectorStorageManager] Failed to delete collection {job_id}: {str(e)}")
            return False
    
    def list_available_collections(self) -> List[Dict[str, Any]]:
        """List all available document collections."""
        try:
            collections = self.chroma_client.list_collections()
            available_collections = []
            
            prefix = config.db_config.vector_collection_prefix
            for collection in collections:
                if collection.name.startswith(prefix):
                    job_id = collection.name[len(prefix) + 1:]  # +1 for underscore
                    collection_info = self.get_collection_info(job_id)
                    available_collections.append(collection_info)
            
            return available_collections
            
        except Exception as e:
            print(f"ERROR: [VectorStorageManager] Failed to list collections: {str(e)}")
            return []

# Global vector storage manager instance
vector_storage_manager = VectorStorageManager()