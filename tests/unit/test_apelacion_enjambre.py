# tests/unit/test_apelacion_enjambre.py
import pytest
from unittest.mock import patch, MagicMock
from enjambres.apelacion_enjambre import (
    analizar_recurso_apelacion,
    analizar_etapa_apelacion,
    _identificar_componentes_apelacion,
    _analizar_contestacion_recurso,
    _extraer_argumentos_contestacion,
    _extraer_solicitud_contestacion,
    _generar_resumen_apelacion
)

class TestApelacionEnjambre:
    """Test suite for Apelacion Enjambre."""
    
    @patch('enjambres.apelacion_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.apelacion_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.apelacion_enjambre.asyncio.run')
    def test_analizar_recurso_apelacion_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful appeal analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {"agravios": ["Agravio 1", "Agravio 2"]}
        mock_asyncio.return_value = {"agravios": ["Agravio 1", "Agravio 2"]}
        
        resultado = analizar_recurso_apelacion("Ollama", "RECURSO DE APELACIÓN: Se agravia...")
        
        assert "error" not in resultado
        assert "agravios" in resultado
        assert "metadata_analisis" in resultado
        assert resultado["metadata_analisis"]["tipo_recurso"] == "apelacion"
        mock_cargar.assert_called_once()
        mock_asyncio.assert_called_once()
    
    @patch('enjambres.apelacion_enjambre.agent_invoker.cargar_prompt')
    def test_analizar_recurso_apelacion_no_prompt(self, mock_cargar):
        """Test appeal analysis with missing prompt."""
        mock_cargar.return_value = None
        
        resultado = analizar_recurso_apelacion("Ollama", "test content")
        
        assert "error" in resultado
        assert "No se pudo cargar el prompt" in resultado["error"]
    
    @patch('enjambres.apelacion_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.apelacion_enjambre.asyncio.run')
    def test_analizar_recurso_apelacion_exception(self, mock_asyncio, mock_cargar):
        """Test appeal analysis with exception."""
        mock_cargar.return_value = "test prompt"
        mock_asyncio.side_effect = Exception("Test exception")
        
        resultado = analizar_recurso_apelacion("Ollama", "test content")
        
        assert "error" in resultado
        assert "Test exception" in resultado["error"]
    
    def test_identificar_componentes_apelacion_recurso_principal(self):
        """Test identification of main appeal components."""
        texto = """
        RECURSO DE APELACIÓN
        
        EXPRESA AGRAVIOS:
        Se agravia la parte de la errónea interpretación...
        
        SOLICITA SE REVOQUE la sentencia apelada.
        """
        
        componentes = _identificar_componentes_apelacion(texto)
        
        assert "recurso_principal" in componentes
        assert "RECURSO DE APELACIÓN" in componentes["recurso_principal"]
        assert "EXPRESA AGRAVIOS" in componentes["recurso_principal"]
    
    def test_identificar_componentes_apelacion_con_adhesion(self):
        """Test identification of appeal with adhesion."""
        texto = """
        RECURSO DE APELACIÓN
        Se agravia de la sentencia...
        
        ADHESIÓN A LA APELACIÓN
        Se adhiere al recurso y amplía los agravios...
        
        CONTESTA EL RECURSO
        Solicita se confirme la sentencia...
        """
        
        componentes = _identificar_componentes_apelacion(texto)
        
        assert "recurso_principal" in componentes
        assert "adhesion" in componentes
        assert "contestacion_recurso" in componentes
        assert "ADHESIÓN A LA APELACIÓN" in componentes["adhesion"]
        assert "CONTESTA EL RECURSO" in componentes["contestacion_recurso"]
    
    def test_identificar_componentes_apelacion_empty(self):
        """Test component identification with no appeal patterns."""
        texto = "Este texto no contiene patrones de apelación reconocibles."
        
        componentes = _identificar_componentes_apelacion(texto)
        
        assert len(componentes) == 0
    
    def test_analizar_contestacion_recurso_success(self):
        """Test successful appeal response analysis."""
        texto = """
        CONTESTA EL RECURSO DE APELACIÓN
        
        SOLICITA SE CONFIRME la sentencia apelada por los siguientes fundamentos:
        
        La sentencia es correcta en todos sus términos.
        No existe agravio alguno que justifique la revocación.
        El recurso debe ser rechazado por improcedente.
        """
        
        resultado = _analizar_contestacion_recurso("Ollama", texto)
        
        assert "error" not in resultado
        assert resultado["tipo_documento"] == "contestacion_recurso"
        assert "argumentos_principales" in resultado
        assert "solicitud_principal" in resultado
        assert len(resultado["argumentos_principales"]) > 0
    
    def test_extraer_argumentos_contestacion(self):
        """Test extraction of response arguments."""
        texto = """
        SOLICITA SE CONFIRME la sentencia por ser correcta.
        LA SENTENCIA ES CORRECTA en todos sus aspectos legales.
        NO EXISTE AGRAVIO fundado en el recurso interpuesto.
        EL RECURSO DEBE SER RECHAZADO por carecer de fundamentos.
        """
        
        argumentos = _extraer_argumentos_contestacion(texto)
        
        assert len(argumentos) > 0
        assert any("CONFIRME" in arg for arg in argumentos)
        assert any("CORRECTA" in arg for arg in argumentos)
    
    def test_extraer_solicitud_contestacion(self):
        """Test extraction of main request from response."""
        texto = """
        Por todo lo expuesto,
        SOLICITA se confirme la sentencia apelada en todos sus términos.
        """
        
        solicitud = _extraer_solicitud_contestacion(texto)
        
        assert "confirme" in solicitud.lower()
        assert "sentencia" in solicitud.lower()
    
    def test_extraer_solicitud_contestacion_no_encontrada(self):
        """Test extraction when no specific request is found."""
        texto = "Texto sin solicitud específica reconocible."
        
        solicitud = _extraer_solicitud_contestacion(texto)
        
        assert "No se pudo identificar" in solicitud
    
    def test_generar_resumen_apelacion_simple(self):
        """Test generation of simple appeal summary."""
        resultado_completo = {
            "componentes_analizados": ["recurso_principal"],
            "errores": [],
            "recurso_apelacion": {
                "agravios": ["Agravio 1", "Agravio 2"],
                "fortaleza_argumentos": "alta"
            }
        }
        
        resumen = _generar_resumen_apelacion(resultado_completo)
        
        assert resumen["componentes_procesados"] == 1
        assert resumen["componentes_exitosos"] == 1
        assert resumen["componentes_con_error"] == 0
        assert resumen["tipo_apelacion"] == "simple"
        assert resumen["probabilidad_exito"] == "alta"
        assert len(resumen["agravios_principales"]) == 2
    
    def test_generar_resumen_apelacion_con_adhesion(self):
        """Test appeal summary with adhesion."""
        resultado_completo = {
            "componentes_analizados": ["recurso_principal", "adhesion"],
            "errores": [],
            "recurso_apelacion": {
                "agravios": ["Agravio 1"],
                "fortaleza_argumentos": "media"
            }
        }
        
        resumen = _generar_resumen_apelacion(resultado_completo)
        
        assert resumen["tipo_apelacion"] == "con_adhesion"
        assert resumen["probabilidad_exito"] == "media"
    
    def test_generar_resumen_apelacion_contestada(self):
        """Test appeal summary with response."""
        resultado_completo = {
            "componentes_analizados": ["recurso_principal", "contestacion_recurso"],
            "errores": [],
            "recurso_apelacion": {
                "agravios": ["Agravio 1"],
                "fortaleza_argumentos": "baja"
            },
            "contestacion_recurso": {
                "argumentos_principales": ["Argumento 1"]
            }
        }
        
        resumen = _generar_resumen_apelacion(resultado_completo)
        
        assert resumen["tipo_apelacion"] == "simple_contestada"
        assert resumen["probabilidad_exito"] == "baja"
        assert any("dúplica" in rec for rec in resumen["recomendaciones_estrategicas"])
        assert any("alternativas" in rec for rec in resumen["recomendaciones_estrategicas"])
    
    def test_generar_resumen_apelacion_con_errores(self):
        """Test appeal summary with errors."""
        resultado_completo = {
            "componentes_analizados": ["recurso_principal"],
            "errores": ["Error en análisis de adhesión"],
            "recurso_apelacion": {
                "agravios": ["Agravio 1", "Agravio 2", "Agravio 3", "Agravio 4", "Agravio 5", "Agravio 6"]
            }
        }
        
        resumen = _generar_resumen_apelacion(resultado_completo)
        
        assert resumen["componentes_con_error"] == 1
        assert any("errores" in rec for rec in resumen["recomendaciones_estrategicas"])
        assert any("concentrar" in rec for rec in resumen["recomendaciones_estrategicas"])
    
    @patch('enjambres.apelacion_enjambre._identificar_componentes_apelacion')
    @patch('enjambres.apelacion_enjambre.analizar_recurso_apelacion')
    @patch('enjambres.apelacion_enjambre._analizar_contestacion_recurso')
    def test_analizar_etapa_apelacion_success(self, mock_contestacion, mock_recurso, mock_identificar):
        """Test successful complete appeal stage analysis."""
        mock_identificar.return_value = {
            "recurso_principal": "RECURSO DE APELACIÓN...",
            "contestacion_recurso": "CONTESTA EL RECURSO..."
        }
        mock_recurso.return_value = {"agravios": ["Agravio 1"]}
        mock_contestacion.return_value = {"argumentos_principales": ["Argumento 1"]}
        
        resultado = analizar_etapa_apelacion("Ollama", "Texto completo de etapa de apelación")
        
        assert "error" not in resultado
        assert resultado["etapa"] == "apelacion"
        assert "recurso_principal" in resultado["componentes_analizados"]
        assert "contestacion_recurso" in resultado["componentes_analizados"]
        assert "recurso_apelacion" in resultado
        assert "contestacion_recurso" in resultado
        assert "resumen_apelacion" in resultado
    
    @patch('enjambres.apelacion_enjambre._identificar_componentes_apelacion')
    @patch('enjambres.apelacion_enjambre.analizar_recurso_apelacion')
    def test_analizar_etapa_apelacion_with_errors(self, mock_recurso, mock_identificar):
        """Test appeal stage analysis with some errors."""
        mock_identificar.return_value = {
            "recurso_principal": "RECURSO DE APELACIÓN..."
        }
        mock_recurso.return_value = {"error": "Analysis failed"}
        
        resultado = analizar_etapa_apelacion("Ollama", "Texto con error")
        
        assert "error" not in resultado  # Main function should not fail
        assert len(resultado["errores"]) > 0
        assert "Analysis failed" in resultado["errores"][0]
        assert len(resultado["componentes_analizados"]) == 0
    
    @patch('enjambres.apelacion_enjambre._identificar_componentes_apelacion')
    def test_analizar_etapa_apelacion_exception(self, mock_identificar):
        """Test appeal stage analysis with exception."""
        mock_identificar.side_effect = Exception("Identification failed")
        
        resultado = analizar_etapa_apelacion("Ollama", "Texto problemático")
        
        assert "error" in resultado
        assert "Identification failed" in resultado["error"]

if __name__ == "__main__":
    pytest.main([__file__])