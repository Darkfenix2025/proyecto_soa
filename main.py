# main.py
from enjambres.litis_orchestrator import LitisOrchestrator

# --- CONFIGURACIÓN ---
RUTA_EXPEDIENTE = "expediente_litis.txt" # Debes crear este archivo con el texto a analizar
PROVEEDOR_IA = "Ollama" # O "API" si quieres usar Gemini

def main():
    print("--- INICIANDO 'LA MÁQUINA DE GANAR CASOS' - MÓDULO DE ANÁLISIS DE LITIS ---")
    
    try:
        with open(RUTA_EXPEDIENTE, 'r', encoding='utf-8') as f:
            texto_completo = f.read()
        print(f"INFO: [Main] Archivo '{RUTA_EXPEDIENTE}' cargado ({len(texto_completo)} caracteres).")
    except FileNotFoundError:
        print(f"ERROR CRÍTICO: No se encontró el archivo de entrada '{RUTA_EXPEDIENTE}'. Por favor, créalo.")
        return

    orquestador = LitisOrchestrator(proveedor_ia=PROVEEDOR_IA)
    
    if orquestador.segmentar_litis(texto_completo):
        orquestador.ejecutar_pipeline_analisis()
        orquestador.guardar_resultado()

if __name__ == "__main__":
    main()