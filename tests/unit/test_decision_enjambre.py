# tests/unit/test_decision_enjambre.py
import pytest
from unittest.mock import patch, MagicMock
from enjambres.decision_enjambre import (
    analizar_alegatos,
    analizar_sentencia,
    analizar_etapa_decision,
    _identificar_secciones_decision,
    _determinar_nivel_sentencia,
    _generar_resumen_decision
)

class TestDecisionEnjambre:
    """Test suite for Decision Enjambre."""
    
    @patch('enjambres.decision_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.decision_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.decision_enjambre.asyncio.run')
    def test_analizar_alegatos_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful alegatos analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {"argumentos_actor": "Solicita se haga lugar"}
        mock_asyncio.return_value = {"argumentos_actor": "Solicita se haga lugar"}
        
        resultado = analizar_alegatos("Ollama", "ALEGATOS: El actor solicita...")
        
        assert "error" not in resultado
        assert "argumentos_actor" in resultado
        mock_cargar.assert_called_once()
        mock_asyncio.assert_called_once()
    
    @patch('enjambres.decision_enjambre.agent_invoker.cargar_prompt')
    def test_analizar_alegatos_no_prompt(self, mock_cargar):
        """Test alegatos analysis with missing prompt."""
        mock_cargar.return_value = None
        
        resultado = analizar_alegatos("Ollama", "test content")
        
        assert "error" in resultado
        assert "No se pudo cargar el prompt" in resultado["error"]
    
    @patch('enjambres.decision_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.decision_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.decision_enjambre.asyncio.run')
    def test_analizar_sentencia_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful sentence analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {"parte_resolutiva": "Hace lugar a la demanda"}
        mock_asyncio.return_value = {"parte_resolutiva": "Hace lugar a la demanda"}
        
        resultado = analizar_sentencia("Ollama", "SENTENCIA: Por ello fallo...", "primera_instancia")
        
        assert "error" not in resultado
        assert "parte_resolutiva" in resultado
        assert "metadata_analisis" in resultado
        assert resultado["metadata_analisis"]["nivel_sentencia"] == "primera_instancia"
    
    @patch('enjambres.decision_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.decision_enjambre.asyncio.run')
    def test_analizar_sentencia_exception(self, mock_asyncio, mock_cargar):
        """Test sentence analysis with exception."""
        mock_cargar.return_value = "test prompt"
        mock_asyncio.side_effect = Exception("Test exception")
        
        resultado = analizar_sentencia("Ollama", "test content")
        
        assert "error" in resultado
        assert "Test exception" in resultado["error"]
    
    def test_identificar_secciones_decision_con_alegatos(self):
        """Test identification of decision sections with alegatos."""
        texto = """
        ALEGATOS DE BIEN PROBADO
        
        El actor solicita se haga lugar a la demanda por los siguientes fundamentos...
        
        SENTENCIA
        
        VISTOS Y CONSIDERANDO:
        Que de las constancias de autos surge...
        
        POR ELLO FALLO: Hacer lugar a la demanda.
        """
        
        secciones = _identificar_secciones_decision(texto, incluye_alegatos=True)
        
        assert "alegatos" in secciones
        assert "sentencia" in secciones
        assert "ALEGATOS DE BIEN PROBADO" in secciones["alegatos"]
        assert "VISTOS Y CONSIDERANDO" in secciones["sentencia"]
        assert "POR ELLO FALLO" in secciones["sentencia"]
    
    def test_identificar_secciones_decision_solo_sentencia(self):
        """Test identification of decision sections with only sentence."""
        texto = """
        SENTENCIA N° 123/2024
        
        VISTOS Y CONSIDERANDO:
        Los hechos de la causa...
        
        POR ELLO FALLO: Rechazar la demanda.
        """
        
        secciones = _identificar_secciones_decision(texto, incluye_alegatos=False)
        
        assert "sentencia" in secciones
        assert "alegatos" not in secciones
        assert "SENTENCIA N°" in secciones["sentencia"]
    
    def test_identificar_secciones_decision_empty(self):
        """Test section identification with no decision patterns."""
        texto = "Este texto no contiene patrones de decisión reconocibles."
        
        secciones = _identificar_secciones_decision(texto)
        
        assert len(secciones) == 0
    
    def test_determinar_nivel_sentencia_primera_instancia(self):
        """Test sentence level determination for first instance."""
        texto = """
        JUZGADO LABORAL N° 1
        SENTENCIA N° 456/2024
        
        En la causa "Actor c/ Demandado s/ Despido"...
        """
        
        nivel = _determinar_nivel_sentencia(texto)
        
        assert nivel == "primera_instancia"
    
    def test_determinar_nivel_sentencia_camara(self):
        """Test sentence level determination for appeals court."""
        texto = """
        CÁMARA DE APELACIONES DEL TRABAJO
        SALA II
        
        En el recurso de apelación interpuesto...
        CONFIRMA LA SENTENCIA de primera instancia.
        """
        
        nivel = _determinar_nivel_sentencia(texto)
        
        assert nivel == "camara"
    
    def test_determinar_nivel_sentencia_tribunal_alzada(self):
        """Test sentence level determination for appeals tribunal."""
        texto = """
        TRIBUNAL DE ALZADA
        
        REVOCA LA SENTENCIA apelada por los siguientes fundamentos...
        """
        
        nivel = _determinar_nivel_sentencia(texto)
        
        assert nivel == "camara"
    
    def test_generar_resumen_decision_completo(self):
        """Test generation of complete decision summary."""
        resultado_completo = {
            "componentes_analizados": ["alegatos", "sentencia"],
            "errores": [],
            "alegatos": {
                "argumentos_actor": "Solicita se haga lugar",
                "argumentos_demandado": "Solicita se rechace"
            },
            "sentencia": {
                "parte_resolutiva": "Hace lugar a la demanda",
                "considerandos_clave": ["Considerando 1", "Considerando 2"],
                "costas": "Por su orden",
                "metadata_analisis": {
                    "nivel_sentencia": "primera_instancia"
                }
            }
        }
        
        resumen = _generar_resumen_decision(resultado_completo)
        
        assert resumen["componentes_procesados"] == 2
        assert resumen["componentes_exitosos"] == 2
        assert resumen["componentes_con_error"] == 0
        assert resumen["decision_final"] == "Hace lugar a la demanda"
        assert resumen["impacto_costas"] == "Por su orden"
        assert resumen["apelabilidad"] == "apelable"
        assert len(resumen["puntos_clave_decision"]) >= 2
    
    def test_generar_resumen_decision_camara(self):
        """Test decision summary for appeals court sentence."""
        resultado_completo = {
            "componentes_analizados": ["sentencia"],
            "errores": [],
            "sentencia": {
                "fallo": "Confirma la sentencia apelada",
                "metadata_analisis": {
                    "nivel_sentencia": "camara"
                }
            }
        }
        
        resumen = _generar_resumen_decision(resultado_completo)
        
        assert resumen["decision_final"] == "Confirma la sentencia apelada"
        assert resumen["apelabilidad"] == "instancia_final"
    
    def test_generar_resumen_decision_con_errores(self):
        """Test decision summary generation with errors."""
        resultado_completo = {
            "componentes_analizados": ["alegatos"],
            "errores": ["Error en análisis de sentencia"],
            "alegatos": {
                "argumentos_actor": "Solicita se haga lugar"
            }
        }
        
        resumen = _generar_resumen_decision(resultado_completo)
        
        assert resumen["componentes_con_error"] == 1
        assert resumen["decision_final"] == "pendiente_analisis"
    
    @patch('enjambres.decision_enjambre._identificar_secciones_decision')
    @patch('enjambres.decision_enjambre.analizar_alegatos')
    @patch('enjambres.decision_enjambre.analizar_sentencia')
    @patch('enjambres.decision_enjambre._determinar_nivel_sentencia')
    def test_analizar_etapa_decision_success(self, mock_nivel, mock_sentencia, mock_alegatos, mock_identificar):
        """Test successful complete decision stage analysis."""
        mock_identificar.return_value = {
            "alegatos": "ALEGATOS: El actor solicita...",
            "sentencia": "SENTENCIA: Por ello fallo..."
        }
        mock_alegatos.return_value = {"argumentos_actor": "Solicita lugar"}
        mock_nivel.return_value = "primera_instancia"
        mock_sentencia.return_value = {"parte_resolutiva": "Hace lugar"}
        
        resultado = analizar_etapa_decision("Ollama", "Texto completo de etapa de decisión")
        
        assert "error" not in resultado
        assert resultado["etapa"] == "decision"
        assert "alegatos" in resultado["componentes_analizados"]
        assert "sentencia" in resultado["componentes_analizados"]
        assert "alegatos" in resultado
        assert "sentencia" in resultado
        assert "resumen_decision" in resultado
    
    @patch('enjambres.decision_enjambre._identificar_secciones_decision')
    @patch('enjambres.decision_enjambre.analizar_alegatos')
    def test_analizar_etapa_decision_with_errors(self, mock_alegatos, mock_identificar):
        """Test decision stage analysis with some errors."""
        mock_identificar.return_value = {
            "alegatos": "ALEGATOS: El actor solicita..."
        }
        mock_alegatos.return_value = {"error": "Analysis failed"}
        
        resultado = analizar_etapa_decision("Ollama", "Texto con error")
        
        assert "error" not in resultado  # Main function should not fail
        assert len(resultado["errores"]) > 0
        assert "Analysis failed" in resultado["errores"][0]
        assert len(resultado["componentes_analizados"]) == 0
    
    @patch('enjambres.decision_enjambre._identificar_secciones_decision')
    def test_analizar_etapa_decision_exception(self, mock_identificar):
        """Test decision stage analysis with exception."""
        mock_identificar.side_effect = Exception("Identification failed")
        
        resultado = analizar_etapa_decision("Ollama", "Texto problemático")
        
        assert "error" in resultado
        assert "Identification failed" in resultado["error"]

if __name__ == "__main__":
    pytest.main([__file__])