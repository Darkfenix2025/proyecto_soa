# tests/unit/test_ejecucion_enjambre.py
import pytest
from unittest.mock import patch, MagicMock
from enjambres.ejecucion_enjambre import (
    analizar_etapa_ejecucion,
    analizar_ejecucion_completa,
    _identificar_hitos_ejecucion,
    _analizar_liquidacion,
    _analizar_intimacion_pago,
    _analizar_embargo,
    _analizar_subasta,
    _analizar_hito_generico,
    _generar_resumen_ejecucion
)

class TestEjecucionEnjambre:
    """Test suite for Ejecucion Enjambre."""
    
    @patch('enjambres.ejecucion_enjambre.agent_invoker.cargar_prompt')
    @patch('enjambres.ejecucion_enjambre.agent_invoker.invocar_agente_async')
    @patch('enjambres.ejecucion_enjambre.asyncio.run')
    def test_analizar_etapa_ejecucion_success(self, mock_asyncio, mock_invocar, mock_cargar):
        """Test successful execution stage analysis."""
        mock_cargar.return_value = "test prompt"
        mock_invocar.return_value = {"hitos_ejecucion": ["liquidacion", "intimacion"]}
        mock_asyncio.return_value = {"hitos_ejecucion": ["liquidacion", "intimacion"]}
        
        resultado = analizar_etapa_ejecucion("Ollama", "LIQUIDACIÓN: Se aprueba...")
        
        assert "error" not in resultado
        assert "hitos_ejecucion" in resultado
        assert "metadata_analisis" in resultado
        assert resultado["metadata_analisis"]["etapa"] == "ejecucion"
        mock_cargar.assert_called_once()
        mock_asyncio.assert_called_once()
    
    @patch('enjambres.ejecucion_enjambre.agent_invoker.cargar_prompt')
    def test_analizar_etapa_ejecucion_no_prompt(self, mock_cargar):
        """Test execution analysis with missing prompt."""
        mock_cargar.return_value = None
        
        resultado = analizar_etapa_ejecucion("Ollama", "test content")
        
        assert "error" in resultado
        assert "No se pudo cargar el prompt" in resultado["error"]
    
    def test_identificar_hitos_ejecucion_liquidacion(self):
        """Test identification of liquidation milestone."""
        texto = """
        LIQUIDACIÓN DE SENTENCIA
        
        Se aprueba la siguiente liquidación:
        CAPITAL: $100.000
        INTERESES: $25.000
        SUMA TOTAL: $125.000
        """
        
        hitos = _identificar_hitos_ejecucion(texto)
        
        assert "liquidacion" in hitos
        assert "LIQUIDACIÓN DE SENTENCIA" in hitos["liquidacion"]
        assert "SUMA TOTAL" in hitos["liquidacion"]
    
    def test_identificar_hitos_ejecucion_intimacion(self):
        """Test identification of payment demand milestone."""
        texto = """
        INTIMACIÓN DE PAGO
        
        Se intima al demandado para que PAGUE EN EL TÉRMINO DE 5 DÍAS
        la suma de $125.000, bajo apercibimiento de EMBARGO.
        """
        
        hitos = _identificar_hitos_ejecucion(texto)
        
        assert "intimacion_pago" in hitos
        assert "INTIMACIÓN DE PAGO" in hitos["intimacion_pago"]
        assert "EMBARGO" in hitos["intimacion_pago"]
    
    def test_identificar_hitos_ejecucion_embargo(self):
        """Test identification of embargo milestone."""
        texto = """
        EMBARGO
        
        Se ordena el EMBARGO de los bienes del deudor hasta la suma de $125.000.
        Se designa DEPOSITARIO JUDICIAL al Sr. Juan Pérez.
        """
        
        hitos = _identificar_hitos_ejecucion(texto)
        
        assert "embargo" in hitos
        assert "EMBARGO" in hitos["embargo"]
        assert "DEPOSITARIO JUDICIAL" in hitos["embargo"]
    
    def test_identificar_hitos_ejecucion_subasta(self):
        """Test identification of auction milestone."""
        texto = """
        SUBASTA PÚBLICA
        
        Se ordena la SUBASTA del inmueble embargado.
        MARTILLERO PÚBLICO: Juan Carlos López
        BASE DE SUBASTA: $80.000
        """
        
        hitos = _identificar_hitos_ejecucion(texto)
        
        assert "subasta" in hitos
        assert "SUBASTA" in hitos["subasta"]
        assert "MARTILLERO PÚBLICO" in hitos["subasta"]
    
    def test_identificar_hitos_ejecucion_multiple(self):
        """Test identification of multiple milestones."""
        texto = """
        LIQUIDACIÓN: Se aprueba por $100.000
        
        INTIMACIÓN DE PAGO: Pague en 5 días
        
        EMBARGO: Se traba embargo de bienes
        """
        
        hitos = _identificar_hitos_ejecucion(texto)
        
        assert len(hitos) >= 2  # Should find multiple milestones
        assert "liquidacion" in hitos
        assert "intimacion_pago" in hitos or "embargo" in hitos
    
    def test_analizar_liquidacion_success(self):
        """Test successful liquidation analysis."""
        texto = """
        LIQUIDACIÓN DE SENTENCIA
        
        Se aprueba la siguiente liquidación:
        CAPITAL: $100.000
        INTERESES: $25.000
        COSTAS: $15.000
        SUMA TOTAL: $140.000
        
        Fecha: 15/03/2024
        """
        
        resultado = _analizar_liquidacion(texto)
        
        assert "error" not in resultado
        assert resultado["tipo_hito"] == "liquidacion"
        assert resultado["estado_aprobacion"] == "aprobada"
        assert "capital" in resultado["montos_identificados"]
        assert resultado["fecha_liquidacion"] == "15/03/2024"
    
    def test_analizar_liquidacion_rechazada(self):
        """Test analysis of rejected liquidation."""
        texto = """
        Se RECHAZA la liquidación presentada por incorrecta.
        """
        
        resultado = _analizar_liquidacion(texto)
        
        assert resultado["estado_aprobacion"] == "rechazada"
    
    def test_analizar_intimacion_pago_success(self):
        """Test successful payment demand analysis."""
        texto = """
        INTIMACIÓN DE PAGO
        
        Se intima al demandado para que PAGUE EN EL TÉRMINO DE 10 DÍAS
        la suma de $125.000, bajo apercibimiento de EMBARGO.
        
        Fecha: 20/03/2024
        """
        
        resultado = _analizar_intimacion_pago(texto)
        
        assert "error" not in resultado
        assert resultado["tipo_hito"] == "intimacion_pago"
        assert resultado["monto_intimado"] == "125.000"
        assert resultado["plazo_pago"] == "10 días"
        assert resultado["apercibimiento"] == "embargo"
        assert resultado["fecha_intimacion"] == "20/03/2024"
    
    def test_analizar_embargo_general(self):
        """Test analysis of general embargo."""
        texto = """
        EMBARGO GENERAL
        
        Se ordena INHIBICIÓN GENERAL del deudor hasta la suma de $125.000.
        Se embarga CUENTA BANCARIA N° 123456.
        DEPOSITARIO: María González
        """
        
        resultado = _analizar_embargo(texto)
        
        assert "error" not in resultado
        assert resultado["tipo_hito"] == "embargo"
        assert resultado["tipo_embargo"] == "inhibicion_general"
        assert resultado["monto_embargo"] == "125.000"
        assert resultado["depositario"] == "María González"
        assert len(resultado["bienes_embargados"]) > 0
    
    def test_analizar_subasta_programada(self):
        """Test analysis of scheduled auction."""
        texto = """
        SUBASTA PÚBLICA
        
        MARTILLERO PÚBLICO: Dr. Carlos Martínez
        BASE DE SUBASTA: $80.000
        FECHA: EL DÍA 15/04/2024
        """
        
        resultado = _analizar_subasta(texto)
        
        assert "error" not in resultado
        assert resultado["tipo_hito"] == "subasta"
        assert resultado["martillero"] == "Dr. Carlos Martínez"
        assert resultado["base_subasta"] == "80.000"
        assert resultado["fecha_subasta"] == "15/04/2024"
        assert resultado["estado"] == "programada"
    
    def test_analizar_subasta_desierta(self):
        """Test analysis of failed auction."""
        texto = """
        SUBASTA DESIERTA
        
        La subasta resultó DESIERTA por falta de oferentes.
        """
        
        resultado = _analizar_subasta(texto)
        
        assert resultado["estado"] == "desierta"
    
    def test_analizar_hito_generico(self):
        """Test generic milestone analysis."""
        texto = "INCIDENTE DE EJECUCIÓN: Se presenta tercería de dominio sobre el inmueble embargado."
        
        resultado = _analizar_hito_generico("incidente", texto)
        
        assert "error" not in resultado
        assert resultado["tipo_hito"] == "incidente"
        assert resultado["longitud_texto"] == len(texto)
        assert len(resultado["palabras_clave"]) > 0
    
    def test_generar_resumen_ejecucion_cobrado(self):
        """Test execution summary for successful collection."""
        resultado_completo = {
            "hitos_identificados": ["liquidacion", "intimacion_pago", "pago"],
            "errores": [],
            "liquidacion": {
                "montos_identificados": {"suma total": "125.000"}
            },
            "pago": {
                "monto_pagado": "125.000"
            }
        }
        
        resumen = _generar_resumen_ejecucion(resultado_completo)
        
        assert resumen["hitos_procesados"] == 3
        assert resumen["hitos_exitosos"] == 3
        assert resumen["hitos_con_error"] == 0
        assert resumen["estado_ejecucion"] == "cobrado"
        assert resumen["efectividad_cobro"] == "exitosa"
        assert resumen["monto_total_ejecutado"] == "125.000"
    
    def test_generar_resumen_ejecucion_embargado(self):
        """Test execution summary for embargo stage."""
        resultado_completo = {
            "hitos_identificados": ["liquidacion", "intimacion_pago", "embargo"],
            "errores": [],
            "embargo": {
                "tipo_embargo": "especifico",
                "monto_embargo": "125.000"
            }
        }
        
        resumen = _generar_resumen_ejecucion(resultado_completo)
        
        assert resumen["estado_ejecucion"] == "bienes_embargados"
        assert any("subasta" in paso for paso in resumen["proximos_pasos"])
    
    def test_generar_resumen_ejecucion_dificultades(self):
        """Test execution summary with collection difficulties."""
        resultado_completo = {
            "hitos_identificados": ["liquidacion", "embargo", "subasta"],
            "errores": [],
            "subasta": {
                "estado": "desierta"
            }
        }
        
        resumen = _generar_resumen_ejecucion(resultado_completo)
        
        assert resumen["estado_ejecucion"] == "dificultades_cobro"
        assert resumen["efectividad_cobro"] == "baja"
        assert any("otros bienes" in paso for paso in resumen["proximos_pasos"])
    
    @patch('enjambres.ejecucion_enjambre._identificar_hitos_ejecucion')
    @patch('enjambres.ejecucion_enjambre._analizar_liquidacion')
    @patch('enjambres.ejecucion_enjambre._analizar_intimacion_pago')
    def test_analizar_ejecucion_completa_success(self, mock_intimacion, mock_liquidacion, mock_identificar):
        """Test successful complete execution analysis."""
        mock_identificar.return_value = {
            "liquidacion": "LIQUIDACIÓN: Se aprueba...",
            "intimacion_pago": "INTIMACIÓN: Pague en 5 días..."
        }
        mock_liquidacion.return_value = {"estado_aprobacion": "aprobada"}
        mock_intimacion.return_value = {"monto_intimado": "125.000"}
        
        resultado = analizar_ejecucion_completa("Ollama", "Texto completo de ejecución")
        
        assert "error" not in resultado
        assert resultado["etapa"] == "ejecucion"
        assert "liquidacion" in resultado["hitos_identificados"]
        assert "intimacion_pago" in resultado["hitos_identificados"]
        assert "liquidacion" in resultado
        assert "intimacion_pago" in resultado
        assert "resumen_ejecucion" in resultado
    
    @patch('enjambres.ejecucion_enjambre._identificar_hitos_ejecucion')
    @patch('enjambres.ejecucion_enjambre.analizar_etapa_ejecucion')
    def test_analizar_ejecucion_completa_sin_hitos(self, mock_analizar, mock_identificar):
        """Test complete execution analysis with no specific milestones."""
        mock_identificar.return_value = {}
        mock_analizar.return_value = {"analisis_general": "Análisis general"}
        
        resultado = analizar_ejecucion_completa("Ollama", "Texto sin hitos específicos")
        
        assert "error" not in resultado
        assert "analisis_general" in resultado["hitos_identificados"]
        assert "analisis_general" in resultado
    
    @patch('enjambres.ejecucion_enjambre._identificar_hitos_ejecucion')
    def test_analizar_ejecucion_completa_exception(self, mock_identificar):
        """Test complete execution analysis with exception."""
        mock_identificar.side_effect = Exception("Identification failed")
        
        resultado = analizar_ejecucion_completa("Ollama", "Texto problemático")
        
        assert "error" in resultado
        assert "Identification failed" in resultado["error"]

if __name__ == "__main__":
    pytest.main([__file__])