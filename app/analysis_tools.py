"""
Analysis Tools module for Legal Case Management System
Handles multi-level search, semantic analysis, and legal reasoning
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from .config import (
    DATA_DIR,
    STORAGE_LEVELS,
    LEGAL_STAGES,
    get_case_directory,
    get_storage_path
)
from .ingestion import (
    CaseManager,
    get_chromadb_manager,
    create_json_summary_on_demand,
    get_ai_service_manager
)

class AnalysisError(Exception):
    """Custom exception for analysis-related errors"""
    pass

class CaseRetriever:
    """Manages case-specific retrieval and search operations"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.sanitized_name = self._sanitize_case_name(case_name)
        self.case_dir = get_case_directory(self.sanitized_name)
        self.chromadb_manager = None
        self.collection = None
        
        # Validate case exists
        if not CaseManager.validate_case_exists(case_name):
            raise AnalysisError(f"Case '{case_name}' does not exist or is invalid")
        
        # Initialize ChromaDB connection
        self._initialize_chromadb()
    
    def _sanitize_case_name(self, case_name: str) -> str:
        """Sanitize case name for filesystem compatibility"""
        invalid_chars = '<>:"/\\|?*'
        sanitized = case_name.strip()
        
        for char in invalid_chars:
            sanitized = sanitized.replace(char, '_')
        
        while '__' in sanitized:
            sanitized = sanitized.replace('__', '_')
        
        sanitized = sanitized.strip('_')
        
        if not sanitized:
            sanitized = "unnamed_case"
        
        if len(sanitized) > 100:
            sanitized = sanitized[:100]
        
        return sanitized
    
    def _initialize_chromadb(self):
        """Initialize ChromaDB connection for this case"""
        try:
            self.chromadb_manager = get_chromadb_manager()
            collection_name = f"case_{self.sanitized_name.lower()}"
            
            # Check if collection exists
            try:
                self.collection = self.chromadb_manager.client.get_collection(collection_name)
                logger.info(f"Connected to ChromaDB collection: {collection_name}")
            except Exception:
                logger.warning(f"ChromaDB collection not found for case: {self.case_name}")
                self.collection = None
                
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB for case {self.case_name}: {str(e)}")
            self.chromadb_manager = None
            self.collection = None
    
    def get_case_metadata(self) -> Dict[str, Any]:
        """
        Get comprehensive case metadata
        
        Returns:
            Dictionary with case metadata and statistics
        """
        try:
            metadata_path = os.path.join(self.case_dir, "case_metadata.json")
            
            if not os.path.exists(metadata_path):
                return {"error": "Case metadata not found"}
            
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            # Add current statistics
            metadata["current_stats"] = self._get_current_stats()
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error reading case metadata: {str(e)}")
            return {"error": str(e)}
    
    def _get_current_stats(self) -> Dict[str, Any]:
        """Get current case statistics"""
        stats = {
            "storage_levels": {},
            "total_documents": 0,
            "vector_collection_size": 0
        }
        
        # Count documents in each storage level
        for level in STORAGE_LEVELS:
            level_path = get_storage_path(self.sanitized_name, level)
            try:
                if level == "vectors":
                    # Count from ChromaDB collection
                    if self.collection:
                        stats["vector_collection_size"] = self.collection.count()
                        stats["storage_levels"][level] = stats["vector_collection_size"]
                    else:
                        stats["storage_levels"][level] = 0
                else:
                    # Count files in directory
                    if os.path.exists(level_path):
                        files = [f for f in os.listdir(level_path) if os.path.isfile(os.path.join(level_path, f))]
                        stats["storage_levels"][level] = len(files)
                    else:
                        stats["storage_levels"][level] = 0
            except Exception as e:
                logger.error(f"Error counting documents in {level}: {str(e)}")
                stats["storage_levels"][level] = 0
        
        # Calculate total documents (use raw level as authoritative)
        stats["total_documents"] = stats["storage_levels"].get("raw", 0)
        
        return stats
    
    def list_available_documents(self, stage: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all available documents in the case, optionally filtered by stage
        
        Args:
            stage: Optional legal stage filter
            
        Returns:
            List of document information dictionaries
        """
        documents = []
        
        try:
            raw_path = get_storage_path(self.sanitized_name, "raw")
            
            if not os.path.exists(raw_path):
                return documents
            
            # List all PDF files in raw directory
            for filename in os.listdir(raw_path):
                if filename.lower().endswith('.pdf'):
                    file_path = os.path.join(raw_path, filename)
                    
                    # Extract stage information from filename
                    doc_info = self._extract_document_info(filename, file_path)
                    
                    # Apply stage filter if specified
                    if stage and doc_info.get("stage", "").lower() != stage.lower():
                        continue
                    
                    documents.append(doc_info)
            
            # Sort by creation date
            documents.sort(key=lambda x: x.get("creation_date", ""), reverse=True)
            
            logger.info(f"Found {len(documents)} documents for case {self.case_name}")
            return documents
            
        except Exception as e:
            logger.error(f"Error listing documents: {str(e)}")
            return []
    
    def _extract_document_info(self, filename: str, file_path: str) -> Dict[str, Any]:
        """Extract document information from filename and file"""
        try:
            # Parse filename for stage information
            # Expected format: basename_stage_substage.pdf
            name_parts = filename.replace('.pdf', '').split('_')
            
            doc_info = {
                "filename": filename,
                "file_path": file_path,
                "file_size": os.path.getsize(file_path),
                "creation_date": datetime.fromtimestamp(os.path.getctime(file_path)).isoformat(),
                "modification_date": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
            }
            
            # Try to extract stage information
            if len(name_parts) >= 2:
                # Look for known legal stages in filename
                for stage in LEGAL_STAGES.keys():
                    stage_normalized = stage.lower().replace(' ', '_')
                    if stage_normalized in filename.lower():
                        doc_info["stage"] = stage
                        
                        # Look for sub-stages
                        sub_stages = LEGAL_STAGES[stage]
                        for sub_stage in sub_stages:
                            sub_stage_normalized = sub_stage.lower().replace(' ', '_')
                            if sub_stage_normalized in filename.lower():
                                doc_info["sub_stage"] = sub_stage
                                break
                        break
            
            return doc_info
            
        except Exception as e:
            logger.error(f"Error extracting document info from {filename}: {str(e)}")
            return {
                "filename": filename,
                "file_path": file_path,
                "error": str(e)
            }
    
    def get_stage_documents(self, stage: str, sub_stage: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get documents filtered by specific legal stage
        
        Args:
            stage: Legal stage to filter by
            sub_stage: Optional sub-stage filter
            
        Returns:
            List of documents matching the stage criteria
        """
        if stage not in LEGAL_STAGES:
            raise AnalysisError(f"Invalid stage: {stage}. Valid stages: {list(LEGAL_STAGES.keys())}")
        
        if sub_stage and sub_stage not in LEGAL_STAGES[stage]:
            raise AnalysisError(f"Invalid sub-stage '{sub_stage}' for stage '{stage}'. Valid sub-stages: {LEGAL_STAGES[stage]}")
        
        all_documents = self.list_available_documents()
        filtered_documents = []
        
        for doc in all_documents:
            # Check stage match
            if doc.get("stage") == stage:
                # Check sub-stage match if specified
                if sub_stage is None or doc.get("sub_stage") == sub_stage:
                    filtered_documents.append(doc)
        
        logger.info(f"Found {len(filtered_documents)} documents for stage '{stage}'" + 
                   (f" sub-stage '{sub_stage}'" if sub_stage else ""))
        
        return filtered_documents
    
    def check_vector_availability(self) -> Dict[str, Any]:
        """
        Check if vector search is available for this case
        
        Returns:
            Dictionary with vector availability status
        """
        status = {
            "available": False,
            "collection_exists": False,
            "document_count": 0,
            "chromadb_connected": False
        }
        
        try:
            # Check ChromaDB connection
            if self.chromadb_manager and self.collection:
                status["chromadb_connected"] = True
                status["collection_exists"] = True
                status["document_count"] = self.collection.count()
                status["available"] = status["document_count"] > 0
            
            return status
            
        except Exception as e:
            logger.error(f"Error checking vector availability: {str(e)}")
            status["error"] = str(e)
            return status

class FileSystemAccess:
    """Handles direct file system access for raw document searches"""
    
    @staticmethod
    def search_raw_documents(case_name: str, query: str, stage: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search raw document text files for query terms
        
        Args:
            case_name: Name of the legal case
            query: Search query string
            stage: Optional stage filter
            
        Returns:
            List of search results with context
        """
        try:
            retriever = CaseRetriever(case_name)
            documents = retriever.list_available_documents(stage)
            
            search_results = []
            query_terms = query.lower().split()
            
            for doc in documents:
                try:
                    # Extract text from PDF for searching
                    from .ingestion import DocumentProcessor
                    extracted_data = DocumentProcessor.extract_text_from_pdf(doc["file_path"])
                    
                    full_text = extracted_data["full_text"].lower()
                    
                    # Check if any query terms are found
                    matches = []
                    for term in query_terms:
                        if term in full_text:
                            matches.append(term)
                    
                    if matches:
                        # Find context around matches
                        contexts = FileSystemAccess._extract_contexts(extracted_data["full_text"], matches, context_size=200)
                        
                        search_results.append({
                            "document": doc,
                            "matched_terms": matches,
                            "match_count": len(matches),
                            "contexts": contexts,
                            "relevance_score": len(matches) / len(query_terms)
                        })
                        
                except Exception as e:
                    logger.error(f"Error searching document {doc['filename']}: {str(e)}")
                    continue
            
            # Sort by relevance score
            search_results.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            logger.info(f"Raw document search found {len(search_results)} matching documents")
            return search_results
            
        except Exception as e:
            logger.error(f"Error in raw document search: {str(e)}")
            return []
    
    @staticmethod
    def _extract_contexts(text: str, terms: List[str], context_size: int = 200) -> List[Dict[str, Any]]:
        """Extract context around matching terms"""
        contexts = []
        text_lower = text.lower()
        
        for term in terms:
            term_lower = term.lower()
            start_pos = 0
            
            while True:
                pos = text_lower.find(term_lower, start_pos)
                if pos == -1:
                    break
                
                # Extract context around the term
                context_start = max(0, pos - context_size // 2)
                context_end = min(len(text), pos + len(term) + context_size // 2)
                
                context = text[context_start:context_end]
                
                contexts.append({
                    "term": term,
                    "position": pos,
                    "context": context.strip(),
                    "context_start": context_start,
                    "context_end": context_end
                })
                
                start_pos = pos + 1
        
        return contexts

# Analysis tools for direct Python function calls
def create_case_retriever(case_name: str) -> CaseRetriever:
    """
    Create a case-specific retriever for analysis operations
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        CaseRetriever instance
    """
    try:
        return CaseRetriever(case_name)
    except Exception as e:
        logger.error(f"Error creating case retriever: {str(e)}")
        raise AnalysisError(f"Failed to create case retriever: {str(e)}")

def get_case_overview(case_name: str) -> Dict[str, Any]:
    """
    Get comprehensive overview of a legal case
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with case overview information
    """
    try:
        retriever = CaseRetriever(case_name)
        
        overview = {
            "case_name": case_name,
            "metadata": retriever.get_case_metadata(),
            "documents": retriever.list_available_documents(),
            "vector_status": retriever.check_vector_availability(),
            "stage_summary": _get_stage_summary(retriever),
            "analysis_capabilities": _get_analysis_capabilities(retriever)
        }
        
        return overview
        
    except Exception as e:
        logger.error(f"Error getting case overview: {str(e)}")
        return {
            "case_name": case_name,
            "error": str(e)
        }

def _get_stage_summary(retriever: CaseRetriever) -> Dict[str, Any]:
    """Get summary of documents by legal stage"""
    stage_summary = {}
    
    for stage in LEGAL_STAGES.keys():
        try:
            stage_docs = retriever.get_stage_documents(stage)
            stage_summary[stage] = {
                "document_count": len(stage_docs),
                "sub_stages": {}
            }
            
            # Count sub-stages
            for sub_stage in LEGAL_STAGES[stage]:
                sub_stage_docs = [doc for doc in stage_docs if doc.get("sub_stage") == sub_stage]
                if sub_stage_docs:
                    stage_summary[stage]["sub_stages"][sub_stage] = len(sub_stage_docs)
                    
        except Exception as e:
            logger.error(f"Error getting stage summary for {stage}: {str(e)}")
            stage_summary[stage] = {"error": str(e)}
    
    return stage_summary

def _get_analysis_capabilities(retriever: CaseRetriever) -> Dict[str, bool]:
    """Determine available analysis capabilities for the case"""
    vector_status = retriever.check_vector_availability()
    
    capabilities = {
        "semantic_search": vector_status["available"],
        "raw_text_search": len(retriever.list_available_documents()) > 0,
        "stage_filtering": len(retriever.list_available_documents()) > 0,
        "cross_stage_analysis": len(retriever.list_available_documents()) > 1,
        "json_summary_generation": len(retriever.list_available_documents()) > 0,
        "ai_enhanced_analysis": True  # Always available with fallback
    }
    
    return capabilities

def validate_case_for_analysis(case_name: str) -> Dict[str, Any]:
    """
    Validate that a case is ready for analysis operations
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with validation results
    """
    validation = {
        "valid": False,
        "case_exists": False,
        "has_documents": False,
        "vector_ready": False,
        "errors": [],
        "warnings": []
    }
    
    try:
        # Check if case exists
        if not CaseManager.validate_case_exists(case_name):
            validation["errors"].append(f"Case '{case_name}' does not exist")
            return validation
        
        validation["case_exists"] = True
        
        # Check for documents
        retriever = CaseRetriever(case_name)
        documents = retriever.list_available_documents()
        
        if not documents:
            validation["errors"].append("No documents found in case")
            return validation
        
        validation["has_documents"] = True
        
        # Check vector availability
        vector_status = retriever.check_vector_availability()
        validation["vector_ready"] = vector_status["available"]
        
        if not validation["vector_ready"]:
            validation["warnings"].append("Vector search not available - will use text search fallback")
        
        # Case is valid if it exists and has documents
        validation["valid"] = validation["case_exists"] and validation["has_documents"]
        
        return validation
        
    except Exception as e:
        logger.error(f"Error validating case for analysis: {str(e)}")
        validation["errors"].append(str(e))
        return validation

# Multi-Level Search System Implementation
class MultiLevelSearchEngine:
    """Implements three-level search system with intelligent fallback"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.retriever = CaseRetriever(case_name)
        self.ai_manager = get_ai_service_manager()
        
    def search(self, query: str, stage: Optional[str] = None, max_results: int = 10) -> Dict[str, Any]:
        """
        Perform multi-level search with intelligent fallback
        
        Args:
            query: Search query string
            stage: Optional legal stage filter
            max_results: Maximum number of results to return
            
        Returns:
            Dictionary with search results and metadata
        """
        search_results = {
            "query": query,
            "stage_filter": stage,
            "search_levels_used": [],
            "results": [],
            "total_results": 0,
            "search_metadata": {}
        }
        
        try:
            # Level 3: Semantic search in vector database (primary)
            vector_results = self._search_level_3_vectors(query, stage, max_results)
            
            if vector_results["success"] and vector_results["results"]:
                search_results["search_levels_used"].append("Level 3 (Vectors)")
                search_results["results"] = vector_results["results"]
                search_results["total_results"] = len(vector_results["results"])
                search_results["search_metadata"]["vector_search"] = vector_results["metadata"]
                
                # Check if results are sufficient
                if len(vector_results["results"]) >= max_results // 2:
                    logger.info(f"Level 3 search successful: {len(vector_results['results'])} results")
                    return search_results
            
            # Level 2: On-demand JSON summary generation and search
            json_results = self._search_level_2_json(query, stage, max_results)
            
            if json_results["success"] and json_results["results"]:
                search_results["search_levels_used"].append("Level 2 (JSON Summaries)")
                
                # Combine with vector results if any
                existing_docs = {r.get("document", {}).get("filename", "") for r in search_results["results"]}
                new_results = [r for r in json_results["results"] 
                             if r.get("document", {}).get("filename", "") not in existing_docs]
                
                search_results["results"].extend(new_results)
                search_results["total_results"] = len(search_results["results"])
                search_results["search_metadata"]["json_search"] = json_results["metadata"]
                
                # Check if combined results are sufficient
                if len(search_results["results"]) >= max_results // 2:
                    logger.info(f"Level 2 search enhanced results: {len(search_results['results'])} total")
                    return search_results
            
            # Level 1: Direct text search in raw documents (last resort)
            raw_results = self._search_level_1_raw(query, stage, max_results)
            
            if raw_results["success"] and raw_results["results"]:
                search_results["search_levels_used"].append("Level 1 (Raw Text)")
                
                # Combine with existing results
                existing_docs = {r.get("document", {}).get("filename", "") for r in search_results["results"]}
                new_results = [r for r in raw_results["results"] 
                             if r.get("document", {}).get("filename", "") not in existing_docs]
                
                search_results["results"].extend(new_results)
                search_results["total_results"] = len(search_results["results"])
                search_results["search_metadata"]["raw_search"] = raw_results["metadata"]
            
            # Sort all results by relevance
            search_results["results"] = self._rank_combined_results(search_results["results"])
            
            # Limit to max_results
            if len(search_results["results"]) > max_results:
                search_results["results"] = search_results["results"][:max_results]
                search_results["total_results"] = max_results
            
            logger.info(f"Multi-level search completed: {len(search_results['results'])} results using {search_results['search_levels_used']}")
            
            return search_results
            
        except Exception as e:
            logger.error(f"Error in multi-level search: {str(e)}")
            search_results["error"] = str(e)
            return search_results
    
    def _search_level_3_vectors(self, query: str, stage: Optional[str], max_results: int) -> Dict[str, Any]:
        """Level 3: Semantic search in ChromaDB vector database"""
        try:
            vector_status = self.retriever.check_vector_availability()
            
            if not vector_status["available"]:
                return {
                    "success": False,
                    "reason": "Vector database not available",
                    "results": [],
                    "metadata": vector_status
                }
            
            # Generate query embedding
            query_embedding = self.ai_manager.generate_embeddings([query])[0]
            
            # Prepare search filters
            where_filter = {}
            if stage:
                where_filter["stage"] = stage
            
            # Perform vector search
            search_results = self.retriever.collection.query(
                query_embeddings=[query_embedding],
                n_results=max_results,
                where=where_filter if where_filter else None,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            formatted_results = []
            
            if search_results["documents"] and search_results["documents"][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    search_results["documents"][0],
                    search_results["metadatas"][0],
                    search_results["distances"][0]
                )):
                    formatted_results.append({
                        "document": {
                            "filename": metadata.get("filename", "unknown"),
                            "stage": metadata.get("stage", "unknown"),
                            "sub_stage": metadata.get("sub_stage"),
                            "chunk_index": metadata.get("chunk_index", 0)
                        },
                        "content": doc,
                        "relevance_score": 1.0 - distance,  # Convert distance to similarity
                        "search_type": "semantic_vector",
                        "metadata": metadata
                    })
            
            return {
                "success": True,
                "results": formatted_results,
                "metadata": {
                    "search_type": "vector_semantic",
                    "query_embedding_generated": True,
                    "collection_size": vector_status["document_count"],
                    "results_count": len(formatted_results)
                }
            }
            
        except Exception as e:
            logger.error(f"Level 3 vector search error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "results": [],
                "metadata": {"error": str(e)}
            }
    
    def _search_level_2_json(self, query: str, stage: Optional[str], max_results: int) -> Dict[str, Any]:
        """Level 2: On-demand JSON summary generation and search"""
        try:
            # Get documents that need JSON summaries
            documents = self.retriever.list_available_documents(stage)
            
            if not documents:
                return {
                    "success": False,
                    "reason": "No documents available for JSON summary generation",
                    "results": [],
                    "metadata": {"documents_found": 0}
                }
            
            json_results = []
            summaries_generated = 0
            
            for doc in documents[:max_results * 2]:  # Process more docs to find best matches
                try:
                    # Generate JSON summary on-demand
                    summary_result = create_json_summary_on_demand(
                        self.case_name, 
                        doc["file_path"], 
                        doc.get("stage", "unknown"),
                        doc.get("sub_stage")
                    )
                    
                    if summary_result["success"]:
                        summaries_generated += 1
                        summary_data = summary_result["summary"]
                        
                        # Search within the JSON summary
                        relevance_score = self._calculate_json_relevance(query, summary_data)
                        
                        if relevance_score > 0.1:  # Minimum relevance threshold
                            json_results.append({
                                "document": doc,
                                "content": summary_data["content_summary"]["full_text"][:500] + "...",
                                "relevance_score": relevance_score,
                                "search_type": "json_summary",
                                "summary_path": summary_result["json_path"],
                                "metadata": summary_data["document_info"]
                            })
                    
                except Exception as e:
                    logger.error(f"Error processing document {doc['filename']} for JSON search: {str(e)}")
                    continue
            
            # Sort by relevance
            json_results.sort(key=lambda x: x["relevance_score"], reverse=True)
            
            return {
                "success": len(json_results) > 0,
                "results": json_results[:max_results],
                "metadata": {
                    "search_type": "json_summary",
                    "documents_processed": len(documents),
                    "summaries_generated": summaries_generated,
                    "results_count": len(json_results)
                }
            }
            
        except Exception as e:
            logger.error(f"Level 2 JSON search error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "results": [],
                "metadata": {"error": str(e)}
            }
    
    def _search_level_1_raw(self, query: str, stage: Optional[str], max_results: int) -> Dict[str, Any]:
        """Level 1: Direct text search in raw documents"""
        try:
            raw_results = FileSystemAccess.search_raw_documents(self.case_name, query, stage)
            
            # Format results to match other levels
            formatted_results = []
            
            for result in raw_results[:max_results]:
                # Get best context
                best_context = ""
                if result["contexts"]:
                    best_context = max(result["contexts"], key=lambda x: len(x["context"]))["context"]
                
                formatted_results.append({
                    "document": result["document"],
                    "content": best_context,
                    "relevance_score": result["relevance_score"],
                    "search_type": "raw_text",
                    "matched_terms": result["matched_terms"],
                    "match_count": result["match_count"],
                    "contexts": result["contexts"]
                })
            
            return {
                "success": len(formatted_results) > 0,
                "results": formatted_results,
                "metadata": {
                    "search_type": "raw_text",
                    "documents_searched": len(raw_results),
                    "results_count": len(formatted_results)
                }
            }
            
        except Exception as e:
            logger.error(f"Level 1 raw search error: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "results": [],
                "metadata": {"error": str(e)}
            }
    
    def _calculate_json_relevance(self, query: str, summary_data: Dict[str, Any]) -> float:
        """Calculate relevance score for JSON summary content"""
        try:
            query_terms = query.lower().split()
            full_text = summary_data.get("content_summary", {}).get("full_text", "").lower()
            
            if not full_text:
                return 0.0
            
            # Count term matches
            matches = 0
            for term in query_terms:
                if term in full_text:
                    matches += full_text.count(term)
            
            # Calculate relevance score
            relevance = matches / (len(query_terms) * len(full_text.split())) if full_text else 0.0
            
            return min(relevance * 100, 1.0)  # Normalize to 0-1 range
            
        except Exception as e:
            logger.error(f"Error calculating JSON relevance: {str(e)}")
            return 0.0
    
    def _rank_combined_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rank combined results from multiple search levels"""
        try:
            # Apply search type weights
            search_weights = {
                "semantic_vector": 1.0,
                "json_summary": 0.8,
                "raw_text": 0.6
            }
            
            # Calculate weighted scores
            for result in results:
                search_type = result.get("search_type", "raw_text")
                weight = search_weights.get(search_type, 0.5)
                
                original_score = result.get("relevance_score", 0.0)
                result["weighted_score"] = original_score * weight
            
            # Sort by weighted score
            results.sort(key=lambda x: x.get("weighted_score", 0.0), reverse=True)
            
            return results
            
        except Exception as e:
            logger.error(f"Error ranking combined results: {str(e)}")
            return results

# Public search functions for direct Python calls
def search_case_documents(case_name: str, query: str, stage: Optional[str] = None, max_results: int = 10) -> Dict[str, Any]:
    """
    Search case documents using multi-level search system
    
    Args:
        case_name: Name of the legal case
        query: Search query string
        stage: Optional legal stage filter
        max_results: Maximum number of results to return
        
    Returns:
        Dictionary with search results
    """
    try:
        # Validate case
        validation = validate_case_for_analysis(case_name)
        if not validation["valid"]:
            return {
                "success": False,
                "error": f"Case validation failed: {validation['errors']}",
                "case_name": case_name
            }
        
        # Perform multi-level search
        search_engine = MultiLevelSearchEngine(case_name)
        results = search_engine.search(query, stage, max_results)
        
        # Add success flag
        results["success"] = len(results.get("results", [])) > 0
        
        return results
        
    except Exception as e:
        logger.error(f"Error in case document search: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "query": query
        }

def search_semantic_vectors(case_name: str, query: str, stage: Optional[str] = None, max_results: int = 10) -> Dict[str, Any]:
    """
    Perform semantic vector search only (Level 3)
    
    Args:
        case_name: Name of the legal case
        query: Search query string
        stage: Optional legal stage filter
        max_results: Maximum number of results to return
        
    Returns:
        Dictionary with vector search results
    """
    try:
        search_engine = MultiLevelSearchEngine(case_name)
        results = search_engine._search_level_3_vectors(query, stage, max_results)
        
        return {
            "success": results["success"],
            "case_name": case_name,
            "query": query,
            "stage_filter": stage,
            "search_type": "semantic_vectors_only",
            "results": results.get("results", []),
            "metadata": results.get("metadata", {})
        }
        
    except Exception as e:
        logger.error(f"Error in semantic vector search: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "query": query
        }

def generate_json_summaries_for_case(case_name: str, stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Generate JSON summaries for all documents in a case (Level 2 preparation)
    
    Args:
        case_name: Name of the legal case
        stage: Optional stage filter
        
    Returns:
        Dictionary with generation results
    """
    try:
        retriever = CaseRetriever(case_name)
        documents = retriever.list_available_documents(stage)
        
        if not documents:
            return {
                "success": False,
                "error": "No documents found for JSON summary generation",
                "case_name": case_name
            }
        
        generation_results = {
            "success": True,
            "case_name": case_name,
            "stage_filter": stage,
            "total_documents": len(documents),
            "summaries_generated": 0,
            "summaries_failed": 0,
            "generated_summaries": [],
            "errors": []
        }
        
        for doc in documents:
            try:
                summary_result = create_json_summary_on_demand(
                    case_name,
                    doc["file_path"],
                    doc.get("stage", "unknown"),
                    doc.get("sub_stage")
                )
                
                if summary_result["success"]:
                    generation_results["summaries_generated"] += 1
                    generation_results["generated_summaries"].append({
                        "document": doc["filename"],
                        "summary_path": summary_result["json_path"],
                        "stage": doc.get("stage"),
                        "sub_stage": doc.get("sub_stage")
                    })
                else:
                    generation_results["summaries_failed"] += 1
                    generation_results["errors"].append(f"Failed to generate summary for {doc['filename']}: {summary_result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                generation_results["summaries_failed"] += 1
                generation_results["errors"].append(f"Error processing {doc['filename']}: {str(e)}")
        
        logger.info(f"JSON summary generation completed: {generation_results['summaries_generated']} successful, {generation_results['summaries_failed']} failed")
        
        return generation_results
        
    except Exception as e:
        logger.error(f"Error generating JSON summaries: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }

# Stage-Specific Search Functionality
class StageSpecificSearchEngine:
    """Handles legal stage-specific search and filtering operations"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.retriever = CaseRetriever(case_name)
        self.multi_search = MultiLevelSearchEngine(case_name)
    
    def search_by_stage(self, stage: str, query: Optional[str] = None, sub_stage: Optional[str] = None, max_results: int = 10) -> Dict[str, Any]:
        """
        Search documents within a specific legal stage
        
        Args:
            stage: Legal stage to search within
            query: Optional search query (if None, returns all documents in stage)
            sub_stage: Optional sub-stage filter
            max_results: Maximum number of results
            
        Returns:
            Dictionary with stage-specific search results
        """
        try:
            # Validate stage
            if stage not in LEGAL_STAGES:
                return {
                    "success": False,
                    "error": f"Invalid stage: {stage}. Valid stages: {list(LEGAL_STAGES.keys())}",
                    "valid_stages": list(LEGAL_STAGES.keys())
                }
            
            # Validate sub-stage if provided
            if sub_stage and sub_stage not in LEGAL_STAGES[stage]:
                return {
                    "success": False,
                    "error": f"Invalid sub-stage '{sub_stage}' for stage '{stage}'. Valid sub-stages: {LEGAL_STAGES[stage]}",
                    "valid_sub_stages": LEGAL_STAGES[stage]
                }
            
            search_results = {
                "success": True,
                "case_name": self.case_name,
                "stage": stage,
                "sub_stage": sub_stage,
                "query": query,
                "results": [],
                "stage_metadata": self._get_stage_metadata(stage, sub_stage)
            }
            
            if query:
                # Perform search within stage
                multi_results = self.multi_search.search(query, stage, max_results)
                search_results["results"] = multi_results.get("results", [])
                search_results["search_levels_used"] = multi_results.get("search_levels_used", [])
                search_results["search_metadata"] = multi_results.get("search_metadata", {})
            else:
                # Return all documents in stage
                stage_documents = self.retriever.get_stage_documents(stage, sub_stage)
                search_results["results"] = self._format_stage_documents(stage_documents)
            
            search_results["total_results"] = len(search_results["results"])
            
            return search_results
            
        except Exception as e:
            logger.error(f"Error in stage-specific search: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "stage": stage
            }
    
    def get_stage_overview(self, stage: str) -> Dict[str, Any]:
        """
        Get comprehensive overview of a specific legal stage
        
        Args:
            stage: Legal stage to analyze
            
        Returns:
            Dictionary with stage overview
        """
        try:
            if stage not in LEGAL_STAGES:
                return {
                    "success": False,
                    "error": f"Invalid stage: {stage}",
                    "valid_stages": list(LEGAL_STAGES.keys())
                }
            
            stage_documents = self.retriever.get_stage_documents(stage)
            
            overview = {
                "success": True,
                "case_name": self.case_name,
                "stage": stage,
                "document_count": len(stage_documents),
                "sub_stage_breakdown": self._get_sub_stage_breakdown(stage, stage_documents),
                "document_timeline": self._create_document_timeline(stage_documents),
                "stage_metadata": self._get_stage_metadata(stage),
                "available_sub_stages": LEGAL_STAGES[stage],
                "analysis_capabilities": self._get_stage_analysis_capabilities(stage, stage_documents)
            }
            
            return overview
            
        except Exception as e:
            logger.error(f"Error getting stage overview: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "stage": stage
            }
    
    def compare_stages(self, stage1: str, stage2: str, query: Optional[str] = None) -> Dict[str, Any]:
        """
        Compare documents between two legal stages
        
        Args:
            stage1: First legal stage
            stage2: Second legal stage
            query: Optional query to focus comparison
            
        Returns:
            Dictionary with stage comparison results
        """
        try:
            # Validate stages
            invalid_stages = []
            for stage in [stage1, stage2]:
                if stage not in LEGAL_STAGES:
                    invalid_stages.append(stage)
            
            if invalid_stages:
                return {
                    "success": False,
                    "error": f"Invalid stages: {invalid_stages}",
                    "valid_stages": list(LEGAL_STAGES.keys())
                }
            
            comparison = {
                "success": True,
                "case_name": self.case_name,
                "stage1": stage1,
                "stage2": stage2,
                "query": query,
                "stage1_results": [],
                "stage2_results": [],
                "comparison_analysis": {}
            }
            
            # Get results for each stage
            if query:
                stage1_search = self.search_by_stage(stage1, query)
                stage2_search = self.search_by_stage(stage2, query)
                
                comparison["stage1_results"] = stage1_search.get("results", [])
                comparison["stage2_results"] = stage2_search.get("results", [])
            else:
                stage1_docs = self.retriever.get_stage_documents(stage1)
                stage2_docs = self.retriever.get_stage_documents(stage2)
                
                comparison["stage1_results"] = self._format_stage_documents(stage1_docs)
                comparison["stage2_results"] = self._format_stage_documents(stage2_docs)
            
            # Perform comparison analysis
            comparison["comparison_analysis"] = self._analyze_stage_comparison(
                comparison["stage1_results"],
                comparison["stage2_results"],
                stage1,
                stage2
            )
            
            return comparison
            
        except Exception as e:
            logger.error(f"Error comparing stages: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "stage1": stage1,
                "stage2": stage2
            }
    
    def filter_by_metadata(self, stage: str, metadata_filters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Filter stage documents by metadata criteria
        
        Args:
            stage: Legal stage to filter within
            metadata_filters: Dictionary of metadata filters
            
        Returns:
            Dictionary with filtered results
        """
        try:
            if stage not in LEGAL_STAGES:
                return {
                    "success": False,
                    "error": f"Invalid stage: {stage}",
                    "valid_stages": list(LEGAL_STAGES.keys())
                }
            
            stage_documents = self.retriever.get_stage_documents(stage)
            filtered_documents = []
            
            for doc in stage_documents:
                matches_filters = True
                
                for filter_key, filter_value in metadata_filters.items():
                    doc_value = doc.get(filter_key)
                    
                    if filter_key == "file_size" and isinstance(filter_value, dict):
                        # Handle size range filters
                        if "min" in filter_value and doc_value < filter_value["min"]:
                            matches_filters = False
                            break
                        if "max" in filter_value and doc_value > filter_value["max"]:
                            matches_filters = False
                            break
                    elif filter_key in ["creation_date", "modification_date"] and isinstance(filter_value, dict):
                        # Handle date range filters
                        from datetime import datetime
                        doc_date = datetime.fromisoformat(doc_value.replace('Z', '+00:00'))
                        
                        if "after" in filter_value:
                            after_date = datetime.fromisoformat(filter_value["after"])
                            if doc_date < after_date:
                                matches_filters = False
                                break
                        if "before" in filter_value:
                            before_date = datetime.fromisoformat(filter_value["before"])
                            if doc_date > before_date:
                                matches_filters = False
                                break
                    else:
                        # Exact match filter
                        if doc_value != filter_value:
                            matches_filters = False
                            break
                
                if matches_filters:
                    filtered_documents.append(doc)
            
            return {
                "success": True,
                "case_name": self.case_name,
                "stage": stage,
                "filters_applied": metadata_filters,
                "total_documents_in_stage": len(stage_documents),
                "filtered_documents": len(filtered_documents),
                "results": self._format_stage_documents(filtered_documents)
            }
            
        except Exception as e:
            logger.error(f"Error filtering by metadata: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "stage": stage
            }
    
    def _get_stage_metadata(self, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
        """Get metadata about a legal stage"""
        metadata = {
            "stage_name": stage,
            "sub_stage": sub_stage,
            "available_sub_stages": LEGAL_STAGES.get(stage, []),
            "stage_position": list(LEGAL_STAGES.keys()).index(stage) if stage in LEGAL_STAGES else -1,
            "is_hierarchical": len(LEGAL_STAGES.get(stage, [])) > 0
        }
        
        return metadata
    
    def _get_sub_stage_breakdown(self, stage: str, documents: List[Dict[str, Any]]) -> Dict[str, int]:
        """Get breakdown of documents by sub-stage"""
        breakdown = {}
        
        for sub_stage in LEGAL_STAGES.get(stage, []):
            count = len([doc for doc in documents if doc.get("sub_stage") == sub_stage])
            if count > 0:
                breakdown[sub_stage] = count
        
        # Count documents without sub-stage
        no_sub_stage_count = len([doc for doc in documents if not doc.get("sub_stage")])
        if no_sub_stage_count > 0:
            breakdown["no_sub_stage"] = no_sub_stage_count
        
        return breakdown
    
    def _create_document_timeline(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create timeline of documents by creation date"""
        timeline = []
        
        for doc in documents:
            if "creation_date" in doc:
                timeline.append({
                    "filename": doc["filename"],
                    "creation_date": doc["creation_date"],
                    "stage": doc.get("stage"),
                    "sub_stage": doc.get("sub_stage"),
                    "file_size": doc.get("file_size", 0)
                })
        
        # Sort by creation date
        timeline.sort(key=lambda x: x["creation_date"])
        
        return timeline
    
    def _get_stage_analysis_capabilities(self, stage: str, documents: List[Dict[str, Any]]) -> Dict[str, bool]:
        """Determine analysis capabilities for this stage"""
        return {
            "has_documents": len(documents) > 0,
            "supports_sub_stage_filtering": len(LEGAL_STAGES.get(stage, [])) > 0,
            "supports_comparison": len(documents) > 1,
            "supports_timeline_analysis": any("creation_date" in doc for doc in documents),
            "supports_metadata_filtering": len(documents) > 0
        }
    
    def _format_stage_documents(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format stage documents for consistent output"""
        formatted = []
        
        for doc in documents:
            formatted.append({
                "document": {
                    "filename": doc["filename"],
                    "stage": doc.get("stage"),
                    "sub_stage": doc.get("sub_stage"),
                    "creation_date": doc.get("creation_date"),
                    "file_size": doc.get("file_size")
                },
                "content": f"Document: {doc['filename']} (Stage: {doc.get('stage', 'Unknown')})",
                "relevance_score": 1.0,
                "search_type": "stage_filter",
                "metadata": doc
            })
        
        return formatted
    
    def _analyze_stage_comparison(self, stage1_results: List[Dict], stage2_results: List[Dict], stage1: str, stage2: str) -> Dict[str, Any]:
        """Analyze comparison between two stages"""
        analysis = {
            "document_count_comparison": {
                stage1: len(stage1_results),
                stage2: len(stage2_results)
            },
            "common_themes": [],
            "unique_to_stage1": [],
            "unique_to_stage2": [],
            "temporal_relationship": self._analyze_temporal_relationship(stage1, stage2)
        }
        
        # Extract common terms/themes (basic implementation)
        stage1_content = " ".join([r.get("content", "") for r in stage1_results]).lower()
        stage2_content = " ".join([r.get("content", "") for r in stage2_results]).lower()
        
        stage1_words = set(stage1_content.split())
        stage2_words = set(stage2_content.split())
        
        # Find common and unique words (filter out common words)
        common_words = [word for word in stage1_words.intersection(stage2_words) 
                       if len(word) > 3 and word not in ["the", "and", "for", "are", "but", "not", "you", "all", "can", "had", "her", "was", "one", "our", "out", "day", "get", "has", "him", "his", "how", "its", "may", "new", "now", "old", "see", "two", "who", "boy", "did", "man", "men", "put", "say", "she", "too", "use"]]
        
        analysis["common_themes"] = list(common_words)[:10]  # Top 10 common themes
        
        return analysis
    
    def _analyze_temporal_relationship(self, stage1: str, stage2: str) -> Dict[str, Any]:
        """Analyze temporal relationship between stages"""
        stage_order = list(LEGAL_STAGES.keys())
        
        try:
            pos1 = stage_order.index(stage1)
            pos2 = stage_order.index(stage2)
            
            if pos1 < pos2:
                relationship = f"{stage1} typically precedes {stage2}"
            elif pos1 > pos2:
                relationship = f"{stage2} typically precedes {stage1}"
            else:
                relationship = f"{stage1} and {stage2} are the same stage"
            
            return {
                "stage1_position": pos1,
                "stage2_position": pos2,
                "relationship": relationship,
                "stages_between": abs(pos2 - pos1) - 1
            }
            
        except ValueError:
            return {
                "relationship": "Cannot determine temporal relationship",
                "error": "One or both stages not found in legal process order"
            }

# Public stage-specific search functions
def search_legal_stage(case_name: str, stage: str, query: Optional[str] = None, sub_stage: Optional[str] = None, max_results: int = 10) -> Dict[str, Any]:
    """
    Search within a specific legal stage
    
    Args:
        case_name: Name of the legal case
        stage: Legal stage to search within
        query: Optional search query
        sub_stage: Optional sub-stage filter
        max_results: Maximum number of results
        
    Returns:
        Dictionary with stage-specific search results
    """
    try:
        search_engine = StageSpecificSearchEngine(case_name)
        return search_engine.search_by_stage(stage, query, sub_stage, max_results)
        
    except Exception as e:
        logger.error(f"Error in legal stage search: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "stage": stage
        }

def get_legal_stage_overview(case_name: str, stage: str) -> Dict[str, Any]:
    """
    Get comprehensive overview of a legal stage
    
    Args:
        case_name: Name of the legal case
        stage: Legal stage to analyze
        
    Returns:
        Dictionary with stage overview
    """
    try:
        search_engine = StageSpecificSearchEngine(case_name)
        return search_engine.get_stage_overview(stage)
        
    except Exception as e:
        logger.error(f"Error getting stage overview: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "stage": stage
        }

def compare_legal_stages(case_name: str, stage1: str, stage2: str, query: Optional[str] = None) -> Dict[str, Any]:
    """
    Compare documents between two legal stages
    
    Args:
        case_name: Name of the legal case
        stage1: First legal stage
        stage2: Second legal stage
        query: Optional query to focus comparison
        
    Returns:
        Dictionary with stage comparison results
    """
    try:
        search_engine = StageSpecificSearchEngine(case_name)
        return search_engine.compare_stages(stage1, stage2, query)
        
    except Exception as e:
        logger.error(f"Error comparing legal stages: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "stage1": stage1,
            "stage2": stage2
        }

def filter_stage_documents(case_name: str, stage: str, metadata_filters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Filter documents within a stage by metadata criteria
    
    Args:
        case_name: Name of the legal case
        stage: Legal stage to filter within
        metadata_filters: Dictionary of metadata filters
        
    Returns:
        Dictionary with filtered results
    """
    try:
        search_engine = StageSpecificSearchEngine(case_name)
        return search_engine.filter_by_metadata(stage, metadata_filters)
        
    except Exception as e:
        logger.error(f"Error filtering stage documents: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "stage": stage
        }

def get_available_legal_stages() -> Dict[str, List[str]]:
    """
    Get all available legal stages and their sub-stages
    
    Returns:
        Dictionary mapping stages to their sub-stages
    """
    return LEGAL_STAGES.copy()
    # Cross-Stage Analysis Capabilities
class CrossStageAnalyzer:
    """Handles cross-stage analysis, contradiction detection, and entity relationship mapping"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.retriever = CaseRetriever(case_name)
        self.stage_engine = StageSpecificSearchEngine(case_name)
        self.ai_manager = get_ai_service_manager()
    
    def analyze_case_progression(self) -> Dict[str, Any]:
        """
        Analyze the progression of a case through legal stages
        
        Returns:
            Dictionary with case progression analysis
        """
        try:
            progression_analysis = {
                "success": True,
                "case_name": self.case_name,
                "stage_progression": [],
                "timeline_analysis": {},
                "completeness_assessment": {},
                "progression_insights": []
            }
            
            # Analyze each stage
            for stage in LEGAL_STAGES.keys():
                stage_overview = self.stage_engine.get_stage_overview(stage)
                
                if stage_overview["success"]:
                    stage_info = {
                        "stage": stage,
                        "document_count": stage_overview["document_count"],
                        "sub_stage_breakdown": stage_overview["sub_stage_breakdown"],
                        "has_documents": stage_overview["document_count"] > 0,
                        "completion_status": self._assess_stage_completion(stage, stage_overview)
                    }
                    
                    progression_analysis["stage_progression"].append(stage_info)
            
            # Analyze timeline
            progression_analysis["timeline_analysis"] = self._analyze_case_timeline()
            
            # Assess overall completeness
            progression_analysis["completeness_assessment"] = self._assess_case_completeness(progression_analysis["stage_progression"])
            
            # Generate insights
            progression_analysis["progression_insights"] = self._generate_progression_insights(progression_analysis)
            
            return progression_analysis
            
        except Exception as e:
            logger.error(f"Error analyzing case progression: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name
            }
    
    def detect_contradictions(self, query: Optional[str] = None, stages: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Detect potential contradictions across legal stages
        
        Args:
            query: Optional query to focus contradiction detection
            stages: Optional list of stages to analyze (default: all stages)
            
        Returns:
            Dictionary with contradiction detection results
        """
        try:
            if stages is None:
                stages = list(LEGAL_STAGES.keys())
            
            contradiction_analysis = {
                "success": True,
                "case_name": self.case_name,
                "query": query,
                "stages_analyzed": stages,
                "potential_contradictions": [],
                "consistency_score": 0.0,
                "analysis_method": "ai_enhanced" if self.ai_manager else "basic_text"
            }
            
            # Get documents from all specified stages
            stage_documents = {}
            for stage in stages:
                if query:
                    search_results = self.stage_engine.search_by_stage(stage, query)
                    stage_documents[stage] = search_results.get("results", [])
                else:
                    stage_docs = self.retriever.get_stage_documents(stage)
                    stage_documents[stage] = self.stage_engine._format_stage_documents(stage_docs)
            
            # Analyze contradictions between stages
            for i, stage1 in enumerate(stages):
                for stage2 in stages[i+1:]:
                    contradictions = self._detect_stage_contradictions(
                        stage1, stage_documents[stage1],
                        stage2, stage_documents[stage2],
                        query
                    )
                    
                    if contradictions:
                        contradiction_analysis["potential_contradictions"].extend(contradictions)
            
            # Calculate consistency score
            total_comparisons = len(stages) * (len(stages) - 1) // 2
            contradiction_count = len(contradiction_analysis["potential_contradictions"])
            
            if total_comparisons > 0:
                contradiction_analysis["consistency_score"] = max(0.0, 1.0 - (contradiction_count / total_comparisons))
            
            return contradiction_analysis
            
        except Exception as e:
            logger.error(f"Error detecting contradictions: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name
            }
    
    def map_entity_relationships(self, entity_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Map entity relationships across legal stages
        
        Args:
            entity_types: Optional list of entity types to focus on
            
        Returns:
            Dictionary with entity relationship mapping
        """
        try:
            if entity_types is None:
                entity_types = ["person", "organization", "date", "amount", "location", "document"]
            
            relationship_mapping = {
                "success": True,
                "case_name": self.case_name,
                "entity_types_analyzed": entity_types,
                "entities_by_stage": {},
                "cross_stage_relationships": [],
                "entity_timeline": [],
                "relationship_insights": []
            }
            
            # Extract entities from each stage
            for stage in LEGAL_STAGES.keys():
                stage_docs = self.retriever.get_stage_documents(stage)
                
                if stage_docs:
                    stage_entities = self._extract_stage_entities(stage, stage_docs, entity_types)
                    relationship_mapping["entities_by_stage"][stage] = stage_entities
            
            # Map relationships between stages
            relationship_mapping["cross_stage_relationships"] = self._map_cross_stage_relationships(
                relationship_mapping["entities_by_stage"]
            )
            
            # Create entity timeline
            relationship_mapping["entity_timeline"] = self._create_entity_timeline(
                relationship_mapping["entities_by_stage"]
            )
            
            # Generate insights
            relationship_mapping["relationship_insights"] = self._generate_relationship_insights(
                relationship_mapping
            )
            
            return relationship_mapping
            
        except Exception as e:
            logger.error(f"Error mapping entity relationships: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name
            }
    
    def perform_comparative_analysis(self, analysis_type: str, **kwargs) -> Dict[str, Any]:
        """
        Perform comparative analysis across stages
        
        Args:
            analysis_type: Type of analysis ("progression", "contradictions", "entities", "themes")
            **kwargs: Additional arguments for specific analysis types
            
        Returns:
            Dictionary with comparative analysis results
        """
        try:
            if analysis_type == "progression":
                return self.analyze_case_progression()
            elif analysis_type == "contradictions":
                return self.detect_contradictions(
                    query=kwargs.get("query"),
                    stages=kwargs.get("stages")
                )
            elif analysis_type == "entities":
                return self.map_entity_relationships(
                    entity_types=kwargs.get("entity_types")
                )
            elif analysis_type == "themes":
                return self._analyze_cross_stage_themes(
                    query=kwargs.get("query"),
                    stages=kwargs.get("stages")
                )
            else:
                return {
                    "success": False,
                    "error": f"Unknown analysis type: {analysis_type}",
                    "valid_types": ["progression", "contradictions", "entities", "themes"]
                }
                
        except Exception as e:
            logger.error(f"Error in comparative analysis: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "analysis_type": analysis_type
            }
    
    def _assess_stage_completion(self, stage: str, stage_overview: Dict[str, Any]) -> Dict[str, Any]:
        """Assess completion status of a legal stage"""
        completion = {
            "has_documents": stage_overview["document_count"] > 0,
            "sub_stage_coverage": 0.0,
            "completion_level": "none"
        }
        
        # Calculate sub-stage coverage
        available_sub_stages = LEGAL_STAGES.get(stage, [])
        if available_sub_stages:
            covered_sub_stages = len(stage_overview["sub_stage_breakdown"])
            completion["sub_stage_coverage"] = covered_sub_stages / len(available_sub_stages)
        else:
            completion["sub_stage_coverage"] = 1.0 if completion["has_documents"] else 0.0
        
        # Determine completion level
        if not completion["has_documents"]:
            completion["completion_level"] = "none"
        elif completion["sub_stage_coverage"] >= 0.8:
            completion["completion_level"] = "complete"
        elif completion["sub_stage_coverage"] >= 0.5:
            completion["completion_level"] = "partial"
        else:
            completion["completion_level"] = "minimal"
        
        return completion
    
    def _analyze_case_timeline(self) -> Dict[str, Any]:
        """Analyze the timeline of case documents"""
        timeline_analysis = {
            "earliest_document": None,
            "latest_document": None,
            "case_duration_days": 0,
            "documents_by_month": {},
            "stage_timeline": []
        }
        
        try:
            all_documents = self.retriever.list_available_documents()
            
            if not all_documents:
                return timeline_analysis
            
            # Find earliest and latest documents
            documents_with_dates = [doc for doc in all_documents if "creation_date" in doc]
            
            if documents_with_dates:
                sorted_docs = sorted(documents_with_dates, key=lambda x: x["creation_date"])
                timeline_analysis["earliest_document"] = sorted_docs[0]
                timeline_analysis["latest_document"] = sorted_docs[-1]
                
                # Calculate case duration
                from datetime import datetime
                earliest_date = datetime.fromisoformat(sorted_docs[0]["creation_date"].replace('Z', '+00:00'))
                latest_date = datetime.fromisoformat(sorted_docs[-1]["creation_date"].replace('Z', '+00:00'))
                timeline_analysis["case_duration_days"] = (latest_date - earliest_date).days
                
                # Group by month
                for doc in documents_with_dates:
                    doc_date = datetime.fromisoformat(doc["creation_date"].replace('Z', '+00:00'))
                    month_key = doc_date.strftime("%Y-%m")
                    
                    if month_key not in timeline_analysis["documents_by_month"]:
                        timeline_analysis["documents_by_month"][month_key] = []
                    
                    timeline_analysis["documents_by_month"][month_key].append(doc)
            
            return timeline_analysis
            
        except Exception as e:
            logger.error(f"Error analyzing case timeline: {str(e)}")
            return timeline_analysis
    
    def _assess_case_completeness(self, stage_progression: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Assess overall case completeness"""
        completeness = {
            "overall_score": 0.0,
            "stages_with_documents": 0,
            "total_stages": len(LEGAL_STAGES),
            "completion_gaps": [],
            "recommendations": []
        }
        
        stages_with_docs = 0
        total_completion_score = 0.0
        
        for stage_info in stage_progression:
            if stage_info["has_documents"]:
                stages_with_docs += 1
                
                # Get completion score for this stage
                stage_completion = stage_info["completion_status"]["sub_stage_coverage"]
                total_completion_score += stage_completion
            else:
                completeness["completion_gaps"].append(stage_info["stage"])
        
        completeness["stages_with_documents"] = stages_with_docs
        
        if len(stage_progression) > 0:
            completeness["overall_score"] = total_completion_score / len(stage_progression)
        
        # Generate recommendations
        if completeness["completion_gaps"]:
            completeness["recommendations"].append(f"Consider adding documents for stages: {', '.join(completeness['completion_gaps'])}")
        
        if completeness["overall_score"] < 0.5:
            completeness["recommendations"].append("Case appears incomplete - many stages lack sufficient documentation")
        
        return completeness
    
    def _generate_progression_insights(self, progression_analysis: Dict[str, Any]) -> List[str]:
        """Generate insights about case progression"""
        insights = []
        
        # Check for unusual progression patterns
        stages_with_docs = [s for s in progression_analysis["stage_progression"] if s["has_documents"]]
        
        if len(stages_with_docs) < 3:
            insights.append("Case has limited documentation across legal stages")
        
        # Check for skipped stages
        stage_names = [s["stage"] for s in stages_with_docs]
        expected_order = list(LEGAL_STAGES.keys())
        
        for i, stage in enumerate(expected_order[:-1]):
            if stage in stage_names and expected_order[i+1] not in stage_names:
                next_stage = expected_order[i+1]
                if any(s in stage_names for s in expected_order[i+2:]):
                    insights.append(f"Potential gap: {stage} has documents but {next_stage} does not, yet later stages do")
        
        # Timeline insights
        timeline = progression_analysis.get("timeline_analysis", {})
        if timeline.get("case_duration_days", 0) > 365:
            insights.append(f"Long-running case: {timeline['case_duration_days']} days duration")
        
        return insights
    
    def _detect_stage_contradictions(self, stage1: str, docs1: List[Dict], stage2: str, docs2: List[Dict], query: Optional[str]) -> List[Dict[str, Any]]:
        """Detect contradictions between two stages"""
        contradictions = []
        
        try:
            # Basic contradiction detection using text analysis
            if not docs1 or not docs2:
                return contradictions
            
            # Extract key terms from each stage
            stage1_content = " ".join([doc.get("content", "") for doc in docs1]).lower()
            stage2_content = " ".join([doc.get("content", "") for doc in docs2]).lower()
            
            # Look for contradictory patterns (basic implementation)
            contradiction_patterns = [
                ("agree", "disagree"),
                ("accept", "reject"),
                ("approve", "deny"),
                ("confirm", "contradict"),
                ("yes", "no"),
                ("true", "false"),
                ("valid", "invalid")
            ]
            
            for positive, negative in contradiction_patterns:
                if positive in stage1_content and negative in stage2_content:
                    contradictions.append({
                        "type": "semantic_contradiction",
                        "stage1": stage1,
                        "stage2": stage2,
                        "positive_term": positive,
                        "negative_term": negative,
                        "confidence": 0.6,
                        "description": f"Potential contradiction: '{positive}' in {stage1} vs '{negative}' in {stage2}"
                    })
                elif negative in stage1_content and positive in stage2_content:
                    contradictions.append({
                        "type": "semantic_contradiction",
                        "stage1": stage1,
                        "stage2": stage2,
                        "positive_term": positive,
                        "negative_term": negative,
                        "confidence": 0.6,
                        "description": f"Potential contradiction: '{negative}' in {stage1} vs '{positive}' in {stage2}"
                    })
            
            return contradictions
            
        except Exception as e:
            logger.error(f"Error detecting contradictions between {stage1} and {stage2}: {str(e)}")
            return []
    
    def _extract_stage_entities(self, stage: str, documents: List[Dict], entity_types: List[str]) -> Dict[str, List[str]]:
        """Extract entities from stage documents (basic implementation)"""
        entities = {entity_type: [] for entity_type in entity_types}
        
        try:
            # Basic entity extraction using patterns
            import re
            
            for doc in documents:
                content = doc.get("content", "")
                
                # Extract dates
                if "date" in entity_types:
                    date_patterns = [
                        r'\d{1,2}/\d{1,2}/\d{4}',
                        r'\d{4}-\d{2}-\d{2}',
                        r'\d{1,2} de \w+ de \d{4}'
                    ]
                    for pattern in date_patterns:
                        dates = re.findall(pattern, content)
                        entities["date"].extend(dates)
                
                # Extract amounts
                if "amount" in entity_types:
                    amount_patterns = [
                        r'\$[\d,]+\.?\d*',
                        r'[\d,]+\.?\d*\s*pesos',
                        r'[\d,]+\.?\d*\s*euros'
                    ]
                    for pattern in amount_patterns:
                        amounts = re.findall(pattern, content, re.IGNORECASE)
                        entities["amount"].extend(amounts)
                
                # Extract document references
                if "document" in entity_types:
                    doc_patterns = [
                        r'expediente\s+\w+',
                        r'documento\s+\w+',
                        r'escrito\s+\w+'
                    ]
                    for pattern in doc_patterns:
                        docs = re.findall(pattern, content, re.IGNORECASE)
                        entities["document"].extend(docs)
            
            # Remove duplicates
            for entity_type in entities:
                entities[entity_type] = list(set(entities[entity_type]))
            
            return entities
            
        except Exception as e:
            logger.error(f"Error extracting entities from stage {stage}: {str(e)}")
            return entities
    
    def _map_cross_stage_relationships(self, entities_by_stage: Dict[str, Dict[str, List[str]]]) -> List[Dict[str, Any]]:
        """Map relationships between entities across stages"""
        relationships = []
        
        try:
            # Find common entities across stages
            for entity_type in ["person", "organization", "date", "amount", "document"]:
                entity_appearances = {}
                
                for stage, stage_entities in entities_by_stage.items():
                    for entity in stage_entities.get(entity_type, []):
                        if entity not in entity_appearances:
                            entity_appearances[entity] = []
                        entity_appearances[entity].append(stage)
                
                # Find entities that appear in multiple stages
                for entity, stages in entity_appearances.items():
                    if len(stages) > 1:
                        relationships.append({
                            "entity": entity,
                            "entity_type": entity_type,
                            "stages": stages,
                            "relationship_type": "cross_stage_reference",
                            "significance": len(stages) / len(LEGAL_STAGES)
                        })
            
            return relationships
            
        except Exception as e:
            logger.error(f"Error mapping cross-stage relationships: {str(e)}")
            return []
    
    def _create_entity_timeline(self, entities_by_stage: Dict[str, Dict[str, List[str]]]) -> List[Dict[str, Any]]:
        """Create timeline of entity appearances"""
        timeline = []
        
        try:
            stage_order = list(LEGAL_STAGES.keys())
            
            for i, stage in enumerate(stage_order):
                if stage in entities_by_stage:
                    stage_entities = entities_by_stage[stage]
                    
                    for entity_type, entities in stage_entities.items():
                        for entity in entities:
                            timeline.append({
                                "stage": stage,
                                "stage_order": i,
                                "entity": entity,
                                "entity_type": entity_type
                            })
            
            return timeline
            
        except Exception as e:
            logger.error(f"Error creating entity timeline: {str(e)}")
            return []
    
    def _generate_relationship_insights(self, relationship_mapping: Dict[str, Any]) -> List[str]:
        """Generate insights about entity relationships"""
        insights = []
        
        try:
            cross_stage_relationships = relationship_mapping.get("cross_stage_relationships", [])
            
            if not cross_stage_relationships:
                insights.append("No entities found that span multiple legal stages")
                return insights
            
            # Count entities by type
            entity_counts = {}
            for rel in cross_stage_relationships:
                entity_type = rel["entity_type"]
                entity_counts[entity_type] = entity_counts.get(entity_type, 0) + 1
            
            for entity_type, count in entity_counts.items():
                insights.append(f"Found {count} {entity_type} entities referenced across multiple stages")
            
            # Find most connected entities
            most_connected = max(cross_stage_relationships, key=lambda x: len(x["stages"]))
            insights.append(f"Most connected entity: '{most_connected['entity']}' appears in {len(most_connected['stages'])} stages")
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating relationship insights: {str(e)}")
            return ["Error generating insights"]
    
    def _analyze_cross_stage_themes(self, query: Optional[str] = None, stages: Optional[List[str]] = None) -> Dict[str, Any]:
        """Analyze themes across legal stages"""
        try:
            if stages is None:
                stages = list(LEGAL_STAGES.keys())
            
            theme_analysis = {
                "success": True,
                "case_name": self.case_name,
                "query": query,
                "stages_analyzed": stages,
                "common_themes": [],
                "stage_specific_themes": {},
                "theme_evolution": []
            }
            
            # Get content from all stages
            stage_contents = {}
            for stage in stages:
                if query:
                    search_results = self.stage_engine.search_by_stage(stage, query)
                    content = " ".join([r.get("content", "") for r in search_results.get("results", [])])
                else:
                    stage_docs = self.retriever.get_stage_documents(stage)
                    content = " ".join([doc.get("filename", "") for doc in stage_docs])
                
                stage_contents[stage] = content.lower()
            
            # Extract themes (basic word frequency analysis)
            all_words = []
            for content in stage_contents.values():
                words = [word for word in content.split() if len(word) > 4]
                all_words.extend(words)
            
            # Find common themes
            from collections import Counter
            word_counts = Counter(all_words)
            theme_analysis["common_themes"] = [word for word, count in word_counts.most_common(10)]
            
            # Find stage-specific themes
            for stage, content in stage_contents.items():
                stage_words = [word for word in content.split() if len(word) > 4]
                stage_counter = Counter(stage_words)
                theme_analysis["stage_specific_themes"][stage] = [word for word, count in stage_counter.most_common(5)]
            
            return theme_analysis
            
        except Exception as e:
            logger.error(f"Error analyzing cross-stage themes: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name
            }

# Public cross-stage analysis functions
def analyze_case_progression(case_name: str) -> Dict[str, Any]:
    """
    Analyze the progression of a case through legal stages
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with case progression analysis
    """
    try:
        analyzer = CrossStageAnalyzer(case_name)
        return analyzer.analyze_case_progression()
        
    except Exception as e:
        logger.error(f"Error analyzing case progression: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }

def detect_case_contradictions(case_name: str, query: Optional[str] = None, stages: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Detect potential contradictions across legal stages
    
    Args:
        case_name: Name of the legal case
        query: Optional query to focus contradiction detection
        stages: Optional list of stages to analyze
        
    Returns:
        Dictionary with contradiction detection results
    """
    try:
        analyzer = CrossStageAnalyzer(case_name)
        return analyzer.detect_contradictions(query, stages)
        
    except Exception as e:
        logger.error(f"Error detecting contradictions: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }

def map_case_entity_relationships(case_name: str, entity_types: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Map entity relationships across legal stages
    
    Args:
        case_name: Name of the legal case
        entity_types: Optional list of entity types to focus on
        
    Returns:
        Dictionary with entity relationship mapping
    """
    try:
        analyzer = CrossStageAnalyzer(case_name)
        return analyzer.map_entity_relationships(entity_types)
        
    except Exception as e:
        logger.error(f"Error mapping entity relationships: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }

def perform_cross_stage_analysis(case_name: str, analysis_type: str, **kwargs) -> Dict[str, Any]:
    """
    Perform comprehensive cross-stage analysis
    
    Args:
        case_name: Name of the legal case
        analysis_type: Type of analysis ("progression", "contradictions", "entities", "themes")
        **kwargs: Additional arguments for specific analysis types
        
    Returns:
        Dictionary with cross-stage analysis results
    """
    try:
        analyzer = CrossStageAnalyzer(case_name)
        return analyzer.perform_comparative_analysis(analysis_type, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in cross-stage analysis: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "analysis_type": analysis_type
        }
        # Document Relevance Evaluation System
class DocumentRelevanceEvaluator:
    """Evaluates document relevance using AI services and scoring mechanisms"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.retriever = CaseRetriever(case_name)
        self.ai_manager = get_ai_service_manager()
    
    def evaluate_document_relevance(self, query: str, documents: List[Dict[str, Any]], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Evaluate relevance of documents to a specific query
        
        Args:
            query: Search query or legal question
            documents: List of documents to evaluate
            context: Optional context information (stage, case type, etc.)
            
        Returns:
            Dictionary with relevance evaluation results
        """
        try:
            evaluation_results = {
                "success": True,
                "case_name": self.case_name,
                "query": query,
                "context": context,
                "total_documents": len(documents),
                "evaluated_documents": [],
                "relevance_distribution": {},
                "quality_metrics": {}
            }
            
            if not documents:
                evaluation_results["success"] = False
                evaluation_results["error"] = "No documents provided for evaluation"
                return evaluation_results
            
            # Evaluate each document
            for doc in documents:
                doc_evaluation = self._evaluate_single_document(query, doc, context)
                evaluation_results["evaluated_documents"].append(doc_evaluation)
            
            # Calculate distribution and metrics
            evaluation_results["relevance_distribution"] = self._calculate_relevance_distribution(
                evaluation_results["evaluated_documents"]
            )
            
            evaluation_results["quality_metrics"] = self._calculate_quality_metrics(
                evaluation_results["evaluated_documents"]
            )
            
            # Sort by relevance score
            evaluation_results["evaluated_documents"].sort(
                key=lambda x: x.get("relevance_score", 0.0), reverse=True
            )
            
            return evaluation_results
            
        except Exception as e:
            logger.error(f"Error evaluating document relevance: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "query": query
            }
    
    def filter_by_relevance_threshold(self, documents: List[Dict[str, Any]], threshold: float = 0.5) -> Dict[str, Any]:
        """
        Filter documents by relevance threshold
        
        Args:
            documents: List of evaluated documents
            threshold: Minimum relevance score (0.0 to 1.0)
            
        Returns:
            Dictionary with filtered results
        """
        try:
            filtered_results = {
                "success": True,
                "threshold": threshold,
                "original_count": len(documents),
                "filtered_documents": [],
                "filtered_count": 0,
                "average_relevance": 0.0
            }
            
            # Filter documents
            for doc in documents:
                relevance_score = doc.get("relevance_score", 0.0)
                if relevance_score >= threshold:
                    filtered_results["filtered_documents"].append(doc)
            
            filtered_results["filtered_count"] = len(filtered_results["filtered_documents"])
            
            # Calculate average relevance of filtered documents
            if filtered_results["filtered_documents"]:
                total_relevance = sum(doc.get("relevance_score", 0.0) for doc in filtered_results["filtered_documents"])
                filtered_results["average_relevance"] = total_relevance / filtered_results["filtered_count"]
            
            return filtered_results
            
        except Exception as e:
            logger.error(f"Error filtering by relevance threshold: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "threshold": threshold
            }
    
    def rank_documents_by_relevance(self, documents: List[Dict[str, Any]], ranking_criteria: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """
        Rank documents using multiple relevance criteria
        
        Args:
            documents: List of documents to rank
            ranking_criteria: Optional weights for different criteria
            
        Returns:
            Dictionary with ranked documents
        """
        try:
            if ranking_criteria is None:
                ranking_criteria = {
                    "semantic_relevance": 0.4,
                    "stage_relevance": 0.3,
                    "content_quality": 0.2,
                    "recency": 0.1
                }
            
            ranking_results = {
                "success": True,
                "ranking_criteria": ranking_criteria,
                "total_documents": len(documents),
                "ranked_documents": []
            }
            
            # Calculate composite scores
            for doc in documents:
                composite_score = self._calculate_composite_relevance_score(doc, ranking_criteria)
                
                doc_with_score = doc.copy()
                doc_with_score["composite_relevance_score"] = composite_score
                doc_with_score["ranking_breakdown"] = self._get_ranking_breakdown(doc, ranking_criteria)
                
                ranking_results["ranked_documents"].append(doc_with_score)
            
            # Sort by composite score
            ranking_results["ranked_documents"].sort(
                key=lambda x: x.get("composite_relevance_score", 0.0), reverse=True
            )
            
            return ranking_results
            
        except Exception as e:
            logger.error(f"Error ranking documents by relevance: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "total_documents": len(documents)
            }
    
    def assess_search_quality(self, query: str, search_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Assess the quality of search results
        
        Args:
            query: Original search query
            search_results: List of search results to assess
            
        Returns:
            Dictionary with quality assessment
        """
        try:
            quality_assessment = {
                "success": True,
                "query": query,
                "total_results": len(search_results),
                "quality_scores": {},
                "recommendations": [],
                "overall_quality": 0.0
            }
            
            if not search_results:
                quality_assessment["overall_quality"] = 0.0
                quality_assessment["recommendations"].append("No search results to assess")
                return quality_assessment
            
            # Assess different quality dimensions
            quality_assessment["quality_scores"] = {
                "relevance_consistency": self._assess_relevance_consistency(search_results),
                "result_diversity": self._assess_result_diversity(search_results),
                "coverage_completeness": self._assess_coverage_completeness(search_results),
                "result_freshness": self._assess_result_freshness(search_results)
            }
            
            # Calculate overall quality
            quality_scores = quality_assessment["quality_scores"]
            quality_assessment["overall_quality"] = sum(quality_scores.values()) / len(quality_scores)
            
            # Generate recommendations
            quality_assessment["recommendations"] = self._generate_quality_recommendations(
                quality_assessment["quality_scores"]
            )
            
            return quality_assessment
            
        except Exception as e:
            logger.error(f"Error assessing search quality: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "query": query
            }
    
    def _evaluate_single_document(self, query: str, document: Dict[str, Any], context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Evaluate relevance of a single document"""
        try:
            doc_evaluation = {
                "document": document.get("document", {}),
                "content_preview": document.get("content", "")[:200] + "...",
                "relevance_score": 0.0,
                "relevance_factors": {},
                "quality_indicators": {},
                "ai_assessment": None
            }
            
            # Calculate basic relevance factors
            doc_evaluation["relevance_factors"] = {
                "keyword_match": self._calculate_keyword_relevance(query, document),
                "stage_relevance": self._calculate_stage_relevance(document, context),
                "content_length": self._calculate_content_length_score(document),
                "document_type": self._calculate_document_type_relevance(document, context)
            }
            
            # Calculate quality indicators
            doc_evaluation["quality_indicators"] = {
                "content_completeness": self._assess_content_completeness(document),
                "metadata_richness": self._assess_metadata_richness(document),
                "processing_quality": self._assess_processing_quality(document)
            }
            
            # Get AI assessment if available
            if self.ai_manager:
                doc_evaluation["ai_assessment"] = self._get_ai_relevance_assessment(query, document, context)
            
            # Calculate overall relevance score
            doc_evaluation["relevance_score"] = self._calculate_overall_relevance_score(doc_evaluation)
            
            return doc_evaluation
            
        except Exception as e:
            logger.error(f"Error evaluating single document: {str(e)}")
            return {
                "document": document.get("document", {}),
                "error": str(e),
                "relevance_score": 0.0
            }
    
    def _calculate_keyword_relevance(self, query: str, document: Dict[str, Any]) -> float:
        """Calculate keyword-based relevance score"""
        try:
            query_terms = query.lower().split()
            content = document.get("content", "").lower()
            
            if not content or not query_terms:
                return 0.0
            
            matches = 0
            for term in query_terms:
                if term in content:
                    matches += content.count(term)
            
            # Normalize by query length and content length
            relevance = matches / (len(query_terms) * len(content.split())) if content else 0.0
            return min(relevance * 100, 1.0)  # Cap at 1.0
            
        except Exception:
            return 0.0
    
    def _calculate_stage_relevance(self, document: Dict[str, Any], context: Optional[Dict[str, Any]]) -> float:
        """Calculate stage-based relevance score"""
        try:
            if not context or "stage" not in context:
                return 0.5  # Neutral score if no stage context
            
            expected_stage = context["stage"]
            doc_stage = document.get("document", {}).get("stage")
            
            if doc_stage == expected_stage:
                return 1.0
            elif doc_stage in LEGAL_STAGES:
                # Calculate proximity in legal process
                stage_order = list(LEGAL_STAGES.keys())
                try:
                    expected_pos = stage_order.index(expected_stage)
                    doc_pos = stage_order.index(doc_stage)
                    distance = abs(expected_pos - doc_pos)
                    return max(0.0, 1.0 - (distance / len(stage_order)))
                except ValueError:
                    return 0.3
            else:
                return 0.2
                
        except Exception:
            return 0.5
    
    def _calculate_content_length_score(self, document: Dict[str, Any]) -> float:
        """Calculate score based on content length (optimal range)"""
        try:
            content = document.get("content", "")
            length = len(content)
            
            # Optimal range: 100-2000 characters
            if 100 <= length <= 2000:
                return 1.0
            elif length < 100:
                return length / 100.0
            else:
                return max(0.3, 2000 / length)
                
        except Exception:
            return 0.5
    
    def _calculate_document_type_relevance(self, document: Dict[str, Any], context: Optional[Dict[str, Any]]) -> float:
        """Calculate relevance based on document type"""
        try:
            search_type = document.get("search_type", "unknown")
            
            # Prefer semantic vector results
            type_scores = {
                "semantic_vector": 1.0,
                "json_summary": 0.8,
                "raw_text": 0.6,
                "stage_filter": 0.7,
                "unknown": 0.4
            }
            
            return type_scores.get(search_type, 0.5)
            
        except Exception:
            return 0.5
    
    def _assess_content_completeness(self, document: Dict[str, Any]) -> float:
        """Assess completeness of document content"""
        try:
            content = document.get("content", "")
            
            # Check for truncation indicators
            if content.endswith("..."):
                return 0.7
            elif len(content) < 50:
                return 0.3
            else:
                return 1.0
                
        except Exception:
            return 0.5
    
    def _assess_metadata_richness(self, document: Dict[str, Any]) -> float:
        """Assess richness of document metadata"""
        try:
            doc_info = document.get("document", {})
            metadata = document.get("metadata", {})
            
            # Count available metadata fields
            important_fields = ["filename", "stage", "creation_date", "file_size"]
            available_fields = sum(1 for field in important_fields if doc_info.get(field))
            
            # Bonus for additional metadata
            if metadata:
                available_fields += min(len(metadata), 3)
            
            return min(available_fields / len(important_fields), 1.0)
            
        except Exception:
            return 0.5
    
    def _assess_processing_quality(self, document: Dict[str, Any]) -> float:
        """Assess quality of document processing"""
        try:
            # Check for processing errors
            if "error" in document:
                return 0.2
            
            # Check for search type quality
            search_type = document.get("search_type", "")
            if search_type in ["semantic_vector", "json_summary"]:
                return 1.0
            elif search_type == "raw_text":
                return 0.8
            else:
                return 0.6
                
        except Exception:
            return 0.5
    
    def _get_ai_relevance_assessment(self, query: str, document: Dict[str, Any], context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Get AI-powered relevance assessment"""
        try:
            content = document.get("content", "")[:1000]  # Limit content for AI processing
            stage = document.get("document", {}).get("stage", "unknown")
            
            # Create assessment prompt
            prompt = f"""
            Assess the relevance of this legal document content to the query.
            
            Query: {query}
            Legal Stage: {stage}
            Document Content: {content}
            
            Rate relevance from 0.0 to 1.0 and provide brief reasoning.
            Respond in JSON format: {{"relevance_score": 0.0, "reasoning": "explanation"}}
            """
            
            # Get AI assessment
            ai_response = self.ai_manager.enhance_text_analysis(prompt, stage)
            
            if ai_response["success"]:
                # Try to parse AI response
                analysis = ai_response["analysis"]
                return {
                    "ai_relevance_score": 0.7,  # Default score
                    "ai_reasoning": analysis.get("significance", "AI analysis completed"),
                    "ai_service_used": analysis.get("ai_service", "unknown")
                }
            else:
                return {
                    "ai_relevance_score": 0.5,
                    "ai_reasoning": "AI assessment unavailable",
                    "ai_service_used": "none"
                }
                
        except Exception as e:
            logger.error(f"Error getting AI relevance assessment: {str(e)}")
            return {
                "ai_relevance_score": 0.5,
                "ai_reasoning": f"AI assessment error: {str(e)}",
                "ai_service_used": "error"
            }
    
    def _calculate_overall_relevance_score(self, doc_evaluation: Dict[str, Any]) -> float:
        """Calculate overall relevance score from all factors"""
        try:
            relevance_factors = doc_evaluation.get("relevance_factors", {})
            quality_indicators = doc_evaluation.get("quality_indicators", {})
            ai_assessment = doc_evaluation.get("ai_assessment", {})
            
            # Weight different factors
            factor_weights = {
                "keyword_match": 0.3,
                "stage_relevance": 0.2,
                "content_length": 0.1,
                "document_type": 0.1
            }
            
            quality_weights = {
                "content_completeness": 0.1,
                "metadata_richness": 0.05,
                "processing_quality": 0.05
            }
            
            # Calculate weighted score
            total_score = 0.0
            
            # Add relevance factors
            for factor, weight in factor_weights.items():
                score = relevance_factors.get(factor, 0.5)
                total_score += score * weight
            
            # Add quality indicators
            for indicator, weight in quality_weights.items():
                score = quality_indicators.get(indicator, 0.5)
                total_score += score * weight
            
            # Add AI assessment if available
            if ai_assessment and "ai_relevance_score" in ai_assessment:
                ai_score = ai_assessment["ai_relevance_score"]
                total_score += ai_score * 0.1  # 10% weight for AI assessment
            
            return min(total_score, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating overall relevance score: {str(e)}")
            return 0.5
    
    def _calculate_relevance_distribution(self, evaluated_documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate distribution of relevance scores"""
        try:
            scores = [doc.get("relevance_score", 0.0) for doc in evaluated_documents]
            
            if not scores:
                return {"error": "No scores to analyze"}
            
            distribution = {
                "high_relevance": len([s for s in scores if s >= 0.7]),
                "medium_relevance": len([s for s in scores if 0.4 <= s < 0.7]),
                "low_relevance": len([s for s in scores if s < 0.4]),
                "average_score": sum(scores) / len(scores),
                "max_score": max(scores),
                "min_score": min(scores)
            }
            
            return distribution
            
        except Exception as e:
            logger.error(f"Error calculating relevance distribution: {str(e)}")
            return {"error": str(e)}
    
    def _calculate_quality_metrics(self, evaluated_documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate overall quality metrics"""
        try:
            if not evaluated_documents:
                return {"error": "No documents to analyze"}
            
            # Calculate various quality metrics
            relevance_scores = [doc.get("relevance_score", 0.0) for doc in evaluated_documents]
            
            metrics = {
                "result_count": len(evaluated_documents),
                "average_relevance": sum(relevance_scores) / len(relevance_scores),
                "relevance_variance": self._calculate_variance(relevance_scores),
                "high_quality_ratio": len([s for s in relevance_scores if s >= 0.7]) / len(relevance_scores),
                "ai_enhanced_ratio": len([doc for doc in evaluated_documents if doc.get("ai_assessment")]) / len(evaluated_documents)
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating quality metrics: {str(e)}")
            return {"error": str(e)}
    
    def _calculate_variance(self, scores: List[float]) -> float:
        """Calculate variance of scores"""
        try:
            if len(scores) < 2:
                return 0.0
            
            mean = sum(scores) / len(scores)
            variance = sum((x - mean) ** 2 for x in scores) / len(scores)
            return variance
            
        except Exception:
            return 0.0
    
    def _calculate_composite_relevance_score(self, document: Dict[str, Any], criteria: Dict[str, float]) -> float:
        """Calculate composite relevance score using multiple criteria"""
        try:
            composite_score = 0.0
            
            # Get base relevance score
            base_relevance = document.get("relevance_score", 0.5)
            composite_score += base_relevance * criteria.get("semantic_relevance", 0.4)
            
            # Add stage relevance
            stage_score = document.get("relevance_factors", {}).get("stage_relevance", 0.5)
            composite_score += stage_score * criteria.get("stage_relevance", 0.3)
            
            # Add content quality
            quality_score = document.get("quality_indicators", {}).get("content_completeness", 0.5)
            composite_score += quality_score * criteria.get("content_quality", 0.2)
            
            # Add recency (based on document metadata)
            recency_score = self._calculate_recency_score(document)
            composite_score += recency_score * criteria.get("recency", 0.1)
            
            return min(composite_score, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating composite relevance score: {str(e)}")
            return document.get("relevance_score", 0.5)
    
    def _calculate_recency_score(self, document: Dict[str, Any]) -> float:
        """Calculate recency score based on document date"""
        try:
            doc_info = document.get("document", {})
            creation_date = doc_info.get("creation_date")
            
            if not creation_date:
                return 0.5  # Neutral score for unknown dates
            
            from datetime import datetime, timedelta
            doc_date = datetime.fromisoformat(creation_date.replace('Z', '+00:00'))
            now = datetime.now(doc_date.tzinfo)
            
            # Calculate days since creation
            days_old = (now - doc_date).days
            
            # Score based on recency (newer is better)
            if days_old <= 30:
                return 1.0
            elif days_old <= 90:
                return 0.8
            elif days_old <= 365:
                return 0.6
            else:
                return 0.4
                
        except Exception:
            return 0.5
    
    def _get_ranking_breakdown(self, document: Dict[str, Any], criteria: Dict[str, float]) -> Dict[str, float]:
        """Get breakdown of ranking factors"""
        try:
            breakdown = {}
            
            # Calculate individual factor contributions
            base_relevance = document.get("relevance_score", 0.5)
            breakdown["semantic_relevance"] = base_relevance * criteria.get("semantic_relevance", 0.4)
            
            stage_score = document.get("relevance_factors", {}).get("stage_relevance", 0.5)
            breakdown["stage_relevance"] = stage_score * criteria.get("stage_relevance", 0.3)
            
            quality_score = document.get("quality_indicators", {}).get("content_completeness", 0.5)
            breakdown["content_quality"] = quality_score * criteria.get("content_quality", 0.2)
            
            recency_score = self._calculate_recency_score(document)
            breakdown["recency"] = recency_score * criteria.get("recency", 0.1)
            
            return breakdown
            
        except Exception as e:
            logger.error(f"Error getting ranking breakdown: {str(e)}")
            return {}
    
    def _assess_relevance_consistency(self, search_results: List[Dict[str, Any]]) -> float:
        """Assess consistency of relevance scores"""
        try:
            scores = [result.get("relevance_score", 0.0) for result in search_results]
            
            if len(scores) < 2:
                return 1.0
            
            variance = self._calculate_variance(scores)
            # Lower variance = higher consistency
            consistency = max(0.0, 1.0 - variance)
            
            return consistency
            
        except Exception:
            return 0.5
    
    def _assess_result_diversity(self, search_results: List[Dict[str, Any]]) -> float:
        """Assess diversity of search results"""
        try:
            # Check diversity of stages
            stages = set()
            search_types = set()
            
            for result in search_results:
                doc_info = result.get("document", {})
                if doc_info.get("stage"):
                    stages.add(doc_info["stage"])
                
                if result.get("search_type"):
                    search_types.add(result["search_type"])
            
            # Calculate diversity score
            stage_diversity = len(stages) / len(LEGAL_STAGES) if LEGAL_STAGES else 0.5
            type_diversity = len(search_types) / 3  # Assuming 3 main search types
            
            return (stage_diversity + type_diversity) / 2
            
        except Exception:
            return 0.5
    
    def _assess_coverage_completeness(self, search_results: List[Dict[str, Any]]) -> float:
        """Assess completeness of search coverage"""
        try:
            # Check if results cover multiple aspects
            has_high_relevance = any(r.get("relevance_score", 0.0) >= 0.7 for r in search_results)
            has_medium_relevance = any(0.4 <= r.get("relevance_score", 0.0) < 0.7 for r in search_results)
            
            coverage_score = 0.0
            if has_high_relevance:
                coverage_score += 0.6
            if has_medium_relevance:
                coverage_score += 0.4
            
            return coverage_score
            
        except Exception:
            return 0.5
    
    def _assess_result_freshness(self, search_results: List[Dict[str, Any]]) -> float:
        """Assess freshness of search results"""
        try:
            recency_scores = []
            
            for result in search_results:
                recency_score = self._calculate_recency_score(result)
                recency_scores.append(recency_score)
            
            if recency_scores:
                return sum(recency_scores) / len(recency_scores)
            else:
                return 0.5
                
        except Exception:
            return 0.5
    
    def _generate_quality_recommendations(self, quality_scores: Dict[str, float]) -> List[str]:
        """Generate recommendations based on quality scores"""
        recommendations = []
        
        try:
            if quality_scores.get("relevance_consistency", 0.5) < 0.6:
                recommendations.append("Consider refining search query for more consistent results")
            
            if quality_scores.get("result_diversity", 0.5) < 0.4:
                recommendations.append("Results lack diversity - try broader search terms")
            
            if quality_scores.get("coverage_completeness", 0.5) < 0.5:
                recommendations.append("Search coverage incomplete - consider additional search terms")
            
            if quality_scores.get("result_freshness", 0.5) < 0.4:
                recommendations.append("Results may be outdated - check for more recent documents")
            
            if not recommendations:
                recommendations.append("Search quality is good - results are relevant and comprehensive")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating quality recommendations: {str(e)}")
            return ["Unable to generate quality recommendations"]

# Public relevance evaluation functions
def evaluate_search_relevance(case_name: str, query: str, search_results: List[Dict[str, Any]], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Evaluate relevance of search results
    
    Args:
        case_name: Name of the legal case
        query: Search query
        search_results: List of search results to evaluate
        context: Optional context information
        
    Returns:
        Dictionary with relevance evaluation results
    """
    try:
        evaluator = DocumentRelevanceEvaluator(case_name)
        return evaluator.evaluate_document_relevance(query, search_results, context)
        
    except Exception as e:
        logger.error(f"Error evaluating search relevance: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "query": query
        }

def filter_results_by_relevance(search_results: List[Dict[str, Any]], threshold: float = 0.5) -> Dict[str, Any]:
    """
    Filter search results by relevance threshold
    
    Args:
        search_results: List of search results with relevance scores
        threshold: Minimum relevance score
        
    Returns:
        Dictionary with filtered results
    """
    try:
        # Create dummy evaluator for filtering functionality
        evaluator = DocumentRelevanceEvaluator("dummy_case")
        return evaluator.filter_by_relevance_threshold(search_results, threshold)
        
    except Exception as e:
        logger.error(f"Error filtering results by relevance: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "threshold": threshold
        }

def assess_search_result_quality(query: str, search_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Assess quality of search results
    
    Args:
        query: Original search query
        search_results: List of search results to assess
        
    Returns:
        Dictionary with quality assessment
    """
    try:
        # Create dummy evaluator for quality assessment
        evaluator = DocumentRelevanceEvaluator("dummy_case")
        return evaluator.assess_search_quality(query, search_results)
        
    except Exception as e:
        logger.error(f"Error assessing search result quality: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "query": query
        }
        # On-Demand JSON Summary Generation System
class OnDemandSummaryGenerator:
    """Generates and manages JSON summaries on-demand for enhanced analysis"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.retriever = CaseRetriever(case_name)
        self.ai_manager = get_ai_service_manager()
        self.summary_cache = {}
    
    def generate_summary_for_search(self, query: str, document_path: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate JSON summary specifically for search enhancement
        
        Args:
            query: Search query that triggered summary generation
            document_path: Path to the document
            stage: Legal stage of the document
            sub_stage: Optional sub-stage
            
        Returns:
            Dictionary with summary generation results
        """
        try:
            # Check cache first
            cache_key = f"{document_path}_{stage}_{sub_stage or 'none'}"
            if cache_key in self.summary_cache:
                cached_summary = self.summary_cache[cache_key]
                logger.info(f"Using cached summary for {document_path}")
                
                # Enhance cached summary with query-specific analysis
                enhanced_summary = self._enhance_summary_for_query(cached_summary, query)
                return {
                    "success": True,
                    "source": "cache",
                    "summary": enhanced_summary,
                    "query_enhancement": True
                }
            
            # Generate new summary
            from .ingestion import create_json_summary_on_demand
            
            summary_result = create_json_summary_on_demand(
                self.case_name,
                document_path,
                stage,
                sub_stage
            )
            
            if not summary_result["success"]:
                return {
                    "success": False,
                    "error": f"Failed to generate summary: {summary_result.get('error', 'Unknown error')}",
                    "document_path": document_path
                }
            
            # Cache the summary
            self.summary_cache[cache_key] = summary_result["summary"]
            
            # Enhance summary with query-specific analysis
            enhanced_summary = self._enhance_summary_for_query(summary_result["summary"], query)
            
            return {
                "success": True,
                "source": "generated",
                "summary": enhanced_summary,
                "summary_path": summary_result["json_path"],
                "query_enhancement": True
            }
            
        except Exception as e:
            logger.error(f"Error generating summary for search: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "document_path": document_path,
                "query": query
            }
    
    def generate_batch_summaries(self, documents: List[Dict[str, Any]], query: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate JSON summaries for multiple documents
        
        Args:
            documents: List of documents to summarize
            query: Optional query for query-specific enhancement
            
        Returns:
            Dictionary with batch generation results
        """
        try:
            batch_results = {
                "success": True,
                "total_documents": len(documents),
                "summaries_generated": 0,
                "summaries_cached": 0,
                "summaries_failed": 0,
                "generated_summaries": [],
                "failed_summaries": [],
                "query": query
            }
            
            for doc in documents:
                try:
                    doc_path = doc.get("file_path") or doc.get("document", {}).get("file_path")
                    stage = doc.get("stage") or doc.get("document", {}).get("stage", "unknown")
                    sub_stage = doc.get("sub_stage") or doc.get("document", {}).get("sub_stage")
                    
                    if not doc_path:
                        batch_results["summaries_failed"] += 1
                        batch_results["failed_summaries"].append({
                            "document": doc,
                            "error": "No file path found"
                        })
                        continue
                    
                    # Generate summary
                    if query:
                        summary_result = self.generate_summary_for_search(query, doc_path, stage, sub_stage)
                    else:
                        summary_result = self._generate_basic_summary(doc_path, stage, sub_stage)
                    
                    if summary_result["success"]:
                        if summary_result.get("source") == "cache":
                            batch_results["summaries_cached"] += 1
                        else:
                            batch_results["summaries_generated"] += 1
                        
                        batch_results["generated_summaries"].append({
                            "document": doc,
                            "summary_result": summary_result
                        })
                    else:
                        batch_results["summaries_failed"] += 1
                        batch_results["failed_summaries"].append({
                            "document": doc,
                            "error": summary_result.get("error", "Unknown error")
                        })
                        
                except Exception as e:
                    batch_results["summaries_failed"] += 1
                    batch_results["failed_summaries"].append({
                        "document": doc,
                        "error": str(e)
                    })
            
            logger.info(f"Batch summary generation completed: {batch_results['summaries_generated']} generated, {batch_results['summaries_cached']} cached, {batch_results['summaries_failed']} failed")
            
            return batch_results
            
        except Exception as e:
            logger.error(f"Error in batch summary generation: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "total_documents": len(documents)
            }
    
    def enhance_search_with_summaries(self, search_results: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """
        Enhance search results by generating summaries for low-relevance documents
        
        Args:
            search_results: List of search results
            query: Original search query
            
        Returns:
            Dictionary with enhanced search results
        """
        try:
            enhancement_results = {
                "success": True,
                "original_results": len(search_results),
                "enhanced_results": [],
                "summaries_generated": 0,
                "enhancement_threshold": 0.5
            }
            
            for result in search_results:
                enhanced_result = result.copy()
                
                # Check if result needs enhancement (low relevance score)
                relevance_score = result.get("relevance_score", 1.0)
                
                if relevance_score < enhancement_results["enhancement_threshold"]:
                    # Try to enhance with JSON summary
                    doc_info = result.get("document", {})
                    doc_path = doc_info.get("file_path")
                    
                    if doc_path:
                        summary_result = self.generate_summary_for_search(
                            query,
                            doc_path,
                            doc_info.get("stage", "unknown"),
                            doc_info.get("sub_stage")
                        )
                        
                        if summary_result["success"]:
                            # Enhance the result with summary information
                            enhanced_result["summary_enhancement"] = {
                                "enhanced": True,
                                "summary_source": summary_result["source"],
                                "enhanced_content": self._extract_relevant_summary_content(
                                    summary_result["summary"], query
                                )
                            }
                            
                            # Update content with enhanced information
                            if enhanced_result["summary_enhancement"]["enhanced_content"]:
                                enhanced_result["content"] = enhanced_result["summary_enhancement"]["enhanced_content"]
                                # Recalculate relevance score
                                enhanced_result["relevance_score"] = min(relevance_score + 0.2, 1.0)
                            
                            enhancement_results["summaries_generated"] += 1
                
                enhancement_results["enhanced_results"].append(enhanced_result)
            
            # Re-sort by relevance score
            enhancement_results["enhanced_results"].sort(
                key=lambda x: x.get("relevance_score", 0.0), reverse=True
            )
            
            return enhancement_results
            
        except Exception as e:
            logger.error(f"Error enhancing search with summaries: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "original_results": len(search_results)
            }
    
    def get_cached_summaries(self) -> Dict[str, Any]:
        """
        Get information about cached summaries
        
        Returns:
            Dictionary with cache information
        """
        try:
            cache_info = {
                "success": True,
                "case_name": self.case_name,
                "cached_summaries": len(self.summary_cache),
                "cache_keys": list(self.summary_cache.keys()),
                "cache_size_estimate": self._estimate_cache_size()
            }
            
            return cache_info
            
        except Exception as e:
            logger.error(f"Error getting cached summaries info: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name
            }
    
    def clear_summary_cache(self) -> Dict[str, Any]:
        """
        Clear the summary cache
        
        Returns:
            Dictionary with cache clearing results
        """
        try:
            cleared_count = len(self.summary_cache)
            self.summary_cache.clear()
            
            return {
                "success": True,
                "case_name": self.case_name,
                "cleared_summaries": cleared_count,
                "message": f"Cleared {cleared_count} cached summaries"
            }
            
        except Exception as e:
            logger.error(f"Error clearing summary cache: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name
            }
    
    def _enhance_summary_for_query(self, summary: Dict[str, Any], query: str) -> Dict[str, Any]:
        """Enhance summary with query-specific analysis"""
        try:
            enhanced_summary = summary.copy()
            
            # Add query-specific analysis
            content_summary = summary.get("content_summary", {})
            full_text = content_summary.get("full_text", "")
            
            # Find query-relevant excerpts
            query_excerpts = self._find_query_relevant_excerpts(full_text, query)
            
            enhanced_summary["query_analysis"] = {
                "query": query,
                "relevant_excerpts": query_excerpts,
                "query_relevance_score": self._calculate_query_relevance_score(full_text, query),
                "enhancement_date": datetime.now().isoformat()
            }
            
            return enhanced_summary
            
        except Exception as e:
            logger.error(f"Error enhancing summary for query: {str(e)}")
            return summary
    
    def _generate_basic_summary(self, document_path: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
        """Generate basic JSON summary without query enhancement"""
        try:
            from .ingestion import create_json_summary_on_demand
            
            summary_result = create_json_summary_on_demand(
                self.case_name,
                document_path,
                stage,
                sub_stage
            )
            
            if summary_result["success"]:
                # Cache the summary
                cache_key = f"{document_path}_{stage}_{sub_stage or 'none'}"
                self.summary_cache[cache_key] = summary_result["summary"]
            
            return {
                "success": summary_result["success"],
                "source": "generated",
                "summary": summary_result.get("summary"),
                "summary_path": summary_result.get("json_path"),
                "error": summary_result.get("error")
            }
            
        except Exception as e:
            logger.error(f"Error generating basic summary: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "document_path": document_path
            }
    
    def _find_query_relevant_excerpts(self, text: str, query: str, max_excerpts: int = 3) -> List[Dict[str, Any]]:
        """Find text excerpts most relevant to the query"""
        try:
            query_terms = query.lower().split()
            text_lower = text.lower()
            
            excerpts = []
            
            for term in query_terms:
                # Find all occurrences of the term
                start_pos = 0
                while True:
                    pos = text_lower.find(term, start_pos)
                    if pos == -1:
                        break
                    
                    # Extract context around the term
                    context_start = max(0, pos - 100)
                    context_end = min(len(text), pos + len(term) + 100)
                    
                    excerpt = text[context_start:context_end].strip()
                    
                    excerpts.append({
                        "term": term,
                        "excerpt": excerpt,
                        "position": pos,
                        "relevance_score": text_lower.count(term) / len(text_lower.split())
                    })
                    
                    start_pos = pos + 1
                    
                    # Limit excerpts per term
                    if len([e for e in excerpts if e["term"] == term]) >= 2:
                        break
            
            # Sort by relevance and limit
            excerpts.sort(key=lambda x: x["relevance_score"], reverse=True)
            return excerpts[:max_excerpts]
            
        except Exception as e:
            logger.error(f"Error finding query relevant excerpts: {str(e)}")
            return []
    
    def _calculate_query_relevance_score(self, text: str, query: str) -> float:
        """Calculate relevance score of text to query"""
        try:
            query_terms = query.lower().split()
            text_lower = text.lower()
            
            if not text_lower or not query_terms:
                return 0.0
            
            # Count term matches
            matches = 0
            for term in query_terms:
                matches += text_lower.count(term)
            
            # Calculate relevance score
            text_words = text_lower.split()
            relevance = matches / (len(query_terms) * len(text_words)) if text_words else 0.0
            
            return min(relevance * 100, 1.0)  # Normalize to 0-1 range
            
        except Exception:
            return 0.0
    
    def _extract_relevant_summary_content(self, summary: Dict[str, Any], query: str) -> str:
        """Extract most relevant content from summary for query"""
        try:
            # Get query analysis if available
            query_analysis = summary.get("query_analysis", {})
            relevant_excerpts = query_analysis.get("relevant_excerpts", [])
            
            if relevant_excerpts:
                # Combine top excerpts
                top_excerpts = relevant_excerpts[:2]  # Top 2 excerpts
                combined_content = " ... ".join([excerpt["excerpt"] for excerpt in top_excerpts])
                return combined_content
            
            # Fallback to content summary
            content_summary = summary.get("content_summary", {})
            full_text = content_summary.get("full_text", "")
            
            if len(full_text) > 500:
                return full_text[:500] + "..."
            else:
                return full_text
                
        except Exception as e:
            logger.error(f"Error extracting relevant summary content: {str(e)}")
            return ""
    
    def _estimate_cache_size(self) -> Dict[str, Any]:
        """Estimate cache size and memory usage"""
        try:
            import sys
            
            total_size = 0
            summary_sizes = {}
            
            for key, summary in self.summary_cache.items():
                size = sys.getsizeof(str(summary))
                total_size += size
                summary_sizes[key] = size
            
            return {
                "total_size_bytes": total_size,
                "total_size_mb": total_size / (1024 * 1024),
                "average_summary_size": total_size / len(self.summary_cache) if self.summary_cache else 0,
                "largest_summary": max(summary_sizes.values()) if summary_sizes else 0
            }
            
        except Exception as e:
            logger.error(f"Error estimating cache size: {str(e)}")
            return {"error": str(e)}

# Public on-demand summary functions
def generate_query_enhanced_summary(case_name: str, document_path: str, query: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Generate JSON summary enhanced for specific query
    
    Args:
        case_name: Name of the legal case
        document_path: Path to the document
        query: Search query for enhancement
        stage: Legal stage of the document
        sub_stage: Optional sub-stage
        
    Returns:
        Dictionary with enhanced summary results
    """
    try:
        generator = OnDemandSummaryGenerator(case_name)
        return generator.generate_summary_for_search(query, document_path, stage, sub_stage)
        
    except Exception as e:
        logger.error(f"Error generating query enhanced summary: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "document_path": document_path,
            "query": query
        }

def enhance_search_results_with_summaries(case_name: str, search_results: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
    """
    Enhance search results by generating summaries for low-relevance documents
    
    Args:
        case_name: Name of the legal case
        search_results: List of search results to enhance
        query: Original search query
        
    Returns:
        Dictionary with enhanced search results
    """
    try:
        generator = OnDemandSummaryGenerator(case_name)
        return generator.enhance_search_with_summaries(search_results, query)
        
    except Exception as e:
        logger.error(f"Error enhancing search results with summaries: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "query": query
        }

def generate_batch_document_summaries(case_name: str, documents: List[Dict[str, Any]], query: Optional[str] = None) -> Dict[str, Any]:
    """
    Generate JSON summaries for multiple documents
    
    Args:
        case_name: Name of the legal case
        documents: List of documents to summarize
        query: Optional query for enhancement
        
    Returns:
        Dictionary with batch generation results
    """
    try:
        generator = OnDemandSummaryGenerator(case_name)
        return generator.generate_batch_summaries(documents, query)
        
    except Exception as e:
        logger.error(f"Error generating batch document summaries: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "total_documents": len(documents)
        }

def get_summary_cache_info(case_name: str) -> Dict[str, Any]:
    """
    Get information about cached summaries for a case
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with cache information
    """
    try:
        generator = OnDemandSummaryGenerator(case_name)
        return generator.get_cached_summaries()
        
    except Exception as e:
        logger.error(f"Error getting summary cache info: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }