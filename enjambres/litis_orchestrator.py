# /enjambres/litis_orchestrator.py
import re
import json
from . import litis_agents

# --- Constantes para la segmentación ---
HITO_CONTESTA = r"(CONTESTA\s*DEMANDA|RESPONDE\s*TRASLADO)"
# Añadimos más flexibilidad para la réplica
HITO_REPLICA = r"(CONTESTA\s*TRASLADO.*DOCUMENTAL|EVACUA\s*TRASLADO|RÉPLICA|PARTE ACTORA ALEGA)"

class LitisOrchestrator:
    def __init__(self, proveedor_ia: str):
        self.proveedor_ia = proveedor_ia
        self.analisis_completo = {}
        self.texto_demanda = None
        self.texto_contestacion = None
        self.texto_replica = None
        print("INFO: [Orquestador Litis] Orquestador inicializado.")

    def segmentar_litis(self, texto_completo: str) -> bool:
        """Divide el texto de la traba de litis de forma robusta, manejando títulos ambiguos."""
        print("INFO: [Orquestador Litis] Segmentando la traba de la litis (modo robusto)...")
        
        # Patrones para identificar cada pieza
        # Usamos patrones que buscan el inicio de cada sección
        HITO_DEMANDA = r"(INICIA DEMANDA|PROMUEVE DEMANDA|PARTE ACTORA ALEGA)"
        HITO_CONTESTA = r"(CONTESTA\s*(DEMANDA|TRASLADO))"

        hitos = []
        
        # Buscamos el inicio de la Demanda
        match_demanda = re.search(HITO_DEMANDA, texto_completo, re.IGNORECASE)
        if match_demanda:
            hitos.append({'tipo': 'demanda', 'pos': match_demanda.start()})
        else:
            # Si no hay un título claro, asumimos que la demanda empieza al principio
            hitos.append({'tipo': 'demanda', 'pos': 0})

        # Buscamos TODAS las ocurrencias de "Contesta..."
        for match in re.finditer(HITO_CONTESTA, texto_completo, re.IGNORECASE):
            # Solo consideramos las que están DESPUÉS del inicio de la demanda
            if match.start() > hitos[0]['pos']:
                 hitos.append({'tipo': 'contesta_o_replica', 'pos': match.start()})
        
        # Ordenamos por posición para asegurar el orden cronológico
        hitos.sort(key=lambda x: x['pos'])

        if len(hitos) < 2:
            print("ERROR: No se pudo identificar claramente la Demanda y la Contestación.")
            self.texto_demanda = texto_completo
            return False

        # Asignamos los bloques de texto
        # Demanda: desde su inicio hasta el inicio de la primera contestación
        self.texto_demanda = texto_completo[hitos[0]['pos']:hitos[1]['pos']]
        
        if len(hitos) == 2:
            # Solo hay demanda y contestación
            self.texto_contestacion = texto_completo[hitos[1]['pos']:]
            self.texto_replica = None
            print("INFO: [Orquestador Litis] Segmentación: Demanda y Contestación encontradas.")
        elif len(hitos) >= 3:
            # Hay demanda, contestación y réplica
            self.texto_contestacion = texto_completo[hitos[1]['pos']:hitos[2]['pos']]
            self.texto_replica = texto_completo[hitos[2]['pos']:]
            print("INFO: [Orquestador Litis] Segmentación: Demanda, Contestación y Réplica encontradas.")

        print(f"INFO: [Orquestador Litis] Tamaño Demanda: {len(self.texto_demanda)} chars, Contestación: {len(self.texto_contestacion)} chars.")
        return True

    def ejecutar_pipeline_analisis(self):
        """
        Ejecuta la secuencia de análisis de cada pieza procesal,
        incluyendo un paso de pre-procesamiento para cada una.
        """
        print("\n--- INICIANDO PIPELINE DE ANÁLISIS DE LITIS ---")

        analisis_demanda_final = None
        analisis_contestacion_final = None
        analisis_replica_final = None

        # --- FASE 1: DEMANDA ---
        if self.texto_demanda:
            print("\n[PASO 1.1] Pre-procesando Demanda...")
            resumen_demanda = litis_agents.preprocesar_y_resumir(self.proveedor_ia, self.texto_demanda)
            self.analisis_completo['resumen_demanda'] = resumen_demanda

            if "error" not in resumen_demanda:
                print("[PASO 1.2] Analizando Demanda en profundidad...")
                analisis_demanda_final = litis_agents.analizar_demanda(self.proveedor_ia, resumen_demanda)
                self.analisis_completo['analisis_demanda'] = analisis_demanda_final
                print("INFO: [Orquestador Litis] Fase de Demanda completada.")
            else:
                print("ERROR: Falló el pre-procesamiento de la Demanda. Abortando análisis de esta etapa.")
                self.analisis_completo['analisis_demanda'] = {"error": "Falla en pre-procesamiento."}

        # --- FASE 2: CONTESTACIÓN ---
        if self.texto_contestacion:
            print("\n[PASO 2.1] Pre-procesando Contestación...")
            resumen_contestacion = litis_agents.preprocesar_y_resumir(self.proveedor_ia, self.texto_contestacion)
            self.analisis_completo['resumen_contestacion'] = resumen_contestacion

            if "error" not in resumen_contestacion:
                print("[PASO 2.2] Analizando Contestación en profundidad...")
                analisis_contestacion_final = litis_agents.analizar_contestacion(self.proveedor_ia, resumen_contestacion)
                self.analisis_completo['analisis_contestacion'] = analisis_contestacion_final
                print("INFO: [Orquestador Litis] Fase de Contestación completada.")
            else:
                print("ERROR: Falló el pre-procesamiento de la Contestación. Abortando análisis de esta etapa.")
                self.analisis_completo['analisis_contestacion'] = {"error": "Falla en pre-procesamiento."}

        # --- FASE 3: RÉPLICA (CONDICIONAL) ---
        if self.texto_replica:
            print("\n[PASO 3.1] Pre-procesando Réplica...")
            resumen_replica = litis_agents.preprocesar_y_resumir(self.proveedor_ia, self.texto_replica)
            self.analisis_completo['resumen_replica'] = resumen_replica

            if "error" not in resumen_replica:
                print("[PASO 3.2] Analizando Réplica en profundidad...")
                analisis_replica_final = litis_agents.analizar_replica(self.proveedor_ia, resumen_replica)
                self.analisis_completo['analisis_replica'] = analisis_replica_final
                print("INFO: [Orquestador Litis] Fase de Réplica completada.")
            else:
                print("ERROR: Falló el pre-procesamiento de la Réplica. Abortando análisis de esta etapa.")
                self.analisis_completo['analisis_replica'] = {"error": "Falla en pre-procesamiento."}

        # --- FASE 4: SÍNTESIS FINAL ---
        if analisis_demanda_final and "error" not in analisis_demanda_final and analisis_contestacion_final and "error" not in analisis_contestacion_final:
            print("\n[PASO 4] Sintetizando la Litis...")
            self.analisis_completo['sintesis_litis'] = litis_agents.sintetizar_litis(
                self.proveedor_ia,
                analisis_demanda_final,
                analisis_contestacion_final,
                analisis_replica_final  # Puede ser None, la función agente lo maneja
            )
            print("INFO: [Orquestador Litis] Síntesis de Litis completada.")
        else:
            print("ERROR: Faltan análisis previos o contienen errores. No se puede sintetizar.")
            self.analisis_completo['sintesis_litis'] = {"error": "Falla en análisis de etapas previas."}

        # --- FASE 5: PERSISTENCIA DE DATOS ---
        print("\n[PASO 5] Persistiendo datos...")
        if 'resumen_demanda' in self.analisis_completo and "error" not in self.analisis_completo['resumen_demanda']:
            self.analisis_completo['persistencia_resumen_demanda'] = litis_agents.persistir_datos(
                self.proveedor_ia, self.texto_demanda, self.analisis_completo['resumen_demanda'], "resumen_demanda"
            )
        if 'resumen_contestacion' in self.analisis_completo and "error" not in self.analisis_completo['resumen_contestacion']:
            self.analisis_completo['persistencia_resumen_contestacion'] = litis_agents.persistir_datos(
                self.proveedor_ia, self.texto_contestacion, self.analisis_completo['resumen_contestacion'], "resumen_contestacion"
            )
        if 'analisis_demanda' in self.analisis_completo and "error" not in self.analisis_completo['analisis_demanda']:
            self.analisis_completo['persistencia_analisis_demanda'] = litis_agents.persistir_datos(
                self.proveedor_ia, self.texto_demanda, self.analisis_completo['analisis_demanda'], "analisis_demanda"
            )
        if 'analisis_contestacion' in self.analisis_completo and "error" not in self.analisis_completo['analisis_contestacion']:
            self.analisis_completo['persistencia_analisis_contestacion'] = litis_agents.persistir_datos(
                self.proveedor_ia, self.texto_contestacion, self.analisis_completo['analisis_contestacion'], "analisis_contestacion"
            )
        if 'analisis_replica' in self.analisis_completo and "error" not in self.analisis_completo['analisis_replica']:
            self.analisis_completo['persistencia_analisis_replica'] = litis_agents.persistir_datos(
                self.proveedor_ia, self.texto_replica, self.analisis_completo['analisis_replica'], "analisis_replica"
            )
        if 'sintesis_litis' in self.analisis_completo and "error" not in self.analisis_completo['sintesis_litis'] and "status" not in self.analisis_completo['sintesis_litis']:
            texto_completo_para_sintesis = self.texto_demanda + "\n\n" + self.texto_contestacion
            if self.texto_replica:
                texto_completo_para_sintesis += "\n\n" + self.texto_replica
            self.analisis_completo['persistencia_sintesis_litis'] = litis_agents.persistir_datos(
                self.proveedor_ia, texto_completo_para_sintesis, self.analisis_completo['sintesis_litis'], "sintesis_litis"
            )
        print("INFO: [Orquestador Litis] Persistencia completada.")

        print("\n--- PIPELINE DE ANÁLISIS DE LITIS COMPLETADO ---")
        
    def guardar_resultado(self, ruta_salida="analisis_litis.json"):
        """Guarda el análisis completo en un archivo JSON."""
        try:
            with open(ruta_salida, 'w', encoding='utf-8') as f:
                json.dump(self.analisis_completo, f, indent=4, ensure_ascii=False)
            print(f"\nÉXITO: Análisis completo guardado en '{ruta_salida}'")
        except Exception as e:
            print(f"\nERROR: No se pudo guardar el archivo JSON. Razón: {e}")