# enjambres/ejecucion_enjambre.py
import os
import sys
import json
from datetime import datetime
import asyncio

# Hack para permitir importaciones desde el directorio raíz del proyecto
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import agent_invoker

# --- Constantes de Prompts ---
PROMPT_ANALIZADOR_EJECUCION_PATH = "prompts/prompt_agente_analizador_ejecucion.txt"

def analizar_etapa_ejecucion(proveedor: str, texto_ejecucion: str) -> dict:
    """
    Invoca al Agente Analizador para identificar hitos como aprobación de liquidación,
    intimaciones de pago, embargos, subastas, etc.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_ejecucion: Texto de la etapa de ejecución
        
    Returns:
        Diccionario con el análisis estructurado de la etapa de ejecución
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_EJECUCION_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de ejecución."}

    contexto = {"contexto_documental_consolidado": texto_ejecucion}
    
    print("INFO: [Ejecucion Enjambre] Iniciando análisis de etapa de ejecución...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        
        if resultado:
            # Agregar metadatos del análisis
            resultado["metadata_analisis"] = {
                "timestamp_analisis": datetime.now().isoformat(),
                "longitud_texto": len(texto_ejecucion),
                "etapa": "ejecucion"
            }
            return resultado
        else:
            return {"error": "El agente analizador de ejecución no devolvió un resultado válido."}
            
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_etapa_ejecucion'. Razón: {e}")
        return {"error": str(e)}def 
analizar_ejecucion_completa(proveedor: str, texto_ejecucion: str) -> dict:
    """
    Función principal que analiza toda la etapa de ejecución, identificando
    todos los hitos y procedimientos ejecutorios.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_ejecucion: Texto completo de la etapa de ejecución
        
    Returns:
        Diccionario con análisis completo de la etapa de ejecución
    """
    print("INFO: [Ejecucion Enjambre] Iniciando análisis completo de etapa de ejecución...")
    
    resultado_completo = {
        "etapa": "ejecucion",
        "timestamp_analisis": datetime.now().isoformat(),
        "hitos_identificados": [],
        "resumen_ejecucion": {},
        "errores": []
    }
    
    try:
        # Identificar diferentes hitos de la ejecución
        hitos_ejecucion = _identificar_hitos_ejecucion(texto_ejecucion)
        
        # Analizar cada hito identificado
        for tipo_hito, contenido_hito in hitos_ejecucion.items():
            print(f"INFO: [Ejecucion Enjambre] Analizando hito: {tipo_hito}")
            
            try:
                if tipo_hito == "liquidacion":
                    resultado_hito = _analizar_liquidacion(contenido_hito)
                elif tipo_hito == "intimacion_pago":
                    resultado_hito = _analizar_intimacion_pago(contenido_hito)
                elif tipo_hito == "embargo":
                    resultado_hito = _analizar_embargo(contenido_hito)
                elif tipo_hito == "subasta":
                    resultado_hito = _analizar_subasta(contenido_hito)
                else:
                    # Análisis genérico para otros hitos
                    resultado_hito = _analizar_hito_generico(tipo_hito, contenido_hito)
                
                if "error" not in resultado_hito:
                    resultado_completo[tipo_hito] = resultado_hito
                    resultado_completo["hitos_identificados"].append(tipo_hito)
                else:
                    resultado_completo["errores"].append(f"{tipo_hito}: {resultado_hito['error']}")
                    
            except Exception as e:
                error_msg = f"Error analizando {tipo_hito}: {str(e)}"
                resultado_completo["errores"].append(error_msg)
                print(f"WARNING: [Ejecucion Enjambre] {error_msg}")
        
        # Si no se identificaron hitos específicos, hacer análisis general
        if not hitos_ejecucion:
            print("INFO: [Ejecucion Enjambre] No se identificaron hitos específicos, realizando análisis general...")
            resultado_general = analizar_etapa_ejecucion(proveedor, texto_ejecucion)
            
            if "error" not in resultado_general:
                resultado_completo["analisis_general"] = resultado_general
                resultado_completo["hitos_identificados"].append("analisis_general")
            else:
                resultado_completo["errores"].append(f"Análisis general: {resultado_general['error']}")
        
        # Generar resumen de ejecución
        resultado_completo["resumen_ejecucion"] = _generar_resumen_ejecucion(resultado_completo)
        
        print(f"INFO: [Ejecucion Enjambre] Análisis completado. Hitos identificados: {len(resultado_completo['hitos_identificados'])}")
        
        return resultado_completo
        
    except Exception as e:
        print(f"ERROR: Falló el análisis de etapa de ejecución. Razón: {e}")
        return {"error": f"Error en análisis de etapa de ejecución: {str(e)}"}

def _identificar_hitos_ejecucion(texto: str) -> dict:
    """
    Identifica los diferentes hitos de la etapa de ejecución.
    
    Args:
        texto: Texto completo de la etapa de ejecución
        
    Returns:
        Diccionario con los hitos identificados
    """
    import re
    
    hitos = {}
    
    # Patrones para identificar diferentes hitos de ejecución
    patrones_hitos = {
        "liquidacion": [
            r"(?i)(LIQUIDACIÓN|PLANILLA\s+DE\s+LIQUIDACIÓN)",
            r"(?i)(APRUEBA\s+LA\s+LIQUIDACIÓN|LIQUIDA\s+LA\s+SUMA)",
            r"(?i)(CAPITAL.*?\$.*?INTERESES.*?\$|SUMA\s+TOTAL.*?\$)"
        ],
        "intimacion_pago": [
            r"(?i)(INTIMACIÓN\s+DE\s+PAGO|INTIMA\s+DE\s+PAGO)",
            r"(?i)(PAGUE\s+EN\s+EL\s+TÉRMINO|ABONE\s+LA\s+SUMA)",
            r"(?i)(BAJO\s+APERCIBIMIENTO\s+DE\s+EMBARGO)"
        ],
        "embargo": [
            r"(?i)(EMBARGO|TRABA\s+EMBARGO)",
            r"(?i)(EMBARGA.*?BIENES|ORDENA\s+EL\s+EMBARGO)",
            r"(?i)(DEPOSITARIO\s+JUDICIAL|INHIBICIÓN\s+GENERAL)"
        ],
        "subasta": [
            r"(?i)(SUBASTA|REMATE)",
            r"(?i)(ORDENA\s+LA\s+SUBASTA|SAQUE\s+A\s+REMATE)",
            r"(?i)(MARTILLERO\s+PÚBLICO|BASE\s+DE\s+SUBASTA)"
        ],
        "pago": [
            r"(?i)(PAGO\s+EFECTUADO|CONSIGNA\s+LA\s+SUMA)",
            r"(?i)(DEPOSITA.*?\$|ABONA.*?\$)",
            r"(?i)(CANCELACIÓN\s+DE\s+LA\s+DEUDA)"
        ],
        "incidente": [
            r"(?i)(INCIDENTE\s+DE\s+EJECUCIÓN|TERCERÍA)",
            r"(?i)(EXCEPCIÓN\s+DE\s+INHABILIDAD|NULIDAD\s+DE\s+ACTUACIONES)",
            r"(?i)(SUSPENDE\s+LA\s+EJECUCIÓN)"
        ]
    }
    
    # Buscar cada tipo de hito
    for tipo_hito, lista_patrones in patrones_hitos.items():
        for patron in lista_patrones:
            matches = list(re.finditer(patron, texto, re.MULTILINE))
            if matches:
                # Tomar el primer match como inicio del hito
                inicio = matches[0].start()
                
                # Buscar el final del hito (próximo hito o final del texto)
                fin = len(texto)
                for otro_tipo, otros_patrones in patrones_hitos.items():
                    if otro_tipo != tipo_hito:
                        for otro_patron in otros_patrones:
                            otros_matches = list(re.finditer(otro_patron, texto[inicio+100:], re.MULTILINE))
                            if otros_matches:
                                posible_fin = inicio + 100 + otros_matches[0].start()
                                if posible_fin < fin:
                                    fin = posible_fin
                
                # Extraer la sección del hito
                seccion_hito = texto[inicio:fin].strip()
                if len(seccion_hito) > 50:  # Solo si tiene contenido suficiente
                    hitos[tipo_hito] = seccion_hito
                break
    
    return hitosdef _anal
izar_liquidacion(texto_liquidacion: str) -> dict:
    """Analiza una liquidación de sentencia."""
    import re
    
    try:
        resultado = {
            "tipo_hito": "liquidacion",
            "montos_identificados": {},
            "fecha_liquidacion": None,
            "estado_aprobacion": "pendiente",
            "detalles": []
        }
        
        # Buscar montos
        patrones_montos = [
            r"(?i)CAPITAL.*?\$\s*([\d.,]+)",
            r"(?i)INTERESES.*?\$\s*([\d.,]+)",
            r"(?i)SUMA\s+TOTAL.*?\$\s*([\d.,]+)",
            r"(?i)COSTAS.*?\$\s*([\d.,]+)"
        ]
        
        for patron in patrones_montos:
            matches = re.findall(patron, texto_liquidacion)
            if matches:
                tipo_monto = patron.split(r'.*?\$')[0].replace('(?i)', '').replace('\\s+', ' ')
                resultado["montos_identificados"][tipo_monto.lower()] = matches[0]
        
        # Buscar estado de aprobación
        if re.search(r"(?i)(APRUEBA\s+LA\s+LIQUIDACIÓN|HOMOLOGA)", texto_liquidacion):
            resultado["estado_aprobacion"] = "aprobada"
        elif re.search(r"(?i)(RECHAZA|OBSERVA)", texto_liquidacion):
            resultado["estado_aprobacion"] = "rechazada"
        
        # Buscar fecha
        fecha_match = re.search(r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", texto_liquidacion)
        if fecha_match:
            resultado["fecha_liquidacion"] = fecha_match.group(1)
        
        return resultado
        
    except Exception as e:
        return {"error": f"Error analizando liquidación: {str(e)}"}

def _analizar_intimacion_pago(texto_intimacion: str) -> dict:
    """Analiza una intimación de pago."""
    import re
    
    try:
        resultado = {
            "tipo_hito": "intimacion_pago",
            "monto_intimado": None,
            "plazo_pago": None,
            "apercibimiento": None,
            "fecha_intimacion": None
        }
        
        # Buscar monto intimado
        monto_match = re.search(r"(?i)(?:PAGUE|ABONE).*?\$\s*([\d.,]+)", texto_intimacion)
        if monto_match:
            resultado["monto_intimado"] = monto_match.group(1)
        
        # Buscar plazo
        plazo_match = re.search(r"(?i)(?:EN\s+EL\s+TÉRMINO\s+DE|DENTRO\s+DE)\s*(\d+)\s*DÍAS", texto_intimacion)
        if plazo_match:
            resultado["plazo_pago"] = f"{plazo_match.group(1)} días"
        
        # Buscar apercibimiento
        if re.search(r"(?i)EMBARGO", texto_intimacion):
            resultado["apercibimiento"] = "embargo"
        elif re.search(r"(?i)EJECUCIÓN", texto_intimacion):
            resultado["apercibimiento"] = "ejecucion_forzada"
        
        # Buscar fecha
        fecha_match = re.search(r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", texto_intimacion)
        if fecha_match:
            resultado["fecha_intimacion"] = fecha_match.group(1)
        
        return resultado
        
    except Exception as e:
        return {"error": f"Error analizando intimación: {str(e)}"}

def _analizar_embargo(texto_embargo: str) -> dict:
    """Analiza un embargo."""
    import re
    
    try:
        resultado = {
            "tipo_hito": "embargo",
            "tipo_embargo": "general",
            "bienes_embargados": [],
            "monto_embargo": None,
            "depositario": None,
            "fecha_embargo": None
        }
        
        # Determinar tipo de embargo
        if re.search(r"(?i)INHIBICIÓN\s+GENERAL", texto_embargo):
            resultado["tipo_embargo"] = "inhibicion_general"
        elif re.search(r"(?i)EMBARGO\s+ESPECÍFICO", texto_embargo):
            resultado["tipo_embargo"] = "especifico"
        
        # Buscar bienes embargados
        bienes_patterns = [
            r"(?i)INMUEBLE.*?(?=\n|\.|,)",
            r"(?i)VEHÍCULO.*?(?=\n|\.|,)",
            r"(?i)CUENTA.*?BANCARIA.*?(?=\n|\.|,)",
            r"(?i)SUELDO.*?(?=\n|\.|,)"
        ]
        
        for patron in bienes_patterns:
            matches = re.findall(patron, texto_embargo)
            resultado["bienes_embargados"].extend(matches)
        
        # Buscar monto
        monto_match = re.search(r"(?i)(?:HASTA\s+LA\s+SUMA\s+DE|POR)\s*\$\s*([\d.,]+)", texto_embargo)
        if monto_match:
            resultado["monto_embargo"] = monto_match.group(1)
        
        # Buscar depositario
        depositario_match = re.search(r"(?i)DEPOSITARIO.*?([A-ZÁÉÍÓÚ][a-záéíóú\s]+)", texto_embargo)
        if depositario_match:
            resultado["depositario"] = depositario_match.group(1).strip()
        
        return resultado
        
    except Exception as e:
        return {"error": f"Error analizando embargo: {str(e)}"}

def _analizar_subasta(texto_subasta: str) -> dict:
    """Analiza una subasta o remate."""
    import re
    
    try:
        resultado = {
            "tipo_hito": "subasta",
            "martillero": None,
            "base_subasta": None,
            "fecha_subasta": None,
            "bienes_subasta": [],
            "estado": "programada"
        }
        
        # Buscar martillero
        martillero_match = re.search(r"(?i)MARTILLERO.*?([A-ZÁÉÍÓÚ][a-záéíóú\s]+)", texto_subasta)
        if martillero_match:
            resultado["martillero"] = martillero_match.group(1).strip()
        
        # Buscar base de subasta
        base_match = re.search(r"(?i)BASE.*?\$\s*([\d.,]+)", texto_subasta)
        if base_match:
            resultado["base_subasta"] = base_match.group(1)
        
        # Buscar fecha de subasta
        fecha_match = re.search(r"(?i)(?:EL\s+DÍA|FECHA).*?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", texto_subasta)
        if fecha_match:
            resultado["fecha_subasta"] = fecha_match.group(1)
        
        # Buscar estado
        if re.search(r"(?i)DESIERTA", texto_subasta):
            resultado["estado"] = "desierta"
        elif re.search(r"(?i)ADJUDICA", texto_subasta):
            resultado["estado"] = "adjudicada"
        
        return resultado
        
    except Exception as e:
        return {"error": f"Error analizando subasta: {str(e)}"}

def _analizar_hito_generico(tipo_hito: str, texto_hito: str) -> dict:
    """Analiza un hito genérico de ejecución."""
    try:
        resultado = {
            "tipo_hito": tipo_hito,
            "contenido_resumido": texto_hito[:300] + "..." if len(texto_hito) > 300 else texto_hito,
            "longitud_texto": len(texto_hito),
            "palabras_clave": []
        }
        
        # Extraer palabras clave básicas
        import re
        palabras_importantes = re.findall(r'\b[A-ZÁÉÍÓÚ][a-záéíóú]{4,}\b', texto_hito)
        resultado["palabras_clave"] = list(set(palabras_importantes[:10]))
        
        return resultado
        
    except Exception as e:
        return {"error": f"Error analizando hito {tipo_hito}: {str(e)}"}

def _generar_resumen_ejecucion(resultado_completo: dict) -> dict:
    """
    Genera un resumen ejecutivo de la etapa de ejecución.
    
    Args:
        resultado_completo: Resultado completo del análisis de ejecución
        
    Returns:
        Diccionario con el resumen de la ejecución
    """
    resumen = {
        "hitos_procesados": len(resultado_completo["hitos_identificados"]),
        "hitos_exitosos": len(resultado_completo["hitos_identificados"]),
        "hitos_con_error": len(resultado_completo["errores"]),
        "estado_ejecucion": "en_proceso",
        "monto_total_ejecutado": None,
        "efectividad_cobro": "pendiente_evaluacion",
        "proximos_pasos": []
    }
    
    # Determinar estado de ejecución basado en hitos
    hitos = resultado_completo["hitos_identificados"]
    
    if "pago" in hitos:
        resumen["estado_ejecucion"] = "cobrado"
        resumen["efectividad_cobro"] = "exitosa"
    elif "subasta" in hitos:
        if "subasta" in resultado_completo:
            subasta = resultado_completo["subasta"]
            if subasta.get("estado") == "adjudicada":
                resumen["estado_ejecucion"] = "cobrado_parcial"
                resumen["efectividad_cobro"] = "parcial"
            elif subasta.get("estado") == "desierta":
                resumen["estado_ejecucion"] = "dificultades_cobro"
                resumen["efectividad_cobro"] = "baja"
    elif "embargo" in hitos:
        resumen["estado_ejecucion"] = "bienes_embargados"
    elif "intimacion_pago" in hitos:
        resumen["estado_ejecucion"] = "intimado"
    elif "liquidacion" in hitos:
        resumen["estado_ejecucion"] = "liquidado"
    
    # Extraer monto total si está disponible
    if "liquidacion" in resultado_completo:
        liquidacion = resultado_completo["liquidacion"]
        if "montos_identificados" in liquidacion:
            montos = liquidacion["montos_identificados"]
            if "suma total" in montos:
                resumen["monto_total_ejecutado"] = montos["suma total"]
    
    # Generar próximos pasos basados en el estado
    if resumen["estado_ejecucion"] == "liquidado":
        resumen["proximos_pasos"].append("Proceder con intimación de pago")
    elif resumen["estado_ejecucion"] == "intimado":
        resumen["proximos_pasos"].append("Evaluar cumplimiento del plazo de pago")
        resumen["proximos_pasos"].append("Preparar medidas de embargo si no hay pago")
    elif resumen["estado_ejecucion"] == "bienes_embargados":
        resumen["proximos_pasos"].append("Evaluar procedimiento de subasta")
    elif resumen["estado_ejecucion"] == "dificultades_cobro":
        resumen["proximos_pasos"].append("Buscar otros bienes embargables")
        resumen["proximos_pasos"].append("Evaluar acuerdo de pago")
    
    if resumen["hitos_con_error"] > 0:
        resumen["proximos_pasos"].append("Revisar hitos con errores de análisis")
    
    return resumen