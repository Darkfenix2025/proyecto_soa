# enjambres/apelacion_enjambre.py
import os
import sys
import json
from datetime import datetime
import asyncio

# Hack para permitir importaciones desde el directorio raíz del proyecto
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import agent_invoker

# --- Constantes de Prompts ---
PROMPT_ANALIZADOR_APELACION_PATH = "prompts/prompt_agente_analizador_apelacion.txt"

def analizar_recurso_apelacion(proveedor: str, texto_apelacion: str) -> dict:
    """
    Invoca al Agente Analizador para identificar y resumir los agravios 
    formulados por la parte apelante.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_apelacion: Texto del recurso de apelación
        
    Returns:
        Diccionario con el análisis estructurado del recurso de apelación
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_APELACION_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de apelación."}

    contexto = {"contexto_documental_consolidado": texto_apelacion}
    
    print("INFO: [Apelacion Enjambre] Iniciando análisis de recurso de apelación...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        
        if resultado:
            # Agregar metadatos del análisis
            resultado["metadata_analisis"] = {
                "timestamp_analisis": datetime.now().isoformat(),
                "longitud_texto": len(texto_apelacion),
                "tipo_recurso": "apelacion"
            }
            return resultado
        else:
            return {"error": "El agente analizador de apelación no devolvió un resultado válido."}
            
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_recurso_apelacion'. Razón: {e}")
        return {"error": str(e)}d
ef analizar_etapa_apelacion(proveedor: str, texto_apelacion: str) -> dict:
    """
    Función principal que analiza toda la etapa de apelación, incluyendo 
    la identificación de agravios, fundamentos y probabilidad de éxito.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_apelacion: Texto completo de la etapa de apelación
        
    Returns:
        Diccionario con análisis completo de la etapa de apelación
    """
    print("INFO: [Apelacion Enjambre] Iniciando análisis completo de etapa de apelación...")
    
    resultado_completo = {
        "etapa": "apelacion",
        "timestamp_analisis": datetime.now().isoformat(),
        "componentes_analizados": [],
        "resumen_apelacion": {},
        "errores": []
    }
    
    try:
        # Identificar diferentes componentes de la apelación
        componentes_apelacion = _identificar_componentes_apelacion(texto_apelacion)
        
        # Analizar recurso de apelación principal
        if componentes_apelacion.get("recurso_principal"):
            print("INFO: [Apelacion Enjambre] Analizando recurso principal...")
            resultado_recurso = analizar_recurso_apelacion(
                proveedor, componentes_apelacion["recurso_principal"]
            )
            
            if "error" not in resultado_recurso:
                resultado_completo["recurso_apelacion"] = resultado_recurso
                resultado_completo["componentes_analizados"].append("recurso_principal")
            else:
                resultado_completo["errores"].append(f"Recurso principal: {resultado_recurso['error']}")
        
        # Analizar adhesión a la apelación si existe
        if componentes_apelacion.get("adhesion"):
            print("INFO: [Apelacion Enjambre] Analizando adhesión a la apelación...")
            resultado_adhesion = analizar_recurso_apelacion(
                proveedor, componentes_apelacion["adhesion"]
            )
            
            if "error" not in resultado_adhesion:
                resultado_adhesion["metadata_analisis"]["tipo_recurso"] = "adhesion"
                resultado_completo["adhesion_apelacion"] = resultado_adhesion
                resultado_completo["componentes_analizados"].append("adhesion")
            else:
                resultado_completo["errores"].append(f"Adhesión: {resultado_adhesion['error']}")
        
        # Analizar contestación del recurso si existe
        if componentes_apelacion.get("contestacion_recurso"):
            print("INFO: [Apelacion Enjambre] Analizando contestación del recurso...")
            resultado_contestacion = _analizar_contestacion_recurso(
                proveedor, componentes_apelacion["contestacion_recurso"]
            )
            
            if "error" not in resultado_contestacion:
                resultado_completo["contestacion_recurso"] = resultado_contestacion
                resultado_completo["componentes_analizados"].append("contestacion_recurso")
            else:
                resultado_completo["errores"].append(f"Contestación: {resultado_contestacion['error']}")
        
        # Generar resumen de apelación
        resultado_completo["resumen_apelacion"] = _generar_resumen_apelacion(resultado_completo)
        
        print(f"INFO: [Apelacion Enjambre] Análisis completado. Componentes analizados: {len(resultado_completo['componentes_analizados'])}")
        
        return resultado_completo
        
    except Exception as e:
        print(f"ERROR: Falló el análisis de etapa de apelación. Razón: {e}")
        return {"error": f"Error en análisis de etapa de apelación: {str(e)}"}

def _identificar_componentes_apelacion(texto: str) -> dict:
    """
    Identifica los diferentes componentes de la etapa de apelación.
    
    Args:
        texto: Texto completo de la etapa de apelación
        
    Returns:
        Diccionario con los componentes identificados
    """
    import re
    
    componentes = {}
    
    # Patrones para identificar recurso de apelación principal
    patrones_recurso = [
        r"(?i)(RECURSO\s+DE\s+APELACIÓN|APELA\s+LA\s+SENTENCIA)",
        r"(?i)(EXPRESA\s+AGRAVIOS|FUNDAMENTOS\s+DEL\s+RECURSO)",
        r"(?i)(SE\s+AGRAVIA|CONSIDERA\s+ERRÓNEA)",
        r"(?i)(SOLICITA\s+SE\s+REVOQUE|SOLICITA\s+SE\s+MODIFIQUE)"
    ]
    
    # Patrones para identificar adhesión
    patrones_adhesion = [
        r"(?i)(ADHESIÓN\s+A\s+LA\s+APELACIÓN|SE\s+ADHIERE\s+AL\s+RECURSO)",
        r"(?i)(ADHIERE\s+Y\s+AMPLÍA|ADHESIÓN\s+Y\s+AMPLIACIÓN)"
    ]
    
    # Patrones para identificar contestación del recurso
    patrones_contestacion = [
        r"(?i)(CONTESTA\s+EL\s+RECURSO|RESPONDE\s+AL\s+RECURSO)",
        r"(?i)(CONTESTACIÓN\s+DEL\s+RECURSO|RESPUESTA\s+A\s+LA\s+APELACIÓN)",
        r"(?i)(SOLICITA\s+SE\s+CONFIRME|SOLICITA\s+EL\s+RECHAZO)"
    ]
    
    # Buscar recurso principal
    for patron in patrones_recurso:
        matches = list(re.finditer(patron, texto, re.MULTILINE))
        if matches:
            inicio_recurso = matches[0].start()
            
            # Buscar el final del recurso (inicio de adhesión o contestación)
            fin_recurso = len(texto)
            
            # Verificar si hay adhesión después
            for patron_adh in patrones_adhesion:
                adh_matches = list(re.finditer(patron_adh, texto[inicio_recurso+100:], re.MULTILINE))
                if adh_matches:
                    fin_recurso = min(fin_recurso, inicio_recurso + 100 + adh_matches[0].start())
            
            # Verificar si hay contestación después
            for patron_cont in patrones_contestacion:
                cont_matches = list(re.finditer(patron_cont, texto[inicio_recurso+100:], re.MULTILINE))
                if cont_matches:
                    fin_recurso = min(fin_recurso, inicio_recurso + 100 + cont_matches[0].start())
            
            seccion_recurso = texto[inicio_recurso:fin_recurso].strip()
            if len(seccion_recurso) > 100:
                componentes["recurso_principal"] = seccion_recurso
            break
    
    # Buscar adhesión
    for patron in patrones_adhesion:
        matches = list(re.finditer(patron, texto, re.MULTILINE))
        if matches:
            inicio_adhesion = matches[0].start()
            
            # Buscar el final de la adhesión
            fin_adhesion = len(texto)
            
            for patron_cont in patrones_contestacion:
                cont_matches = list(re.finditer(patron_cont, texto[inicio_adhesion+100:], re.MULTILINE))
                if cont_matches:
                    fin_adhesion = inicio_adhesion + 100 + cont_matches[0].start()
                    break
            
            seccion_adhesion = texto[inicio_adhesion:fin_adhesion].strip()
            if len(seccion_adhesion) > 100:
                componentes["adhesion"] = seccion_adhesion
            break
    
    # Buscar contestación del recurso
    for patron in patrones_contestacion:
        matches = list(re.finditer(patron, texto, re.MULTILINE))
        if matches:
            inicio_contestacion = matches[0].start()
            seccion_contestacion = texto[inicio_contestacion:].strip()
            
            if len(seccion_contestacion) > 100:
                componentes["contestacion_recurso"] = seccion_contestacion
            break
    
    return componentesdef _an
alizar_contestacion_recurso(proveedor: str, texto_contestacion: str) -> dict:
    """
    Analiza la contestación del recurso de apelación.
    
    Args:
        proveedor: Proveedor de IA
        texto_contestacion: Texto de la contestación del recurso
        
    Returns:
        Diccionario con el análisis de la contestación
    """
    # Para la contestación, usamos un análisis más simple ya que no tenemos prompt específico
    # En una implementación completa, se podría crear un prompt específico
    
    try:
        # Análisis básico de la contestación
        resultado = {
            "tipo_documento": "contestacion_recurso",
            "argumentos_principales": _extraer_argumentos_contestacion(texto_contestacion),
            "solicitud_principal": _extraer_solicitud_contestacion(texto_contestacion),
            "longitud_texto": len(texto_contestacion),
            "timestamp_analisis": datetime.now().isoformat()
        }
        
        return resultado
        
    except Exception as e:
        return {"error": f"Error analizando contestación del recurso: {str(e)}"}

def _extraer_argumentos_contestacion(texto: str) -> list:
    """Extrae argumentos principales de la contestación del recurso."""
    import re
    
    argumentos = []
    
    # Patrones que indican argumentos de contestación
    patrones_argumentos = [
        r"(?i)(SOLICITA\s+SE\s+CONFIRME.*?)(?=\n\n|\n[A-Z]|$)",
        r"(?i)(LA\s+SENTENCIA\s+ES\s+CORRECTA.*?)(?=\n\n|\n[A-Z]|$)",
        r"(?i)(NO\s+EXISTE\s+AGRAVIO.*?)(?=\n\n|\n[A-Z]|$)",
        r"(?i)(EL\s+RECURSO\s+DEBE\s+SER\s+RECHAZADO.*?)(?=\n\n|\n[A-Z]|$)"
    ]
    
    for patron in patrones_argumentos:
        matches = re.findall(patron, texto, re.MULTILINE | re.DOTALL)
        for match in matches:
            argumento_limpio = re.sub(r'\s+', ' ', match.strip())
            if len(argumento_limpio) > 20:
                argumentos.append(argumento_limpio[:200] + "..." if len(argumento_limpio) > 200 else argumento_limpio)
    
    return argumentos[:5]  # Máximo 5 argumentos principales

def _extraer_solicitud_contestacion(texto: str) -> str:
    """Extrae la solicitud principal de la contestación."""
    import re
    
    # Patrones para identificar la solicitud principal
    patrones_solicitud = [
        r"(?i)(SOLICITA.*?(?:CONFIRME|RECHACE|DESESTIME).*?)(?=\n\n|\n[A-Z]|$)",
        r"(?i)(POR\s+ELLO.*?(?:CONFIRMAR|RECHAZAR|DESESTIMAR).*?)(?=\n\n|\n[A-Z]|$)"
    ]
    
    for patron in patrones_solicitud:
        matches = re.findall(patron, texto, re.MULTILINE | re.DOTALL)
        if matches:
            solicitud = re.sub(r'\s+', ' ', matches[0].strip())
            return solicitud[:300] + "..." if len(solicitud) > 300 else solicitud
    
    return "No se pudo identificar solicitud específica"

def _generar_resumen_apelacion(resultado_completo: dict) -> dict:
    """
    Genera un resumen ejecutivo de la etapa de apelación.
    
    Args:
        resultado_completo: Resultado completo del análisis de apelación
        
    Returns:
        Diccionario con el resumen de la apelación
    """
    resumen = {
        "componentes_procesados": len(resultado_completo["componentes_analizados"]),
        "componentes_exitosos": len(resultado_completo["componentes_analizados"]),
        "componentes_con_error": len(resultado_completo["errores"]),
        "tipo_apelacion": "simple",
        "agravios_principales": [],
        "probabilidad_exito": "pendiente_evaluacion",
        "recomendaciones_estrategicas": []
    }
    
    # Determinar tipo de apelación
    if "adhesion" in resultado_completo["componentes_analizados"]:
        resumen["tipo_apelacion"] = "con_adhesion"
    
    if "contestacion_recurso" in resultado_completo["componentes_analizados"]:
        resumen["tipo_apelacion"] += "_contestada"
    
    # Extraer agravios principales del recurso
    if "recurso_apelacion" in resultado_completo:
        recurso = resultado_completo["recurso_apelacion"]
        
        if isinstance(recurso, dict):
            if "agravios" in recurso:
                resumen["agravios_principales"] = recurso["agravios"]
            elif "puntos_principales" in recurso:
                resumen["agravios_principales"] = recurso["puntos_principales"]
            
            # Evaluar probabilidad de éxito básica
            if "fortaleza_argumentos" in recurso:
                fortaleza = recurso["fortaleza_argumentos"]
                if isinstance(fortaleza, str):
                    if "alta" in fortaleza.lower():
                        resumen["probabilidad_exito"] = "alta"
                    elif "media" in fortaleza.lower():
                        resumen["probabilidad_exito"] = "media"
                    else:
                        resumen["probabilidad_exito"] = "baja"
    
    # Generar recomendaciones estratégicas
    if resumen["componentes_con_error"] > 0:
        resumen["recomendaciones_estrategicas"].append(
            "Revisar componentes con errores de análisis"
        )
    
    if "contestacion_recurso" in resultado_completo:
        resumen["recomendaciones_estrategicas"].append(
            "Preparar dúplica considerando argumentos de la contestación"
        )
    
    if resumen["probabilidad_exito"] == "baja":
        resumen["recomendaciones_estrategicas"].append(
            "Evaluar reforzar argumentos o considerar estrategias alternativas"
        )
    
    if len(resumen["agravios_principales"]) > 5:
        resumen["recomendaciones_estrategicas"].append(
            "Considerar concentrar argumentos en agravios más sólidos"
        )
    
    return resumen