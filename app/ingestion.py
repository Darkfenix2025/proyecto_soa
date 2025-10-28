"""
Ingestion module for Legal Case Management System
Handles document processing, PDF text extraction, and ChromaDB storage
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from .config import (
    DATA_DIR, 
    STORAGE_LEVELS, 
    CHROMADB_CONFIG,
    DOCUMENT_CONFIG,
    AI_SERVICE_CONFIG,
    get_case_directory,
    get_storage_path
)

class IngestionError(Exception):
    """Custom exception for ingestion-related errors"""
    pass

class CaseManager:
    """Manages case directory structure and validation"""
    
    @staticmethod
    def create_case_directories(case_name: str) -> Dict[str, str]:
        """
        Create three-level directory structure for a new case
        
        Args:
            case_name: Name of the legal case
            
        Returns:
            Dictionary with paths for each storage level
            
        Raises:
            IngestionError: If directory creation fails
        """
        if not case_name or not case_name.strip():
            raise IngestionError("Case name cannot be empty")
        
        # Sanitize case name for filesystem
        sanitized_name = _sanitize_case_name(case_name)
        case_dir = get_case_directory(sanitized_name)
        
        try:
            # Create main case directory
            os.makedirs(case_dir, exist_ok=True)
            
            # Create storage level directories
            storage_paths = {}
            for level in STORAGE_LEVELS:
                level_path = get_storage_path(sanitized_name, level)
                os.makedirs(level_path, exist_ok=True)
                storage_paths[level] = level_path
                logger.info(f"Created directory: {level_path}")
            
            # Create case metadata file
            metadata_path = os.path.join(case_dir, "case_metadata.json")
            if not os.path.exists(metadata_path):
                import json
                metadata = {
                    "case_name": case_name,
                    "sanitized_name": sanitized_name,
                    "created_date": datetime.now().isoformat(),
                    "storage_levels": storage_paths,
                    "document_count": 0
                }
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Successfully created case directories for: {case_name}")
            return storage_paths
            
        except Exception as e:
            logger.error(f"Failed to create case directories for {case_name}: {str(e)}")
            raise IngestionError(f"Failed to create case directories: {str(e)}")
    
    @staticmethod
    def validate_case_exists(case_name: str) -> bool:
        """
        Validate that a case directory exists with proper structure
        
        Args:
            case_name: Name of the legal case
            
        Returns:
            True if case exists and has proper structure, False otherwise
        """
        if not case_name or not case_name.strip():
            return False
        
        sanitized_name = _sanitize_case_name(case_name)
        case_dir = get_case_directory(sanitized_name)
        
        # Check if main directory exists
        if not os.path.exists(case_dir):
            return False
        
        # Check if all storage level directories exist
        for level in STORAGE_LEVELS:
            level_path = get_storage_path(sanitized_name, level)
            if not os.path.exists(level_path):
                logger.warning(f"Missing storage level directory: {level_path}")
                return False
        
        # Check if metadata file exists
        metadata_path = os.path.join(case_dir, "case_metadata.json")
        if not os.path.exists(metadata_path):
            logger.warning(f"Missing case metadata file: {metadata_path}")
            return False
        
        return True
    
    @staticmethod
    def list_existing_cases() -> List[str]:
        """
        List all existing cases in the data directory
        
        Returns:
            List of case names
        """
        if not os.path.exists(DATA_DIR):
            return []
        
        cases = []
        try:
            for item in os.listdir(DATA_DIR):
                item_path = os.path.join(DATA_DIR, item)
                if os.path.isdir(item_path) and item != "chromadb":
                    # Check if it's a valid case directory
                    if CaseManager.validate_case_exists(item):
                        cases.append(item)
        except Exception as e:
            logger.error(f"Error listing cases: {str(e)}")
        
        return sorted(cases)
    
    @staticmethod
    def get_case_info(case_name: str) -> Optional[Dict[str, Any]]:
        """
        Get case information from metadata file
        
        Args:
            case_name: Name of the legal case
            
        Returns:
            Case metadata dictionary or None if not found
        """
        if not CaseManager.validate_case_exists(case_name):
            return None
        
        sanitized_name = _sanitize_case_name(case_name)
        case_dir = get_case_directory(sanitized_name)
        metadata_path = os.path.join(case_dir, "case_metadata.json")
        
        try:
            import json
            with open(metadata_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading case metadata: {str(e)}")
            return None

class DocumentValidator:
    """Validates documents before processing"""
    
    @staticmethod
    def validate_pdf_file(file_path: str) -> Tuple[bool, str]:
        """
        Validate PDF file format and size
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not os.path.exists(file_path):
            return False, "File does not exist"
        
        # Check file extension
        if not file_path.lower().endswith('.pdf'):
            return False, "File must be a PDF"
        
        # Check file size
        try:
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            if file_size_mb > DOCUMENT_CONFIG["max_file_size_mb"]:
                return False, f"File size ({file_size_mb:.1f}MB) exceeds maximum allowed size ({DOCUMENT_CONFIG['max_file_size_mb']}MB)"
        except Exception as e:
            return False, f"Error checking file size: {str(e)}"
        
        # Basic PDF header validation
        try:
            with open(file_path, 'rb') as f:
                header = f.read(4)
                if header != b'%PDF':
                    return False, "Invalid PDF file format"
        except Exception as e:
            return False, f"Error reading PDF header: {str(e)}"
        
        return True, "Valid PDF file"
    
    @staticmethod
    def validate_stage_tag(stage: str, sub_stage: Optional[str] = None) -> Tuple[bool, str]:
        """
        Validate legal stage and sub-stage tags
        
        Args:
            stage: Main legal stage
            sub_stage: Optional sub-stage
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        from .config import LEGAL_STAGES
        
        if stage not in LEGAL_STAGES:
            return False, f"Invalid stage: {stage}. Valid stages: {list(LEGAL_STAGES.keys())}"
        
        if sub_stage:
            valid_sub_stages = LEGAL_STAGES[stage]
            if valid_sub_stages and sub_stage not in valid_sub_stages:
                return False, f"Invalid sub-stage '{sub_stage}' for stage '{stage}'. Valid sub-stages: {valid_sub_stages}"
        
        return True, "Valid stage tags"

def _sanitize_case_name(case_name: str) -> str:
    """
    Sanitize case name for filesystem compatibility
    
    Args:
        case_name: Original case name
        
    Returns:
        Sanitized case name safe for filesystem
    """
    # Remove or replace invalid filesystem characters
    invalid_chars = '<>:"/\\|?*'
    sanitized = case_name.strip()
    
    for char in invalid_chars:
        sanitized = sanitized.replace(char, '_')
    
    # Remove multiple consecutive underscores
    while '__' in sanitized:
        sanitized = sanitized.replace('__', '_')
    
    # Remove leading/trailing underscores
    sanitized = sanitized.strip('_')
    
    # Ensure name is not empty and not too long
    if not sanitized:
        sanitized = "unnamed_case"
    
    if len(sanitized) > 100:
        sanitized = sanitized[:100]
    
    return sanitized

# Basic ingestion functions for direct Python calls
def create_case(case_name: str) -> Dict[str, Any]:
    """
    Create a new legal case with directory structure
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with creation status and paths
    """
    try:
        # Check if case already exists
        if CaseManager.validate_case_exists(case_name):
            return {
                "success": False,
                "error": f"Case '{case_name}' already exists",
                "case_name": case_name
            }
        
        # Create case directories
        storage_paths = CaseManager.create_case_directories(case_name)
        
        return {
            "success": True,
            "message": f"Case '{case_name}' created successfully",
            "case_name": case_name,
            "sanitized_name": _sanitize_case_name(case_name),
            "storage_paths": storage_paths
        }
        
    except Exception as e:
        logger.error(f"Error creating case {case_name}: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }

def validate_document(file_path: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Validate document and stage information before processing
    
    Args:
        file_path: Path to the document file
        stage: Legal stage tag
        sub_stage: Optional sub-stage tag
        
    Returns:
        Dictionary with validation results
    """
    validation_results = {
        "file_valid": False,
        "stage_valid": False,
        "errors": [],
        "warnings": []
    }
    
    # Validate PDF file
    file_valid, file_error = DocumentValidator.validate_pdf_file(file_path)
    validation_results["file_valid"] = file_valid
    if not file_valid:
        validation_results["errors"].append(f"File validation: {file_error}")
    
    # Validate stage tags
    stage_valid, stage_error = DocumentValidator.validate_stage_tag(stage, sub_stage)
    validation_results["stage_valid"] = stage_valid
    if not stage_valid:
        validation_results["errors"].append(f"Stage validation: {stage_error}")
    
    validation_results["overall_valid"] = file_valid and stage_valid
    
    return validation_results

def get_case_list() -> List[str]:
    """
    Get list of all existing cases
    
    Returns:
        List of case names
    """
    return CaseManager.list_existing_cases()

def get_case_status(case_name: str) -> Dict[str, Any]:
    """
    Get status and information about a specific case
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with case status information
    """
    if not CaseManager.validate_case_exists(case_name):
        return {
            "exists": False,
            "error": f"Case '{case_name}' does not exist or is invalid"
        }
    
    case_info = CaseManager.get_case_info(case_name)
    if not case_info:
        return {
            "exists": True,
            "error": "Could not read case metadata"
        }
    
    # Count documents in each storage level
    sanitized_name = _sanitize_case_name(case_name)
    document_counts = {}
    
    for level in STORAGE_LEVELS:
        level_path = get_storage_path(sanitized_name, level)
        try:
            if level == "vectors":
                # For vectors, we'll count ChromaDB collections later
                document_counts[level] = 0
            else:
                files = [f for f in os.listdir(level_path) if os.path.isfile(os.path.join(level_path, f))]
                document_counts[level] = len(files)
        except Exception:
            document_counts[level] = 0
    
    return {
        "exists": True,
        "case_info": case_info,
        "document_counts": document_counts,
        "storage_paths": {
            level: get_storage_path(sanitized_name, level) 
            for level in STORAGE_LEVELS
        }
    }

# Document Processing Pipeline
import fitz  # PyMuPDF
import json
from typing import Union
import hashlib

# Import OCR processor
from .ocr_processor import get_ocr_processor, extract_text_from_pdf_with_ocr

class DocumentProcessor:
    """Handles PDF processing and text extraction"""
    
    @staticmethod
    def _calculate_file_hash(file_path: str) -> str:
        """Calculate SHA-256 hash of file"""
        try:
            hash_sha256 = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating file hash: {str(e)}")
            return "unknown"
    
    @staticmethod
    def extract_text_from_pdf(pdf_path: str) -> Dict[str, Any]:
        """
        Extract text content from PDF file with OCR support
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            # Use hybrid extraction (regular PDF + OCR if needed)
            ocr_result = extract_text_from_pdf_with_ocr(pdf_path, use_hybrid=True)
            
            if ocr_result["success"]:
                # Convert OCR result format to our expected format
                extracted_data = {
                    "filename": os.path.basename(pdf_path),
                    "total_pages": len(ocr_result.get("pages", [])),
                    "full_text": ocr_result["text"],
                    "pages": ocr_result.get("pages", []),
                    "extraction_date": datetime.now().isoformat(),
                    "extraction_method": ocr_result.get("method", "unknown"),
                    "ocr_statistics": ocr_result.get("statistics", {}),
                    "file_hash": DocumentProcessor._calculate_file_hash(pdf_path)
                }
                
                # Calculate text statistics
                extracted_data["total_chars"] = len(extracted_data["full_text"])
                extracted_data["total_words"] = len(extracted_data["full_text"].split())
                
                logger.info(f"Successfully extracted text from {pdf_path}: {extracted_data['total_pages']} pages, {extracted_data['total_words']} words using {extracted_data['extraction_method']}")
                
                return extracted_data
            else:
                # OCR failed, try fallback regular extraction
                logger.warning(f"OCR extraction failed for {pdf_path}, trying regular extraction: {ocr_result.get('error', 'Unknown error')}")
                
                doc = fitz.open(pdf_path)
                
                extracted_data = {
                    "filename": os.path.basename(pdf_path),
                    "total_pages": len(doc),
                    "full_text": "",
                    "pages": [],
                    "extraction_date": datetime.now().isoformat(),
                    "extraction_method": "regular_pdf_fallback",
                    "ocr_error": ocr_result.get("error", "Unknown OCR error"),
                    "file_hash": DocumentProcessor._calculate_file_hash(pdf_path)
                }
                
                # Extract text from each page using regular method
                for page_num in range(len(doc)):
                    page = doc[page_num]
                    page_text = page.get_text()
                    
                    extracted_data["pages"].append({
                        "page_number": page_num + 1,
                        "text": page_text,
                        "char_count": len(page_text),
                        "method": "regular_extraction"
                    })
                    
                    extracted_data["full_text"] += page_text + "\n"
                
                doc.close()
                
                # Calculate text statistics
                extracted_data["total_chars"] = len(extracted_data["full_text"])
                extracted_data["total_words"] = len(extracted_data["full_text"].split())
                
                logger.info(f"Fallback extraction from {pdf_path}: {extracted_data['total_pages']} pages, {extracted_data['total_words']} words")
                
                return extracted_data
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {str(e)}")
            raise IngestionError(f"Failed to extract text from PDF: {str(e)}")
    
    @staticmethod
    def chunk_text_for_vectors(text: str, chunk_size: int = None, chunk_overlap: int = None) -> List[Dict[str, Any]]:
        """
        Split text into chunks for vector processing
        
        Args:
            text: Full text to chunk
            chunk_size: Size of each chunk (uses config default if None)
            chunk_overlap: Overlap between chunks (uses config default if None)
            
        Returns:
            List of text chunks with metadata
        """
        if chunk_size is None:
            chunk_size = DOCUMENT_CONFIG["chunk_size"]
        if chunk_overlap is None:
            chunk_overlap = DOCUMENT_CONFIG["chunk_overlap"]
        
        if not text or not text.strip():
            return []
        
        chunks = []
        text = text.strip()
        
        # Simple chunking strategy - split by sentences when possible
        sentences = text.split('. ')
        current_chunk = ""
        chunk_index = 0
        
        for sentence in sentences:
            # Add sentence to current chunk
            potential_chunk = current_chunk + sentence + ". "
            
            if len(potential_chunk) <= chunk_size:
                current_chunk = potential_chunk
            else:
                # Current chunk is full, save it and start new one
                if current_chunk.strip():
                    chunks.append({
                        "chunk_index": chunk_index,
                        "text": current_chunk.strip(),
                        "char_count": len(current_chunk.strip()),
                        "word_count": len(current_chunk.strip().split())
                    })
                    chunk_index += 1
                
                # Start new chunk with overlap
                if chunk_overlap > 0 and current_chunk:
                    # Take last part of previous chunk as overlap
                    overlap_text = current_chunk[-chunk_overlap:] if len(current_chunk) > chunk_overlap else current_chunk
                    current_chunk = overlap_text + sentence + ". "
                else:
                    current_chunk = sentence + ". "
        
        # Add final chunk if it has content
        if current_chunk.strip():
            chunks.append({
                "chunk_index": chunk_index,
                "text": current_chunk.strip(),
                "char_count": len(current_chunk.strip()),
                "word_count": len(current_chunk.strip().split())
            })
        
        # Limit number of chunks
        max_chunks = DOCUMENT_CONFIG["max_chunks_per_document"]
        if len(chunks) > max_chunks:
            logger.warning(f"Document has {len(chunks)} chunks, limiting to {max_chunks}")
            chunks = chunks[:max_chunks]
        
        logger.info(f"Created {len(chunks)} text chunks")
        return chunks

def store_raw_document(case_name: str, source_file_path: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Store original PDF file in raw directory (Level 1)
    
    Args:
        case_name: Name of the legal case
        source_file_path: Path to the source PDF file
        stage: Legal stage tag
        sub_stage: Optional sub-stage tag
        
    Returns:
        Dictionary with storage results
    """
    try:
        # Validate inputs
        if not CaseManager.validate_case_exists(case_name):
            raise IngestionError(f"Case '{case_name}' does not exist")
        
        validation = validate_document(source_file_path, stage, sub_stage)
        if not validation["overall_valid"]:
            raise IngestionError(f"Document validation failed: {validation['errors']}")
        
        # Generate destination filename
        sanitized_name = _sanitize_case_name(case_name)
        raw_dir = get_storage_path(sanitized_name, "raw")
        
        # Create filename with stage information
        base_filename = os.path.splitext(os.path.basename(source_file_path))[0]
        stage_suffix = f"_{stage.lower().replace(' ', '_')}"
        if sub_stage:
            stage_suffix += f"_{sub_stage.lower().replace(' ', '_')}"
        
        dest_filename = f"{base_filename}{stage_suffix}.pdf"
        dest_path = os.path.join(raw_dir, dest_filename)
        
        # Handle filename conflicts
        counter = 1
        original_dest_path = dest_path
        while os.path.exists(dest_path):
            name_part = os.path.splitext(original_dest_path)[0]
            dest_path = f"{name_part}_{counter}.pdf"
            counter += 1
        
        # Copy file to raw directory
        shutil.copy2(source_file_path, dest_path)
        
        # Create document metadata
        file_hash = _calculate_file_hash(dest_path)
        metadata = {
            "original_filename": os.path.basename(source_file_path),
            "stored_filename": os.path.basename(dest_path),
            "stage": stage,
            "sub_stage": sub_stage,
            "storage_date": datetime.now().isoformat(),
            "file_size_bytes": os.path.getsize(dest_path),
            "file_hash": file_hash,
            "storage_level": "raw"
        }
        
        logger.info(f"Successfully stored raw document: {dest_path}")
        
        return {
            "success": True,
            "storage_path": dest_path,
            "metadata": metadata,
            "message": f"Document stored in raw directory as {os.path.basename(dest_path)}"
        }
        
    except Exception as e:
        logger.error(f"Error storing raw document: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def process_document_to_vectors(case_name: str, pdf_path: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Process PDF document and prepare for vector storage (Level 3)
    
    Args:
        case_name: Name of the legal case
        pdf_path: Path to the PDF file
        stage: Legal stage tag
        sub_stage: Optional sub-stage tag
        
    Returns:
        Dictionary with processing results and chunks ready for vectorization
    """
    try:
        # Extract text from PDF
        extracted_data = DocumentProcessor.extract_text_from_pdf(pdf_path)
        
        if not extracted_data["full_text"].strip():
            raise IngestionError("No text content found in PDF")
        
        # Create text chunks for vectorization
        chunks = DocumentProcessor.chunk_text_for_vectors(extracted_data["full_text"])
        
        if not chunks:
            raise IngestionError("No text chunks created from document")
        
        # Prepare metadata for each chunk
        base_metadata = {
            "case_name": case_name,
            "filename": extracted_data["filename"],
            "stage": stage,
            "sub_stage": sub_stage,
            "total_pages": extracted_data["total_pages"],
            "processing_date": datetime.now().isoformat(),
            "file_hash": extracted_data["file_hash"],
            "storage_level": "vectors"
        }
        
        # Add metadata to each chunk
        processed_chunks = []
        for chunk in chunks:
            chunk_metadata = base_metadata.copy()
            chunk_metadata.update({
                "chunk_index": chunk["chunk_index"],
                "chunk_char_count": chunk["char_count"],
                "chunk_word_count": chunk["word_count"]
            })
            
            processed_chunks.append({
                "text": chunk["text"],
                "metadata": chunk_metadata
            })
        
        logger.info(f"Successfully processed document for vectors: {len(processed_chunks)} chunks created")
        
        return {
            "success": True,
            "chunks": processed_chunks,
            "extraction_stats": {
                "total_pages": extracted_data["total_pages"],
                "total_chars": extracted_data["total_chars"],
                "total_words": extracted_data["total_words"],
                "chunks_created": len(processed_chunks)
            },
            "message": f"Document processed into {len(processed_chunks)} chunks for vectorization"
        }
        
    except Exception as e:
        logger.error(f"Error processing document to vectors: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def create_json_summary_on_demand(case_name: str, pdf_path: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Create structured JSON summary for Level 2 storage (on-demand function)
    
    Args:
        case_name: Name of the legal case
        pdf_path: Path to the PDF file
        stage: Legal stage tag
        sub_stage: Optional sub-stage tag
        
    Returns:
        Dictionary with JSON summary creation results
    """
    try:
        # Extract text from PDF
        extracted_data = DocumentProcessor.extract_text_from_pdf(pdf_path)
        
        # Create structured summary
        json_summary = {
            "document_info": {
                "filename": extracted_data["filename"],
                "stage": stage,
                "sub_stage": sub_stage,
                "processing_date": datetime.now().isoformat(),
                "total_pages": extracted_data["total_pages"],
                "file_hash": extracted_data["file_hash"]
            },
            "content_summary": {
                "total_chars": extracted_data["total_chars"],
                "total_words": extracted_data["total_words"],
                "full_text": extracted_data["full_text"],
                "pages": extracted_data["pages"]
            },
            "metadata": {
                "case_name": case_name,
                "storage_level": "json",
                "created_for": "on_demand_analysis"
            }
        }
        
        # Save to JSON directory
        sanitized_name = _sanitize_case_name(case_name)
        json_dir = get_storage_path(sanitized_name, "json")
        
        # Generate JSON filename
        base_filename = os.path.splitext(extracted_data["filename"])[0]
        stage_suffix = f"_{stage.lower().replace(' ', '_')}"
        if sub_stage:
            stage_suffix += f"_{sub_stage.lower().replace(' ', '_')}"
        
        json_filename = f"{base_filename}{stage_suffix}_summary.json"
        json_path = os.path.join(json_dir, json_filename)
        
        # Handle filename conflicts
        counter = 1
        original_json_path = json_path
        while os.path.exists(json_path):
            name_part = os.path.splitext(original_json_path)[0]
            json_path = f"{name_part}_{counter}.json"
            counter += 1
        
        # Save JSON summary
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_summary, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Successfully created JSON summary: {json_path}")
        
        return {
            "success": True,
            "json_path": json_path,
            "summary": json_summary,
            "message": f"JSON summary created: {os.path.basename(json_path)}"
        }
        
    except Exception as e:
        logger.error(f"Error creating JSON summary: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def _calculate_file_hash(file_path: str) -> str:
    """
    Calculate SHA-256 hash of a file
    
    Args:
        file_path: Path to the file
        
    Returns:
        Hexadecimal hash string
    """
    hash_sha256 = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    except Exception as e:
        logger.error(f"Error calculating file hash: {str(e)}")
        return "unknown"

# AI Services Integration with Fallback System
import time
from typing import List
import google.generativeai as genai
import requests

class AIServiceManager:
    """Manages AI services with automatic fallback"""
    
    def __init__(self):
        self.primary_service = "gemini"
        self.fallback_service = "ollama"
        self.failure_count = 0
        self.max_failures = AI_SERVICE_CONFIG["fallback_threshold"]
        self.using_fallback = False
        
        # Initialize services
        self._initialize_services()
    
    def _initialize_services(self):
        """Initialize AI services"""
        from .config import GOOGLE_API_KEY, OLLAMA_BASE_URL, get_ai_service_config
        
        # Initialize Gemini if API key is available
        if GOOGLE_API_KEY:
            try:
                genai.configure(api_key=GOOGLE_API_KEY)
                self.gemini_model = genai.GenerativeModel('gemini-pro')
                logger.info("Gemini API initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini API: {str(e)}")
                self.using_fallback = True
        else:
            logger.warning("Google API key not found, using fallback service")
            self.using_fallback = True
        
        # Check Ollama availability
        self.ollama_url = OLLAMA_BASE_URL
        self._check_ollama_availability()
    
    def _check_ollama_availability(self) -> bool:
        """Check if Ollama service is available"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            if response.status_code == 200:
                logger.info("Ollama service is available")
                return True
        except Exception as e:
            logger.warning(f"Ollama service not available: {str(e)}")
        return False
    
    def _should_use_fallback(self) -> bool:
        """Determine if fallback service should be used"""
        return self.using_fallback or self.failure_count >= self.max_failures
    
    def _record_failure(self):
        """Record a service failure"""
        self.failure_count += 1
        if self.failure_count >= self.max_failures:
            logger.warning(f"Switching to fallback service after {self.failure_count} failures")
            self.using_fallback = True
    
    def _record_success(self):
        """Record a successful service call"""
        if self.failure_count > 0:
            self.failure_count = max(0, self.failure_count - 1)
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for text chunks with fallback
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            List of embedding vectors
        """
        if self._should_use_fallback():
            return self._generate_embeddings_ollama(texts)
        else:
            try:
                return self._generate_embeddings_gemini(texts)
            except Exception as e:
                logger.error(f"Gemini embedding generation failed: {str(e)}")
                self._record_failure()
                return self._generate_embeddings_ollama(texts)
    
    def _generate_embeddings_gemini(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Gemini API"""
        embeddings = []
        
        for text in texts:
            try:
                # Use Gemini embedding model
                result = genai.embed_content(
                    model="models/text-embedding-004",
                    content=text,
                    task_type="retrieval_document"
                )
                embeddings.append(result['embedding'])
                time.sleep(0.1)  # Rate limiting
                
            except Exception as e:
                logger.error(f"Error generating Gemini embedding: {str(e)}")
                raise
        
        self._record_success()
        logger.info(f"Generated {len(embeddings)} embeddings using Gemini")
        return embeddings
    
    def _generate_embeddings_ollama(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Ollama local service"""
        embeddings = []
        
        for text in texts:
            try:
                response = requests.post(
                    f"{self.ollama_url}/api/embeddings",
                    json={
                        "model": "nomic-embed-text",
                        "prompt": text
                    },
                    timeout=AI_SERVICE_CONFIG["request_timeout"]
                )
                
                if response.status_code == 200:
                    embedding = response.json()["embedding"]
                    embeddings.append(embedding)
                else:
                    raise Exception(f"Ollama API error: {response.status_code}")
                    
            except Exception as e:
                logger.error(f"Error generating Ollama embedding: {str(e)}")
                raise
        
        logger.info(f"Generated {len(embeddings)} embeddings using Ollama")
        return embeddings
    
    def enhance_text_analysis(self, text: str, stage: str) -> Dict[str, Any]:
        """
        Enhance text analysis with AI insights
        
        Args:
            text: Text to analyze
            stage: Legal stage context
            
        Returns:
            Dictionary with analysis results
        """
        if self._should_use_fallback():
            return self._analyze_text_ollama(text, stage)
        else:
            try:
                return self._analyze_text_gemini(text, stage)
            except Exception as e:
                logger.error(f"Gemini text analysis failed: {str(e)}")
                self._record_failure()
                return self._analyze_text_ollama(text, stage)
    
    def _analyze_text_gemini(self, text: str, stage: str) -> Dict[str, Any]:
        """Analyze text using Gemini API"""
        try:
            prompt = f"""
            Analyze this legal document text from the "{stage}" stage and provide:
            1. Key legal entities (persons, organizations, dates, amounts)
            2. Main legal topics and issues
            3. Document significance in the legal process
            4. Potential relationships to other legal stages
            
            Text to analyze:
            {text[:2000]}...  # Limit text length for API
            
            Provide response in JSON format with keys: entities, topics, significance, related_stages
            """
            
            response = self.gemini_model.generate_content(prompt)
            
            # Try to parse JSON response
            try:
                import json
                analysis = json.loads(response.text)
            except:
                # Fallback to structured text parsing
                analysis = {
                    "entities": [],
                    "topics": [],
                    "significance": response.text[:500],
                    "related_stages": [],
                    "ai_service": "gemini",
                    "analysis_type": "text_fallback"
                }
            
            analysis["ai_service"] = "gemini"
            self._record_success()
            return analysis
            
        except Exception as e:
            logger.error(f"Gemini text analysis error: {str(e)}")
            raise
    
    def _analyze_text_ollama(self, text: str, stage: str) -> Dict[str, Any]:
        """Analyze text using Ollama local service"""
        try:
            prompt = f"""
            Analyze this legal document from "{stage}" stage. Extract:
            - Key entities (people, dates, amounts)
            - Main topics
            - Legal significance
            
            Text: {text[:1000]}...
            
            Respond in JSON format.
            """
            
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": "llama3.1",
                    "prompt": prompt,
                    "stream": False
                },
                timeout=AI_SERVICE_CONFIG["request_timeout"]
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Basic analysis without complex parsing
                analysis = {
                    "entities": [],
                    "topics": [stage],
                    "significance": result.get("response", "")[:500],
                    "related_stages": [],
                    "ai_service": "ollama",
                    "analysis_type": "basic"
                }
                
                return analysis
            else:
                raise Exception(f"Ollama API error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Ollama text analysis error: {str(e)}")
            # Return minimal analysis
            return {
                "entities": [],
                "topics": [stage],
                "significance": "Basic text processing completed",
                "related_stages": [],
                "ai_service": "none",
                "analysis_type": "minimal"
            }

# Global AI service manager instance
_ai_service_manager = None

def get_ai_service_manager() -> AIServiceManager:
    """Get or create AI service manager instance"""
    global _ai_service_manager
    if _ai_service_manager is None:
        _ai_service_manager = AIServiceManager()
    return _ai_service_manager

def generate_document_embeddings(chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generate embeddings for document chunks with AI fallback
    
    Args:
        chunks: List of text chunks with metadata
        
    Returns:
        Dictionary with embedding results
    """
    try:
        ai_manager = get_ai_service_manager()
        
        # Extract text from chunks
        texts = [chunk["text"] for chunk in chunks]
        
        if not texts:
            return {
                "success": False,
                "error": "No text chunks provided for embedding generation"
            }
        
        # Generate embeddings
        embeddings = ai_manager.generate_embeddings(texts)
        
        if len(embeddings) != len(chunks):
            raise Exception(f"Embedding count mismatch: {len(embeddings)} vs {len(chunks)}")
        
        # Combine chunks with embeddings
        embedded_chunks = []
        for i, chunk in enumerate(chunks):
            embedded_chunk = chunk.copy()
            embedded_chunk["embedding"] = embeddings[i]
            embedded_chunk["embedding_model"] = ai_manager.primary_service if not ai_manager.using_fallback else ai_manager.fallback_service
            embedded_chunks.append(embedded_chunk)
        
        logger.info(f"Successfully generated embeddings for {len(embedded_chunks)} chunks")
        
        return {
            "success": True,
            "embedded_chunks": embedded_chunks,
            "ai_service_used": ai_manager.primary_service if not ai_manager.using_fallback else ai_manager.fallback_service,
            "message": f"Generated embeddings for {len(embedded_chunks)} chunks"
        }
        
    except Exception as e:
        logger.error(f"Error generating document embeddings: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def enhance_document_analysis(text: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Enhance document analysis with AI insights
    
    Args:
        text: Document text to analyze
        stage: Legal stage
        sub_stage: Optional sub-stage
        
    Returns:
        Dictionary with enhanced analysis
    """
    try:
        ai_manager = get_ai_service_manager()
        
        # Create stage context
        stage_context = stage
        if sub_stage:
            stage_context += f" - {sub_stage}"
        
        # Get AI analysis
        analysis = ai_manager.enhance_text_analysis(text, stage_context)
        
        # Add processing metadata
        analysis["processing_info"] = {
            "stage": stage,
            "sub_stage": sub_stage,
            "text_length": len(text),
            "analysis_date": datetime.now().isoformat(),
            "ai_service_used": analysis.get("ai_service", "unknown")
        }
        
        return {
            "success": True,
            "analysis": analysis,
            "message": "Document analysis completed with AI enhancement"
        }
        
    except Exception as e:
        logger.error(f"Error in enhanced document analysis: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "fallback_analysis": {
                "entities": [],
                "topics": [stage],
                "significance": "Basic processing completed without AI enhancement",
                "related_stages": [],
                "ai_service": "none"
            }
        }# ChromaDB
''' Persistent Storage Functions'''
import chromadb
from chromadb.config import Settings

class ChromaDBManager:
    """Manages ChromaDB collections and persistent storage"""
    
    def __init__(self):
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize ChromaDB client with persistent storage"""
        try:
            from .config import CHROMADB_CONFIG
            
            # Create persistent client
            self.client = chromadb.PersistentClient(
                path=CHROMADB_CONFIG["persist_directory"],
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Ensure persist directory exists
            os.makedirs(CHROMADB_CONFIG["persist_directory"], exist_ok=True)
            
            logger.info(f"ChromaDB client initialized with persistent storage: {CHROMADB_CONFIG['persist_directory']}")
            
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB client: {str(e)}")
            raise IngestionError(f"ChromaDB initialization failed: {str(e)}")
    
    def get_or_create_collection(self, case_name: str) -> chromadb.Collection:
        """
        Get or create a ChromaDB collection for a specific case
        
        Args:
            case_name: Name of the legal case
            
        Returns:
            ChromaDB collection object
        """
        try:
            # Sanitize collection name
            collection_name = f"case_{_sanitize_case_name(case_name).lower()}"
            
            # Get or create collection
            collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={
                    "case_name": case_name,
                    "created_date": datetime.now().isoformat(),
                    "storage_type": "legal_documents"
                }
            )
            
            logger.info(f"Retrieved/created collection: {collection_name}")
            return collection
            
        except Exception as e:
            logger.error(f"Error getting/creating collection for case {case_name}: {str(e)}")
            raise IngestionError(f"Failed to access ChromaDB collection: {str(e)}")
    
    def store_document_chunks(self, case_name: str, embedded_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Store document chunks with embeddings in ChromaDB
        
        Args:
            case_name: Name of the legal case
            embedded_chunks: List of chunks with embeddings and metadata
            
        Returns:
            Dictionary with storage results
        """
        try:
            collection = self.get_or_create_collection(case_name)
            
            # Prepare data for ChromaDB
            ids = []
            embeddings = []
            documents = []
            metadatas = []
            
            for i, chunk in enumerate(embedded_chunks):
                # Generate unique ID for chunk
                chunk_id = f"{chunk['metadata']['filename']}_{chunk['metadata']['stage']}_{chunk['metadata']['chunk_index']}_{int(time.time())}_{i}"
                
                ids.append(chunk_id)
                embeddings.append(chunk["embedding"])
                documents.append(chunk["text"])
                
                # Prepare metadata (ChromaDB requires string values)
                metadata = {}
                for key, value in chunk["metadata"].items():
                    if value is not None:
                        metadata[key] = str(value)
                
                metadatas.append(metadata)
            
            # Store in ChromaDB
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            
            logger.info(f"Successfully stored {len(embedded_chunks)} chunks in ChromaDB collection for case: {case_name}")
            
            return {
                "success": True,
                "chunks_stored": len(embedded_chunks),
                "collection_name": collection.name,
                "chunk_ids": ids,
                "message": f"Stored {len(embedded_chunks)} document chunks in vector database"
            }
            
        except Exception as e:
            logger.error(f"Error storing chunks in ChromaDB: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_collection_info(self, case_name: str) -> Dict[str, Any]:
        """
        Get information about a case's ChromaDB collection
        
        Args:
            case_name: Name of the legal case
            
        Returns:
            Dictionary with collection information
        """
        try:
            collection_name = f"case_{_sanitize_case_name(case_name).lower()}"
            
            # Check if collection exists
            try:
                collection = self.client.get_collection(collection_name)
                
                # Get collection stats
                count = collection.count()
                metadata = collection.metadata
                
                return {
                    "exists": True,
                    "collection_name": collection_name,
                    "document_count": count,
                    "metadata": metadata,
                    "case_name": case_name
                }
                
            except Exception:
                return {
                    "exists": False,
                    "collection_name": collection_name,
                    "case_name": case_name,
                    "message": "Collection does not exist"
                }
                
        except Exception as e:
            logger.error(f"Error getting collection info: {str(e)}")
            return {
                "exists": False,
                "error": str(e)
            }
    
    def delete_collection(self, case_name: str) -> Dict[str, Any]:
        """
        Delete a case's ChromaDB collection
        
        Args:
            case_name: Name of the legal case
            
        Returns:
            Dictionary with deletion results
        """
        try:
            collection_name = f"case_{_sanitize_case_name(case_name).lower()}"
            
            # Delete collection
            self.client.delete_collection(collection_name)
            
            logger.info(f"Successfully deleted collection: {collection_name}")
            
            return {
                "success": True,
                "collection_name": collection_name,
                "message": f"Collection for case '{case_name}' deleted successfully"
            }
            
        except Exception as e:
            logger.error(f"Error deleting collection: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def list_collections(self) -> List[Dict[str, Any]]:
        """
        List all ChromaDB collections
        
        Returns:
            List of collection information dictionaries
        """
        try:
            collections = self.client.list_collections()
            
            collection_info = []
            for collection in collections:
                info = {
                    "name": collection.name,
                    "metadata": collection.metadata,
                    "document_count": collection.count()
                }
                collection_info.append(info)
            
            return collection_info
            
        except Exception as e:
            logger.error(f"Error listing collections: {str(e)}")
            return []

# Global ChromaDB manager instance
_chromadb_manager = None

def get_chromadb_manager() -> ChromaDBManager:
    """Get or create ChromaDB manager instance"""
    global _chromadb_manager
    if _chromadb_manager is None:
        _chromadb_manager = ChromaDBManager()
    return _chromadb_manager

def store_document_vectors(case_name: str, embedded_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Store document vectors in ChromaDB with efficient indexing
    
    Args:
        case_name: Name of the legal case
        embedded_chunks: List of chunks with embeddings and metadata
        
    Returns:
        Dictionary with storage results
    """
    try:
        if not embedded_chunks:
            return {
                "success": False,
                "error": "No embedded chunks provided for storage"
            }
        
        chromadb_manager = get_chromadb_manager()
        
        # Store chunks in ChromaDB
        result = chromadb_manager.store_document_chunks(case_name, embedded_chunks)
        
        if result["success"]:
            # Update case metadata with vector storage info
            _update_case_metadata_vectors(case_name, len(embedded_chunks))
        
        return result
        
    except Exception as e:
        logger.error(f"Error storing document vectors: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def get_case_vector_info(case_name: str) -> Dict[str, Any]:
    """
    Get vector storage information for a case
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with vector storage information
    """
    try:
        chromadb_manager = get_chromadb_manager()
        return chromadb_manager.get_collection_info(case_name)
        
    except Exception as e:
        logger.error(f"Error getting case vector info: {str(e)}")
        return {
            "exists": False,
            "error": str(e)
        }

def delete_case_vectors(case_name: str) -> Dict[str, Any]:
    """
    Delete vector storage for a case
    
    Args:
        case_name: Name of the legal case
        
    Returns:
        Dictionary with deletion results
    """
    try:
        chromadb_manager = get_chromadb_manager()
        return chromadb_manager.delete_collection(case_name)
        
    except Exception as e:
        logger.error(f"Error deleting case vectors: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }

def _update_case_metadata_vectors(case_name: str, chunk_count: int):
    """
    Update case metadata with vector storage information
    
    Args:
        case_name: Name of the legal case
        chunk_count: Number of chunks stored
    """
    try:
        sanitized_name = _sanitize_case_name(case_name)
        case_dir = get_case_directory(sanitized_name)
        metadata_path = os.path.join(case_dir, "case_metadata.json")
        
        if os.path.exists(metadata_path):
            import json
            
            # Read existing metadata
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            # Update vector storage info
            if "vector_storage" not in metadata:
                metadata["vector_storage"] = {}
            
            metadata["vector_storage"]["total_chunks"] = metadata["vector_storage"].get("total_chunks", 0) + chunk_count
            metadata["vector_storage"]["last_update"] = datetime.now().isoformat()
            metadata["document_count"] = metadata.get("document_count", 0) + 1
            
            # Write updated metadata
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
                
    except Exception as e:
        logger.error(f"Error updating case metadata: {str(e)}")

# Complete document ingestion pipeline function
def ingest_complete_document(case_name: str, pdf_path: str, stage: str, sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Complete document ingestion pipeline: Raw storage + Vector processing + ChromaDB storage
    
    Args:
        case_name: Name of the legal case
        pdf_path: Path to the PDF file
        stage: Legal stage tag
        sub_stage: Optional sub-stage tag
        
    Returns:
        Dictionary with complete ingestion results
    """
    ingestion_results = {
        "success": False,
        "case_name": case_name,
        "document": os.path.basename(pdf_path),
        "stage": stage,
        "sub_stage": sub_stage,
        "processing_steps": {},
        "errors": []
    }
    
    try:
        # Step 1: Store raw document (Level 1)
        logger.info(f"Step 1: Storing raw document for case {case_name}")
        raw_result = store_raw_document(case_name, pdf_path, stage, sub_stage)
        ingestion_results["processing_steps"]["raw_storage"] = raw_result
        
        if not raw_result["success"]:
            ingestion_results["errors"].append(f"Raw storage failed: {raw_result['error']}")
            return ingestion_results
        
        # Step 2: Process document for vectors (Level 3 preparation)
        logger.info(f"Step 2: Processing document for vectorization")
        vector_prep_result = process_document_to_vectors(case_name, pdf_path, stage, sub_stage)
        ingestion_results["processing_steps"]["vector_preparation"] = vector_prep_result
        
        if not vector_prep_result["success"]:
            ingestion_results["errors"].append(f"Vector preparation failed: {vector_prep_result['error']}")
            return ingestion_results
        
        # Step 3: Generate embeddings with AI fallback
        logger.info(f"Step 3: Generating embeddings with AI services")
        embedding_result = generate_document_embeddings(vector_prep_result["chunks"])
        ingestion_results["processing_steps"]["embedding_generation"] = embedding_result
        
        if not embedding_result["success"]:
            ingestion_results["errors"].append(f"Embedding generation failed: {embedding_result['error']}")
            return ingestion_results
        
        # Step 4: Store vectors in ChromaDB (Level 3)
        logger.info(f"Step 4: Storing vectors in ChromaDB")
        storage_result = store_document_vectors(case_name, embedding_result["embedded_chunks"])
        ingestion_results["processing_steps"]["vector_storage"] = storage_result
        
        if not storage_result["success"]:
            ingestion_results["errors"].append(f"Vector storage failed: {storage_result['error']}")
            return ingestion_results
        
        # Success - compile final results
        ingestion_results["success"] = True
        ingestion_results["summary"] = {
            "raw_document_stored": True,
            "chunks_created": len(vector_prep_result["chunks"]),
            "embeddings_generated": len(embedding_result["embedded_chunks"]),
            "vectors_stored": storage_result["chunks_stored"],
            "ai_service_used": embedding_result["ai_service_used"],
            "processing_time": datetime.now().isoformat()
        }
        
        logger.info(f"Successfully completed full document ingestion for {case_name}: {os.path.basename(pdf_path)}")
        
        return ingestion_results
        
    except Exception as e:
        logger.error(f"Error in complete document ingestion: {str(e)}")
        ingestion_results["errors"].append(f"Pipeline error: {str(e)}")
        return ingestion_results