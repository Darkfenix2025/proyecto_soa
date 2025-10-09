# tests/unit/test_prueba_enjambre.py
import pytest
from unittest.mock import patch, MagicMock
from enjambres.prueba_enjambre import (
    analizar_prueba_testimonial,
    analizar_prueba_pericial,
    analizar_prueba_documental,
    analizar_etapa_probatoria,
    _identificar_secciones_probatorias,
    _generar_resumen_probatorio
)

class TestPruebaEnjambre:
    """Test suite for Prueba Enjambre."""
    
    @patch('enjambres.prueba_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.prueba_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.prueba_enjambre.asyncio.run')
    def test_analizar_prueba_testimonial_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful testimonial evidence analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {"puntos_clave": ["Testigo confirma hechos"]}
        mock_asyncio.return_value = {"puntos_clave": ["Testigo confirma hechos"]}
        
        resultado = analizar_prueba_testimonial("Ollama", "DECLARA EL TESTIGO: Los hechos son ciertos")
        
        assert "error" not in resultado
        assert "puntos_clave" in resultado
        mock_cargar.assert_called_once()
        mock_asyncio.assert_called_once()
    
    @patch('enjambres.prueba_enjambre.agent_invoker.cargar_prompt')
    def test_analizar_prueba_testimonial_no_prompt(self, mock_cargar):
        """Test testimonial analysis with missing prompt."""
        mock_cargar.return_value = None
        
        resultado = analizar_prueba_testimonial("Ollama", "test content")
        
        assert "error" in resultado
        assert "No se pudo cargar el prompt" in resultado["error"]
    
    @patch('enjambres.prueba_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.prueba_enjambre.asyncio.run')
    def test_analizar_prueba_testimonial_exception(self, mock_asyncio, mock_cargar):
        """Test testimonial analysis with exception."""
        mock_cargar.return_value = "test prompt"
        mock_asyncio.side_effect = Exception("Test exception")
        
        resultado = analizar_prueba_testimonial("Ollama", "test content")
        
        assert "error" in resultado
        assert "Test exception" in resultado["error"]
    
    @patch('enjambres.prueba_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.prueba_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.prueba_enjambre.asyncio.run')
    def test_analizar_prueba_pericial_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful expert evidence analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {"conclusiones": "Peritaje favorable"}
        mock_asyncio.return_value = {"conclusiones": "Peritaje favorable"}
        
        resultado = analizar_prueba_pericial("Ollama", "PERITO INFORMA: Conclusiones técnicas")
        
        assert "error" not in resultado
        assert "conclusiones" in resultado
    
    @patch('enjambres.prueba_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.prueba_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.prueba_enjambre.asyncio.run')
    def test_analizar_prueba_documental_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful documentary evidence analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {"documentos_relevantes": ["Doc1", "Doc2"]}
        mock_asyncio.return_value = {"documentos_relevantes": ["Doc1", "Doc2"]}
        
        resultado = analizar_prueba_documental("Ollama", "PRUEBA DOCUMENTAL: Documentos adjuntos")
        
        assert "error" not in resultado
        assert "documentos_relevantes" in resultado
    
    def test_identificar_secciones_probatorias_testimonial(self):
        """Test identification of testimonial evidence sections."""
        texto = """
        ETAPA PROBATORIA
        
        PRUEBA TESTIMONIAL
        DECLARA EL TESTIGO Juan Pérez: Los hechos ocurrieron como se describe.
        
        PRUEBA PERICIAL
        PERITO INFORMA: Según el análisis técnico...
        """
        
        secciones = _identificar_secciones_probatorias(texto)
        
        assert "testimonial" in secciones
        assert "pericial" in secciones
        assert "DECLARA EL TESTIGO" in secciones["testimonial"]
        assert "PERITO INFORMA" in secciones["pericial"]
    
    def test_identificar_secciones_probatorias_documental(self):
        """Test identification of documentary evidence sections."""
        texto = """
        PRUEBA DOCUMENTAL
        Se acompañan los siguientes documentos:
        - Contrato de trabajo
        - Recibos de sueldo
        
        OFICIO 123/2024
        Respuesta del empleador...
        """
        
        secciones = _identificar_secciones_probatorias(texto)
        
        assert "documental" in secciones
        assert "PRUEBA DOCUMENTAL" in secciones["documental"]
    
    def test_identificar_secciones_probatorias_empty(self):
        """Test section identification with no evidence patterns."""
        texto = "Este texto no contiene patrones de prueba reconocibles."
        
        secciones = _identificar_secciones_probatorias(texto)
        
        assert len(secciones) == 0
    
    def test_generar_resumen_probatorio_completo(self):
        """Test generation of complete evidence summary."""
        resultado_completo = {
            "medios_prueba_analizados": ["testimonial", "pericial"],
            "errores": [],
            "prueba_testimonial": {
                "puntos_clave": ["Testigo confirma hechos", "Declaración coherente"]
            },
            "prueba_pericial": {
                "conclusiones": "Peritaje favorable al actor"
            }
        }
        
        resumen = _generar_resumen_probatorio(resultado_completo)
        
        assert resumen["total_medios_prueba"] == 2
        assert resumen["medios_exitosos"] == 2
        assert resumen["medios_con_error"] == 0
        assert resumen["fortaleza_probatoria"] == "alta"
        assert len(resumen["puntos_clave"]) >= 2
    
    def test_generar_resumen_probatorio_con_errores(self):
        """Test evidence summary generation with errors."""
        resultado_completo = {
            "medios_prueba_analizados": ["testimonial"],
            "errores": ["Error en prueba pericial"],
            "prueba_testimonial": {
                "puntos_clave": ["Testigo confirma hechos"]
            }
        }
        
        resumen = _generar_resumen_probatorio(resultado_completo)
        
        assert resumen["medios_con_error"] == 1
        assert resumen["fortaleza_probatoria"] == "media"
        assert any("errores" in rec for rec in resumen["recomendaciones"])
    
    def test_generar_resumen_probatorio_baja_fortaleza(self):
        """Test evidence summary with low strength."""
        resultado_completo = {
            "medios_prueba_analizados": [],
            "errores": ["Error 1", "Error 2"]
        }
        
        resumen = _generar_resumen_probatorio(resultado_completo)
        
        assert resumen["fortaleza_probatoria"] == "baja"
        assert any("adicionales" in rec for rec in resumen["recomendaciones"])
    
    @patch('enjambres.prueba_enjambre._identificar_secciones_probatorias')
    @patch('enjambres.prueba_enjambre.analizar_prueba_testimonial')
    @patch('enjambres.prueba_enjambre.analizar_prueba_pericial')
    def test_analizar_etapa_probatoria_success(self, mock_pericial, mock_testimonial, mock_identificar):
        """Test successful complete evidence stage analysis."""
        mock_identificar.return_value = {
            "testimonial": "DECLARA EL TESTIGO...",
            "pericial": "PERITO INFORMA..."
        }
        mock_testimonial.return_value = {"puntos_clave": ["Punto 1"]}
        mock_pericial.return_value = {"conclusiones": "Favorable"}
        
        resultado = analizar_etapa_probatoria("Ollama", "Texto completo de etapa probatoria")
        
        assert "error" not in resultado
        assert resultado["etapa"] == "probatoria"
        assert "testimonial" in resultado["medios_prueba_analizados"]
        assert "pericial" in resultado["medios_prueba_analizados"]
        assert "prueba_testimonial" in resultado
        assert "prueba_pericial" in resultado
        assert "resumen_probatorio" in resultado
    
    @patch('enjambres.prueba_enjambre._identificar_secciones_probatorias')
    @patch('enjambres.prueba_enjambre.analizar_prueba_testimonial')
    def test_analizar_etapa_probatoria_with_errors(self, mock_testimonial, mock_identificar):
        """Test evidence stage analysis with some errors."""
        mock_identificar.return_value = {
            "testimonial": "DECLARA EL TESTIGO..."
        }
        mock_testimonial.return_value = {"error": "Analysis failed"}
        
        resultado = analizar_etapa_probatoria("Ollama", "Texto con error")
        
        assert "error" not in resultado  # Main function should not fail
        assert len(resultado["errores"]) > 0
        assert "Analysis failed" in resultado["errores"][0]
        assert len(resultado["medios_prueba_analizados"]) == 0
    
    @patch('enjambres.prueba_enjambre._identificar_secciones_probatorias')
    def test_analizar_etapa_probatoria_exception(self, mock_identificar):
        """Test evidence stage analysis with exception."""
        mock_identificar.side_effect = Exception("Identification failed")
        
        resultado = analizar_etapa_probatoria("Ollama", "Texto problemático")
        
        assert "error" in resultado
        assert "Identification failed" in resultado["error"]

if __name__ == "__main__":
    pytest.main([__file__])