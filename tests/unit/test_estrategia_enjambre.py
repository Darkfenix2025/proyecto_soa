# tests/unit/test_estrategia_enjambre.py
import pytest
from unittest.mock import patch, MagicMock
from enjambres.estrategia_enjambre import (
    generar_analisis_global,
    generar_estrategia_completa,
    _validar_analisis_entrada,
    _generar_resumen_ejecutivo,
    _generar_analisis_respaldo,
    _generar_recomendaciones_estrategicas,
    _calcular_metricas_confianza
)

class TestEstrategiaEnjambre:
    """Test suite for Estrategia Enjambre."""
    
    @patch('enjambres.estrategia_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.estrategia_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.estrategia_enjambre.asyncio.run')
    def test_generar_analisis_global_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful global strategic analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {
            "estado_procesal_actual": "sentenciado",
            "evaluacion_de_riesgos": "medio",
            "proximos_pasos_sugeridos": ["Evaluar apelación"]
        }
        mock_asyncio.return_value = {
            "estado_procesal_actual": "sentenciado",
            "evaluacion_de_riesgos": "medio",
            "proximos_pasos_sugeridos": ["Evaluar apelación"]
        }
        
        analisis_completos = {
            "demanda": {"analisis": "test"},
            "sentencia": {"parte_resolutiva": "Hace lugar"}
        }
        
        resultado = generar_analisis_global("Ollama", analisis_completos)
        
        assert "error" not in resultado
        assert "estado_procesal_actual" in resultado
        assert "metadata_estrategia" in resultado
        assert resultado["metadata_estrategia"]["tipo_analisis"] == "meta_estrategico"
        assert len(resultado["metadata_estrategia"]["enjambres_analizados"]) == 2
        mock_cargar.assert_called_once()
        mock_asyncio.assert_called_once()
    
    @patch('enjambres.estrategia_enjambre.agent_invoker.cargar_prompt')
    def test_generar_analisis_global_no_prompt(self, mock_cargar):
        """Test global analysis with missing prompt."""
        mock_cargar.return_value = None
        
        resultado = generar_analisis_global("Ollama", {})
        
        assert "error" in resultado
        assert "No se pudo cargar el prompt" in resultado["error"]
    
    def test_validar_analisis_entrada_success(self):
        """Test successful input analysis validation."""
        analisis_completos = {
            "demanda": {"analisis": "válido", "puntos_clave": ["punto1"]},
            "contestacion": {"analisis": "válido", "defensas": ["defensa1"]},
            "sentencia": {"parte_resolutiva": "Hace lugar"}
        }
        
        resultado = _validar_analisis_entrada(analisis_completos)
        
        assert resultado["estadisticas"]["total_recibidos"] == 3
        assert resultado["estadisticas"]["validos"] == 3
        assert resultado["estadisticas"]["con_errores"] == 0
        assert len(resultado["analisis_validos"]) == 3
        assert len(resultado["errores"]) == 0
    
    def test_validar_analisis_entrada_con_errores(self):
        """Test input validation with errors."""
        analisis_completos = {
            "demanda": {"error": "Análisis falló"},
            "contestacion": {"analisis": "válido"},
            "replica": None,
            "sentencia": {}
        }
        
        resultado = _validar_analisis_entrada(analisis_completos)
        
        assert resultado["estadisticas"]["total_recibidos"] == 4
        assert resultado["estadisticas"]["validos"] == 1
        assert resultado["estadisticas"]["con_errores"] == 1
        assert resultado["estadisticas"]["vacios"] == 2
        assert len(resultado["errores"]) == 3
    
    def test_generar_resumen_ejecutivo_caso_completo(self):
        """Test executive summary generation for complete case."""
        analisis_validos = {
            "demanda": {"puntos_clave": ["Despido injustificado"]},
            "contestacion": {"defensas": ["Justa causa"]},
            "sentencia": {"parte_resolutiva": "Hace lugar a la demanda"},
            "ejecucion": {"estado_ejecucion": "cobrado"}
        }
        
        resumen = _generar_resumen_ejecutivo(analisis_validos)
        
        assert resumen["estado_procesal_actual"] == "ejecucion"
        assert resumen["total_etapas_analizadas"] == 4
        assert resumen["resultado_probable"] == "favorable"
        assert resumen["nivel_complejidad"] == "alto"
        assert "demanda" in resumen["etapas_completadas"]
    
    def test_generar_resumen_ejecutivo_caso_inicial(self):
        """Test executive summary for early stage case."""
        analisis_validos = {
            "demanda": {"puntos_clave": ["Despido"]},
            "contestacion": {"defensas": ["Causa justificada"]}
        }
        
        resumen = _generar_resumen_ejecutivo(analisis_validos)
        
        assert resumen["estado_procesal_actual"] == "contestacion"
        assert resumen["total_etapas_analizadas"] == 2
        assert resumen["nivel_complejidad"] == "bajo"
        assert resumen["resultado_probable"] == "indeterminado"
    
    def test_generar_analisis_respaldo(self):
        """Test backup analysis generation without AI."""
        analisis_validos = {
            "apelacion": {"probabilidad_exito": "alta"},
            "ejecucion": {"efectividad_cobro": "baja"},
            "sentencia": {"parte_resolutiva": "Favorable"}
        }
        
        analisis = _generar_analisis_respaldo(analisis_validos)
        
        assert analisis["tipo_analisis"] == "respaldo_sin_ia"
        assert "evaluacion_riesgos" in analisis
        assert "proximos_pasos_sugeridos" in analisis
        assert len(analisis["evaluacion_riesgos"]["fortalezas_identificadas"]) > 0
        assert len(analisis["evaluacion_riesgos"]["riesgos_identificados"]) > 0
    
    def test_generar_recomendaciones_estrategicas_ejecucion(self):
        """Test strategic recommendations for execution stage."""
        resumen_ejecutivo = {
            "estado_procesal_actual": "ejecucion",
            "resultado_probable": "favorable",
            "puntos_debiles_caso": ["Dificultades de cobro"]
        }
        
        analisis_estrategico = {
            "proximos_pasos_sugeridos": ["Monitorear intimaciones", "Evaluar bienes"]
        }
        
        recomendaciones = _generar_recomendaciones_estrategicas(
            resumen_ejecutivo, analisis_estrategico
        )
        
        assert len(recomendaciones["recomendaciones_inmediatas"]) > 0
        assert any("intimaciones" in rec for rec in recomendaciones["recomendaciones_inmediatas"])
        assert any("Dificultades de cobro" in cons for cons in recomendaciones["consideraciones_especiales"])
    
    def test_generar_recomendaciones_estrategicas_apelacion(self):
        """Test strategic recommendations for appeal stage."""
        resumen_ejecutivo = {
            "estado_procesal_actual": "apelacion",
            "resultado_probable": "desfavorable"
        }
        
        analisis_estrategico = {}
        
        recomendaciones = _generar_recomendaciones_estrategicas(
            resumen_ejecutivo, analisis_estrategico
        )
        
        assert len(recomendaciones["recomendaciones_inmediatas"]) > 0
        assert len(recomendaciones["recomendaciones_contingencia"]) > 0
        assert any("recurso" in rec.lower() for rec in recomendaciones["recomendaciones_inmediatas"])
    
    def test_calcular_metricas_confianza_alta(self):
        """Test confidence metrics calculation for high confidence."""
        datos_validados = {
            "estadisticas": {
                "total_recibidos": 5,
                "validos": 5,
                "con_errores": 0,
                "vacios": 0
            }
        }
        
        resultado_estrategia = {
            "errores": []
        }
        
        metricas = _calcular_metricas_confianza(datos_validados, resultado_estrategia)
        
        assert metricas["completitud_analisis"] == 1.0
        assert metricas["calidad_datos"] == 1.0
        assert metricas["confianza_general"] > 0.8
        assert len(metricas["factores_confianza"]) > 0
        assert len(metricas["factores_riesgo"]) == 0
    
    def test_calcular_metricas_confianza_baja(self):
        """Test confidence metrics calculation for low confidence."""
        datos_validados = {
            "estadisticas": {
                "total_recibidos": 4,
                "validos": 1,
                "con_errores": 3,
                "vacios": 0
            }
        }
        
        resultado_estrategia = {
            "errores": ["Error 1", "Error 2", "Error 3"]
        }
        
        metricas = _calcular_metricas_confianza(datos_validados, resultado_estrategia)
        
        assert metricas["completitud_analisis"] == 0.25
        assert metricas["calidad_datos"] == 0.25
        assert metricas["confianza_general"] < 0.5
        assert len(metricas["factores_riesgo"]) > 0
    
    @patch('enjambres.estrategia_enjambre._validar_analisis_entrada')
    @patch('enjambres.estrategia_enjambre._generar_resumen_ejecutivo')
    @patch('enjambres.estrategia_enjambre.generar_analisis_global')
    @patch('enjambres.estrategia_enjambre._generar_recomendaciones_estrategicas')
    @patch('enjambres.estrategia_enjambre._calcular_metricas_confianza')
    def test_generar_estrategia_completa_success(self, mock_metricas, mock_recomendaciones, 
                                               mock_analisis_global, mock_resumen, mock_validar):
        """Test successful complete strategy generation."""
        mock_validar.return_value = {
            "analisis_validos": {"demanda": {"test": "data"}},
            "errores": []
        }
        mock_resumen.return_value = {"estado_procesal_actual": "sentenciado"}
        mock_analisis_global.return_value = {"evaluacion_riesgos": "medio"}
        mock_recomendaciones.return_value = {"recomendaciones_inmediatas": ["Acción 1"]}
        mock_metricas.return_value = {"confianza_general": 0.8}
        
        analisis_completos = {"demanda": {"analisis": "test"}}
        
        resultado = generar_estrategia_completa("Ollama", analisis_completos)
        
        assert "error" not in resultado
        assert resultado["tipo_analisis"] == "estrategia_completa"
        assert "resumen_ejecutivo" in resultado
        assert "analisis_estrategico" in resultado
        assert "recomendaciones" in resultado
        assert "metricas_confianza" in resultado
        assert len(resultado["errores"]) == 0
    
    @patch('enjambres.estrategia_enjambre._validar_analisis_entrada')
    @patch('enjambres.estrategia_enjambre.generar_analisis_global')
    @patch('enjambres.estrategia_enjambre._generar_analisis_respaldo')
    def test_generar_estrategia_completa_con_fallback(self, mock_respaldo, mock_analisis_global, mock_validar):
        """Test complete strategy generation with AI fallback."""
        mock_validar.return_value = {
            "analisis_validos": {"demanda": {"test": "data"}},
            "errores": []
        }
        mock_analisis_global.return_value = {"error": "AI analysis failed"}
        mock_respaldo.return_value = {"tipo_analisis": "respaldo_sin_ia"}
        
        analisis_completos = {"demanda": {"analisis": "test"}}
        
        resultado = generar_estrategia_completa("Ollama", analisis_completos)
        
        assert "error" not in resultado
        assert resultado["analisis_estrategico"]["tipo_analisis"] == "respaldo_sin_ia"
        assert len(resultado["errores"]) == 1
        assert "AI analysis failed" in resultado["errores"][0]
    
    @patch('enjambres.estrategia_enjambre._validar_analisis_entrada')
    def test_generar_estrategia_completa_sin_analisis_validos(self, mock_validar):
        """Test complete strategy generation with no valid analyses."""
        mock_validar.return_value = {
            "analisis_validos": {},
            "errores": ["No hay datos válidos"]
        }
        
        resultado = generar_estrategia_completa("Ollama", {})
        
        assert len(resultado["errores"]) > 0
        assert "No hay análisis válidos" in resultado["errores"][-1]
    
    @patch('enjambres.estrategia_enjambre._validar_analisis_entrada')
    def test_generar_estrategia_completa_exception(self, mock_validar):
        """Test complete strategy generation with exception."""
        mock_validar.side_effect = Exception("Validation failed")
        
        resultado = generar_estrategia_completa("Ollama", {})
        
        assert "error" in resultado
        assert "Validation failed" in resultado["error"]

if __name__ == "__main__":
    pytest.main([__file__])