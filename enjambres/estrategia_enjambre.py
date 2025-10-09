# enjambres/estrategia_enjambre.py
import os
import sys
import json
from datetime import datetime
import asyncio

# Hack para permitir importaciones desde el directorio raíz del proyecto
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import agent_invoker

# --- Constantes de Prompts ---
PROMPT_ESTRATEGIA_FINAL_PATH = "prompts/prompt_agente_estrategia_final.txt"

def generar_analisis_global(proveedor: str, analisis_completos: dict) -> dict:
    """
    Invoca al Agente de Estrategia Final para realizar un meta-análisis de todos
    los outputs de los enjambres anteriores y producir el informe final.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        analisis_completos: Diccionario masivo con los outputs de todos los enjambres
        
    Returns:
        Diccionario con el análisis estratégico global
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ESTRATEGIA_FINAL_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del estratega final."}

    contexto = {
        "analisis_completos": analisis_completos,
        "timestamp_analisis": datetime.now().isoformat()
    }
    
    print("INFO: [Estrategia Enjambre] Iniciando análisis estratégico global...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        
        if resultado:
            # Agregar metadatos del análisis estratégico
            resultado["metadata_estrategia"] = {
                "timestamp_analisis": datetime.now().isoformat(),
                "enjambres_analizados": list(analisis_completos.keys()),
                "total_etapas_procesadas": len(analisis_completos),
                "tipo_analisis": "meta_estrategico"
            }
            return resultado
        else:
            return {"error": "El agente estratega final no devolvió un resultado válido."}
            
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'generar_analisis_global'. Razón: {e}")
        return {"error": str(e)}def g
enerar_estrategia_completa(proveedor: str, analisis_completos: dict, 
                              contexto_adicional: dict = None) -> dict:
    """
    Función principal que genera una estrategia legal completa basada en todos
    los análisis de las etapas procesales.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        analisis_completos: Todos los análisis de los enjambres
        contexto_adicional: Información adicional del caso (opcional)
        
    Returns:
        Diccionario con la estrategia legal completa
    """
    print("INFO: [Estrategia Enjambre] Iniciando generación de estrategia completa...")
    
    resultado_estrategia = {
        "tipo_analisis": "estrategia_completa",
        "timestamp_analisis": datetime.now().isoformat(),
        "resumen_ejecutivo": {},
        "analisis_estrategico": {},
        "recomendaciones": {},
        "errores": []
    }
    
    try:
        # Paso 1: Validar y preparar datos de entrada
        datos_validados = _validar_analisis_entrada(analisis_completos)
        
        if datos_validados["errores"]:
            resultado_estrategia["errores"].extend(datos_validados["errores"])
        
        # Paso 2: Generar resumen ejecutivo del caso
        print("INFO: [Estrategia Enjambre] Generando resumen ejecutivo...")
        resultado_estrategia["resumen_ejecutivo"] = _generar_resumen_ejecutivo(
            datos_validados["analisis_validos"]
        )
        
        # Paso 3: Realizar análisis estratégico usando IA
        if datos_validados["analisis_validos"]:
            print("INFO: [Estrategia Enjambre] Realizando análisis estratégico con IA...")
            analisis_ia = generar_analisis_global(proveedor, datos_validados["analisis_validos"])
            
            if "error" not in analisis_ia:
                resultado_estrategia["analisis_estrategico"] = analisis_ia
            else:
                resultado_estrategia["errores"].append(f"Análisis IA: {analisis_ia['error']}")
                # Generar análisis de respaldo sin IA
                resultado_estrategia["analisis_estrategico"] = _generar_analisis_respaldo(
                    datos_validados["analisis_validos"]
                )
        else:
            resultado_estrategia["errores"].append("No hay análisis válidos para procesar")
            return resultado_estrategia
        
        # Paso 4: Generar recomendaciones estratégicas
        print("INFO: [Estrategia Enjambre] Generando recomendaciones estratégicas...")
        resultado_estrategia["recomendaciones"] = _generar_recomendaciones_estrategicas(
            resultado_estrategia["resumen_ejecutivo"],
            resultado_estrategia["analisis_estrategico"],
            contexto_adicional
        )
        
        # Paso 5: Calcular métricas de confianza
        resultado_estrategia["metricas_confianza"] = _calcular_metricas_confianza(
            datos_validados, resultado_estrategia
        )
        
        print(f"INFO: [Estrategia Enjambre] Estrategia completa generada. Errores: {len(resultado_estrategia['errores'])}")
        
        return resultado_estrategia
        
    except Exception as e:
        print(f"ERROR: Falló la generación de estrategia completa. Razón: {e}")
        return {"error": f"Error en generación de estrategia: {str(e)}"}

def _validar_analisis_entrada(analisis_completos: dict) -> dict:
    """
    Valida y filtra los análisis de entrada para asegurar calidad de datos.
    
    Args:
        analisis_completos: Diccionario con todos los análisis
        
    Returns:
        Diccionario con análisis validados y errores encontrados
    """
    resultado_validacion = {
        "analisis_validos": {},
        "analisis_con_errores": {},
        "errores": [],
        "estadisticas": {
            "total_recibidos": len(analisis_completos),
            "validos": 0,
            "con_errores": 0,
            "vacios": 0
        }
    }
    
    for etapa, analisis in analisis_completos.items():
        if not analisis:
            resultado_validacion["estadisticas"]["vacios"] += 1
            resultado_validacion["errores"].append(f"Análisis vacío para etapa: {etapa}")
            continue
        
        if isinstance(analisis, dict) and "error" in analisis:
            resultado_validacion["analisis_con_errores"][etapa] = analisis
            resultado_validacion["estadisticas"]["con_errores"] += 1
            resultado_validacion["errores"].append(f"Error en {etapa}: {analisis['error']}")
            continue
        
        # Validar que el análisis tenga contenido mínimo
        if isinstance(analisis, dict) and len(analisis) > 1:
            resultado_validacion["analisis_validos"][etapa] = analisis
            resultado_validacion["estadisticas"]["validos"] += 1
        else:
            resultado_validacion["estadisticas"]["vacios"] += 1
            resultado_validacion["errores"].append(f"Análisis insuficiente para etapa: {etapa}")
    
    return resultado_validacion

def _generar_resumen_ejecutivo(analisis_validos: dict) -> dict:
    """
    Genera un resumen ejecutivo del caso basado en todos los análisis válidos.
    
    Args:
        analisis_validos: Análisis validados de todas las etapas
        
    Returns:
        Diccionario con el resumen ejecutivo
    """
    resumen = {
        "estado_procesal_actual": "indeterminado",
        "etapas_completadas": list(analisis_validos.keys()),
        "total_etapas_analizadas": len(analisis_validos),
        "puntos_fuertes_caso": [],
        "puntos_debiles_caso": [],
        "resultado_probable": "indeterminado",
        "nivel_complejidad": "medio"
    }
    
    # Determinar estado procesal actual basado en las etapas presentes
    if "ejecucion" in analisis_validos:
        resumen["estado_procesal_actual"] = "ejecucion"
    elif "apelacion" in analisis_validos:
        resumen["estado_procesal_actual"] = "apelacion"
    elif "sentencia" in analisis_validos or "decision" in analisis_validos:
        resumen["estado_procesal_actual"] = "sentenciado"
    elif "alegatos" in analisis_validos:
        resumen["estado_procesal_actual"] = "alegatos"
    elif "prueba" in analisis_validos or "etapa_probatoria" in analisis_validos:
        resumen["estado_procesal_actual"] = "prueba"
    elif "replica" in analisis_validos:
        resumen["estado_procesal_actual"] = "replica"
    elif "contestacion" in analisis_validos:
        resumen["estado_procesal_actual"] = "contestacion"
    elif "demanda" in analisis_validos:
        resumen["estado_procesal_actual"] = "demanda"
    
    # Extraer puntos fuertes y débiles de cada etapa
    for etapa, analisis in analisis_validos.items():
        if isinstance(analisis, dict):
            # Buscar indicadores de fortaleza
            if "fortaleza" in str(analisis).lower() and "alta" in str(analisis).lower():
                resumen["puntos_fuertes_caso"].append(f"Fortaleza en {etapa}")
            
            # Buscar indicadores de debilidad
            if "debilidad" in str(analisis).lower() or "riesgo" in str(analisis).lower():
                resumen["puntos_debiles_caso"].append(f"Riesgo identificado en {etapa}")
            
            # Buscar resultado específico de sentencia
            if etapa in ["sentencia", "decision"] and "parte_resolutiva" in analisis:
                if "hace lugar" in str(analisis["parte_resolutiva"]).lower():
                    resumen["resultado_probable"] = "favorable"
                elif "rechaza" in str(analisis["parte_resolutiva"]).lower():
                    resumen["resultado_probable"] = "desfavorable"
    
    # Determinar nivel de complejidad
    if len(analisis_validos) >= 5:
        resumen["nivel_complejidad"] = "alto"
    elif len(analisis_validos) <= 2:
        resumen["nivel_complejidad"] = "bajo"
    
    return resumendef _gen
erar_analisis_respaldo(analisis_validos: dict) -> dict:
    """
    Genera un análisis estratégico de respaldo sin usar IA externa.
    
    Args:
        analisis_validos: Análisis validados de todas las etapas
        
    Returns:
        Diccionario con análisis estratégico básico
    """
    analisis_respaldo = {
        "tipo_analisis": "respaldo_sin_ia",
        "evaluacion_riesgos": {},
        "estado_procesal_actual": "indeterminado",
        "proximos_pasos_sugeridos": [],
        "fortaleza_caso_general": "media"
    }
    
    # Evaluar riesgos por etapa
    riesgos_identificados = []
    fortalezas_identificadas = []
    
    for etapa, analisis in analisis_validos.items():
        if isinstance(analisis, dict):
            # Análisis de riesgos básico
            if "error" in str(analisis).lower():
                riesgos_identificados.append(f"Problemas en análisis de {etapa}")
            
            if etapa == "apelacion":
                if "probabilidad_exito" in analisis:
                    prob = str(analisis["probabilidad_exito"]).lower()
                    if "baja" in prob:
                        riesgos_identificados.append("Baja probabilidad de éxito en apelación")
                    elif "alta" in prob:
                        fortalezas_identificadas.append("Alta probabilidad de éxito en apelación")
            
            if etapa == "ejecucion":
                if "efectividad_cobro" in analisis:
                    efect = str(analisis["efectividad_cobro"]).lower()
                    if "baja" in efect:
                        riesgos_identificados.append("Dificultades en el cobro")
                    elif "exitosa" in efect:
                        fortalezas_identificadas.append("Cobro exitoso")
    
    analisis_respaldo["evaluacion_riesgos"] = {
        "riesgos_identificados": riesgos_identificados,
        "fortalezas_identificadas": fortalezas_identificadas,
        "nivel_riesgo_general": "medio"
    }
    
    # Determinar próximos pasos basados en etapas presentes
    if "ejecucion" in analisis_validos:
        analisis_respaldo["proximos_pasos_sugeridos"].append("Monitorear proceso de ejecución")
        analisis_respaldo["proximos_pasos_sugeridos"].append("Evaluar efectividad de medidas ejecutorias")
    elif "apelacion" in analisis_validos:
        analisis_respaldo["proximos_pasos_sugeridos"].append("Preparar argumentos para audiencia de apelación")
        analisis_respaldo["proximos_pasos_sugeridos"].append("Evaluar posibilidad de acuerdo")
    elif "sentencia" in analisis_validos or "decision" in analisis_validos:
        analisis_respaldo["proximos_pasos_sugeridos"].append("Evaluar si apelar la sentencia")
        analisis_respaldo["proximos_pasos_sugeridos"].append("Preparar ejecución si es favorable")
    else:
        analisis_respaldo["proximos_pasos_sugeridos"].append("Continuar con el proceso según cronograma")
    
    # Evaluar fortaleza general del caso
    if len(fortalezas_identificadas) > len(riesgos_identificados):
        analisis_respaldo["fortaleza_caso_general"] = "alta"
    elif len(riesgos_identificados) > len(fortalezas_identificadas):
        analisis_respaldo["fortaleza_caso_general"] = "baja"
    
    return analisis_respaldo

def _generar_recomendaciones_estrategicas(resumen_ejecutivo: dict, 
                                        analisis_estrategico: dict,
                                        contexto_adicional: dict = None) -> dict:
    """
    Genera recomendaciones estratégicas específicas basadas en el análisis completo.
    
    Args:
        resumen_ejecutivo: Resumen ejecutivo del caso
        analisis_estrategico: Análisis estratégico detallado
        contexto_adicional: Contexto adicional del caso
        
    Returns:
        Diccionario con recomendaciones estratégicas
    """
    recomendaciones = {
        "recomendaciones_inmediatas": [],
        "recomendaciones_mediano_plazo": [],
        "recomendaciones_contingencia": [],
        "propuesta_borrador_escrito": None,
        "consideraciones_especiales": []
    }
    
    estado_actual = resumen_ejecutivo.get("estado_procesal_actual", "indeterminado")
    
    # Recomendaciones basadas en el estado procesal
    if estado_actual == "ejecucion":
        recomendaciones["recomendaciones_inmediatas"].extend([
            "Monitorear cumplimiento de intimaciones de pago",
            "Verificar efectividad de medidas cautelares",
            "Evaluar solvencia del deudor"
        ])
        recomendaciones["recomendaciones_mediano_plazo"].extend([
            "Considerar acuerdo de pago si hay dificultades de cobro",
            "Explorar otros bienes embargables"
        ])
    
    elif estado_actual == "apelacion":
        recomendaciones["recomendaciones_inmediatas"].extend([
            "Revisar fundamentos del recurso de apelación",
            "Preparar argumentos para audiencia",
            "Evaluar jurisprudencia aplicable"
        ])
        recomendaciones["recomendaciones_contingencia"].extend([
            "Preparar estrategia si se confirma la sentencia",
            "Evaluar recursos extraordinarios disponibles"
        ])
    
    elif estado_actual == "sentenciado":
        recomendaciones["recomendaciones_inmediatas"].extend([
            "Analizar si la sentencia es apelable",
            "Evaluar fundamentos para eventual recurso",
            "Calcular plazos procesales"
        ])
        
        if resumen_ejecutivo.get("resultado_probable") == "favorable":
            recomendaciones["recomendaciones_mediano_plazo"].append("Preparar ejecución de sentencia")
        else:
            recomendaciones["recomendaciones_mediano_plazo"].append("Evaluar viabilidad de apelación")
    
    elif estado_actual in ["prueba", "alegatos"]:
        recomendaciones["recomendaciones_inmediatas"].extend([
            "Revisar fortaleza de la prueba producida",
            "Preparar alegatos finales sólidos",
            "Identificar puntos débiles del contrario"
        ])
    
    # Recomendaciones basadas en puntos débiles identificados
    puntos_debiles = resumen_ejecutivo.get("puntos_debiles_caso", [])
    if puntos_debiles:
        recomendaciones["consideraciones_especiales"].append(
            f"Atender especialmente: {', '.join(puntos_debiles)}"
        )
    
    # Recomendaciones basadas en análisis estratégico
    if isinstance(analisis_estrategico, dict):
        if "proximos_pasos_sugeridos" in analisis_estrategico:
            pasos_ia = analisis_estrategico["proximos_pasos_sugeridos"]
            if isinstance(pasos_ia, list):
                recomendaciones["recomendaciones_inmediatas"].extend(pasos_ia[:3])
        
        if "propuesta_borrador_escrito" in analisis_estrategico:
            recomendaciones["propuesta_borrador_escrito"] = analisis_estrategico["propuesta_borrador_escrito"]
    
    # Eliminar duplicados
    for key in ["recomendaciones_inmediatas", "recomendaciones_mediano_plazo", "recomendaciones_contingencia"]:
        recomendaciones[key] = list(set(recomendaciones[key]))
    
    return recomendaciones

def _calcular_metricas_confianza(datos_validados: dict, resultado_estrategia: dict) -> dict:
    """
    Calcula métricas de confianza para el análisis estratégico.
    
    Args:
        datos_validados: Datos de validación de entrada
        resultado_estrategia: Resultado del análisis estratégico
        
    Returns:
        Diccionario con métricas de confianza
    """
    metricas = {
        "confianza_general": 0.0,
        "completitud_analisis": 0.0,
        "calidad_datos": 0.0,
        "factores_confianza": [],
        "factores_riesgo": []
    }
    
    stats = datos_validados["estadisticas"]
    
    # Calcular completitud del análisis
    if stats["total_recibidos"] > 0:
        metricas["completitud_analisis"] = stats["validos"] / stats["total_recibidos"]
    
    # Calcular calidad de datos
    total_procesados = stats["validos"] + stats["con_errores"]
    if total_procesados > 0:
        metricas["calidad_datos"] = stats["validos"] / total_procesados
    
    # Factores que aumentan la confianza
    if metricas["completitud_analisis"] > 0.8:
        metricas["factores_confianza"].append("Alta completitud de análisis")
    
    if metricas["calidad_datos"] > 0.9:
        metricas["factores_confianza"].append("Alta calidad de datos")
    
    if stats["validos"] >= 3:
        metricas["factores_confianza"].append("Múltiples etapas analizadas")
    
    # Factores que reducen la confianza
    if stats["con_errores"] > stats["validos"]:
        metricas["factores_riesgo"].append("Más errores que análisis válidos")
    
    if len(resultado_estrategia.get("errores", [])) > 2:
        metricas["factores_riesgo"].append("Múltiples errores en el procesamiento")
    
    if metricas["completitud_analisis"] < 0.5:
        metricas["factores_riesgo"].append("Baja completitud de análisis")
    
    # Calcular confianza general
    base_confianza = (metricas["completitud_analisis"] + metricas["calidad_datos"]) / 2
    
    # Ajustar por factores
    ajuste_positivo = len(metricas["factores_confianza"]) * 0.1
    ajuste_negativo = len(metricas["factores_riesgo"]) * 0.15
    
    metricas["confianza_general"] = max(0.0, min(1.0, base_confianza + ajuste_positivo - ajuste_negativo))
    
    return metricas