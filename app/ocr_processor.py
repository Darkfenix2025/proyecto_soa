"""
OCR Processing module for Legal Case Management System
Handles text extraction from scanned PDFs and images using Tesseract OCR
"""

import os
import io
import logging
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import tempfile
from datetime import datetime

# OCR and image processing imports
try:
    import pytesseract
    import pdf2image
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError as e:
    OCR_AVAILABLE = False
    OCR_IMPORT_ERROR = str(e)

# PDF processing
import fitz  # PyMuPDF

# Configure logging
logger = logging.getLogger(__name__)

class OCRProcessor:
    """Handles OCR processing for scanned documents"""
    
    def __init__(self):
        self.ocr_available = OCR_AVAILABLE
        self.tesseract_path = self._find_tesseract_path()
        self.poppler_path = self._find_poppler_path()
        
        if self.ocr_available and self.tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_path
            logger.info(f"OCR initialized with Tesseract at: {self.tesseract_path}")
        else:
            logger.warning("OCR not available - install Tesseract OCR for scanned document support")
    
    def _find_tesseract_path(self) -> Optional[str]:
        """Find Tesseract executable path"""
        
        # Common Windows paths
        windows_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Users\{}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe".format(os.getenv('USERNAME', '')),
            r"C:\tesseract\tesseract.exe"
        ]
        
        # Check if tesseract is in PATH
        try:
            import shutil
            tesseract_path = shutil.which("tesseract")
            if tesseract_path:
                return tesseract_path
        except:
            pass
        
        # Check common Windows installation paths
        for path in windows_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def _find_poppler_path(self) -> Optional[str]:
        """Find Poppler utilities path (for pdf2image)"""
        
        # Common Windows paths for poppler
        windows_paths = [
            r"C:\Program Files\poppler\bin",
            r"C:\Program Files (x86)\poppler\bin",
            r"C:\poppler\bin",
            r"C:\tools\poppler\bin"
        ]
        
        for path in windows_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def is_pdf_scanned(self, pdf_path: str) -> bool:
        """
        Determine if a PDF is scanned (image-based) or has selectable text
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            True if PDF appears to be scanned, False if it has selectable text
        """
        try:
            doc = fitz.open(pdf_path)
            
            # Check first few pages for text content
            pages_to_check = min(3, len(doc))
            total_text_length = 0
            
            for page_num in range(pages_to_check):
                page = doc[page_num]
                text = page.get_text().strip()
                total_text_length += len(text)
            
            doc.close()
            
            # If very little text found, likely scanned
            # Threshold: less than 100 characters per page on average
            avg_text_per_page = total_text_length / pages_to_check if pages_to_check > 0 else 0
            
            is_scanned = avg_text_per_page < 100
            
            logger.info(f"PDF analysis: {avg_text_per_page:.1f} chars/page, scanned: {is_scanned}")
            
            return is_scanned
            
        except Exception as e:
            logger.error(f"Error analyzing PDF: {str(e)}")
            # If we can't analyze, assume it might be scanned
            return True
    
    def extract_text_with_ocr(self, pdf_path: str, language: str = 'spa+eng') -> Dict[str, Any]:
        """
        Extract text from scanned PDF using OCR
        
        Args:
            pdf_path: Path to the PDF file
            language: OCR language (default: Spanish + English)
            
        Returns:
            Dictionary with extracted text and metadata
        """
        if not self.ocr_available:
            return {
                "success": False,
                "error": f"OCR not available: {OCR_IMPORT_ERROR}",
                "text": "",
                "pages": [],
                "method": "ocr_unavailable"
            }
        
        if not self.tesseract_path:
            return {
                "success": False,
                "error": "Tesseract OCR not found. Please install Tesseract OCR.",
                "text": "",
                "pages": [],
                "method": "tesseract_not_found"
            }
        
        try:
            logger.info(f"Starting OCR processing for: {pdf_path}")
            
            # Convert PDF to images
            images = self._pdf_to_images(pdf_path)
            
            if not images:
                return {
                    "success": False,
                    "error": "Could not convert PDF to images",
                    "text": "",
                    "pages": [],
                    "method": "pdf_conversion_failed"
                }
            
            # Process each page with OCR
            pages_data = []
            full_text = ""
            
            for page_num, image in enumerate(images, 1):
                try:
                    # Perform OCR on the image
                    page_text = pytesseract.image_to_string(
                        image, 
                        lang=language,
                        config='--psm 1 --oem 3'  # Page segmentation and OCR engine modes
                    )
                    
                    # Clean up the text
                    page_text = self._clean_ocr_text(page_text)
                    
                    pages_data.append({
                        "page_number": page_num,
                        "text": page_text,
                        "char_count": len(page_text),
                        "confidence": self._estimate_ocr_confidence(page_text)
                    })
                    
                    full_text += f"\n--- Página {page_num} ---\n{page_text}\n"
                    
                    logger.info(f"OCR completed for page {page_num}: {len(page_text)} characters")
                    
                except Exception as e:
                    logger.error(f"OCR failed for page {page_num}: {str(e)}")
                    pages_data.append({
                        "page_number": page_num,
                        "text": "",
                        "char_count": 0,
                        "confidence": 0.0,
                        "error": str(e)
                    })
            
            # Calculate overall statistics
            total_chars = sum(page.get("char_count", 0) for page in pages_data)
            avg_confidence = sum(page.get("confidence", 0) for page in pages_data) / len(pages_data) if pages_data else 0
            
            result = {
                "success": True,
                "text": full_text.strip(),
                "pages": pages_data,
                "method": "tesseract_ocr",
                "language": language,
                "statistics": {
                    "total_pages": len(pages_data),
                    "total_characters": total_chars,
                    "average_confidence": avg_confidence,
                    "processing_time": datetime.now().isoformat()
                }
            }
            
            logger.info(f"OCR processing completed: {total_chars} characters from {len(pages_data)} pages")
            
            return result
            
        except Exception as e:
            logger.error(f"OCR processing failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "text": "",
                "pages": [],
                "method": "ocr_error"
            }
    
    def _pdf_to_images(self, pdf_path: str) -> List[Image.Image]:
        """Convert PDF pages to PIL Images"""
        
        try:
            # Use pdf2image to convert PDF to images
            if self.poppler_path:
                images = pdf2image.convert_from_path(
                    pdf_path,
                    dpi=300,  # High DPI for better OCR accuracy
                    poppler_path=self.poppler_path
                )
            else:
                # Try without specifying poppler path (if it's in PATH)
                images = pdf2image.convert_from_path(
                    pdf_path,
                    dpi=300
                )
            
            logger.info(f"Converted PDF to {len(images)} images")
            return images
            
        except Exception as e:
            logger.error(f"PDF to image conversion failed: {str(e)}")
            
            # Fallback: try to extract images from PDF using PyMuPDF
            try:
                return self._extract_images_with_pymupdf(pdf_path)
            except Exception as fallback_error:
                logger.error(f"Fallback image extraction failed: {str(fallback_error)}")
                return []
    
    def _extract_images_with_pymupdf(self, pdf_path: str) -> List[Image.Image]:
        """Fallback method to extract images using PyMuPDF"""
        
        images = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Render page as image
                mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better quality
                pix = page.get_pixmap(matrix=mat)
                
                # Convert to PIL Image
                img_data = pix.tobytes("ppm")
                img = Image.open(io.BytesIO(img_data))
                images.append(img)
            
            doc.close()
            
            logger.info(f"Extracted {len(images)} images using PyMuPDF fallback")
            return images
            
        except Exception as e:
            logger.error(f"PyMuPDF image extraction failed: {str(e)}")
            return []
    
    def _clean_ocr_text(self, text: str) -> str:
        """Clean and normalize OCR text output"""
        
        if not text:
            return ""
        
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:  # Skip empty lines
                cleaned_lines.append(line)
        
        # Join lines with single newlines
        cleaned_text = '\n'.join(cleaned_lines)
        
        # Remove multiple consecutive newlines
        import re
        cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)
        
        return cleaned_text
    
    def _estimate_ocr_confidence(self, text: str) -> float:
        """Estimate OCR confidence based on text characteristics"""
        
        if not text:
            return 0.0
        
        # Simple heuristic based on text characteristics
        confidence = 1.0
        
        # Penalize for too many special characters
        special_char_ratio = sum(1 for c in text if not c.isalnum() and not c.isspace()) / len(text)
        if special_char_ratio > 0.3:
            confidence -= 0.3
        
        # Penalize for very short words (likely OCR errors)
        words = text.split()
        if words:
            avg_word_length = sum(len(word) for word in words) / len(words)
            if avg_word_length < 3:
                confidence -= 0.2
        
        # Penalize for excessive uppercase (OCR often mistakes case)
        upper_ratio = sum(1 for c in text if c.isupper()) / len(text) if text else 0
        if upper_ratio > 0.7:
            confidence -= 0.2
        
        return max(0.0, min(1.0, confidence))
    
    def extract_text_hybrid(self, pdf_path: str) -> Dict[str, Any]:
        """
        Hybrid text extraction: try regular PDF text first, then OCR if needed
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            # First, try regular PDF text extraction
            doc = fitz.open(pdf_path)
            
            regular_text = ""
            pages_data = []
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                page_text = page.get_text().strip()
                
                pages_data.append({
                    "page_number": page_num + 1,
                    "text": page_text,
                    "char_count": len(page_text),
                    "method": "regular_extraction"
                })
                
                regular_text += f"\n--- Página {page_num + 1} ---\n{page_text}\n"
            
            doc.close()
            
            # Check if we got sufficient text
            total_chars = sum(page["char_count"] for page in pages_data)
            avg_chars_per_page = total_chars / len(pages_data) if pages_data else 0
            
            # If we have good text extraction, use it
            if avg_chars_per_page > 100:
                logger.info(f"Using regular PDF text extraction: {total_chars} characters")
                return {
                    "success": True,
                    "text": regular_text.strip(),
                    "pages": pages_data,
                    "method": "regular_pdf_extraction",
                    "statistics": {
                        "total_pages": len(pages_data),
                        "total_characters": total_chars,
                        "average_chars_per_page": avg_chars_per_page
                    }
                }
            
            # If text extraction yielded little content, try OCR
            logger.info(f"Regular extraction yielded little text ({avg_chars_per_page:.1f} chars/page), trying OCR")
            
            ocr_result = self.extract_text_with_ocr(pdf_path)
            
            # If OCR was successful and yielded more text, use it
            if ocr_result["success"]:
                ocr_chars = ocr_result["statistics"]["total_characters"]
                if ocr_chars > total_chars * 2:  # OCR yielded significantly more text
                    logger.info(f"OCR yielded more text ({ocr_chars} vs {total_chars}), using OCR result")
                    return ocr_result
            
            # If OCR failed or didn't yield better results, return regular extraction
            logger.info("Using regular PDF extraction as fallback")
            return {
                "success": True,
                "text": regular_text.strip(),
                "pages": pages_data,
                "method": "regular_pdf_extraction_fallback",
                "ocr_attempted": True,
                "ocr_result": ocr_result if not ocr_result["success"] else "ocr_yielded_less_text",
                "statistics": {
                    "total_pages": len(pages_data),
                    "total_characters": total_chars,
                    "average_chars_per_page": avg_chars_per_page
                }
            }
            
        except Exception as e:
            logger.error(f"Hybrid text extraction failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "text": "",
                "pages": [],
                "method": "hybrid_extraction_error"
            }
    
    def get_ocr_status(self) -> Dict[str, Any]:
        """Get OCR system status and capabilities"""
        
        status = {
            "ocr_available": self.ocr_available,
            "tesseract_path": self.tesseract_path,
            "poppler_path": self.poppler_path,
            "capabilities": []
        }
        
        if not self.ocr_available:
            status["error"] = OCR_IMPORT_ERROR
            status["recommendations"] = [
                "Install pytesseract: pip install pytesseract",
                "Install Pillow: pip install Pillow", 
                "Install pdf2image: pip install pdf2image"
            ]
        elif not self.tesseract_path:
            status["error"] = "Tesseract OCR executable not found"
            status["recommendations"] = [
                "Download Tesseract OCR from: https://github.com/UB-Mannheim/tesseract/wiki",
                "Install Tesseract OCR and ensure it's in PATH",
                "Or install to a standard location like C:\\Program Files\\Tesseract-OCR\\"
            ]
        else:
            status["capabilities"] = [
                "Text extraction from scanned PDFs",
                "Multi-language OCR support",
                "Hybrid extraction (regular + OCR)",
                "OCR confidence estimation"
            ]
            
            # Try to get Tesseract version
            try:
                version = pytesseract.get_tesseract_version()
                status["tesseract_version"] = str(version)
            except:
                status["tesseract_version"] = "unknown"
        
        return status

# Global OCR processor instance
_ocr_processor = None

def get_ocr_processor() -> OCRProcessor:
    """Get or create global OCR processor instance"""
    
    global _ocr_processor
    
    if _ocr_processor is None:
        _ocr_processor = OCRProcessor()
    
    return _ocr_processor

# Convenience functions
def extract_text_from_pdf_with_ocr(pdf_path: str, use_hybrid: bool = True) -> Dict[str, Any]:
    """
    Extract text from PDF with OCR support
    
    Args:
        pdf_path: Path to PDF file
        use_hybrid: Whether to use hybrid extraction (regular + OCR)
        
    Returns:
        Dictionary with extraction results
    """
    processor = get_ocr_processor()
    
    if use_hybrid:
        return processor.extract_text_hybrid(pdf_path)
    else:
        return processor.extract_text_with_ocr(pdf_path)

def check_ocr_availability() -> Dict[str, Any]:
    """Check OCR system availability and status"""
    
    processor = get_ocr_processor()
    return processor.get_ocr_status()

# Export main functions
__all__ = [
    "OCRProcessor",
    "get_ocr_processor",
    "extract_text_from_pdf_with_ocr",
    "check_ocr_availability"
]