# enjambres/decision_enjambre.py
import os
import sys
import json
from datetime import datetime
import asyncio

# Hack para permitir importaciones desde el directorio raíz del proyecto
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import agent_invoker

# --- Constantes de Prompts ---
PROMPT_ANALIZADOR_ALEGATOS_PATH = "prompts/prompt_agente_analizador_alegatos.txt"
PROMPT_ANALIZADOR_SENTENCIA_PATH = "prompts/prompt_agente_analizador_sentencia.txt"

def analizar_alegatos(proveedor: str, texto_alegatos: str) -> dict:
    """
    Invoca al Agente Analizador para resumir los argumentos principales de cada parte.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_alegatos: Texto con los alegatos de las partes
        
    Returns:
        Diccionario con el análisis estructurado de los alegatos
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_ALEGATOS_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de alegatos."}

    contexto = {"contexto_documental_consolidado": texto_alegatos}
    
    print("INFO: [Decision Enjambre] Iniciando análisis de alegatos...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        return resultado if resultado else {"error": "El agente analizador de alegatos no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_alegatos'. Razón: {e}")
        return {"error": str(e)}d
ef analizar_sentencia(proveedor: str, texto_sentencia: str, nivel: str = "primera_instancia") -> dict:
    """
    Invoca al Agente Analizador para extraer la parte resolutiva, considerandos clave 
    y decisión sobre costas de una sentencia.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_sentencia: Texto de la sentencia
        nivel: Nivel de la sentencia ("primera_instancia" o "camara")
        
    Returns:
        Diccionario con el análisis estructurado de la sentencia
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_SENTENCIA_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de sentencia."}

    contexto = {
        "contexto_documental_consolidado": texto_sentencia,
        "nivel_sentencia": nivel
    }
    
    print(f"INFO: [Decision Enjambre] Iniciando análisis de sentencia ({nivel})...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        
        if resultado:
            # Agregar metadatos del análisis
            resultado["metadata_analisis"] = {
                "nivel_sentencia": nivel,
                "timestamp_analisis": datetime.now().isoformat(),
                "longitud_texto": len(texto_sentencia)
            }
            return resultado
        else:
            return {"error": "El agente analizador de sentencia no devolvió un resultado válido."}
            
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_sentencia'. Razón: {e}")
        return {"error": str(e)}

def analizar_etapa_decision(proveedor: str, texto_decision: str, incluye_alegatos: bool = True) -> dict:
    """
    Función principal que analiza toda la etapa de decisión, incluyendo alegatos y sentencia.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_decision: Texto completo de la etapa de decisión
        incluye_alegatos: Si el texto incluye alegatos además de la sentencia
        
    Returns:
        Diccionario con análisis completo de la etapa de decisión
    """
    print("INFO: [Decision Enjambre] Iniciando análisis completo de etapa de decisión...")
    
    resultado_completo = {
        "etapa": "decision",
        "timestamp_analisis": datetime.now().isoformat(),
        "componentes_analizados": [],
        "resumen_decision": {},
        "errores": []
    }
    
    try:
        # Identificar y separar alegatos y sentencia
        secciones_decision = _identificar_secciones_decision(texto_decision, incluye_alegatos)
        
        # Analizar alegatos si existen
        if secciones_decision.get("alegatos"):
            print("INFO: [Decision Enjambre] Analizando alegatos...")
            resultado_alegatos = analizar_alegatos(proveedor, secciones_decision["alegatos"])
            
            if "error" not in resultado_alegatos:
                resultado_completo["alegatos"] = resultado_alegatos
                resultado_completo["componentes_analizados"].append("alegatos")
            else:
                resultado_completo["errores"].append(f"Alegatos: {resultado_alegatos['error']}")
        
        # Analizar sentencia si existe
        if secciones_decision.get("sentencia"):
            print("INFO: [Decision Enjambre] Analizando sentencia...")
            
            # Determinar nivel de sentencia
            nivel_sentencia = _determinar_nivel_sentencia(secciones_decision["sentencia"])
            
            resultado_sentencia = analizar_sentencia(
                proveedor, secciones_decision["sentencia"], nivel_sentencia
            )
            
            if "error" not in resultado_sentencia:
                resultado_completo["sentencia"] = resultado_sentencia
                resultado_completo["componentes_analizados"].append("sentencia")
            else:
                resultado_completo["errores"].append(f"Sentencia: {resultado_sentencia['error']}")
        
        # Generar resumen de decisión
        resultado_completo["resumen_decision"] = _generar_resumen_decision(resultado_completo)
        
        print(f"INFO: [Decision Enjambre] Análisis completado. Componentes analizados: {len(resultado_completo['componentes_analizados'])}")
        
        return resultado_completo
        
    except Exception as e:
        print(f"ERROR: Falló el análisis de etapa de decisión. Razón: {e}")
        return {"error": f"Error en análisis de etapa de decisión: {str(e)}"}def
 _identificar_secciones_decision(texto: str, incluye_alegatos: bool = True) -> dict:
    """
    Identifica y separa las secciones de alegatos y sentencia en el texto.
    
    Args:
        texto: Texto completo de la etapa de decisión
        incluye_alegatos: Si se deben buscar alegatos en el texto
        
    Returns:
        Diccionario con las secciones identificadas
    """
    import re
    
    secciones = {}
    
    # Patrones para identificar alegatos
    if incluye_alegatos:
        patrones_alegatos = [
            r"(?i)(ALEGATOS|ALEGATO\s+DE\s+BIEN\s+PROBADO)",
            r"(?i)(CONCLUSIONES\s+FINALES|ARGUMENTOS\s+FINALES)",
            r"(?i)(SOLICITA\s+SE\s+HAGA\s+LUGAR|PARTE\s+ACTORA\s+ALEGA)",
            r"(?i)(DEMANDADO\s+ALEGA|PARTE\s+DEMANDADA\s+SOSTIENE)"
        ]
        
        for patron in patrones_alegatos:
            matches = list(re.finditer(patron, texto, re.MULTILINE))
            if matches:
                inicio_alegatos = matches[0].start()
                
                # Buscar donde terminan los alegatos (inicio de sentencia)
                patrones_sentencia = [
                    r"(?i)(SENTENCIA|FALLO|RESUELVE)",
                    r"(?i)(VISTOS\s+Y\s+CONSIDERANDO|CONSIDERANDO)",
                    r"(?i)(POR\s+ELLO\s+FALLO|SE\s+RESUELVE)"
                ]
                
                fin_alegatos = len(texto)
                for patron_sent in patrones_sentencia:
                    sent_matches = list(re.finditer(patron_sent, texto[inicio_alegatos+100:], re.MULTILINE))
                    if sent_matches:
                        fin_alegatos = inicio_alegatos + 100 + sent_matches[0].start()
                        break
                
                seccion_alegatos = texto[inicio_alegatos:fin_alegatos].strip()
                if len(seccion_alegatos) > 100:
                    secciones["alegatos"] = seccion_alegatos
                break
    
    # Patrones para identificar sentencia
    patrones_sentencia = [
        r"(?i)(SENTENCIA|FALLO|RESUELVE)",
        r"(?i)(VISTOS\s+Y\s+CONSIDERANDO|CONSIDERANDO)",
        r"(?i)(POR\s+ELLO\s+FALLO|SE\s+RESUELVE)",
        r"(?i)(HACE\s+LUGAR\s+A\s+LA\s+DEMANDA|RECHAZA\s+LA\s+DEMANDA)"
    ]
    
    for patron in patrones_sentencia:
        matches = list(re.finditer(patron, texto, re.MULTILINE))
        if matches:
            inicio_sentencia = matches[0].start()
            
            # La sentencia va hasta el final del texto o hasta encontrar otra sección
            fin_sentencia = len(texto)
            
            seccion_sentencia = texto[inicio_sentencia:fin_sentencia].strip()
            if len(seccion_sentencia) > 100:
                secciones["sentencia"] = seccion_sentencia
            break
    
    return secciones

def _determinar_nivel_sentencia(texto_sentencia: str) -> str:
    """
    Determina si la sentencia es de primera instancia o de cámara.
    
    Args:
        texto_sentencia: Texto de la sentencia
        
    Returns:
        Nivel de la sentencia ("primera_instancia" o "camara")
    """
    import re
    
    # Patrones que indican sentencia de cámara
    patrones_camara = [
        r"(?i)(CÁMARA\s+DE\s+APELACIONES|TRIBUNAL\s+DE\s+ALZADA)",
        r"(?i)(SALA\s+\w+\s+DE\s+LA\s+CÁMARA|CÁMARA\s+LABORAL)",
        r"(?i)(RECURSO\s+DE\s+APELACIÓN|APELACIÓN\s+INTERPUESTA)",
        r"(?i)(CONFIRMA\s+LA\s+SENTENCIA|REVOCA\s+LA\s+SENTENCIA)",
        r"(?i)(TRIBUNAL\s+DE\s+SEGUNDA\s+INSTANCIA)"
    ]
    
    for patron in patrones_camara:
        if re.search(patron, texto_sentencia):
            return "camara"
    
    return "primera_instancia"

def _generar_resumen_decision(resultado_completo: dict) -> dict:
    """
    Genera un resumen ejecutivo de la etapa de decisión.
    
    Args:
        resultado_completo: Resultado completo del análisis de decisión
        
    Returns:
        Diccionario con el resumen de la decisión
    """
    resumen = {
        "componentes_procesados": len(resultado_completo["componentes_analizados"]),
        "componentes_exitosos": len(resultado_completo["componentes_analizados"]),
        "componentes_con_error": len(resultado_completo["errores"]),
        "decision_final": "pendiente_analisis",
        "puntos_clave_decision": [],
        "impacto_costas": "no_determinado",
        "apelabilidad": "pendiente_evaluacion"
    }
    
    # Extraer información de la sentencia si está disponible
    if "sentencia" in resultado_completo:
        sentencia = resultado_completo["sentencia"]
        
        if isinstance(sentencia, dict):
            # Extraer decisión final
            if "parte_resolutiva" in sentencia:
                resumen["decision_final"] = sentencia["parte_resolutiva"]
            elif "fallo" in sentencia:
                resumen["decision_final"] = sentencia["fallo"]
            
            # Extraer información sobre costas
            if "costas" in sentencia:
                resumen["impacto_costas"] = sentencia["costas"]
            
            # Extraer considerandos clave
            if "considerandos_clave" in sentencia:
                resumen["puntos_clave_decision"].extend(sentencia["considerandos_clave"])
            
            # Evaluar apelabilidad básica
            if "metadata_analisis" in sentencia:
                nivel = sentencia["metadata_analisis"].get("nivel_sentencia", "primera_instancia")
                if nivel == "primera_instancia":
                    resumen["apelabilidad"] = "apelable"
                else:
                    resumen["apelabilidad"] = "instancia_final"
    
    # Extraer información de alegatos si están disponibles
    if "alegatos" in resultado_completo:
        alegatos = resultado_completo["alegatos"]
        
        if isinstance(alegatos, dict):
            if "argumentos_actor" in alegatos:
                resumen["puntos_clave_decision"].append(f"Actor: {alegatos['argumentos_actor']}")
            
            if "argumentos_demandado" in alegatos:
                resumen["puntos_clave_decision"].append(f"Demandado: {alegatos['argumentos_demandado']}")
    
    return resumen