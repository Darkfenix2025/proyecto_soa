# enjambres/prueba_enjambre.py
import os
import sys
import json
from datetime import datetime
import asyncio

# Hack para permitir importaciones desde el directorio raíz del proyecto
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import agent_invoker

# --- Constantes de Prompts ---
PROMPT_ANALIZADOR_PRUEBA_TESTIMONIAL_PATH = "prompts/prompt_agente_analizador_prueba_testimonial.txt"
PROMPT_ANALIZADOR_PRUEBA_PERICIAL_PATH = "prompts/prompt_agente_analizador_prueba_pericial.txt"
PROMPT_ANALIZADOR_PRUEBA_DOCUMENTAL_PATH = "prompts/prompt_agente_analizador_prueba_documental.txt"

def analizar_prueba_testimonial(proveedor: str, texto_testimonial: str) -> dict:
    """
    Invoca al Agente Analizador para extraer puntos clave de declaraciones testimoniales.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_testimonial: Texto con las declaraciones testimoniales
        
    Returns:
        Diccionario con el análisis estructurado de la prueba testimonial
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_PRUEBA_TESTIMONIAL_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de prueba testimonial."}

    contexto = {"contexto_documental_consolidado": texto_testimonial}
    
    print("INFO: [Prueba Enjambre] Iniciando análisis de prueba testimonial...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        return resultado if resultado else {"error": "El agente analizador de prueba testimonial no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_prueba_testimonial'. Razón: {e}")
        return {"error": str(e)}
def a
nalizar_prueba_pericial(proveedor: str, texto_pericial: str) -> dict:
    """
    Invoca al Agente Analizador para extraer conclusiones de pericias.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_pericial: Texto con los informes periciales
        
    Returns:
        Diccionario con el análisis estructurado de la prueba pericial
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_PRUEBA_PERICIAL_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de prueba pericial."}

    contexto = {"contexto_documental_consolidado": texto_pericial}
    
    print("INFO: [Prueba Enjambre] Iniciando análisis de prueba pericial...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        return resultado if resultado else {"error": "El agente analizador de prueba pericial no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_prueba_pericial'. Razón: {e}")
        return {"error": str(e)}

def analizar_prueba_documental(proveedor: str, texto_documental: str) -> dict:
    """
    Invoca al Agente Analizador para procesar prueba documental.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_documental: Texto con la prueba documental
        
    Returns:
        Diccionario con el análisis estructurado de la prueba documental
    """
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_PRUEBA_DOCUMENTAL_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de prueba documental."}

    contexto = {"contexto_documental_consolidado": texto_documental}
    
    print("INFO: [Prueba Enjambre] Iniciando análisis de prueba documental...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        return resultado if resultado else {"error": "El agente analizador de prueba documental no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_prueba_documental'. Razón: {e}")
        return {"error": str(e)}de
f analizar_etapa_probatoria(proveedor: str, texto_etapa_probatoria: str) -> dict:
    """
    Función principal que analiza toda la etapa probatoria identificando y 
    estructurando los diferentes medios de prueba producidos.
    
    Args:
        proveedor: Proveedor de IA ("Ollama" o "API")
        texto_etapa_probatoria: Texto completo de la etapa probatoria
        
    Returns:
        Diccionario con análisis completo de todos los medios de prueba
    """
    print("INFO: [Prueba Enjambre] Iniciando análisis completo de etapa probatoria...")
    
    resultado_completo = {
        "etapa": "probatoria",
        "timestamp_analisis": datetime.now().isoformat(),
        "medios_prueba_analizados": [],
        "resumen_probatorio": {},
        "errores": []
    }
    
    try:
        # Identificar y separar diferentes tipos de prueba en el texto
        secciones_prueba = _identificar_secciones_probatorias(texto_etapa_probatoria)
        
        # Analizar prueba testimonial si existe
        if secciones_prueba.get("testimonial"):
            print("INFO: [Prueba Enjambre] Analizando prueba testimonial...")
            resultado_testimonial = analizar_prueba_testimonial(
                proveedor, secciones_prueba["testimonial"]
            )
            
            if "error" not in resultado_testimonial:
                resultado_completo["prueba_testimonial"] = resultado_testimonial
                resultado_completo["medios_prueba_analizados"].append("testimonial")
            else:
                resultado_completo["errores"].append(f"Prueba testimonial: {resultado_testimonial['error']}")
        
        # Analizar prueba pericial si existe
        if secciones_prueba.get("pericial"):
            print("INFO: [Prueba Enjambre] Analizando prueba pericial...")
            resultado_pericial = analizar_prueba_pericial(
                proveedor, secciones_prueba["pericial"]
            )
            
            if "error" not in resultado_pericial:
                resultado_completo["prueba_pericial"] = resultado_pericial
                resultado_completo["medios_prueba_analizados"].append("pericial")
            else:
                resultado_completo["errores"].append(f"Prueba pericial: {resultado_pericial['error']}")
        
        # Analizar prueba documental si existe
        if secciones_prueba.get("documental"):
            print("INFO: [Prueba Enjambre] Analizando prueba documental...")
            resultado_documental = analizar_prueba_documental(
                proveedor, secciones_prueba["documental"]
            )
            
            if "error" not in resultado_documental:
                resultado_completo["prueba_documental"] = resultado_documental
                resultado_completo["medios_prueba_analizados"].append("documental")
            else:
                resultado_completo["errores"].append(f"Prueba documental: {resultado_documental['error']}")
        
        # Generar resumen probatorio
        resultado_completo["resumen_probatorio"] = _generar_resumen_probatorio(resultado_completo)
        
        print(f"INFO: [Prueba Enjambre] Análisis completado. Medios analizados: {len(resultado_completo['medios_prueba_analizados'])}")
        
        return resultado_completo
        
    except Exception as e:
        print(f"ERROR: Falló el análisis de etapa probatoria. Razón: {e}")
        return {"error": f"Error en análisis de etapa probatoria: {str(e)}"}de
f _identificar_secciones_probatorias(texto: str) -> dict:
    """
    Identifica y separa las diferentes secciones de prueba en el texto.
    
    Args:
        texto: Texto completo de la etapa probatoria
        
    Returns:
        Diccionario con las secciones identificadas
    """
    import re
    
    secciones = {}
    
    # Patrones para identificar diferentes tipos de prueba
    patrones = {
        "testimonial": [
            r"(?i)(PRUEBA\s+TESTIMONIAL|DECLARACIÓN\s+TESTIMONIAL)",
            r"(?i)(DECLARA\s+EL\s+TESTIGO|TESTIGO\s+\w+\s+DECLARA)",
            r"(?i)(TESTIMONIAL\s+DE|A\s+CARGO\s+DEL\s+TESTIGO)"
        ],
        "pericial": [
            r"(?i)(PRUEBA\s+PERICIAL|INFORME\s+PERICIAL)",
            r"(?i)(PERITO\s+INFORMA|DICTAMEN\s+PERICIAL)",
            r"(?i)(PERICIA\s+\w+|PERITAJE\s+DE)"
        ],
        "documental": [
            r"(?i)(PRUEBA\s+DOCUMENTAL|DOCUMENTOS\s+ACOMPAÑADOS)",
            r"(?i)(OFICIO\s+\w+|RESPUESTA\s+AL\s+OFICIO)",
            r"(?i)(INFORMATIVA\s+DE|DOCUMENTAL\s+DE)"
        ]
    }
    
    # Buscar cada tipo de prueba
    for tipo_prueba, lista_patrones in patrones.items():
        for patron in lista_patrones:
            matches = list(re.finditer(patron, texto, re.MULTILINE))
            if matches:
                # Tomar el primer match como inicio de la sección
                inicio = matches[0].start()
                
                # Buscar el final de la sección (próximo tipo de prueba o final del texto)
                fin = len(texto)
                for otro_tipo, otros_patrones in patrones.items():
                    if otro_tipo != tipo_prueba:
                        for otro_patron in otros_patrones:
                            otros_matches = list(re.finditer(otro_patron, texto[inicio+100:], re.MULTILINE))
                            if otros_matches:
                                posible_fin = inicio + 100 + otros_matches[0].start()
                                if posible_fin < fin:
                                    fin = posible_fin
                
                # Extraer la sección
                seccion_texto = texto[inicio:fin].strip()
                if len(seccion_texto) > 50:  # Solo si tiene contenido suficiente
                    secciones[tipo_prueba] = seccion_texto
                break
    
    return secciones

def _generar_resumen_probatorio(resultado_completo: dict) -> dict:
    """
    Genera un resumen ejecutivo de toda la prueba analizada.
    
    Args:
        resultado_completo: Resultado completo del análisis probatorio
        
    Returns:
        Diccionario con el resumen probatorio
    """
    resumen = {
        "total_medios_prueba": len(resultado_completo["medios_prueba_analizados"]),
        "medios_exitosos": len(resultado_completo["medios_prueba_analizados"]),
        "medios_con_error": len(resultado_completo["errores"]),
        "fortaleza_probatoria": "pendiente_evaluacion",
        "puntos_clave": [],
        "recomendaciones": []
    }
    
    # Extraer puntos clave de cada medio de prueba
    if "prueba_testimonial" in resultado_completo:
        testimonial = resultado_completo["prueba_testimonial"]
        if isinstance(testimonial, dict) and "puntos_clave" in testimonial:
            resumen["puntos_clave"].extend(testimonial["puntos_clave"])
    
    if "prueba_pericial" in resultado_completo:
        pericial = resultado_completo["prueba_pericial"]
        if isinstance(pericial, dict) and "conclusiones" in pericial:
            resumen["puntos_clave"].append(f"Pericial: {pericial['conclusiones']}")
    
    if "prueba_documental" in resultado_completo:
        documental = resultado_completo["prueba_documental"]
        if isinstance(documental, dict) and "documentos_relevantes" in documental:
            resumen["puntos_clave"].append(f"Documental: {len(documental['documentos_relevantes'])} documentos")
    
    # Evaluar fortaleza probatoria básica
    if resumen["medios_exitosos"] >= 2:
        resumen["fortaleza_probatoria"] = "alta"
    elif resumen["medios_exitosos"] == 1:
        resumen["fortaleza_probatoria"] = "media"
    else:
        resumen["fortaleza_probatoria"] = "baja"
    
    # Generar recomendaciones básicas
    if resumen["medios_con_error"] > 0:
        resumen["recomendaciones"].append("Revisar medios de prueba con errores de análisis")
    
    if resumen["medios_exitosos"] < 2:
        resumen["recomendaciones"].append("Considerar incorporar medios de prueba adicionales")
    
    return resumen