# /enjambres/litis_agents.py
import os
import sys
import json
from datetime import datetime
import chromadb
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
import asyncio

# Hack para permitir importaciones desde el directorio raíz del proyecto
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils import agent_invoker

# --- Constantes de Prompts ---
PROMPT_ANALIZADOR_DEMANDA_PATH = "prompts/prompt_agente_analizador.txt"

# La función analizar_demanda ahora recibe el resumen
def analizar_demanda(proveedor: str, resumen_preprocesado: dict) -> dict:
    # ... (la lógica interna es la misma, pero el 'contexto' de entrada es el JSON del resumen)
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_DEMANDA_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de demanda."}

    # ¡El contexto ahora es el resumen!
    contexto = resumen_preprocesado
    
    print("INFO: [Agente Litis] Iniciando ciclo de eventos para 'analizar_demanda' con contexto preprocesado...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto) # Usamos el modelo potente aquí
        )
        return resultado if resultado else {"error": "El agente analizador no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_demanda'. Razón: {e}")
        return {"error": str(e)}

# /enjambres/litis_agents.py
# ... (después de la función analizar_contestacion) ...

PROMPT_ANALIZADOR_REPLICA_PATH = "prompts/prompt_agente_analizador_replica.txt"

def analizar_replica(proveedor: str, texto_replica: str) -> dict:
    """Invoca al Agente Analizador para deconstruir la réplica de la actora."""
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_REPLICA_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de réplica."}

    # Para la réplica, el pre-procesamiento es menos crítico, podemos pasar el texto directamente.
    contexto = {"contexto_documental_consolidado": texto_replica}
    
    print("INFO: [Agente Litis] Iniciando ciclo de eventos para 'analizar_replica'...")
    try:
        # Usamos el modelo potente para entender los matices de la refutación
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        return resultado if resultado else {"error": "El agente analizador de réplica no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_replica'. Razón: {e}")
        return {"error": str(e)}

# (La función sintetizar_litis debe ser modificada para aceptar un argumento opcional)
def sintetizar_litis(proveedor: str, analisis_demanda: dict, analisis_contestacion: dict, analisis_replica: dict = None) -> dict:
    """Invoca al Agente de Síntesis para determinar los puntos controvertidos de la litis."""
    prompt = agent_invoker.cargar_prompt(PROMPT_SINTESIS_LITIS_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del sintetizador de litis."}

    contexto = {
        "analisis_demanda": analisis_demanda, 
        "analisis_contestacion": analisis_contestacion
    }
    if analisis_replica:
        contexto["analisis_replica"] = analisis_replica

    print("INFO: [Agente Litis] Iniciando ciclo de eventos para 'sintetizar_litis'...")
    try:
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto, modelo_override=agent_invoker.OLLAMA_MODEL_RAPIDO)
        )
        return resultado if resultado else {"error": "El agente sintetizador no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'sintetizar_litis'. Razón: {e}")
        return {"error": str(e)}
    
PROMPT_PREPROCESADOR_RESUMEN_PATH = "prompts/prompt_agente_preprocesador_resumen.txt"

def preprocesar_y_resumir(proveedor: str, texto_documento: str) -> dict:
    """Invoca al Agente de Triage para obtener un resumen estructurado inicial."""
    prompt = agent_invoker.cargar_prompt(PROMPT_PREPROCESADOR_RESUMEN_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del preprocesador."}

    contexto = {"contexto_documental_consolidado": texto_documento}
    
    print("INFO: [Agente Litis] Iniciando ciclo de eventos para 'preprocesar_y_resumir'...")
    try:
        # Usamos el modelo más rápido para esta tarea simple
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto, modelo_override=agent_invoker.OLLAMA_MODEL_RAPIDO)
        )
        return resultado if resultado else {"error": "El agente preprocesador no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'preprocesar_y_resumir'. Razón: {e}")
        return {"error": str(e)}

# /enjambres/litis_agents.py
# ... (código existente y la función analizar_demanda) ...

PROMPT_ANALIZADOR_CONTESTACION_PATH = "prompts/prompt_agente_analizador_contestacion.txt"

def analizar_contestacion(proveedor: str, resumen_contestacion: dict) -> dict:
    """Invoca al Agente Analizador para deconstruir la contestación de demanda."""
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_CONTESTACION_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de contestación."}

    contexto = resumen_contestacion
    
    print("INFO: [Agente Litis] Iniciando ciclo de eventos para 'analizar_contestacion'...")
    try:
        # Usamos el modelo potente para esta tarea analítica
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        return resultado if resultado else {"error": "El agente analizador de contestación no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_contestacion'. Razón: {e}")
        return {"error": str(e)}


PROMPT_ANALIZADOR_REPLICA_PATH = "prompts/prompt_agente_analizador_replica.txt"

def analizar_replica(proveedor: str, resumen_replica: dict) -> dict:
    """Invoca al Agente Analizador para deconstruir la réplica de demanda."""
    prompt = agent_invoker.cargar_prompt(PROMPT_ANALIZADOR_REPLICA_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del analizador de réplica."}

    contexto = resumen_replica
    
    print("INFO: [Agente Litis] Iniciando ciclo de eventos para 'analizar_replica'...")
    try:
        # Usamos el modelo potente para esta tarea analítica
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto)
        )
        return resultado if resultado else {"error": "El agente analizador de réplica no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'analizar_replica'. Razón: {e}")
        return {"error": str(e)}

# ... (futuros agentes) ...
# --- FUTUROS AGENTES DE ESTE ENJAMBRE ---

PROMPT_SINTESIS_LITIS_PATH = "prompts/prompt_agente_sintesis_litis.txt"

''' def sintetizar_litis(proveedor: str, analisis_demanda: dict, analisis_contestacion: dict, analisis_replica: dict = None) -> dict:
    """Invoca al Agente de Síntesis para determinar los puntos controvertidos de la litis."""
    prompt = agent_invoker.cargar_prompt(PROMPT_SINTESIS_LITIS_PATH)
    if not prompt:
        return {"error": "No se pudo cargar el prompt del sintetizador de litis."}

    contexto = {"analisis_demanda": analisis_demanda, "analisis_contestacion": analisis_contestacion}
    if analisis_replica:
        contexto["analisis_replica"] = analisis_replica

    print("INFO: [Agente Litis] Iniciando ciclo de eventos para 'sintetizar_litis'...")
    try:
        # Usamos el modelo rápido para esta tarea de síntesis
        resultado = asyncio.run(
            agent_invoker.invocar_agente_async(proveedor, prompt, contexto, modelo_override=agent_invoker.OLLAMA_MODEL_RAPIDO)
        )
        return resultado if resultado else {"error": "El agente sintetizador no devolvió un resultado válido."}
    except Exception as e:
        print(f"ERROR: Falló la ejecución de 'sintetizar_litis'. Razón: {e}")
        return {"error": str(e)}
''' 

PROMPT_PERSISTENCIA_PATH = "prompts/prompt_agente_persistencia.txt"

def persistir_datos(proveedor: str, texto_original: str, analisis_json: dict, nombre_etapa: str, fuente_documento: str = "expediente_litis.txt") -> dict:
    """Invoca al Agente de Persistencia para guardar datos en JSON y ChromaDB."""
    # Paso 1: Guardado del JSON
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_json = f"outputs/json_cache/{timestamp}_{nombre_etapa}.json"
    os.makedirs(os.path.dirname(ruta_json), exist_ok=True)
    with open(ruta_json, 'w', encoding='utf-8') as f:
        json.dump(analisis_json, f, indent=4, ensure_ascii=False)
    tamaño_kb = os.path.getsize(ruta_json) / 1024

    # Paso 2: Chunking inteligente
    text_splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", " "],
        chunk_size=512,
        chunk_overlap=50,
        length_function=len
    )
    chunks = text_splitter.split_text(texto_original)

    # Paso 3: Generación de embeddings
    model = SentenceTransformer('google/embeddinggemma-300m')
    embeddings = model.encode(chunks)

    # Paso 4: Metadatos
    metadatas = []
    ids = []
    for i, chunk in enumerate(chunks):
        metadatas.append({
            "fuente_documento": fuente_documento,
            "etapa_procesal": nombre_etapa,
            "chunk_id": f"{nombre_etapa}_chunk_{i+1:03d}",
            "timestamp_procesado": datetime.now().isoformat()
        })
        ids.append(f"{timestamp}_{nombre_etapa}_{i+1}")

    # Paso 5: Almacenamiento en ChromaDB
    client = chromadb.PersistentClient(path="chroma_db")
    collection_name = f"expediente_{fuente_documento.split('.')[0]}"
    collection = client.get_or_create_collection(name=collection_name)
    collection.add(
        embeddings=embeddings.tolist(),
        metadatas=metadatas,
        documents=chunks,
        ids=ids
    )

    # Retornar confirmación
    return {
        "resultado_persistencia": {
            "status": "Éxito",
            "memoria_json": {
                "ruta_archivo": ruta_json,
                "tamaño_kb": round(tamaño_kb, 2)
            },
            "memoria_vectorial": {
                "coleccion_chromadb": collection_name,
                "cantidad_vectores_añadidos": len(chunks)
            }
        }
    }