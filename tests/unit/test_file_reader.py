# tests/unit/test_file_reader.py
import pytest
import tempfile
import os
from backend.modules.file_reader import SelectiveFileReader

class TestSelectiveFileReader:
    """Test suite for SelectiveFileReader."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.reader = SelectiveFileReader()
    
    def test_validar_codificacion_utf8(self):
        """Test encoding validation for UTF-8 file."""
        content = "Contenido con acentos: ñáéíóú"
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.txt', delete=False) as f:
            f.write(content)
            temp_path = f.name
        
        try:
            is_valid, encoding = self.reader.validar_codificacion(temp_path)
            assert is_valid
            assert encoding.lower() in ['utf-8', 'utf8']
        finally:
            os.unlink(temp_path)
    
    def test_validar_codificacion_empty_file(self):
        """Test encoding validation for empty file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_path = f.name
        
        try:
            is_valid, error = self.reader.validar_codificacion(temp_path)
            assert not is_valid
            assert "Empty file" in error
        finally:
            os.unlink(temp_path)
    
    def test_validar_codificacion_nonexistent_file(self):
        """Test encoding validation for non-existent file."""
        is_valid, error = self.reader.validar_codificacion("nonexistent.txt")
        assert not is_valid
        assert "Error detecting encoding" in error
    
    @pytest.mark.asyncio
    async def test_leer_seccion_basic(self):
        """Test basic section reading."""
        content = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Read middle section
            result = await self.reader.leer_seccion(temp_path, 10, 20)
            assert "ABCDEFGHIJ" in result  # Should contain this substring
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.asyncio
    async def test_leer_seccion_file_not_found(self):
        """Test section reading with non-existent file."""
        with pytest.raises(FileNotFoundError):
            await self.reader.leer_seccion("nonexistent.txt", 0, 10)
    
    @pytest.mark.asyncio
    async def test_leer_seccion_invalid_range(self):
        """Test section reading with invalid byte range."""
        content = "Test content"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Test negative start
            with pytest.raises(ValueError, match="Invalid byte range"):
                await self.reader.leer_seccion(temp_path, -1, 10)
            
            # Test end before start
            with pytest.raises(ValueError, match="Invalid byte range"):
                await self.reader.leer_seccion(temp_path, 10, 5)
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.asyncio
    async def test_leer_seccion_too_large(self):
        """Test section reading with section too large."""
        content = "Test content"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Try to read section larger than max allowed
            large_size = self.reader.max_section_size + 1
            with pytest.raises(ValueError, match="Section too large"):
                await self.reader.leer_seccion(temp_path, 0, large_size)
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.asyncio
    async def test_leer_seccion_word_boundaries(self):
        """Test section reading with word boundary adjustment."""
        content = "palabra1 palabra2 palabra3 palabra4 palabra5"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Read section that would cut through a word
            result = await self.reader.leer_seccion(temp_path, 5, 15)
            
            # Should not start or end in the middle of a word
            assert not result.startswith("abra")  # Partial word
            assert result.strip()  # Should have content
        finally:
            os.unlink(temp_path)
    
    def test_validar_contenido_leido_valid(self):
        """Test content validation with valid text."""
        valid_content = "Este es un texto válido con acentos ñáéíóú."
        assert self.reader._validar_contenido_leido(valid_content)
    
    def test_validar_contenido_leido_empty(self):
        """Test content validation with empty content."""
        assert not self.reader._validar_contenido_leido("")
        assert not self.reader._validar_contenido_leido("   ")
    
    def test_validar_contenido_leido_too_many_replacements(self):
        """Test content validation with too many replacement characters."""
        invalid_content = "Text with many � replacement � characters �"
        assert not self.reader._validar_contenido_leido(invalid_content)
    
    def test_validar_contenido_leido_non_text(self):
        """Test content validation with non-text content."""
        binary_content = "\x00\x01\x02\x03\x04\x05"
        assert not self.reader._validar_contenido_leido(binary_content)
    
    @pytest.mark.asyncio
    async def test_leer_multiples_secciones(self):
        """Test reading multiple sections efficiently."""
        content = "Section1 Section2 Section3 Section4 Section5"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # Define multiple sections
            secciones = [
                (0, 8),    # "Section1"
                (9, 17),   # "Section2"
                (27, 35)   # "Section4"
            ]
            
            results = await self.reader.leer_multiples_secciones(temp_path, secciones)
            
            assert len(results) == 3
            assert "0" in results  # First section
            assert "1" in results  # Second section
            assert "2" in results  # Third section
            
            # Check content
            assert "Section1" in results["0"]
            assert "Section2" in results["1"]
            assert "Section4" in results["2"]
        finally:
            os.unlink(temp_path)
    
    @pytest.mark.asyncio
    async def test_leer_multiples_secciones_empty_list(self):
        """Test reading multiple sections with empty list."""
        content = "Test content"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            results = await self.reader.leer_multiples_secciones(temp_path, [])
            assert results == {}
        finally:
            os.unlink(temp_path)
    
    def test_obtener_info_archivo_valid(self):
        """Test getting file information for valid file."""
        content = "Line 1\nLine 2\nLine 3"
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name
        
        try:
            info = self.reader.obtener_info_archivo(temp_path)
            
            assert "error" not in info
            assert info["nombre"] == os.path.basename(temp_path)
            assert info["tamaño_bytes"] > 0
            assert info["tamaño_mb"] > 0
            assert info["encoding_valid"]
            assert info["lineas"] == 3
            assert info["extension"] == ".txt"
        finally:
            os.unlink(temp_path)
    
    def test_obtener_info_archivo_nonexistent(self):
        """Test getting file information for non-existent file."""
        info = self.reader.obtener_info_archivo("nonexistent.txt")
        assert "error" in info
        assert "File not found" in info["error"]
    
    @pytest.mark.asyncio
    async def test_leer_con_encoding_fallback(self):
        """Test reading with encoding fallback."""
        # Create file with latin-1 encoding
        content = "Contenido con ñ y acentos"
        with tempfile.NamedTemporaryFile(mode='w', encoding='latin-1', suffix='.txt', delete=False) as f:
            f.write(content)
            temp_path = f.name
        
        try:
            # This should work with fallback encoding
            result = await self.reader._leer_con_encoding_fallback(temp_path, 0, len(content.encode('latin-1')))
            assert len(result) > 0
            assert "Contenido" in result
        finally:
            os.unlink(temp_path)

if __name__ == "__main__":
    pytest.main([__file__])