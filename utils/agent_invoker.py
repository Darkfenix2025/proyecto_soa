# /utils/agent_invoker.py

import ollama
import json
import os
from dotenv import load_dotenv
import google.generativeai as genai
import asyncio

load_dotenv()

# --- CONFIGURACIÓN DE PROVEEDORES ---
# Modelos por defecto para diferentes niveles de complejidad
OLLAMA_MODEL_RAPIDO = os.getenv("OLLAMA_MODEL_RAPIDO", "gemma3:4b-it-qat")
OLLAMA_MODEL_POTENTE = os.getenv("OLLAMA_MODEL_POTENTE", "gemma3:27b-it-qat") 
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY and GEMINI_API_KEY != "TU_API_KEY_DE_GEMINI_AQUI":
    genai.configure(api_key=GEMINI_API_KEY)

def cargar_prompt(ruta_prompt: str) -> str | None:
    """Carga el contenido de un archivo de prompt de texto."""
    try:
        with open(ruta_prompt, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        print(f"ERROR CRÍTICO: No se encontró el archivo de prompt en {ruta_prompt}")
        return None

async def invocar_agente_async(proveedor: str, prompt: str, contexto: dict, modelo_override: str = None) -> dict | None:
    """Función unificada y asíncrona para invocar agentes de IA."""
    if proveedor == "Ollama":
        modelo_a_usar = modelo_override or OLLAMA_MODEL_POTENTE
        return await _llamar_agente_ollama_async(prompt, contexto, modelo_a_usar)
    elif proveedor == "API":
        return await _llamar_agente_gemini_async(prompt, contexto)
    else:
        print(f"ERROR: Proveedor de IA '{proveedor}' no reconocido.")
        return None

def _extraer_json_de_respuesta(respuesta: str) -> str:
    """Extrae JSON de una respuesta que puede contener texto adicional."""
    import re

    # Primero, intenta encontrar bloques de código JSON
    json_match = re.search(r'```json\s*(.*?)\s*```', respuesta, re.DOTALL)
    if json_match:
        return json_match.group(1).strip()

    # Si no hay bloque de código, busca el primer { y el último }
    start = respuesta.find('{')
    end = respuesta.rfind('}')
    if start != -1 and end != -1 and end > start:
        return respuesta[start:end+1]

    # Si no encuentra nada, devuelve la respuesta tal cual
    return respuesta

async def _llamar_agente_ollama_async(prompt: str, contexto: dict, modelo: str) -> dict | None:
    """Versión asíncrona para Ollama, ahora recibe el nombre del modelo a usar."""
    full_prompt = f"{prompt}\n\n--- CONTEXTO PARA EL ANÁLISIS ---\n{json.dumps(contexto, indent=2, ensure_ascii=False)}"

    print(f"INFO: [Invoker] Enviando petición al modelo local '{modelo}'...")
    try:
        # Usamos un cliente asíncrono para no bloquear
        client = ollama.AsyncClient()
        response = await client.chat(
            model=modelo,
            messages=[{'role': 'user', 'content': full_prompt}],
            format='json'
        )
        print(f"INFO: [Invoker] Respuesta de '{modelo}' recibida.")
        # El contenido de la respuesta es un string JSON, hay que parsearlo
        contenido_respuesta = response['message']['content']
        contenido_json_str = _extraer_json_de_respuesta(contenido_respuesta)
        contenido_json = json.loads(contenido_json_str)
        print(f"INFO: [Invoker] JSON parseado con éxito.")
        return contenido_json
    except json.JSONDecodeError as e:
        print(f"ERROR CRÍTICO: [Invoker] La respuesta de la IA no es un JSON válido. Error: {e}")
        print(f"Respuesta recibida: {response['message']['content']}")
        return None
    except Exception as e:
        print(f"ERROR CRÍTICO: [Invoker] La llamada a Ollama con el modelo '{modelo}' falló. Razón: {e}")
        return None

async def _llamar_agente_gemini_async(prompt: str, contexto: dict) -> dict | None:
    """Función asíncrona para llamar a Gemini (implementación pendiente)."""
    print(f"\nINFO: [Invoker] La llamada a Gemini API no está implementada en esta versión.")
    # Aquí iría la lógica para llamar a Gemini, que es similar a Ollama.
    # Por ahora, devolvemos un resultado simulado para no romper el flujo.
    await asyncio.sleep(1) # Simula una llamada de red
    return {"error": "Llamada a Gemini no implementada."}