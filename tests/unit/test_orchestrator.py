# tests/unit/test_orchestrator.py
import pytest
import tempfile
import os
from unittest.mock import patch, MagicMock, AsyncMock
from backend.modules.orchestrator import MasterOrchestrator
from backend.modules.document_interfaces import EtapaProcesal, SeccionDocumento, MapaDocumento

class TestMasterOrchestrator:
    """Test suite for MasterOrchestrator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.orchestrator = MasterOrchestrator("Ollama")
    
    def test_init(self):
        """Test orchestrator initialization."""
        assert self.orchestrator.proveedor_ia == "Ollama"
        assert self.orchestrator.pre_processor is not None
        assert self.orchestrator.file_reader is not None
        assert len(self.orchestrator.stage_handlers) >= 3  # demanda, contestacion, replica
    
    def test_get_supported_stages(self):
        """Test getting supported stages."""
        stages = self.orchestrator.get_supported_stages()
        assert "demanda" in stages
        assert "contestacion" in stages
        assert "replica" in stages
        assert isinstance(stages, list)
    
    def test_get_orchestrator_stats(self):
        """Test getting orchestrator statistics."""
        stats = self.orchestrator.get_orchestrator_stats()
        
        assert "provider" in stats
        assert "supported_stages" in stats
        assert "total_handlers" in stats
        assert "pre_processor" in stats
        assert "file_reader" in stats
        assert "config" in stats
        
        assert stats["provider"] == "Ollama"
        assert stats["total_handlers"] >= 3
    
    @pytest.mark.asyncio
    async def test_obtener_estado_procesamiento(self):
        """Test getting processing status."""
        # This will return None for non-existent job
        status = await self.orchestrator.obtener_estado_procesamiento("fake-job-id")
        assert status is None
    
    @pytest.mark.asyncio
    @patch('backend.modules.orchestrator.job_manager')
    @patch('backend.modules.orchestrator.preprocesar_y_resumir')
    @patch('backend.modules.orchestrator.analizar_demanda')
    async def test_procesar_demanda_success(self, mock_analizar, mock_preprocesar, mock_job_manager):
        """Test successful demanda processing."""
        # Mock the preprocessing and analysis functions
        mock_preprocesar.return_value = {"resumen": "test summary"}
        mock_analizar.return_value = {"analisis": "test analysis"}
        
        # Create a mock section
        seccion = SeccionDocumento(
            etapa=EtapaProcesal.DEMANDA,
            inicio_byte=0,
            fin_byte=100,
            confianza=0.8
        )
        
        contenido = "INICIA DEMANDA LABORAL\nEl actor solicita..."
        
        resultado = await self.orchestrator._procesar_demanda(contenido, seccion)
        
        assert "error" not in resultado
        assert resultado["stage"] == "demanda"
        assert "preprocessing" in resultado
        assert "analysis" in resultado
        assert "content_stats" in resultado
        assert resultado["content_stats"]["confidence"] == 0.8
    
    @pytest.mark.asyncio
    @patch('backend.modules.orchestrator.preprocesar_y_resumir')
    async def test_procesar_demanda_preprocessing_error(self, mock_preprocesar):
        """Test demanda processing with preprocessing error."""
        mock_preprocesar.return_value = {"error": "Preprocessing failed"}
        
        seccion = SeccionDocumento(
            etapa=EtapaProcesal.DEMANDA,
            inicio_byte=0,
            fin_byte=100,
            confianza=0.8
        )
        
        contenido = "INICIA DEMANDA LABORAL\nEl actor solicita..."
        
        resultado = await self.orchestrator._procesar_demanda(contenido, seccion)
        
        assert "error" in resultado
        assert "Preprocessing failed" in resultado["error"]
    
    @pytest.mark.asyncio
    @patch('backend.modules.orchestrator.preprocesar_y_resumir')
    @patch('backend.modules.orchestrator.analizar_demanda')
    async def test_procesar_demanda_analysis_error(self, mock_analizar, mock_preprocesar):
        """Test demanda processing with analysis error."""
        mock_preprocesar.return_value = {"resumen": "test summary"}
        mock_analizar.return_value = {"error": "Analysis failed"}
        
        seccion = SeccionDocumento(
            etapa=EtapaProcesal.DEMANDA,
            inicio_byte=0,
            fin_byte=100,
            confianza=0.8
        )
        
        contenido = "INICIA DEMANDA LABORAL\nEl actor solicita..."
        
        resultado = await self.orchestrator._procesar_demanda(contenido, seccion)
        
        assert "error" in resultado
        assert "Analysis failed" in resultado["error"]
    
    @pytest.mark.asyncio
    @patch('backend.modules.orchestrator.sintetizar_litis')
    async def test_generar_sintesis_estrategica_success(self, mock_sintetizar):
        """Test successful strategic synthesis generation."""
        mock_sintetizar.return_value = {"sintesis": "test synthesis"}
        
        resultados_etapas = {
            "demanda": {
                "analysis": {"analisis_demanda": "test"}
            },
            "contestacion": {
                "analysis": {"analisis_contestacion": "test"}
            }
        }
        
        resultado = await self.orchestrator._generar_sintesis_estrategica("job-123", resultados_etapas)
        
        assert "error" not in resultado
        assert "litis_synthesis" in resultado
        assert "synthesis_metadata" in resultado
    
    @pytest.mark.asyncio
    async def test_generar_sintesis_estrategica_insufficient_data(self):
        """Test strategic synthesis with insufficient data."""
        resultados_etapas = {
            "demanda": {
                "analysis": {"analisis_demanda": "test"}
            }
            # Missing contestacion
        }
        
        resultado = await self.orchestrator._generar_sintesis_estrategica("job-123", resultados_etapas)
        
        assert resultado["status"] == "insufficient_data"
        assert "Need at least demanda and contestacion" in resultado["message"]
    
    @pytest.mark.asyncio
    @patch('backend.modules.orchestrator.sintetizar_litis')
    async def test_generar_sintesis_estrategica_with_replica(self, mock_sintetizar):
        """Test strategic synthesis with replica included."""
        mock_sintetizar.return_value = {"sintesis": "test synthesis"}
        
        resultados_etapas = {
            "demanda": {
                "analysis": {"analisis_demanda": "test"}
            },
            "contestacion": {
                "analysis": {"analisis_contestacion": "test"}
            },
            "replica": {
                "analysis": {"analisis_replica": "test"}
            }
        }
        
        resultado = await self.orchestrator._generar_sintesis_estrategica("job-123", resultados_etapas)
        
        assert "error" not in resultado
        assert "litis_synthesis" in resultado
        
        # Verify that sintetizar_litis was called with replica
        mock_sintetizar.assert_called_once()
        args = mock_sintetizar.call_args[0]
        assert len(args) == 4  # proveedor, demanda, contestacion, replica
        assert args[3] is not None  # replica should not be None
    
    @pytest.mark.asyncio
    @patch('backend.modules.orchestrator.job_manager')
    async def test_procesar_etapas_identificadas_not_implemented(self, mock_job_manager):
        """Test processing stages with not-implemented handlers."""
        # Create a mock document map with an unimplemented stage
        mapa_documento = MapaDocumento(
            ruta_archivo="test.txt",
            tamaño_bytes=1000,
            secciones=[
                SeccionDocumento(
                    etapa=EtapaProcesal.ETAPA_PROBATORIA,  # Not implemented yet
                    inicio_byte=0,
                    fin_byte=500,
                    confianza=0.8
                )
            ],
            timestamp_mapeo="2024-01-01T00:00:00",
            confianza_global=0.8
        )
        
        # Mock file reader
        self.orchestrator.file_reader.leer_seccion = AsyncMock(
            return_value="ETAPA PROBATORIA content"
        )
        
        resultados = await self.orchestrator._procesar_etapas_identificadas("job-123", mapa_documento)
        
        assert "etapa_probatoria" in resultados
        assert resultados["etapa_probatoria"]["status"] == "not_implemented"
        assert "Handler for etapa_probatoria not yet implemented" in resultados["etapa_probatoria"]["message"]
    
    @pytest.mark.asyncio
    @patch('backend.modules.orchestrator.job_manager')
    async def test_procesar_etapas_identificadas_with_error(self, mock_job_manager):
        """Test processing stages with file reading error."""
        mapa_documento = MapaDocumento(
            ruta_archivo="test.txt",
            tamaño_bytes=1000,
            secciones=[
                SeccionDocumento(
                    etapa=EtapaProcesal.DEMANDA,
                    inicio_byte=0,
                    fin_byte=500,
                    confianza=0.8
                )
            ],
            timestamp_mapeo="2024-01-01T00:00:00",
            confianza_global=0.8
        )
        
        # Mock file reader to raise an exception
        self.orchestrator.file_reader.leer_seccion = AsyncMock(
            side_effect=Exception("File reading failed")
        )
        
        resultados = await self.orchestrator._procesar_etapas_identificadas("job-123", mapa_documento)
        
        assert "demanda" in resultados
        assert "error" in resultados["demanda"]
        assert "File reading failed" in resultados["demanda"]["error"]

if __name__ == "__main__":
    pytest.main([__file__])