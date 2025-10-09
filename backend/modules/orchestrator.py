# backend/modules/orchestrator.py
import asyncio
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime
import sys
import os

# Add project root to path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from .document_interfaces import IOrchestrator, EtapaProcesal, MapaDocumento
from .pre_processor import PreProcessorHeuristico
from .file_reader import SelectiveFileReader
from .job_manager import job_manager, JobStatus
from .config import config
from .vector_storage import vector_storage_manager

# Import existing enjambres
from enjambres.litis_agents import (
    preprocesar_y_resumir,
    analizar_demanda,
    analizar_contestacion,
    analizar_replica,
    sintetizar_litis,
    persistir_datos
)

class MasterOrchestrator(IOrchestrator):
    """
    Enhanced master orchestrator that processes legal documents efficiently
    using memory-optimized techniques and selective content loading.
    """
    
    def __init__(self, proveedor_ia: str = "Ollama"):
        self.proveedor_ia = proveedor_ia
        self.pre_processor = PreProcessorHeuristico()
        self.file_reader = SelectiveFileReader()
        self.vector_storage = vector_storage_manager
        
        # Stage to enjambre mapping
        self.stage_handlers = {
            EtapaProcesal.DEMANDA: self._procesar_demanda,
            EtapaProcesal.CONTESTACION: self._procesar_contestacion,
            EtapaProcesal.REPLICA: self._procesar_replica,
            # Future enjambres will be added here
            # EtapaProcesal.ETAPA_PROBATORIA: self._procesar_prueba,
            # EtapaProcesal.ALEGATOS: self._procesar_alegatos,
            # EtapaProcesal.SENTENCIA: self._procesar_sentencia,
            # EtapaProcesal.APELACION: self._procesar_apelacion,
            # EtapaProcesal.EJECUCION: self._procesar_ejecucion,
        }
        
        print(f"INFO: [MasterOrchestrator] Initialized with provider: {self.proveedor_ia}")
    
    async def procesar_documento(self, ruta_archivo: str) -> Dict[str, Any]:
        """
        Processes a complete legal document using memory-efficient techniques.
        
        Args:
            ruta_archivo: Path to the legal document
            
        Returns:
            Complete analysis results
        """
        job_id = job_manager.create_job(ruta_archivo)
        
        try:
            job_manager.update_job_status(
                job_id, JobStatus.MAPPING, 
                current_stage="Document Mapping", 
                progress=5.0
            )
            
            # Step 1: Map document structure
            print(f"\n=== STEP 1: DOCUMENT MAPPING ===")
            mapa_documento = await self.pre_processor.mapear_expediente(ruta_archivo)
            
            job_manager.log_message(
                job_id, 
                f"Document mapped: {len(mapa_documento.secciones)} stages found"
            )
            
            job_manager.update_job_status(
                job_id, JobStatus.PROCESSING,
                current_stage="Stage Analysis",
                progress=15.0
            )
            
            # Step 2: Process each identified stage
            print(f"\n=== STEP 2: STAGE PROCESSING ===")
            resultados_etapas = await self._procesar_etapas_identificadas(
                job_id, mapa_documento
            )
            
            # Step 3: Generate strategic synthesis (if we have enough data)
            print(f"\n=== STEP 3: STRATEGIC SYNTHESIS ===")
            sintesis_estrategica = await self._generar_sintesis_estrategica(
                job_id, resultados_etapas
            )
            
            # Step 4: Persist results
            print(f"\n=== STEP 4: PERSISTENCE ===")
            await self._persistir_resultados_completos(
                job_id, mapa_documento, resultados_etapas, sintesis_estrategica
            )
            
            # Compile final results
            resultado_final = {
                "job_id": job_id,
                "document_mapping": {
                    "file_path": mapa_documento.ruta_archivo,
                    "file_size_bytes": mapa_documento.tamaño_bytes,
                    "stages_found": len(mapa_documento.secciones),
                    "confidence": mapa_documento.confianza_global,
                    "stages_detail": [
                        {
                            "stage": seccion.etapa.value,
                            "start_byte": seccion.inicio_byte,
                            "end_byte": seccion.fin_byte,
                            "confidence": seccion.confianza
                        }
                        for seccion in mapa_documento.secciones
                    ]
                },
                "stage_analysis": resultados_etapas,
                "strategic_synthesis": sintesis_estrategica,
                "processing_summary": {
                    "total_stages_processed": len(resultados_etapas),
                    "successful_analyses": sum(1 for r in resultados_etapas.values() 
                                             if "error" not in r),
                    "failed_analyses": sum(1 for r in resultados_etapas.values() 
                                         if "error" in r)
                }
            }
            
            # Save results and mark job as completed
            job_manager.save_job_results(job_id, resultado_final)
            job_manager.update_job_status(
                job_id, JobStatus.COMPLETED,
                current_stage="Completed",
                progress=100.0
            )
            
            print(f"\n=== PROCESSING COMPLETED ===")
            print(f"Job ID: {job_id}")
            print(f"Stages processed: {len(resultados_etapas)}")
            print(f"Success rate: {resultado_final['processing_summary']['successful_analyses']}/{len(resultados_etapas)}")
            
            return resultado_final
            
        except Exception as e:
            error_msg = f"Processing failed: {str(e)}"
            job_manager.update_job_status(
                job_id, JobStatus.FAILED,
                error_message=error_msg
            )
            job_manager.log_message(job_id, f"ERROR: {error_msg}")
            
            print(f"ERROR: [MasterOrchestrator] {error_msg}")
            raise RuntimeError(error_msg)
    
    async def obtener_estado_procesamiento(self, job_id: str) -> Dict[str, Any]:
        """Gets the current processing status for a job."""
        return job_manager.get_job_status(job_id)
    
    async def _procesar_etapas_identificadas(self, job_id: str, 
                                           mapa_documento: MapaDocumento) -> Dict[str, Any]:
        """
        Processes all identified stages using selective content loading.
        """
        resultados = {}
        total_stages = len(mapa_documento.secciones)
        
        for i, seccion in enumerate(mapa_documento.secciones):
            stage_name = seccion.etapa.value
            progress = 20.0 + (60.0 * i / total_stages)  # 20-80% for stage processing
            
            job_manager.update_job_status(
                job_id, JobStatus.PROCESSING,
                current_stage=f"Processing {stage_name}",
                progress=progress
            )
            
            job_manager.log_message(
                job_id, 
                f"Processing stage: {stage_name} ({seccion.inicio_byte}-{seccion.fin_byte})"
            )
            
            try:
                # Load only the content for this specific stage
                contenido_etapa = await self.file_reader.leer_seccion(
                    mapa_documento.ruta_archivo,
                    seccion.inicio_byte,
                    seccion.fin_byte
                )
                
                # Process the stage using appropriate handler
                if seccion.etapa in self.stage_handlers:
                    resultado_etapa = await self.stage_handlers[seccion.etapa](
                        contenido_etapa, seccion
                    )
                    resultados[stage_name] = resultado_etapa
                    
                    job_manager.log_message(
                        job_id,
                        f"Successfully processed {stage_name}"
                    )
                else:
                    # Stage handler not implemented yet
                    resultados[stage_name] = {
                        "status": "not_implemented",
                        "message": f"Handler for {stage_name} not yet implemented",
                        "content_length": len(contenido_etapa),
                        "stage_info": {
                            "start_byte": seccion.inicio_byte,
                            "end_byte": seccion.fin_byte,
                            "confidence": seccion.confianza
                        }
                    }
                    
                    job_manager.log_message(
                        job_id,
                        f"Stage {stage_name} handler not implemented (placeholder created)"
                    )
                
            except Exception as e:
                error_msg = f"Error processing {stage_name}: {str(e)}"
                resultados[stage_name] = {"error": error_msg}
                
                job_manager.log_message(job_id, f"ERROR: {error_msg}")
                print(f"WARNING: [MasterOrchestrator] {error_msg}")
        
        return resultados
    
    async def _procesar_demanda(self, contenido: str, seccion) -> Dict[str, Any]:
        """Processes DEMANDA stage using existing litis agents."""
        try:
            # First, preprocess and summarize
            resumen = preprocesar_y_resumir(self.proveedor_ia, contenido)
            if "error" in resumen:
                return {"error": f"Preprocessing failed: {resumen['error']}"}
            
            # Then analyze in depth
            analisis = analizar_demanda(self.proveedor_ia, resumen)
            if "error" in analisis:
                return {"error": f"Analysis failed: {analisis['error']}"}
            
            return {
                "stage": "demanda",
                "preprocessing": resumen,
                "analysis": analisis,
                "content_stats": {
                    "length_chars": len(contenido),
                    "confidence": seccion.confianza
                }
            }
            
        except Exception as e:
            return {"error": f"Exception in demanda processing: {str(e)}"}
    
    async def _procesar_contestacion(self, contenido: str, seccion) -> Dict[str, Any]:
        """Processes CONTESTACION stage using existing litis agents."""
        try:
            # First, preprocess and summarize
            resumen = preprocesar_y_resumir(self.proveedor_ia, contenido)
            if "error" in resumen:
                return {"error": f"Preprocessing failed: {resumen['error']}"}
            
            # Then analyze in depth
            analisis = analizar_contestacion(self.proveedor_ia, resumen)
            if "error" in analisis:
                return {"error": f"Analysis failed: {analisis['error']}"}
            
            return {
                "stage": "contestacion",
                "preprocessing": resumen,
                "analysis": analisis,
                "content_stats": {
                    "length_chars": len(contenido),
                    "confidence": seccion.confianza
                }
            }
            
        except Exception as e:
            return {"error": f"Exception in contestacion processing: {str(e)}"}
    
    async def _procesar_replica(self, contenido: str, seccion) -> Dict[str, Any]:
        """Processes REPLICA stage using existing litis agents."""
        try:
            # First, preprocess and summarize
            resumen = preprocesar_y_resumir(self.proveedor_ia, contenido)
            if "error" in resumen:
                return {"error": f"Preprocessing failed: {resumen['error']}"}
            
            # Then analyze in depth
            analisis = analizar_replica(self.proveedor_ia, resumen)
            if "error" in analisis:
                return {"error": f"Analysis failed: {analisis['error']}"}
            
            return {
                "stage": "replica",
                "preprocessing": resumen,
                "analysis": analisis,
                "content_stats": {
                    "length_chars": len(contenido),
                    "confidence": seccion.confianza
                }
            }
            
        except Exception as e:
            return {"error": f"Exception in replica processing: {str(e)}"}
    
    async def _generar_sintesis_estrategica(self, job_id: str, 
                                          resultados_etapas: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generates strategic synthesis from all stage analyses.
        """
        job_manager.update_job_status(
            job_id, JobStatus.PROCESSING,
            current_stage="Strategic Synthesis",
            progress=85.0
        )
        
        try:
            # Check if we have the minimum required stages for synthesis
            required_stages = ["demanda", "contestacion"]
            available_stages = [
                stage for stage in required_stages 
                if stage in resultados_etapas and "error" not in resultados_etapas[stage]
            ]
            
            if len(available_stages) < 2:
                return {
                    "status": "insufficient_data",
                    "message": "Need at least demanda and contestacion for synthesis",
                    "available_stages": list(resultados_etapas.keys())
                }
            
            # Extract analysis results for synthesis
            analisis_demanda = resultados_etapas["demanda"].get("analysis", {})
            analisis_contestacion = resultados_etapas["contestacion"].get("analysis", {})
            analisis_replica = None
            
            if "replica" in resultados_etapas and "error" not in resultados_etapas["replica"]:
                analisis_replica = resultados_etapas["replica"].get("analysis", {})
            
            # Generate litis synthesis using existing function
            sintesis_litis = sintetizar_litis(
                self.proveedor_ia,
                analisis_demanda,
                analisis_contestacion,
                analisis_replica
            )
            
            if "error" in sintesis_litis:
                return {"error": f"Litis synthesis failed: {sintesis_litis['error']}"}
            
            # TODO: Add strategic meta-analysis when estrategia_enjambre is implemented
            
            job_manager.log_message(job_id, "Strategic synthesis completed")
            
            return {
                "litis_synthesis": sintesis_litis,
                "synthesis_metadata": {
                    "stages_used": available_stages,
                    "synthesis_timestamp": datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            error_msg = f"Strategic synthesis failed: {str(e)}"
            job_manager.log_message(job_id, f"ERROR: {error_msg}")
            return {"error": error_msg}
    
    async def _persistir_resultados_completos(self, job_id: str, mapa_documento: MapaDocumento,
                                            resultados_etapas: Dict[str, Any],
                                            sintesis_estrategica: Dict[str, Any]):
        """
        Persists all results using the existing persistence system.
        """
        job_manager.update_job_status(
            job_id, JobStatus.PROCESSING,
            current_stage="Persisting Results",
            progress=90.0
        )
        
        try:
            # Persist each stage's results
            for stage_name, resultado in resultados_etapas.items():
                if "error" not in resultado and "analysis" in resultado:
                    # Get the original content for this stage
                    seccion = next(
                        (s for s in mapa_documento.secciones if s.etapa.value == stage_name),
                        None
                    )
                    
                    if seccion:
                        contenido_original = await self.file_reader.leer_seccion(
                            mapa_documento.ruta_archivo,
                            seccion.inicio_byte,
                            seccion.fin_byte
                        )
                        
                        # Persist using existing function
                        persistencia_resultado = persistir_datos(
                            self.proveedor_ia,
                            contenido_original,
                            resultado["analysis"],
                            stage_name,
                            os.path.basename(mapa_documento.ruta_archivo)
                        )
                        
                        job_manager.log_message(
                            job_id,
                            f"Persisted {stage_name}: {persistencia_resultado.get('resultado_persistencia', {}).get('status', 'Unknown')}"
                        )
            
            # Persist synthesis if available
            if "error" not in sintesis_estrategica and "litis_synthesis" in sintesis_estrategica:
                # Create combined content for synthesis persistence
                contenido_completo = ""
                for seccion in mapa_documento.secciones:
                    if seccion.etapa.value in resultados_etapas:
                        seccion_content = await self.file_reader.leer_seccion(
                            mapa_documento.ruta_archivo,
                            seccion.inicio_byte,
                            seccion.fin_byte
                        )
                        contenido_completo += f"\n\n=== {seccion.etapa.value.upper()} ===\n\n"
                        contenido_completo += seccion_content
                
                persistencia_sintesis = persistir_datos(
                    self.proveedor_ia,
                    contenido_completo,
                    sintesis_estrategica["litis_synthesis"],
                    "sintesis_litis",
                    os.path.basename(mapa_documento.ruta_archivo)
                )
                
                job_manager.log_message(
                    job_id,
                    f"Persisted synthesis: {persistencia_sintesis.get('resultado_persistencia', {}).get('status', 'Unknown')}"
                )
            
            # Store in vector database for chat functionality
            job_manager.update_job_status(
                job_id, JobStatus.PROCESSING,
                current_stage="Creating Vector Storage",
                progress=95.0
            )
            
            try:
                collection_name = await self.vector_storage.store_document_analysis(
                    job_id, mapa_documento, resultados_etapas
                )
                job_manager.log_message(
                    job_id, 
                    f"Vector storage created: {collection_name}"
                )
            except Exception as ve:
                job_manager.log_message(
                    job_id, 
                    f"WARNING: Vector storage failed: {str(ve)}"
                )
            
            job_manager.log_message(job_id, "All results persisted successfully")
            
        except Exception as e:
            error_msg = f"Persistence failed: {str(e)}"
            job_manager.log_message(job_id, f"WARNING: {error_msg}")
            print(f"WARNING: [MasterOrchestrator] {error_msg}")
    
    def get_supported_stages(self) -> List[str]:
        """Returns list of currently supported procedural stages."""
        return [stage.value for stage in self.stage_handlers.keys()]
    
    def get_orchestrator_stats(self) -> Dict[str, Any]:
        """Returns orchestrator statistics and configuration."""
        return {
            "provider": self.proveedor_ia,
            "supported_stages": self.get_supported_stages(),
            "total_handlers": len(self.stage_handlers),
            "pre_processor": type(self.pre_processor).__name__,
            "file_reader": type(self.file_reader).__name__,
            "config": {
                "chunk_size": self.pre_processor.chunk_size,
                "max_file_size_mb": self.pre_processor.max_file_size / (1024 * 1024),
                "max_section_size_mb": self.file_reader.max_section_size / (1024 * 1024)
            }
        }