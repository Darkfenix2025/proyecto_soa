# backend/modules/file_reader.py
import os
import re
from typing import Tuple, Optional, Dict, Any
import chardet
import asyncio
from .document_interfaces import IFileReader
from .config import config

class SelectiveFileReader(IFileReader):
    """
    Efficient file reader that can read specific sections of large files
    without loading the entire content into memory.
    """
    
    def __init__(self):
        self.supported_encodings = config.processing_config.supported_encodings
        self.max_section_size = 10 * 1024 * 1024  # 10MB max per section
        self.boundary_buffer = 512  # Buffer for word boundary handling
    
    async def leer_seccion(self, ruta_archivo: str, inicio: int, fin: int) -> str:
        """
        Reads a specific section of a file efficiently.
        
        Args:
            ruta_archivo: Path to the file
            inicio: Starting byte position
            fin: Ending byte position
            
        Returns:
            Content of the specified section
        """
        if not os.path.exists(ruta_archivo):
            raise FileNotFoundError(f"File not found: {ruta_archivo}")
        
        if inicio < 0 or fin < inicio:
            raise ValueError(f"Invalid byte range: {inicio}-{fin}")
        
        section_size = fin - inicio
        if section_size > self.max_section_size:
            raise ValueError(f"Section too large: {section_size} bytes > {self.max_section_size}")
        
        # Detect encoding
        is_valid, encoding = self.validar_codificacion(ruta_archivo)
        if not is_valid:
            raise ValueError(f"Cannot determine file encoding: {encoding}")
        
        print(f"INFO: [FileReader] Reading section {inicio}-{fin} from {os.path.basename(ruta_archivo)}")
        
        try:
            with open(ruta_archivo, 'r', encoding=encoding, errors='ignore') as f:
                # Seek to start position
                f.seek(inicio)
                
                # Read the requested section
                content = f.read(section_size)
                
                # Handle word boundaries to avoid cutting words in half
                content = await self._ajustar_limites_palabras(
                    f, content, inicio, fin, encoding
                )
                
                print(f"INFO: [FileReader] Successfully read {len(content)} characters")
                return content
                
        except UnicodeDecodeError as e:
            # Try with different encoding
            print(f"WARNING: [FileReader] Unicode error with {encoding}, trying fallback")
            return await self._leer_con_encoding_fallback(ruta_archivo, inicio, fin)
        
        except Exception as e:
            raise RuntimeError(f"Error reading file section: {str(e)}")
    
    def validar_codificacion(self, ruta_archivo: str) -> Tuple[bool, str]:
        """
        Validates and detects file encoding.
        
        Args:
            ruta_archivo: Path to the file
            
        Returns:
            Tuple of (is_valid, encoding_detected)
        """
        try:
            # Read sample for encoding detection
            with open(ruta_archivo, 'rb') as f:
                sample = f.read(8192)  # Read first 8KB
                
                if not sample:
                    return False, "Empty file"
                
                # Use chardet for detection
                result = chardet.detect(sample)
                
                if result['confidence'] > 0.8:
                    detected_encoding = result['encoding']
                    
                    # Verify the detected encoding works
                    try:
                        sample.decode(detected_encoding)
                        return True, detected_encoding
                    except UnicodeDecodeError:
                        pass
                
                # Try supported encodings
                for encoding in self.supported_encodings:
                    try:
                        sample.decode(encoding)
                        return True, encoding
                    except UnicodeDecodeError:
                        continue
                
                return False, "No compatible encoding found"
                
        except Exception as e:
            return False, f"Error detecting encoding: {str(e)}"
    
    async def _ajustar_limites_palabras(self, file_handle, content: str, 
                                      inicio: int, fin: int, encoding: str) -> str:
        """
        Adjusts section boundaries to avoid cutting words in half.
        """
        if not content:
            return content
        
        adjusted_content = content
        
        # Check if we need to extend the beginning to complete a word
        if inicio > 0 and not content[0].isspace():
            # Read some characters before the start to find word boundary
            file_handle.seek(max(0, inicio - self.boundary_buffer))
            prefix = file_handle.read(self.boundary_buffer)
            
            # Find the last word boundary before our start position
            word_boundary_match = re.search(r'\s+(?=\S)', prefix[::-1])
            if word_boundary_match:
                # Add the partial word at the beginning
                word_start = len(prefix) - word_boundary_match.start()
                partial_word = prefix[word_start:]
                adjusted_content = partial_word + content
        
        # Check if we need to extend the end to complete a word
        if not content[-1].isspace():
            current_pos = file_handle.tell()
            file_handle.seek(fin)
            suffix = file_handle.read(self.boundary_buffer)
            
            if suffix:
                # Find the first word boundary after our end position
                word_boundary_match = re.search(r'\s', suffix)
                if word_boundary_match:
                    # Add the partial word at the end
                    word_end = word_boundary_match.start()
                    partial_word = suffix[:word_end]
                    adjusted_content = adjusted_content + partial_word
            
            # Restore file position
            file_handle.seek(current_pos)
        
        return adjusted_content
    
    async def _leer_con_encoding_fallback(self, ruta_archivo: str, 
                                        inicio: int, fin: int) -> str:
        """
        Attempts to read file section with fallback encodings.
        """
        section_size = fin - inicio
        
        for encoding in self.supported_encodings:
            try:
                print(f"INFO: [FileReader] Trying fallback encoding: {encoding}")
                
                with open(ruta_archivo, 'r', encoding=encoding, errors='replace') as f:
                    f.seek(inicio)
                    content = f.read(section_size)
                    
                    # Basic validation - check if content looks reasonable
                    if self._validar_contenido_leido(content):
                        print(f"INFO: [FileReader] Successfully read with {encoding}")
                        return content
                        
            except Exception as e:
                print(f"WARNING: [FileReader] Failed with {encoding}: {str(e)}")
                continue
        
        # Last resort - read as binary and decode with errors='replace'
        print("WARNING: [FileReader] Using binary fallback with error replacement")
        
        with open(ruta_archivo, 'rb') as f:
            f.seek(inicio)
            binary_content = f.read(section_size)
            return binary_content.decode('utf-8', errors='replace')
    
    def _validar_contenido_leido(self, content: str) -> bool:
        """
        Validates that the read content looks reasonable.
        """
        if not content or len(content.strip()) == 0:
            return False
        
        # Check for excessive replacement characters (indicates encoding issues)
        replacement_ratio = content.count('�') / len(content)
        if replacement_ratio > 0.1:  # More than 10% replacement characters
            return False
        
        # Check for reasonable text patterns (letters, spaces, punctuation)
        text_chars = sum(1 for c in content if c.isalnum() or c.isspace() or c in '.,;:!?()-"\'')
        text_ratio = text_chars / len(content)
        
        return text_ratio > 0.8  # At least 80% should be reasonable text characters
    
    async def leer_multiples_secciones(self, ruta_archivo: str, 
                                     secciones: list[Tuple[int, int]]) -> Dict[str, str]:
        """
        Reads multiple sections from a file efficiently.
        
        Args:
            ruta_archivo: Path to the file
            secciones: List of (inicio, fin) byte ranges
            
        Returns:
            Dictionary mapping section indices to content
        """
        if not secciones:
            return {}
        
        # Sort sections by start position for efficient reading
        sorted_sections = sorted(enumerate(secciones), key=lambda x: x[1][0])
        
        results = {}
        
        # Detect encoding once
        is_valid, encoding = self.validar_codificacion(ruta_archivo)
        if not is_valid:
            raise ValueError(f"Cannot determine file encoding: {encoding}")
        
        print(f"INFO: [FileReader] Reading {len(secciones)} sections from {os.path.basename(ruta_archivo)}")
        
        with open(ruta_archivo, 'r', encoding=encoding, errors='ignore') as f:
            for original_index, (inicio, fin) in sorted_sections:
                try:
                    f.seek(inicio)
                    section_size = fin - inicio
                    content = f.read(section_size)
                    
                    # Apply word boundary adjustment
                    content = await self._ajustar_limites_palabras(
                        f, content, inicio, fin, encoding
                    )
                    
                    results[str(original_index)] = content
                    
                except Exception as e:
                    print(f"WARNING: [FileReader] Error reading section {original_index}: {str(e)}")
                    results[str(original_index)] = ""
        
        print(f"INFO: [FileReader] Successfully read {len(results)} sections")
        return results
    
    def obtener_info_archivo(self, ruta_archivo: str) -> Dict[str, Any]:
        """
        Gets comprehensive information about a file.
        
        Args:
            ruta_archivo: Path to the file
            
        Returns:
            Dictionary with file information
        """
        if not os.path.exists(ruta_archivo):
            return {"error": "File not found"}
        
        try:
            stat = os.stat(ruta_archivo)
            is_valid, encoding = self.validar_codificacion(ruta_archivo)
            
            # Count lines efficiently
            line_count = 0
            with open(ruta_archivo, 'r', encoding=encoding if is_valid else 'utf-8', 
                     errors='ignore') as f:
                for _ in f:
                    line_count += 1
            
            return {
                "ruta": ruta_archivo,
                "nombre": os.path.basename(ruta_archivo),
                "tamaño_bytes": stat.st_size,
                "tamaño_mb": round(stat.st_size / (1024 * 1024), 2),
                "modificado": stat.st_mtime,
                "encoding": encoding if is_valid else "unknown",
                "encoding_valid": is_valid,
                "lineas": line_count,
                "extension": os.path.splitext(ruta_archivo)[1].lower()
            }
            
        except Exception as e:
            return {"error": f"Error getting file info: {str(e)}"}