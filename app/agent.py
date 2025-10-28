"""
Core Agent module for Legal Case Management System
Orchestrates all modules using LangGraph workflow for complex legal queries
"""

import os
import json
from typing import Dict, List, Optional, Any, TypedDict, Annotated
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import monitoring system
from .monitoring import get_monitoring_system, monitor_performance, monitor_ai_service

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# Import our modules
from .config import validate_configuration, LEGAL_STAGES
from .ingestion import (
    create_case,
    validate_document,
    get_case_list,
    get_case_status,
    ingest_complete_document
)
from .analysis_tools import (
    create_case_retriever,
    get_case_overview,
    validate_case_for_analysis,
    search_case_documents,
    search_legal_stage,
    compare_legal_stages
)
from .reporting import (
    format_conversational_response,
    format_formal_legal_report,
    format_stage_comparison,
    format_search_results_display,
    export_legal_document
)

class AgentError(Exception):
    """Custom exception for agent-related errors"""
    pass

# LangGraph State Definition
class GraphState(TypedDict):
    """State definition for the LangGraph workflow"""
    # Input parameters
    query: str
    case_name: str
    query_type: str  # "search", "analysis", "comparison", "ingestion"
    stage_filters: Optional[List[str]]
    
    # Document ingestion parameters
    document_path: Optional[str]
    document_stage: Optional[str]
    document_sub_stage: Optional[str]
    
    # Processing state
    messages: Annotated[List[BaseMessage], add_messages]
    current_step: str
    processing_metadata: Dict[str, Any]
    
    # Module results
    ingestion_results: Optional[Dict[str, Any]]
    analysis_results: Optional[Dict[str, Any]]
    formatted_response: Optional[Dict[str, Any]]
    
    # Error handling
    errors: List[str]
    warnings: List[str]
    
    # Final output
    final_response: Optional[str]
    response_metadata: Optional[Dict[str, Any]]

class LegalCaseAgent:
    """Core orchestrator agent that coordinates all modules using LangGraph"""
    
    def __init__(self):
        self.graph = None
        self.config_status = validate_configuration()
        self.monitoring = get_monitoring_system()
        self._initialize_graph()
        
        # Log agent initialization
        self.monitoring.logger.log_application_event("agent_initialized", {
            "config_status": self.config_status
        })
        
        logger.info("Legal Case Agent initialized")
    
    def _initialize_graph(self):
        """Initialize the LangGraph workflow"""
        try:
            # Create the state graph
            workflow = StateGraph(GraphState)
            
            # Add nodes
            workflow.add_node("validate_input", self.validate_input_node)
            workflow.add_node("ingestion", self.ingestion_node)
            workflow.add_node("analysis", self.analysis_node)
            workflow.add_node("formatting", self.formatting_node)
            workflow.add_node("error_handler", self.error_handler_node)
            
            # Add edges and routing
            workflow.set_entry_point("validate_input")
            
            # Conditional routing from validation
            workflow.add_conditional_edges(
                "validate_input",
                self.route_after_validation,
                {
                    "ingestion": "ingestion",
                    "analysis": "analysis", 
                    "error": "error_handler"
                }
            )
            
            # From ingestion
            workflow.add_edge("ingestion", "formatting")
            
            # From analysis
            workflow.add_edge("analysis", "formatting")
            
            # From formatting and error handler to END
            workflow.add_edge("formatting", END)
            workflow.add_edge("error_handler", END)
            
            # Compile the graph
            self.graph = workflow.compile()
            
            logger.info("LangGraph workflow initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing LangGraph workflow: {str(e)}")
            raise AgentError(f"Failed to initialize workflow: {str(e)}")
    
    # Node implementations
    def validate_input_node(self, state: GraphState) -> GraphState:
        """
        Validate input parameters and determine processing path
        """
        logger.info(f"Validating input for query type: {state.get('query_type', 'unknown')}")
        
        try:
            state["current_step"] = "validation"
            state["errors"] = state.get("errors", [])
            state["warnings"] = state.get("warnings", [])
            state["processing_metadata"] = state.get("processing_metadata", {})
            
            # Validate required fields
            if not state.get("case_name"):
                state["errors"].append("Case name is required")
            
            query_type = state.get("query_type", "")
            if query_type not in ["search", "analysis", "comparison", "ingestion"]:
                state["errors"].append(f"Invalid query type: {query_type}")
            
            # Validate case exists for non-ingestion operations
            if query_type != "ingestion":
                if not state.get("case_name"):
                    state["errors"].append("Case name required for analysis operations")
                else:
                    case_validation = validate_case_for_analysis(state["case_name"])
                    if not case_validation["valid"]:
                        state["errors"].extend(case_validation["errors"])
                        state["warnings"].extend(case_validation.get("warnings", []))
            
            # Validate ingestion-specific parameters
            if query_type == "ingestion":
                if not state.get("document_path"):
                    state["errors"].append("Document path required for ingestion")
                if not state.get("document_stage"):
                    state["errors"].append("Document stage required for ingestion")
                
                # Validate document and stage
                if state.get("document_path") and state.get("document_stage"):
                    doc_validation = validate_document(
                        state["document_path"],
                        state["document_stage"],
                        state.get("document_sub_stage")
                    )
                    if not doc_validation["overall_valid"]:
                        state["errors"].extend(doc_validation["errors"])
            
            # Validate analysis-specific parameters
            if query_type in ["search", "analysis", "comparison"]:
                if not state.get("query"):
                    state["errors"].append("Query is required for analysis operations")
                
                # Validate stage filters
                stage_filters = state.get("stage_filters", [])
                if stage_filters:
                    for stage in stage_filters:
                        if stage not in LEGAL_STAGES:
                            state["warnings"].append(f"Unknown legal stage: {stage}")
            
            # Add validation metadata
            state["processing_metadata"]["validation"] = {
                "timestamp": datetime.now().isoformat(),
                "config_status": self.config_status,
                "errors_count": len(state["errors"]),
                "warnings_count": len(state["warnings"])
            }
            
            # Add validation message
            if state["errors"]:
                state["messages"].append(
                    AIMessage(content=f"Validation failed with {len(state['errors'])} errors")
                )
            else:
                state["messages"].append(
                    AIMessage(content=f"Input validation successful for {query_type} operation")
                )
            
            logger.info(f"Input validation completed: {len(state['errors'])} errors, {len(state['warnings'])} warnings")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in validation node: {str(e)}")
            state["errors"].append(f"Validation error: {str(e)}")
            return state
    
    def ingestion_node(self, state: GraphState) -> GraphState:
        """
        Handle document ingestion operations by calling ingestion module functions
        """
        logger.info(f"Processing document ingestion for case: {state.get('case_name')}")
        
        try:
            state["current_step"] = "ingestion"
            
            case_name = state["case_name"]
            document_path = state["document_path"]
            document_stage = state["document_stage"]
            document_sub_stage = state.get("document_sub_stage")
            
            # Create case if it doesn't exist
            case_creation_result = create_case(case_name)
            if not case_creation_result["success"] and "already exists" not in case_creation_result.get("error", ""):
                state["errors"].append(f"Failed to create case: {case_creation_result['error']}")
                return state
            
            # Perform complete document ingestion
            ingestion_result = ingest_complete_document(
                case_name, 
                document_path, 
                document_stage, 
                document_sub_stage
            )
            
            state["ingestion_results"] = ingestion_result
            
            # Add processing metadata
            state["processing_metadata"]["ingestion"] = {
                "timestamp": datetime.now().isoformat(),
                "success": ingestion_result["success"],
                "processing_steps": len(ingestion_result.get("processing_steps", {})),
                "errors": len(ingestion_result.get("errors", []))
            }
            
            if ingestion_result["success"]:
                state["messages"].append(
                    AIMessage(content=f"Document successfully ingested: {ingestion_result['summary']}")
                )
                logger.info(f"Document ingestion successful for {case_name}")
            else:
                state["errors"].extend(ingestion_result.get("errors", []))
                state["messages"].append(
                    AIMessage(content=f"Document ingestion failed: {ingestion_result.get('errors', [])}")
                )
                logger.error(f"Document ingestion failed for {case_name}")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in ingestion node: {str(e)}")
            state["errors"].append(f"Ingestion error: {str(e)}")
            return state
    
    def analysis_node(self, state: GraphState) -> GraphState:
        """
        Handle analysis operations by calling analysis_tools module functions
        """
        logger.info(f"Processing analysis for case: {state.get('case_name')}, query: {state.get('query')}")
        
        try:
            state["current_step"] = "analysis"
            
            case_name = state["case_name"]
            query = state["query"]
            query_type = state["query_type"]
            stage_filters = state.get("stage_filters", [])
            
            analysis_results = {}
            
            # Route to appropriate analysis function based on query type
            if query_type == "search":
                # Multi-level search
                if stage_filters:
                    # Stage-specific search
                    search_results = search_legal_stage(
                        case_name, stage_filters[0], query, 
                        stage_filters[1] if len(stage_filters) > 1 else None
                    )
                else:
                    # General multi-level search
                    search_results = search_case_documents(case_name, query)
                
                analysis_results = search_results
                
            elif query_type == "analysis":
                # Enhanced analysis with relevance evaluation
                search_results = search_case_documents(case_name, query)
                
                if search_results.get("success") and search_results.get("results"):
                    # For now, just use the search results
                    # TODO: Implement evaluate_document_relevance_batch if needed
                    analysis_results = {
                        "search_results": search_results,
                        "success": True
                    }
                else:
                    analysis_results = search_results
                    
            elif query_type == "comparison":
                # Cross-stage analysis
                if len(stage_filters) >= 2:
                    comparison_results = compare_legal_stages(
                        case_name, stage_filters[0], stage_filters[1], query
                    )
                    analysis_results = comparison_results
                else:
                    state["errors"].append("Cross-stage comparison requires at least 2 stages")
                    return state
            
            state["analysis_results"] = analysis_results
            
            # Add processing metadata
            state["processing_metadata"]["analysis"] = {
                "timestamp": datetime.now().isoformat(),
                "query_type": query_type,
                "stage_filters": stage_filters,
                "success": analysis_results.get("success", False),
                "results_count": len(analysis_results.get("results", []))
            }
            
            if analysis_results.get("success"):
                state["messages"].append(
                    AIMessage(content=f"Analysis completed successfully: {len(analysis_results.get('results', []))} results found")
                )
                logger.info(f"Analysis successful for {case_name}: {query_type}")
            else:
                error_msg = analysis_results.get("error", "Unknown analysis error")
                state["errors"].append(f"Analysis failed: {error_msg}")
                state["messages"].append(
                    AIMessage(content=f"Analysis failed: {error_msg}")
                )
                logger.error(f"Analysis failed for {case_name}: {error_msg}")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in analysis node: {str(e)}")
            state["errors"].append(f"Analysis error: {str(e)}")
            return state
    
    def formatting_node(self, state: GraphState) -> GraphState:
        """
        Handle response formatting by calling reporting module functions
        """
        logger.info(f"Formatting response for query type: {state.get('query_type')}")
        
        try:
            state["current_step"] = "formatting"
            
            case_name = state["case_name"]
            query = state.get("query", "")
            query_type = state["query_type"]
            
            formatted_result = {}
            
            # Route to appropriate formatting function based on query type and results
            if query_type == "ingestion":
                # Format ingestion results
                ingestion_results = state.get("ingestion_results", {})
                
                if ingestion_results.get("success"):
                    content = f"Documento procesado exitosamente para el caso '{case_name}'.\n\n"
                    content += f"**Resumen del procesamiento:**\n"
                    
                    summary = ingestion_results.get("summary", {})
                    content += f"- Documento almacenado en formato original: ✓\n"
                    content += f"- Fragmentos de texto creados: {summary.get('chunks_created', 0)}\n"
                    content += f"- Embeddings generados: {summary.get('embeddings_generated', 0)}\n"
                    content += f"- Vectores almacenados: {summary.get('vectors_stored', 0)}\n"
                    content += f"- Servicio de IA utilizado: {summary.get('ai_service_used', 'N/A')}\n"
                    
                    formatted_result = format_conversational_response(
                        content, [], case_name, "Ingesta de documento",
                        confidence_level="Alta"
                    )
                else:
                    content = f"Error al procesar el documento para el caso '{case_name}'.\n\n"
                    content += "**Errores encontrados:**\n"
                    for error in ingestion_results.get("errors", []):
                        content += f"- {error}\n"
                    
                    formatted_result = {
                        "success": False,
                        "formatted_response": content,
                        "format_type": "error_response"
                    }
                    
            elif query_type == "search":
                # Format search results
                analysis_results = state.get("analysis_results", {})
                
                if analysis_results.get("success"):
                    search_results = analysis_results.get("results", [])
                    formatted_result = format_search_results_display(
                        search_results, case_name, query
                    )
                else:
                    formatted_result = {
                        "success": False,
                        "formatted_response": f"No se encontraron resultados para la consulta: {query}",
                        "format_type": "no_results"
                    }
                    
            elif query_type == "analysis":
                # Format detailed analysis
                analysis_results = state.get("analysis_results", {})
                
                if analysis_results.get("success"):
                    # Extract search results and relevance evaluation
                    search_data = analysis_results.get("search_results", {})
                    relevance_data = analysis_results.get("relevance_evaluation", {})
                    
                    # Create comprehensive analysis content
                    content = f"Análisis detallado para la consulta: '{query}'\n\n"
                    
                    if search_data.get("results"):
                        content += f"Se encontraron {len(search_data['results'])} documentos relevantes.\n\n"
                        
                        # Add relevance insights if available
                        if relevance_data.get("success"):
                            high_relevance = [r for r in relevance_data.get("results", []) if r.get("relevance_score", 0) > 0.7]
                            if high_relevance:
                                content += f"**Documentos de alta relevancia:** {len(high_relevance)}\n\n"
                    
                    formatted_result = format_conversational_response(
                        content, search_data.get("results", []), case_name, query,
                        confidence_level="Media"
                    )
                else:
                    formatted_result = {
                        "success": False,
                        "formatted_response": f"Error en el análisis: {analysis_results.get('error', 'Error desconocido')}",
                        "format_type": "error_response"
                    }
                    
            elif query_type == "comparison":
                # Format comparative analysis
                analysis_results = state.get("analysis_results", {})
                
                if analysis_results.get("success"):
                    formatted_result = format_stage_comparison(analysis_results, case_name)
                else:
                    formatted_result = {
                        "success": False,
                        "formatted_response": f"Error en el análisis comparativo: {analysis_results.get('error', 'Error desconocido')}",
                        "format_type": "error_response"
                    }
            
            state["formatted_response"] = formatted_result
            
            # Extract final response
            if formatted_result.get("success"):
                state["final_response"] = formatted_result.get("formatted_response", formatted_result.get("formatted_results", ""))
                state["response_metadata"] = formatted_result.get("metadata", {})
                
                state["messages"].append(
                    AIMessage(content="Response formatted successfully")
                )
                logger.info(f"Response formatting successful for {query_type}")
            else:
                state["final_response"] = formatted_result.get("formatted_response", "Error en el formateo de la respuesta")
                state["errors"].append("Response formatting failed")
                
                state["messages"].append(
                    AIMessage(content="Response formatting failed")
                )
                logger.error(f"Response formatting failed for {query_type}")
            
            # Add processing metadata
            state["processing_metadata"]["formatting"] = {
                "timestamp": datetime.now().isoformat(),
                "format_type": formatted_result.get("format_type", "unknown"),
                "success": formatted_result.get("success", False)
            }
            
            return state
            
        except Exception as e:
            logger.error(f"Error in formatting node: {str(e)}")
            state["errors"].append(f"Formatting error: {str(e)}")
            state["final_response"] = f"Error al formatear la respuesta: {str(e)}"
            return state
    
    def error_handler_node(self, state: GraphState) -> GraphState:
        """
        Handle errors and provide user-friendly error responses
        """
        logger.info("Processing errors in error handler node")
        
        try:
            state["current_step"] = "error_handling"
            
            errors = state.get("errors", [])
            warnings = state.get("warnings", [])
            
            # Create error response
            error_content = "Se encontraron los siguientes problemas:\n\n"
            
            if errors:
                error_content += "**Errores:**\n"
                for i, error in enumerate(errors, 1):
                    error_content += f"{i}. {error}\n"
                error_content += "\n"
            
            if warnings:
                error_content += "**Advertencias:**\n"
                for i, warning in enumerate(warnings, 1):
                    error_content += f"{i}. {warning}\n"
                error_content += "\n"
            
            error_content += "Por favor, revise los parámetros de entrada y vuelva a intentar."
            
            state["final_response"] = error_content
            state["response_metadata"] = {
                "error_count": len(errors),
                "warning_count": len(warnings),
                "processing_failed": True
            }
            
            state["messages"].append(
                AIMessage(content=f"Error handling completed: {len(errors)} errors processed")
            )
            
            logger.info(f"Error handling completed: {len(errors)} errors, {len(warnings)} warnings")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in error handler node: {str(e)}")
            state["final_response"] = f"Error crítico en el procesamiento: {str(e)}"
            return state
    
    # Routing functions
    def route_after_validation(self, state: GraphState) -> str:
        """
        Route to appropriate node after validation
        """
        if state.get("errors"):
            return "error"
        
        query_type = state.get("query_type", "")
        
        if query_type == "ingestion":
            return "ingestion"
        elif query_type in ["search", "analysis", "comparison"]:
            return "analysis"
        else:
            return "error"  
  
    # Public interface methods for direct module communication
    @monitor_performance("document_ingestion")
    def process_document_ingestion(self, case_name: str, document_path: str, 
                                 document_stage: str, document_sub_stage: Optional[str] = None) -> Dict[str, Any]:
        """
        Process document ingestion with error handling and retry logic
        
        Args:
            case_name: Name of the legal case
            document_path: Path to the document file
            document_stage: Legal stage of the document
            document_sub_stage: Optional sub-stage
            
        Returns:
            Dictionary with ingestion results
        """
        try:
            logger.info(f"Processing document ingestion: {case_name} - {document_path}")
            
            # Log ingestion start
            self.monitoring.logger.log_application_event("document_ingestion_started", {
                "case_name": case_name,
                "document_stage": document_stage,
                "document_sub_stage": document_sub_stage
            })
            
            # Prepare initial state
            initial_state = GraphState(
                query="",
                case_name=case_name,
                query_type="ingestion",
                stage_filters=None,
                document_path=document_path,
                document_stage=document_stage,
                document_sub_stage=document_sub_stage,
                messages=[HumanMessage(content=f"Ingest document: {document_path}")],
                current_step="",
                processing_metadata={},
                ingestion_results=None,
                analysis_results=None,
                formatted_response=None,
                errors=[],
                warnings=[],
                final_response=None,
                response_metadata=None
            )
            
            # Execute workflow
            result = self.graph.invoke(initial_state)
            
            success = len(result.get("errors", [])) == 0
            
            # Log ingestion completion
            self.monitoring.logger.log_application_event("document_ingestion_completed", {
                "case_name": case_name,
                "success": success,
                "errors_count": len(result.get("errors", [])),
                "warnings_count": len(result.get("warnings", []))
            })
            
            return {
                "success": success,
                "final_response": result.get("final_response", ""),
                "ingestion_results": result.get("ingestion_results", {}),
                "processing_metadata": result.get("processing_metadata", {}),
                "errors": result.get("errors", []),
                "warnings": result.get("warnings", [])
            }
            
        except Exception as e:
            logger.error(f"Error in document ingestion processing: {str(e)}")
            
            # Log error
            self.monitoring.logger.log_error(e, {
                "operation": "document_ingestion",
                "case_name": case_name,
                "document_path": document_path
            })
            
            return {
                "success": False,
                "error": str(e),
                "final_response": f"Error al procesar la ingesta del documento: {str(e)}"
            }
    
    @monitor_performance("legal_query")
    def process_legal_query(self, case_name: str, query: str, query_type: str = "search",
                          stage_filters: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Process legal query with error handling and retry logic
        
        Args:
            case_name: Name of the legal case
            query: Legal query string
            query_type: Type of query ("search", "analysis", "comparison")
            stage_filters: Optional list of legal stages to filter by
            
        Returns:
            Dictionary with query results
        """
        try:
            logger.info(f"Processing legal query: {case_name} - {query} ({query_type})")
            
            # Log query start
            self.monitoring.logger.log_application_event("legal_query_started", {
                "case_name": case_name,
                "query_type": query_type,
                "query_length": len(query),
                "stage_filters": stage_filters
            })
            
            # Prepare initial state
            initial_state = GraphState(
                query=query,
                case_name=case_name,
                query_type=query_type,
                stage_filters=stage_filters,
                document_path=None,
                document_stage=None,
                document_sub_stage=None,
                messages=[HumanMessage(content=f"Legal query: {query}")],
                current_step="",
                processing_metadata={},
                ingestion_results=None,
                analysis_results=None,
                formatted_response=None,
                errors=[],
                warnings=[],
                final_response=None,
                response_metadata=None
            )
            
            # Execute workflow
            result = self.graph.invoke(initial_state)
            
            success = len(result.get("errors", [])) == 0
            
            # Log query completion
            self.monitoring.logger.log_application_event("legal_query_completed", {
                "case_name": case_name,
                "query_type": query_type,
                "success": success,
                "errors_count": len(result.get("errors", [])),
                "warnings_count": len(result.get("warnings", [])),
                "response_length": len(result.get("final_response", ""))
            })
            
            return {
                "success": success,
                "final_response": result.get("final_response", ""),
                "analysis_results": result.get("analysis_results", {}),
                "formatted_response": result.get("formatted_response", {}),
                "processing_metadata": result.get("processing_metadata", {}),
                "errors": result.get("errors", []),
                "warnings": result.get("warnings", [])
            }
            
        except Exception as e:
            logger.error(f"Error in legal query processing: {str(e)}")
            
            # Log error
            self.monitoring.logger.log_error(e, {
                "operation": "legal_query",
                "case_name": case_name,
                "query_type": query_type,
                "query": query[:100]  # First 100 chars for privacy
            })
            
            return {
                "success": False,
                "error": str(e),
                "final_response": f"Error al procesar la consulta legal: {str(e)}"
            }
    
    def check_module_availability(self) -> Dict[str, Any]:
        """
        Check availability of all required modules and services
        
        Returns:
            Dictionary with module availability status
        """
        try:
            availability_status = {
                "config": self.config_status,
                "modules": {},
                "services": {},
                "overall_status": "unknown"
            }
            
            # Check ingestion module
            try:
                case_list = get_case_list()
                availability_status["modules"]["ingestion"] = {
                    "available": True,
                    "cases_found": len(case_list)
                }
            except Exception as e:
                availability_status["modules"]["ingestion"] = {
                    "available": False,
                    "error": str(e)
                }
            
            # Check analysis module
            try:
                # Try to validate a dummy case (will fail but module should be importable)
                validate_case_for_analysis("dummy_case")
                availability_status["modules"]["analysis"] = {
                    "available": True,
                    "note": "Module loaded successfully"
                }
            except Exception as e:
                if "does not exist" in str(e):
                    # Expected error for dummy case
                    availability_status["modules"]["analysis"] = {
                        "available": True,
                        "note": "Module loaded successfully"
                    }
                else:
                    availability_status["modules"]["analysis"] = {
                        "available": False,
                        "error": str(e)
                    }
            
            # Check reporting module
            try:
                # Try to format a dummy response
                format_conversational_response("test", [], "test_case", "test_query")
                availability_status["modules"]["reporting"] = {
                    "available": True,
                    "note": "Module loaded successfully"
                }
            except Exception as e:
                availability_status["modules"]["reporting"] = {
                    "available": False,
                    "error": str(e)
                }
            
            # Check AI services (from config)
            availability_status["services"]["google_api"] = {
                "configured": self.config_status.get("google_api_key", False)
            }
            
            # Determine overall status
            modules_available = all(
                module.get("available", False) 
                for module in availability_status["modules"].values()
            )
            
            if modules_available:
                availability_status["overall_status"] = "ready"
            else:
                availability_status["overall_status"] = "degraded"
            
            return availability_status
            
        except Exception as e:
            logger.error(f"Error checking module availability: {str(e)}")
            return {
                "overall_status": "error",
                "error": str(e)
            }
    
    def retry_failed_operation(self, operation_type: str, parameters: Dict[str, Any], 
                             max_retries: int = 3) -> Dict[str, Any]:
        """
        Retry failed operations with exponential backoff
        
        Args:
            operation_type: Type of operation to retry ("ingestion", "query")
            parameters: Parameters for the operation
            max_retries: Maximum number of retry attempts
            
        Returns:
            Dictionary with retry results
        """
        import time
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Retry attempt {attempt + 1}/{max_retries} for {operation_type}")
                
                if operation_type == "ingestion":
                    result = self.process_document_ingestion(**parameters)
                elif operation_type == "query":
                    result = self.process_legal_query(**parameters)
                else:
                    return {
                        "success": False,
                        "error": f"Unknown operation type: {operation_type}"
                    }
                
                if result.get("success"):
                    logger.info(f"Retry successful on attempt {attempt + 1}")
                    result["retry_attempt"] = attempt + 1
                    return result
                
                # Wait before next retry (exponential backoff)
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    logger.info(f"Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                
            except Exception as e:
                logger.error(f"Retry attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_retries - 1:
                    return {
                        "success": False,
                        "error": f"All retry attempts failed. Last error: {str(e)}",
                        "retry_attempts": max_retries
                    }
        
        return {
            "success": False,
            "error": "Maximum retry attempts exceeded",
            "retry_attempts": max_retries
        }
    
    def get_processing_status(self, operation_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get status of current or recent processing operations
        
        Args:
            operation_id: Optional operation ID to check specific operation
            
        Returns:
            Dictionary with processing status
        """
        try:
            # For now, return general system status
            # In a full implementation, this could track specific operations
            
            status = {
                "system_status": "operational",
                "modules_available": True,
                "recent_operations": [],
                "timestamp": datetime.now().isoformat()
            }
            
            # Check module availability
            availability = self.check_module_availability()
            status["modules_available"] = availability.get("overall_status") == "ready"
            status["module_details"] = availability
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting processing status: {str(e)}")
            return {
                "system_status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

# Global agent instance
_agent_instance = None

def get_agent() -> LegalCaseAgent:
    """
    Get or create the global agent instance
    
    Returns:
        LegalCaseAgent instance
    """
    global _agent_instance
    
    if _agent_instance is None:
        _agent_instance = LegalCaseAgent()
    
    return _agent_instance

# Public functions for direct Python calls
def process_document_ingestion(case_name: str, document_path: str, document_stage: str, 
                             document_sub_stage: Optional[str] = None) -> Dict[str, Any]:
    """
    Process document ingestion using the agent orchestrator
    
    Args:
        case_name: Name of the legal case
        document_path: Path to the document file
        document_stage: Legal stage of the document
        document_sub_stage: Optional sub-stage
        
    Returns:
        Dictionary with ingestion results
    """
    try:
        agent = get_agent()
        return agent.process_document_ingestion(case_name, document_path, document_stage, document_sub_stage)
        
    except Exception as e:
        logger.error(f"Error in document ingestion: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "final_response": f"Error al procesar la ingesta del documento: {str(e)}"
        }

def process_legal_search(case_name: str, query: str, stage_filters: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Process legal search query using the agent orchestrator
    
    Args:
        case_name: Name of the legal case
        query: Search query string
        stage_filters: Optional list of legal stages to filter by
        
    Returns:
        Dictionary with search results
    """
    try:
        agent = get_agent()
        return agent.process_legal_query(case_name, query, "search", stage_filters)
        
    except Exception as e:
        logger.error(f"Error in legal search: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "final_response": f"Error al procesar la búsqueda legal: {str(e)}"
        }

def process_legal_analysis(case_name: str, query: str, stage_filters: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Process detailed legal analysis using the agent orchestrator
    
    Args:
        case_name: Name of the legal case
        query: Analysis query string
        stage_filters: Optional list of legal stages to filter by
        
    Returns:
        Dictionary with analysis results
    """
    try:
        agent = get_agent()
        return agent.process_legal_query(case_name, query, "analysis", stage_filters)
        
    except Exception as e:
        logger.error(f"Error in legal analysis: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "final_response": f"Error al procesar el análisis legal: {str(e)}"
        }

def process_stage_comparison(case_name: str, query: str, stage1: str, stage2: str) -> Dict[str, Any]:
    """
    Process cross-stage comparison using the agent orchestrator
    
    Args:
        case_name: Name of the legal case
        query: Comparison query string
        stage1: First legal stage to compare
        stage2: Second legal stage to compare
        
    Returns:
        Dictionary with comparison results
    """
    try:
        agent = get_agent()
        return agent.process_legal_query(case_name, query, "comparison", [stage1, stage2])
        
    except Exception as e:
        logger.error(f"Error in stage comparison: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "final_response": f"Error al procesar la comparación de etapas: {str(e)}"
        }

def check_agent_status() -> Dict[str, Any]:
    """
    Check the status of the agent and all its modules
    
    Returns:
        Dictionary with agent status information
    """
    try:
        agent = get_agent()
        return agent.check_module_availability()
        
    except Exception as e:
        logger.error(f"Error checking agent status: {str(e)}")
        return {
            "overall_status": "error",
            "error": str(e)
        }

def get_agent_processing_status() -> Dict[str, Any]:
    """
    Get current processing status of the agent
    
    Returns:
        Dictionary with processing status
    """
    try:
        agent = get_agent()
        return agent.get_processing_status()
        
    except Exception as e:
        logger.error(f"Error getting agent processing status: {str(e)}")
        return {
            "system_status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

class WorkflowOrchestrator:
    """Handles complex workflow patterns and routing logic"""
    
    def __init__(self, agent: LegalCaseAgent):
        self.agent = agent
        self.workflow_patterns = self._initialize_workflow_patterns()
    
    def _initialize_workflow_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize workflow patterns for different legal analysis scenarios"""
        return {
            "simple_search": {
                "description": "Basic document search within a case",
                "steps": ["validate_input", "analysis", "formatting"],
                "requirements": ["case_name", "query"],
                "optional": ["stage_filters"]
            },
            "stage_comparison": {
                "description": "Compare documents between legal stages",
                "steps": ["validate_input", "analysis", "formatting"],
                "requirements": ["case_name", "query", "stage_filters"],
                "validation": "requires_two_stages"
            },
            "document_ingestion": {
                "description": "Ingest new document into case",
                "steps": ["validate_input", "ingestion", "formatting"],
                "requirements": ["case_name", "document_path", "document_stage"],
                "optional": ["document_sub_stage"]
            },
            "comprehensive_analysis": {
                "description": "Multi-step analysis with relevance evaluation",
                "steps": ["validate_input", "analysis", "formatting"],
                "requirements": ["case_name", "query"],
                "features": ["relevance_evaluation", "cross_reference"]
            },
            "case_overview": {
                "description": "Generate comprehensive case overview",
                "steps": ["validate_input", "analysis", "formatting"],
                "requirements": ["case_name"],
                "special_handling": "overview_mode"
            }
        }
    
    def determine_workflow_pattern(self, state: GraphState) -> str:
        """
        Determine the appropriate workflow pattern based on input parameters
        
        Args:
            state: Current graph state
            
        Returns:
            Workflow pattern name
        """
        try:
            query_type = state.get("query_type", "")
            stage_filters = state.get("stage_filters", [])
            query = state.get("query", "")
            
            # Document ingestion workflow
            if query_type == "ingestion":
                return "document_ingestion"
            
            # Stage comparison workflow
            if query_type == "comparison" or len(stage_filters) >= 2:
                return "stage_comparison"
            
            # Case overview workflow (no specific query)
            if not query or query.lower() in ["overview", "resumen", "estado del caso"]:
                return "case_overview"
            
            # Comprehensive analysis workflow (detailed analysis)
            if query_type == "analysis":
                return "comprehensive_analysis"
            
            # Default to simple search
            return "simple_search"
            
        except Exception as e:
            logger.error(f"Error determining workflow pattern: {str(e)}")
            return "simple_search"
    
    def validate_workflow_requirements(self, pattern: str, state: GraphState) -> Dict[str, Any]:
        """
        Validate that state meets workflow pattern requirements
        
        Args:
            pattern: Workflow pattern name
            state: Current graph state
            
        Returns:
            Validation results
        """
        try:
            if pattern not in self.workflow_patterns:
                return {
                    "valid": False,
                    "errors": [f"Unknown workflow pattern: {pattern}"]
                }
            
            pattern_config = self.workflow_patterns[pattern]
            validation_result = {
                "valid": True,
                "errors": [],
                "warnings": [],
                "pattern": pattern
            }
            
            # Check required fields
            for requirement in pattern_config.get("requirements", []):
                if not state.get(requirement):
                    validation_result["errors"].append(f"Missing required field: {requirement}")
            
            # Special validations
            validation_type = pattern_config.get("validation")
            if validation_type == "requires_two_stages":
                stage_filters = state.get("stage_filters", [])
                if len(stage_filters) < 2:
                    validation_result["errors"].append("Stage comparison requires at least 2 stages")
            
            # Check optional fields and warn if missing
            for optional in pattern_config.get("optional", []):
                if not state.get(optional):
                    validation_result["warnings"].append(f"Optional field not provided: {optional}")
            
            validation_result["valid"] = len(validation_result["errors"]) == 0
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating workflow requirements: {str(e)}")
            return {
                "valid": False,
                "errors": [f"Validation error: {str(e)}"],
                "pattern": pattern
            }
    
    def optimize_execution_path(self, pattern: str, state: GraphState) -> Dict[str, Any]:
        """
        Optimize execution path based on workflow pattern and state
        
        Args:
            pattern: Workflow pattern name
            state: Current graph state
            
        Returns:
            Optimization recommendations
        """
        try:
            optimization = {
                "pattern": pattern,
                "optimizations": [],
                "estimated_time": "unknown",
                "resource_requirements": "normal"
            }
            
            # Pattern-specific optimizations
            if pattern == "simple_search":
                case_validation = validate_case_for_analysis(state["case_name"])
                if case_validation.get("vector_ready"):
                    optimization["optimizations"].append("Use vector search for faster results")
                    optimization["estimated_time"] = "fast"
                else:
                    optimization["optimizations"].append("Vector search not available, using text search")
                    optimization["estimated_time"] = "medium"
            
            elif pattern == "document_ingestion":
                optimization["optimizations"].append("Full pipeline: raw storage + vectorization")
                optimization["estimated_time"] = "slow"
                optimization["resource_requirements"] = "high"
            
            elif pattern == "stage_comparison":
                optimization["optimizations"].append("Cross-stage analysis with temporal relationship detection")
                optimization["estimated_time"] = "medium"
            
            elif pattern == "comprehensive_analysis":
                optimization["optimizations"].append("Multi-level search with relevance evaluation")
                optimization["estimated_time"] = "medium"
                optimization["resource_requirements"] = "high"
            
            elif pattern == "case_overview":
                optimization["optimizations"].append("Aggregate statistics and document summaries")
                optimization["estimated_time"] = "fast"
            
            return optimization
            
        except Exception as e:
            logger.error(f"Error optimizing execution path: {str(e)}")
            return {
                "pattern": pattern,
                "optimizations": [],
                "error": str(e)
            }

class StateManager:
    """Manages state transitions and persistence across workflow steps"""
    
    def __init__(self):
        self.state_history = []
        self.checkpoints = {}
    
    def create_checkpoint(self, state: GraphState, checkpoint_name: str):
        """
        Create a checkpoint of the current state
        
        Args:
            state: Current graph state
            checkpoint_name: Name for the checkpoint
        """
        try:
            # Create a deep copy of relevant state data
            checkpoint_data = {
                "timestamp": datetime.now().isoformat(),
                "current_step": state.get("current_step", ""),
                "processing_metadata": state.get("processing_metadata", {}),
                "errors": state.get("errors", []).copy(),
                "warnings": state.get("warnings", []).copy()
            }
            
            self.checkpoints[checkpoint_name] = checkpoint_data
            logger.info(f"Created checkpoint: {checkpoint_name}")
            
        except Exception as e:
            logger.error(f"Error creating checkpoint {checkpoint_name}: {str(e)}")
    
    def restore_checkpoint(self, state: GraphState, checkpoint_name: str) -> bool:
        """
        Restore state from a checkpoint
        
        Args:
            state: Current graph state to restore to
            checkpoint_name: Name of checkpoint to restore
            
        Returns:
            True if restoration successful, False otherwise
        """
        try:
            if checkpoint_name not in self.checkpoints:
                logger.error(f"Checkpoint not found: {checkpoint_name}")
                return False
            
            checkpoint_data = self.checkpoints[checkpoint_name]
            
            # Restore relevant state data
            state["current_step"] = checkpoint_data["current_step"]
            state["processing_metadata"] = checkpoint_data["processing_metadata"]
            state["errors"] = checkpoint_data["errors"].copy()
            state["warnings"] = checkpoint_data["warnings"].copy()
            
            logger.info(f"Restored checkpoint: {checkpoint_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error restoring checkpoint {checkpoint_name}: {str(e)}")
            return False
    
    def track_state_transition(self, from_step: str, to_step: str, state: GraphState):
        """
        Track state transitions for debugging and optimization
        
        Args:
            from_step: Previous step name
            to_step: Next step name
            state: Current graph state
        """
        try:
            transition = {
                "timestamp": datetime.now().isoformat(),
                "from_step": from_step,
                "to_step": to_step,
                "case_name": state.get("case_name", ""),
                "query_type": state.get("query_type", ""),
                "errors_count": len(state.get("errors", [])),
                "warnings_count": len(state.get("warnings", []))
            }
            
            self.state_history.append(transition)
            
            # Keep only last 100 transitions
            if len(self.state_history) > 100:
                self.state_history = self.state_history[-100:]
            
        except Exception as e:
            logger.error(f"Error tracking state transition: {str(e)}")
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """
        Get summary of execution history
        
        Returns:
            Dictionary with execution summary
        """
        try:
            if not self.state_history:
                return {"message": "No execution history available"}
            
            summary = {
                "total_transitions": len(self.state_history),
                "checkpoints_created": len(self.checkpoints),
                "recent_transitions": self.state_history[-5:] if len(self.state_history) >= 5 else self.state_history,
                "error_transitions": [t for t in self.state_history if t["errors_count"] > 0],
                "most_common_query_types": {}
            }
            
            # Count query types
            query_type_counts = {}
            for transition in self.state_history:
                query_type = transition.get("query_type", "unknown")
                query_type_counts[query_type] = query_type_counts.get(query_type, 0) + 1
            
            summary["most_common_query_types"] = query_type_counts
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting execution summary: {str(e)}")
            return {"error": str(e)}

# Enhanced agent with workflow orchestration
class EnhancedLegalCaseAgent(LegalCaseAgent):
    """Enhanced agent with advanced workflow orchestration capabilities"""
    
    def __init__(self):
        super().__init__()
        self.orchestrator = WorkflowOrchestrator(self)
        self.state_manager = StateManager()
    
    def process_with_orchestration(self, **kwargs) -> Dict[str, Any]:
        """
        Process request with advanced orchestration
        
        Args:
            **kwargs: Request parameters
            
        Returns:
            Dictionary with processing results
        """
        try:
            # Create initial state
            initial_state = self._create_initial_state(**kwargs)
            
            # Determine workflow pattern
            pattern = self.orchestrator.determine_workflow_pattern(initial_state)
            logger.info(f"Determined workflow pattern: {pattern}")
            
            # Validate workflow requirements
            validation = self.orchestrator.validate_workflow_requirements(pattern, initial_state)
            if not validation["valid"]:
                return {
                    "success": False,
                    "errors": validation["errors"],
                    "workflow_pattern": pattern
                }
            
            # Optimize execution path
            optimization = self.orchestrator.optimize_execution_path(pattern, initial_state)
            logger.info(f"Execution optimization: {optimization}")
            
            # Create checkpoint before execution
            self.state_manager.create_checkpoint(initial_state, f"pre_execution_{pattern}")
            
            # Execute workflow
            result = self.graph.invoke(initial_state)
            
            # Track final state
            self.state_manager.track_state_transition("execution", "completed", result)
            
            # Enhance result with orchestration metadata
            result["orchestration_metadata"] = {
                "workflow_pattern": pattern,
                "validation": validation,
                "optimization": optimization,
                "execution_summary": self.state_manager.get_execution_summary()
            }
            
            return {
                "success": len(result.get("errors", [])) == 0,
                "final_response": result.get("final_response", ""),
                "result": result,
                "orchestration_metadata": result["orchestration_metadata"]
            }
            
        except Exception as e:
            logger.error(f"Error in orchestrated processing: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "final_response": f"Error en el procesamiento orquestado: {str(e)}"
            }
    
    def _create_initial_state(self, **kwargs) -> GraphState:
        """Create initial state from request parameters"""
        return GraphState(
            query=kwargs.get("query", ""),
            case_name=kwargs.get("case_name", ""),
            query_type=kwargs.get("query_type", "search"),
            stage_filters=kwargs.get("stage_filters"),
            document_path=kwargs.get("document_path"),
            document_stage=kwargs.get("document_stage"),
            document_sub_stage=kwargs.get("document_sub_stage"),
            messages=[HumanMessage(content=kwargs.get("query", ""))],
            current_step="",
            processing_metadata={},
            ingestion_results=None,
            analysis_results=None,
            formatted_response=None,
            errors=[],
            warnings=[],
            final_response=None,
            response_metadata=None
        )

# Update global agent to use enhanced version
def get_enhanced_agent() -> EnhancedLegalCaseAgent:
    """
    Get or create the global enhanced agent instance
    
    Returns:
        EnhancedLegalCaseAgent instance
    """
    global _agent_instance
    
    if _agent_instance is None or not isinstance(_agent_instance, EnhancedLegalCaseAgent):
        _agent_instance = EnhancedLegalCaseAgent()
    
    return _agent_instance

class GraphExecutionManager:
    """Manages graph compilation and execution with optimization and monitoring"""
    
    def __init__(self, agent: LegalCaseAgent):
        self.agent = agent
        self.execution_stats = {
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
            "average_execution_time": 0.0,
            "node_execution_times": {}
        }
        self.execution_log = []
    
    def compile_optimized_graph(self) -> StateGraph:
        """
        Compile graph with optimizations for legal case processing
        
        Returns:
            Compiled StateGraph instance
        """
        try:
            logger.info("Compiling optimized LangGraph workflow")
            
            # Create the state graph with optimizations
            workflow = StateGraph(GraphState)
            
            # Add nodes with execution monitoring
            workflow.add_node("validate_input", self._monitored_node(self.agent.validate_input_node, "validate_input"))
            workflow.add_node("ingestion", self._monitored_node(self.agent.ingestion_node, "ingestion"))
            workflow.add_node("analysis", self._monitored_node(self.agent.analysis_node, "analysis"))
            workflow.add_node("formatting", self._monitored_node(self.agent.formatting_node, "formatting"))
            workflow.add_node("error_handler", self._monitored_node(self.agent.error_handler_node, "error_handler"))
            
            # Set entry point
            workflow.set_entry_point("validate_input")
            
            # Add conditional routing with enhanced logic
            workflow.add_conditional_edges(
                "validate_input",
                self._enhanced_routing_logic,
                {
                    "ingestion": "ingestion",
                    "analysis": "analysis",
                    "error": "error_handler"
                }
            )
            
            # Add edges with error handling
            workflow.add_edge("ingestion", "formatting")
            workflow.add_edge("analysis", "formatting")
            workflow.add_edge("formatting", END)
            workflow.add_edge("error_handler", END)
            
            # Compile with optimizations
            compiled_graph = workflow.compile(
                checkpointer=None,  # Could add checkpointing for long-running processes
                debug=True  # Enable debug mode for development
            )
            
            logger.info("Graph compilation completed successfully")
            return compiled_graph
            
        except Exception as e:
            logger.error(f"Error compiling graph: {str(e)}")
            raise AgentError(f"Graph compilation failed: {str(e)}")
    
    def _monitored_node(self, node_func, node_name: str):
        """
        Wrap node function with monitoring and error handling
        
        Args:
            node_func: Original node function
            node_name: Name of the node for logging
            
        Returns:
            Wrapped node function
        """
        def wrapped_node(state: GraphState) -> GraphState:
            start_time = datetime.now()
            
            try:
                logger.info(f"Executing node: {node_name}")
                
                # Execute original node function
                result_state = node_func(state)
                
                # Calculate execution time
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Update statistics
                self._update_node_stats(node_name, execution_time, True)
                
                # Log execution
                self._log_node_execution(node_name, execution_time, True, result_state)
                
                logger.info(f"Node {node_name} completed successfully in {execution_time:.2f}s")
                
                return result_state
                
            except Exception as e:
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Update statistics
                self._update_node_stats(node_name, execution_time, False)
                
                # Log error
                self._log_node_execution(node_name, execution_time, False, state, str(e))
                
                logger.error(f"Node {node_name} failed after {execution_time:.2f}s: {str(e)}")
                
                # Add error to state
                if "errors" not in state:
                    state["errors"] = []
                state["errors"].append(f"Node {node_name} failed: {str(e)}")
                
                return state
        
        return wrapped_node
    
    def _enhanced_routing_logic(self, state: GraphState) -> str:
        """
        Enhanced routing logic with better decision making
        
        Args:
            state: Current graph state
            
        Returns:
            Next node name
        """
        try:
            # Check for errors first
            if state.get("errors"):
                logger.info("Routing to error handler due to validation errors")
                return "error"
            
            query_type = state.get("query_type", "")
            
            # Route based on query type with additional validation
            if query_type == "ingestion":
                # Additional validation for ingestion
                if not state.get("document_path") or not state.get("document_stage"):
                    logger.warning("Incomplete ingestion parameters, routing to error handler")
                    return "error"
                logger.info("Routing to ingestion node")
                return "ingestion"
                
            elif query_type in ["search", "analysis", "comparison"]:
                # Additional validation for analysis
                if not state.get("query") or not state.get("case_name"):
                    logger.warning("Incomplete analysis parameters, routing to error handler")
                    return "error"
                logger.info("Routing to analysis node")
                return "analysis"
            
            else:
                logger.warning(f"Unknown query type: {query_type}, routing to error handler")
                return "error"
                
        except Exception as e:
            logger.error(f"Error in routing logic: {str(e)}")
            return "error"
    
    def _update_node_stats(self, node_name: str, execution_time: float, success: bool):
        """Update execution statistics for a node"""
        try:
            if node_name not in self.execution_stats["node_execution_times"]:
                self.execution_stats["node_execution_times"][node_name] = {
                    "total_executions": 0,
                    "successful_executions": 0,
                    "failed_executions": 0,
                    "total_time": 0.0,
                    "average_time": 0.0
                }
            
            node_stats = self.execution_stats["node_execution_times"][node_name]
            node_stats["total_executions"] += 1
            node_stats["total_time"] += execution_time
            
            if success:
                node_stats["successful_executions"] += 1
            else:
                node_stats["failed_executions"] += 1
            
            # Update average
            node_stats["average_time"] = node_stats["total_time"] / node_stats["total_executions"]
            
        except Exception as e:
            logger.error(f"Error updating node stats: {str(e)}")
    
    def _log_node_execution(self, node_name: str, execution_time: float, success: bool, 
                          state: GraphState, error: Optional[str] = None):
        """Log node execution details"""
        try:
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "node_name": node_name,
                "execution_time": execution_time,
                "success": success,
                "case_name": state.get("case_name", ""),
                "query_type": state.get("query_type", ""),
                "current_step": state.get("current_step", ""),
                "errors_count": len(state.get("errors", [])),
                "warnings_count": len(state.get("warnings", []))
            }
            
            if error:
                log_entry["error"] = error
            
            self.execution_log.append(log_entry)
            
            # Keep only last 1000 log entries
            if len(self.execution_log) > 1000:
                self.execution_log = self.execution_log[-1000:]
                
        except Exception as e:
            logger.error(f"Error logging node execution: {str(e)}")
    
    def execute_with_monitoring(self, graph: StateGraph, initial_state: GraphState) -> Dict[str, Any]:
        """
        Execute graph with comprehensive monitoring
        
        Args:
            graph: Compiled graph to execute
            initial_state: Initial state for execution
            
        Returns:
            Dictionary with execution results and monitoring data
        """
        start_time = datetime.now()
        
        try:
            logger.info("Starting monitored graph execution")
            
            # Update execution stats
            self.execution_stats["total_executions"] += 1
            
            # Execute the graph
            result_state = graph.invoke(initial_state)
            
            # Calculate total execution time
            total_execution_time = (datetime.now() - start_time).total_seconds()
            
            # Determine success
            success = len(result_state.get("errors", [])) == 0
            
            if success:
                self.execution_stats["successful_executions"] += 1
            else:
                self.execution_stats["failed_executions"] += 1
            
            # Update average execution time
            total_executions = self.execution_stats["total_executions"]
            current_avg = self.execution_stats["average_execution_time"]
            self.execution_stats["average_execution_time"] = (
                (current_avg * (total_executions - 1) + total_execution_time) / total_executions
            )
            
            # Create execution summary
            execution_summary = {
                "success": success,
                "total_execution_time": total_execution_time,
                "nodes_executed": len([log for log in self.execution_log if log["timestamp"] >= start_time.isoformat()]),
                "errors_encountered": len(result_state.get("errors", [])),
                "warnings_encountered": len(result_state.get("warnings", [])),
                "final_step": result_state.get("current_step", "unknown")
            }
            
            logger.info(f"Graph execution completed: {execution_summary}")
            
            return {
                "result_state": result_state,
                "execution_summary": execution_summary,
                "monitoring_data": {
                    "execution_stats": self.execution_stats,
                    "recent_log_entries": self.execution_log[-10:]  # Last 10 entries
                }
            }
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Update failure stats
            self.execution_stats["failed_executions"] += 1
            
            logger.error(f"Graph execution failed after {execution_time:.2f}s: {str(e)}")
            
            return {
                "result_state": initial_state,
                "execution_summary": {
                    "success": False,
                    "total_execution_time": execution_time,
                    "error": str(e)
                },
                "monitoring_data": {
                    "execution_stats": self.execution_stats,
                    "error": str(e)
                }
            }
    
    def get_performance_report(self) -> Dict[str, Any]:
        """
        Generate performance report for graph execution
        
        Returns:
            Dictionary with performance metrics
        """
        try:
            report = {
                "overall_stats": self.execution_stats.copy(),
                "success_rate": 0.0,
                "node_performance": {},
                "recent_executions": self.execution_log[-20:] if len(self.execution_log) >= 20 else self.execution_log,
                "recommendations": []
            }
            
            # Calculate success rate
            total = self.execution_stats["total_executions"]
            if total > 0:
                report["success_rate"] = self.execution_stats["successful_executions"] / total
            
            # Node performance analysis
            for node_name, stats in self.execution_stats["node_execution_times"].items():
                node_success_rate = stats["successful_executions"] / stats["total_executions"] if stats["total_executions"] > 0 else 0
                
                report["node_performance"][node_name] = {
                    "success_rate": node_success_rate,
                    "average_time": stats["average_time"],
                    "total_executions": stats["total_executions"],
                    "performance_rating": self._rate_node_performance(stats, node_success_rate)
                }
            
            # Generate recommendations
            report["recommendations"] = self._generate_performance_recommendations(report)
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating performance report: {str(e)}")
            return {
                "error": str(e),
                "overall_stats": self.execution_stats
            }
    
    def _rate_node_performance(self, stats: Dict[str, Any], success_rate: float) -> str:
        """Rate node performance based on stats"""
        if success_rate >= 0.95 and stats["average_time"] < 5.0:
            return "excellent"
        elif success_rate >= 0.90 and stats["average_time"] < 10.0:
            return "good"
        elif success_rate >= 0.80:
            return "fair"
        else:
            return "poor"
    
    def _generate_performance_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate performance improvement recommendations"""
        recommendations = []
        
        try:
            # Overall success rate recommendations
            if report["success_rate"] < 0.90:
                recommendations.append("Overall success rate is below 90%. Review error patterns and input validation.")
            
            # Node-specific recommendations
            for node_name, perf in report["node_performance"].items():
                if perf["performance_rating"] == "poor":
                    recommendations.append(f"Node '{node_name}' has poor performance. Consider optimization or error handling improvements.")
                elif perf["average_time"] > 30.0:
                    recommendations.append(f"Node '{node_name}' has high execution time ({perf['average_time']:.1f}s). Consider performance optimization.")
            
            # General recommendations
            if report["overall_stats"]["total_executions"] > 100:
                recommendations.append("Consider implementing caching for frequently accessed data.")
            
            if not recommendations:
                recommendations.append("System performance is within acceptable parameters.")
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            recommendations.append("Unable to generate performance recommendations due to analysis error.")
        
        return recommendations

# Enhanced agent with graph execution management
class ProductionLegalCaseAgent(EnhancedLegalCaseAgent):
    """Production-ready agent with advanced graph execution management"""
    
    def __init__(self):
        super().__init__()
        self.execution_manager = GraphExecutionManager(self)
        # Recompile graph with execution management
        self.graph = self.execution_manager.compile_optimized_graph()
        
        logger.info("Production Legal Case Agent initialized with execution management")
    
    def execute_workflow(self, **kwargs) -> Dict[str, Any]:
        """
        Execute workflow with full monitoring and error handling
        
        Args:
            **kwargs: Workflow parameters
            
        Returns:
            Dictionary with execution results and monitoring data
        """
        try:
            # Create initial state
            initial_state = self._create_initial_state(**kwargs)
            
            # Execute with monitoring
            execution_result = self.execution_manager.execute_with_monitoring(self.graph, initial_state)
            
            # Extract results
            result_state = execution_result["result_state"]
            
            return {
                "success": execution_result["execution_summary"]["success"],
                "final_response": result_state.get("final_response", ""),
                "analysis_results": result_state.get("analysis_results", {}),
                "ingestion_results": result_state.get("ingestion_results", {}),
                "formatted_response": result_state.get("formatted_response", {}),
                "processing_metadata": result_state.get("processing_metadata", {}),
                "errors": result_state.get("errors", []),
                "warnings": result_state.get("warnings", []),
                "execution_summary": execution_result["execution_summary"],
                "monitoring_data": execution_result["monitoring_data"]
            }
            
        except Exception as e:
            logger.error(f"Error in workflow execution: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "final_response": f"Error en la ejecución del flujo de trabajo: {str(e)}"
            }
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        Get comprehensive system status including performance metrics
        
        Returns:
            Dictionary with system status
        """
        try:
            # Get basic status
            basic_status = self.check_module_availability()
            
            # Get performance report
            performance_report = self.execution_manager.get_performance_report()
            
            # Combine into comprehensive status
            system_status = {
                "timestamp": datetime.now().isoformat(),
                "overall_health": "healthy" if basic_status.get("overall_status") == "ready" else "degraded",
                "module_availability": basic_status,
                "performance_metrics": performance_report,
                "system_recommendations": []
            }
            
            # Add system-level recommendations
            if basic_status.get("overall_status") != "ready":
                system_status["system_recommendations"].append("Some modules are not available. Check configuration and dependencies.")
            
            if performance_report.get("success_rate", 0) < 0.90:
                system_status["system_recommendations"].append("System success rate is below optimal. Review error patterns.")
            
            return system_status
            
        except Exception as e:
            logger.error(f"Error getting system status: {str(e)}")
            return {
                "timestamp": datetime.now().isoformat(),
                "overall_health": "error",
                "error": str(e)
            }

# Update global agent to use production version
def get_production_agent() -> ProductionLegalCaseAgent:
    """
    Get or create the global production agent instance
    
    Returns:
        ProductionLegalCaseAgent instance
    """
    global _agent_instance
    
    if _agent_instance is None or not isinstance(_agent_instance, ProductionLegalCaseAgent):
        _agent_instance = ProductionLegalCaseAgent()
    
    return _agent_instance

# Updated public functions to use production agent
def execute_legal_workflow(**kwargs) -> Dict[str, Any]:
    """
    Execute legal workflow with full monitoring and optimization
    
    Args:
        **kwargs: Workflow parameters
        
    Returns:
        Dictionary with execution results
    """
    try:
        agent = get_production_agent()
        return agent.execute_workflow(**kwargs)
        
    except Exception as e:
        logger.error(f"Error executing legal workflow: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "final_response": f"Error en la ejecución del flujo de trabajo legal: {str(e)}"
        }

def get_system_performance_report() -> Dict[str, Any]:
    """
    Get comprehensive system performance report
    
    Returns:
        Dictionary with performance metrics and recommendations
    """
    try:
        agent = get_production_agent()
        return agent.get_system_status()
        
    except Exception as e:
        logger.error(f"Error getting system performance report: {str(e)}")
        return {
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }