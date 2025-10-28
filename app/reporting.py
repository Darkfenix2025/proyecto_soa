"""
Reporting module for Legal Case Management System
Handles professional response formatting, legal document formatting, and export functionality
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import logging
from datetime import datetime
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from .config import (
    DATA_DIR,
    LEGAL_STAGES,
    get_case_directory
)

class ReportingError(Exception):
    """Custom exception for reporting-related errors"""
    pass

@dataclass
class ResponseMetadata:
    """Metadata for formatted responses"""
    case_name: str
    query: str
    response_type: str
    generation_date: str
    sources_count: int
    confidence_level: str
    processing_time_ms: Optional[float] = None
    ai_services_used: Optional[List[str]] = None

@dataclass
class DocumentCitation:
    """Citation information for source documents"""
    filename: str
    stage: str
    sub_stage: Optional[str]
    page_reference: Optional[str]
    excerpt: str
    relevance_score: float
    document_date: Optional[str] = None

@dataclass
class LegalResponse:
    """Structured legal response with metadata and citations"""
    content: str
    summary: str
    metadata: ResponseMetadata
    citations: List[DocumentCitation]
    recommendations: Optional[List[str]] = None
    related_stages: Optional[List[str]] = None

class ResponseTemplateEngine:
    """Manages response templates for different types of legal queries"""
    
    def __init__(self):
        self.templates = self._initialize_templates()
    
    def _initialize_templates(self) -> Dict[str, Dict[str, str]]:
        """Initialize response templates for different query types"""
        return {
            "conversational": {
                "header": "## Respuesta Legal\n\n",
                "content_intro": "Basándome en el análisis de los documentos del caso **{case_name}**, puedo proporcionarte la siguiente información:\n\n",
                "summary_intro": "### Resumen Ejecutivo\n\n",
                "citations_intro": "### Fuentes Consultadas\n\n",
                "recommendations_intro": "### Recomendaciones\n\n",
                "footer": "\n---\n*Análisis generado el {date} | Fuentes: {sources_count} documentos*"
            },
            "formal_report": {
                "header": "# INFORME LEGAL\n## Caso: {case_name}\n\n",
                "metadata_section": "**Fecha del Informe:** {date}  \n**Consulta:** {query}  \n**Documentos Analizados:** {sources_count}  \n**Nivel de Confianza:** {confidence_level}\n\n",
                "executive_summary": "## RESUMEN EJECUTIVO\n\n",
                "detailed_analysis": "## ANÁLISIS DETALLADO\n\n",
                "legal_citations": "## REFERENCIAS LEGALES\n\n",
                "conclusions": "## CONCLUSIONES Y RECOMENDACIONES\n\n",
                "footer": "\n---\n\n**Nota Legal:** Este informe se basa en el análisis automatizado de documentos del caso. Se recomienda revisión por parte de un profesional legal antes de tomar decisiones basadas en este análisis.\n\n*Generado por Sistema de Gestión de Casos Legales - {date}*"
            },
            "comparative_analysis": {
                "header": "# ANÁLISIS COMPARATIVO\n## Caso: {case_name}\n\n",
                "comparison_intro": "### Comparación entre Etapas Procesales\n\n",
                "stage_analysis": "#### Análisis por Etapa\n\n",
                "contradictions": "#### Contradicciones Identificadas\n\n",
                "evolution": "#### Evolución del Caso\n\n",
                "recommendations": "#### Recomendaciones Procesales\n\n"
            },
            "search_results": {
                "header": "## Resultados de Búsqueda\n### Caso: {case_name}\n\n",
                "query_info": "**Consulta:** {query}  \n**Resultados encontrados:** {results_count}  \n**Fecha:** {date}\n\n",
                "results_intro": "### Documentos Relevantes\n\n",
                "summary_section": "### Resumen de Hallazgos\n\n"
            }
        }
    
    def get_template(self, template_type: str) -> Dict[str, str]:
        """
        Get template for specific response type
        
        Args:
            template_type: Type of template to retrieve
            
        Returns:
            Dictionary with template sections
        """
        if template_type not in self.templates:
            logger.warning(f"Template type '{template_type}' not found, using conversational template")
            return self.templates["conversational"]
        
        return self.templates[template_type]
    
    def format_template_section(self, template_section: str, **kwargs) -> str:
        """
        Format a template section with provided variables
        
        Args:
            template_section: Template section string
            **kwargs: Variables to substitute in template
            
        Returns:
            Formatted template section
        """
        try:
            return template_section.format(**kwargs)
        except KeyError as e:
            logger.error(f"Missing template variable: {e}")
            return template_section
        except Exception as e:
            logger.error(f"Error formatting template section: {str(e)}")
            return template_section

class ResponseFormatter:
    """Formats responses for different output types and audiences"""
    
    def __init__(self):
        self.template_engine = ResponseTemplateEngine()
    
    def format_conversational_response(self, content: str, sources: List[Dict[str, Any]], 
                                     case_name: str, query: str, **kwargs) -> Dict[str, Any]:
        """
        Format response for conversational interface
        
        Args:
            content: Main response content
            sources: List of source documents
            case_name: Name of the legal case
            query: Original query
            **kwargs: Additional formatting options
            
        Returns:
            Dictionary with formatted response
        """
        try:
            template = self.template_engine.get_template("conversational")
            
            # Create metadata
            metadata = ResponseMetadata(
                case_name=case_name,
                query=query,
                response_type="conversational",
                generation_date=datetime.now().strftime("%d/%m/%Y %H:%M"),
                sources_count=len(sources),
                confidence_level=kwargs.get("confidence_level", "Media"),
                ai_services_used=kwargs.get("ai_services_used", [])
            )
            
            # Create citations
            citations = self._create_citations_from_sources(sources)
            
            # Format response sections
            formatted_response = ""
            
            # Header
            formatted_response += template["header"]
            
            # Content introduction
            formatted_response += template["content_intro"].format(case_name=case_name)
            
            # Main content
            formatted_response += content + "\n\n"
            
            # Summary if provided
            if kwargs.get("summary"):
                formatted_response += template["summary_intro"]
                formatted_response += kwargs["summary"] + "\n\n"
            
            # Citations
            if citations:
                formatted_response += template["citations_intro"]
                formatted_response += self._format_citations_conversational(citations)
            
            # Recommendations if provided
            if kwargs.get("recommendations"):
                formatted_response += template["recommendations_intro"]
                for i, rec in enumerate(kwargs["recommendations"], 1):
                    formatted_response += f"{i}. {rec}\n"
                formatted_response += "\n"
            
            # Footer
            formatted_response += template["footer"].format(
                date=metadata.generation_date,
                sources_count=metadata.sources_count
            )
            
            return {
                "success": True,
                "formatted_response": formatted_response,
                "metadata": asdict(metadata),
                "citations": [asdict(c) for c in citations],
                "format_type": "conversational"
            }
            
        except Exception as e:
            logger.error(f"Error formatting conversational response: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format_type": "conversational"
            }
    
    def format_formal_report(self, analysis_results: Dict[str, Any], case_name: str, 
                           query: str, **kwargs) -> Dict[str, Any]:
        """
        Format formal legal report
        
        Args:
            analysis_results: Results from legal analysis
            case_name: Name of the legal case
            query: Original query
            **kwargs: Additional formatting options
            
        Returns:
            Dictionary with formatted formal report
        """
        try:
            template = self.template_engine.get_template("formal_report")
            
            # Extract information from analysis results
            sources = analysis_results.get("sources", [])
            content = analysis_results.get("content", "")
            summary = analysis_results.get("summary", "")
            recommendations = analysis_results.get("recommendations", [])
            
            # Create metadata
            metadata = ResponseMetadata(
                case_name=case_name,
                query=query,
                response_type="formal_report",
                generation_date=datetime.now().strftime("%d de %B de %Y"),
                sources_count=len(sources),
                confidence_level=kwargs.get("confidence_level", "Media"),
                processing_time_ms=kwargs.get("processing_time_ms"),
                ai_services_used=kwargs.get("ai_services_used", [])
            )
            
            # Create citations
            citations = self._create_citations_from_sources(sources)
            
            # Format formal report
            formatted_report = ""
            
            # Header
            formatted_report += template["header"].format(case_name=case_name)
            
            # Metadata section
            formatted_report += template["metadata_section"].format(
                date=metadata.generation_date,
                query=query,
                sources_count=metadata.sources_count,
                confidence_level=metadata.confidence_level
            )
            
            # Executive summary
            if summary:
                formatted_report += template["executive_summary"]
                formatted_report += summary + "\n\n"
            
            # Detailed analysis
            formatted_report += template["detailed_analysis"]
            formatted_report += content + "\n\n"
            
            # Legal citations
            if citations:
                formatted_report += template["legal_citations"]
                formatted_report += self._format_citations_formal(citations)
            
            # Conclusions and recommendations
            if recommendations:
                formatted_report += template["conclusions"]
                for i, rec in enumerate(recommendations, 1):
                    formatted_report += f"{i}. {rec}\n\n"
            
            # Footer
            formatted_report += template["footer"].format(
                date=metadata.generation_date
            )
            
            return {
                "success": True,
                "formatted_report": formatted_report,
                "metadata": asdict(metadata),
                "citations": [asdict(c) for c in citations],
                "format_type": "formal_report"
            }
            
        except Exception as e:
            logger.error(f"Error formatting formal report: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format_type": "formal_report"
            }
    
    def format_comparative_analysis(self, comparison_results: Dict[str, Any], 
                                  case_name: str, **kwargs) -> Dict[str, Any]:
        """
        Format comparative analysis between legal stages
        
        Args:
            comparison_results: Results from cross-stage analysis
            case_name: Name of the legal case
            **kwargs: Additional formatting options
            
        Returns:
            Dictionary with formatted comparative analysis
        """
        try:
            template = self.template_engine.get_template("comparative_analysis")
            
            # Extract comparison data
            stage1 = comparison_results.get("stage1", "")
            stage2 = comparison_results.get("stage2", "")
            stage1_results = comparison_results.get("stage1_results", [])
            stage2_results = comparison_results.get("stage2_results", [])
            comparison_analysis = comparison_results.get("comparison_analysis", {})
            
            # Create metadata
            metadata = ResponseMetadata(
                case_name=case_name,
                query=f"Comparación entre {stage1} y {stage2}",
                response_type="comparative_analysis",
                generation_date=datetime.now().strftime("%d/%m/%Y"),
                sources_count=len(stage1_results) + len(stage2_results),
                confidence_level=kwargs.get("confidence_level", "Media")
            )
            
            # Format comparative analysis
            formatted_analysis = ""
            
            # Header
            formatted_analysis += template["header"].format(case_name=case_name)
            
            # Comparison introduction
            formatted_analysis += template["comparison_intro"]
            formatted_analysis += f"**Etapas comparadas:** {stage1} vs {stage2}\n\n"
            
            # Stage analysis
            formatted_analysis += template["stage_analysis"]
            formatted_analysis += f"**{stage1}:**\n"
            formatted_analysis += f"- Documentos encontrados: {len(stage1_results)}\n"
            if stage1_results:
                formatted_analysis += f"- Documento principal: {stage1_results[0].get('document', {}).get('filename', 'N/A')}\n"
            
            formatted_analysis += f"\n**{stage2}:**\n"
            formatted_analysis += f"- Documentos encontrados: {len(stage2_results)}\n"
            if stage2_results:
                formatted_analysis += f"- Documento principal: {stage2_results[0].get('document', {}).get('filename', 'N/A')}\n"
            formatted_analysis += "\n"
            
            # Contradictions
            contradictions = comparison_analysis.get("contradictions", [])
            if contradictions:
                formatted_analysis += template["contradictions"]
                for contradiction in contradictions:
                    formatted_analysis += f"- {contradiction.get('description', 'Contradicción detectada')}\n"
                formatted_analysis += "\n"
            
            # Evolution analysis
            temporal_relationship = comparison_analysis.get("temporal_relationship", {})
            if temporal_relationship:
                formatted_analysis += template["evolution"]
                formatted_analysis += f"**Relación temporal:** {temporal_relationship.get('relationship', 'No determinada')}\n\n"
            
            # Recommendations
            formatted_analysis += template["recommendations"]
            formatted_analysis += "1. Revisar la consistencia entre las etapas analizadas\n"
            formatted_analysis += "2. Verificar la completitud de la documentación\n"
            formatted_analysis += "3. Considerar la evolución temporal del caso\n\n"
            
            return {
                "success": True,
                "formatted_analysis": formatted_analysis,
                "metadata": asdict(metadata),
                "format_type": "comparative_analysis"
            }
            
        except Exception as e:
            logger.error(f"Error formatting comparative analysis: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format_type": "comparative_analysis"
            }
    
    def format_search_results(self, search_results: List[Dict[str, Any]], 
                            case_name: str, query: str, **kwargs) -> Dict[str, Any]:
        """
        Format search results for display
        
        Args:
            search_results: List of search results
            case_name: Name of the legal case
            query: Original search query
            **kwargs: Additional formatting options
            
        Returns:
            Dictionary with formatted search results
        """
        try:
            template = self.template_engine.get_template("search_results")
            
            # Create metadata
            metadata = ResponseMetadata(
                case_name=case_name,
                query=query,
                response_type="search_results",
                generation_date=datetime.now().strftime("%d/%m/%Y %H:%M"),
                sources_count=len(search_results),
                confidence_level=kwargs.get("confidence_level", "Media")
            )
            
            # Format search results
            formatted_results = ""
            
            # Header
            formatted_results += template["header"].format(case_name=case_name)
            
            # Query information
            formatted_results += template["query_info"].format(
                query=query,
                results_count=len(search_results),
                date=metadata.generation_date
            )
            
            # Results
            formatted_results += template["results_intro"]
            
            for i, result in enumerate(search_results, 1):
                doc_info = result.get("document", {})
                content = result.get("content", "")
                relevance = result.get("relevance_score", 0.0)
                
                formatted_results += f"#### {i}. {doc_info.get('filename', 'Documento sin nombre')}\n\n"
                formatted_results += f"**Etapa:** {doc_info.get('stage', 'No especificada')}  \n"
                if doc_info.get('sub_stage'):
                    formatted_results += f"**Sub-etapa:** {doc_info.get('sub_stage')}  \n"
                formatted_results += f"**Relevancia:** {relevance:.2f}  \n\n"
                
                # Content preview
                if content:
                    preview = content[:300] + "..." if len(content) > 300 else content
                    formatted_results += f"**Contenido:** {preview}\n\n"
                
                formatted_results += "---\n\n"
            
            # Summary section
            if kwargs.get("summary"):
                formatted_results += template["summary_section"]
                formatted_results += kwargs["summary"] + "\n\n"
            
            return {
                "success": True,
                "formatted_results": formatted_results,
                "metadata": asdict(metadata),
                "format_type": "search_results"
            }
            
        except Exception as e:
            logger.error(f"Error formatting search results: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format_type": "search_results"
            }
    
    def _create_citations_from_sources(self, sources: List[Dict[str, Any]]) -> List[DocumentCitation]:
        """Create citation objects from source documents"""
        citations = []
        
        for source in sources:
            try:
                doc_info = source.get("document", {})
                
                citation = DocumentCitation(
                    filename=doc_info.get("filename", "Documento sin nombre"),
                    stage=doc_info.get("stage", "No especificada"),
                    sub_stage=doc_info.get("sub_stage"),
                    page_reference=None,  # Could be enhanced with page info
                    excerpt=source.get("content", "")[:200] + "..." if source.get("content") else "",
                    relevance_score=source.get("relevance_score", 0.0),
                    document_date=doc_info.get("creation_date")
                )
                
                citations.append(citation)
                
            except Exception as e:
                logger.error(f"Error creating citation from source: {str(e)}")
                continue
        
        return citations
    
    def _format_citations_conversational(self, citations: List[DocumentCitation]) -> str:
        """Format citations for conversational response"""
        formatted_citations = ""
        
        for i, citation in enumerate(citations, 1):
            formatted_citations += f"{i}. **{citation.filename}** ({citation.stage}"
            if citation.sub_stage:
                formatted_citations += f" - {citation.sub_stage}"
            formatted_citations += f") - Relevancia: {citation.relevance_score:.2f}\n"
            
            if citation.excerpt:
                formatted_citations += f"   *\"{citation.excerpt}\"*\n"
            
            formatted_citations += "\n"
        
        return formatted_citations
    
    def _format_citations_formal(self, citations: List[DocumentCitation]) -> str:
        """Format citations for formal report"""
        formatted_citations = ""
        
        for i, citation in enumerate(citations, 1):
            formatted_citations += f"[{i}] {citation.filename}. "
            formatted_citations += f"Etapa: {citation.stage}"
            
            if citation.sub_stage:
                formatted_citations += f", Sub-etapa: {citation.sub_stage}"
            
            if citation.document_date:
                try:
                    date_obj = datetime.fromisoformat(citation.document_date.replace('Z', '+00:00'))
                    formatted_date = date_obj.strftime("%d/%m/%Y")
                    formatted_citations += f". Fecha: {formatted_date}"
                except:
                    pass
            
            formatted_citations += f". Relevancia: {citation.relevance_score:.2f}\n\n"
            
            if citation.excerpt:
                formatted_citations += f"   Extracto: \"{citation.excerpt}\"\n\n"
        
        return formatted_citations

# Public formatting functions for direct Python calls
def format_conversational_response(content: str, sources: List[Dict[str, Any]], 
                                 case_name: str, query: str, **kwargs) -> Dict[str, Any]:
    """
    Format response for conversational interface
    
    Args:
        content: Main response content
        sources: List of source documents
        case_name: Name of the legal case
        query: Original query
        **kwargs: Additional formatting options
        
    Returns:
        Dictionary with formatted response
    """
    try:
        formatter = ResponseFormatter()
        return formatter.format_conversational_response(content, sources, case_name, query, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in conversational response formatting: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "format_type": "conversational"
        }

def format_formal_legal_report(analysis_results: Dict[str, Any], case_name: str, 
                             query: str, **kwargs) -> Dict[str, Any]:
    """
    Format formal legal report
    
    Args:
        analysis_results: Results from legal analysis
        case_name: Name of the legal case
        query: Original query
        **kwargs: Additional formatting options
        
    Returns:
        Dictionary with formatted formal report
    """
    try:
        formatter = ResponseFormatter()
        return formatter.format_formal_report(analysis_results, case_name, query, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in formal report formatting: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "format_type": "formal_report"
        }

def format_stage_comparison(comparison_results: Dict[str, Any], case_name: str, **kwargs) -> Dict[str, Any]:
    """
    Format comparative analysis between legal stages
    
    Args:
        comparison_results: Results from cross-stage analysis
        case_name: Name of the legal case
        **kwargs: Additional formatting options
        
    Returns:
        Dictionary with formatted comparative analysis
    """
    try:
        formatter = ResponseFormatter()
        return formatter.format_comparative_analysis(comparison_results, case_name, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in comparative analysis formatting: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "format_type": "comparative_analysis"
        }

def format_search_results_display(search_results: List[Dict[str, Any]], 
                                case_name: str, query: str, **kwargs) -> Dict[str, Any]:
    """
    Format search results for display
    
    Args:
        search_results: List of search results
        case_name: Name of the legal case
        query: Original search query
        **kwargs: Additional formatting options
        
    Returns:
        Dictionary with formatted search results
    """
    try:
        formatter = ResponseFormatter()
        return formatter.format_search_results(search_results, case_name, query, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in search results formatting: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "format_type": "search_results"
        }

# Legal Response Formatting Functions
class LegalResponseFormatter:
    """Specialized formatter for legal responses with professional standards"""
    
    def __init__(self):
        self.response_formatter = ResponseFormatter()
        self.legal_terminology = self._initialize_legal_terminology()
    
    def _initialize_legal_terminology(self) -> Dict[str, str]:
        """Initialize legal terminology mappings for professional language"""
        return {
            "demanda": "demanda inicial",
            "contestación": "contestación de la demanda",
            "réplica": "escrito de réplica",
            "dúplica": "escrito de dúplica",
            "reconvención": "demanda reconvencional",
            "prueba": "período probatorio",
            "alegatos": "alegatos de bien probado",
            "sentencia": "resolución judicial",
            "apelación": "recurso de apelación",
            "ejecución": "ejecución de sentencia"
        }
    
    def format_legal_query_response(self, query: str, analysis_results: Dict[str, Any], 
                                  case_name: str, response_style: str = "professional") -> Dict[str, Any]:
        """
        Format response to legal query with appropriate professional language
        
        Args:
            query: Original legal query
            analysis_results: Results from legal analysis
            case_name: Name of the legal case
            response_style: Style of response ("professional", "conversational", "technical")
            
        Returns:
            Dictionary with formatted legal response
        """
        try:
            # Extract and process analysis results
            search_results = analysis_results.get("results", [])
            search_metadata = analysis_results.get("search_metadata", {})
            
            # Generate legal response content
            response_content = self._generate_legal_response_content(
                query, search_results, case_name, response_style
            )
            
            # Create legal summary
            legal_summary = self._create_legal_summary(search_results, query)
            
            # Generate legal recommendations
            recommendations = self._generate_legal_recommendations(search_results, query)
            
            # Determine confidence level
            confidence_level = self._assess_response_confidence(search_results, search_metadata)
            
            # Format based on response style
            if response_style == "professional":
                return self._format_professional_response(
                    response_content, search_results, case_name, query,
                    legal_summary, recommendations, confidence_level
                )
            elif response_style == "technical":
                return self._format_technical_response(
                    response_content, search_results, case_name, query,
                    search_metadata, confidence_level
                )
            else:  # conversational
                return self.response_formatter.format_conversational_response(
                    response_content, search_results, case_name, query,
                    summary=legal_summary, recommendations=recommendations,
                    confidence_level=confidence_level
                )
                
        except Exception as e:
            logger.error(f"Error formatting legal query response: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "case_name": case_name
            }
    
    def format_legal_analysis_report(self, analysis_type: str, analysis_results: Dict[str, Any], 
                                   case_name: str, **kwargs) -> Dict[str, Any]:
        """
        Format comprehensive legal analysis report
        
        Args:
            analysis_type: Type of analysis performed
            analysis_results: Results from legal analysis
            case_name: Name of the legal case
            **kwargs: Additional formatting options
            
        Returns:
            Dictionary with formatted legal analysis report
        """
        try:
            report_sections = {
                "header": self._create_analysis_header(analysis_type, case_name),
                "methodology": self._describe_analysis_methodology(analysis_type, analysis_results),
                "findings": self._format_analysis_findings(analysis_results),
                "legal_implications": self._analyze_legal_implications(analysis_results),
                "procedural_recommendations": self._generate_procedural_recommendations(analysis_results),
                "conclusion": self._create_analysis_conclusion(analysis_results)
            }
            
            # Combine sections into full report
            full_report = ""
            for section_name, section_content in report_sections.items():
                if section_content:
                    full_report += section_content + "\n\n"
            
            # Create metadata
            metadata = ResponseMetadata(
                case_name=case_name,
                query=f"Análisis {analysis_type}",
                response_type="legal_analysis_report",
                generation_date=datetime.now().strftime("%d de %B de %Y"),
                sources_count=len(analysis_results.get("sources", [])),
                confidence_level=kwargs.get("confidence_level", "Alta"),
                ai_services_used=kwargs.get("ai_services_used", [])
            )
            
            return {
                "success": True,
                "formatted_report": full_report,
                "report_sections": report_sections,
                "metadata": asdict(metadata),
                "format_type": "legal_analysis_report"
            }
            
        except Exception as e:
            logger.error(f"Error formatting legal analysis report: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "analysis_type": analysis_type,
                "case_name": case_name
            }
    
    def format_case_summary_report(self, case_overview: Dict[str, Any], 
                                 case_name: str, **kwargs) -> Dict[str, Any]:
        """
        Format comprehensive case summary report
        
        Args:
            case_overview: Overview data from case analysis
            case_name: Name of the legal case
            **kwargs: Additional formatting options
            
        Returns:
            Dictionary with formatted case summary report
        """
        try:
            # Extract case information
            documents = case_overview.get("documents", [])
            stage_summary = case_overview.get("stage_summary", {})
            vector_status = case_overview.get("vector_status", {})
            
            # Create report sections
            report_content = f"# RESUMEN EJECUTIVO DEL CASO\n## {case_name}\n\n"
            
            # Case overview section
            report_content += "## INFORMACIÓN GENERAL\n\n"
            report_content += f"**Fecha del Reporte:** {datetime.now().strftime('%d de %B de %Y')}\n"
            report_content += f"**Total de Documentos:** {len(documents)}\n"
            report_content += f"**Estado de Vectorización:** {'Disponible' if vector_status.get('available') else 'No disponible'}\n\n"
            
            # Stage analysis section
            report_content += "## ANÁLISIS POR ETAPAS PROCESALES\n\n"
            
            for stage, stage_info in stage_summary.items():
                if isinstance(stage_info, dict) and stage_info.get("document_count", 0) > 0:
                    report_content += f"### {stage}\n"
                    report_content += f"- **Documentos:** {stage_info['document_count']}\n"
                    
                    sub_stages = stage_info.get("sub_stages", {})
                    if sub_stages:
                        report_content += "- **Sub-etapas:**\n"
                        for sub_stage, count in sub_stages.items():
                            report_content += f"  - {sub_stage}: {count} documento(s)\n"
                    
                    report_content += "\n"
            
            # Document timeline section
            if documents:
                report_content += "## CRONOLOGÍA DE DOCUMENTOS\n\n"
                
                # Sort documents by date
                dated_docs = [doc for doc in documents if doc.get("creation_date")]
                dated_docs.sort(key=lambda x: x["creation_date"])
                
                for doc in dated_docs[:10]:  # Show first 10 documents
                    try:
                        date_obj = datetime.fromisoformat(doc["creation_date"].replace('Z', '+00:00'))
                        formatted_date = date_obj.strftime("%d/%m/%Y")
                        report_content += f"- **{formatted_date}:** {doc['filename']} ({doc.get('stage', 'Sin etapa')})\n"
                    except:
                        report_content += f"- **Fecha desconocida:** {doc['filename']} ({doc.get('stage', 'Sin etapa')})\n"
                
                report_content += "\n"
            
            # Recommendations section
            report_content += "## RECOMENDACIONES\n\n"
            recommendations = self._generate_case_recommendations(case_overview)
            for i, rec in enumerate(recommendations, 1):
                report_content += f"{i}. {rec}\n"
            
            report_content += "\n"
            
            # Create metadata
            metadata = ResponseMetadata(
                case_name=case_name,
                query="Resumen general del caso",
                response_type="case_summary_report",
                generation_date=datetime.now().strftime("%d de %B de %Y"),
                sources_count=len(documents),
                confidence_level="Alta"
            )
            
            return {
                "success": True,
                "formatted_report": report_content,
                "metadata": asdict(metadata),
                "format_type": "case_summary_report"
            }
            
        except Exception as e:
            logger.error(f"Error formatting case summary report: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": case_name
            }
    
    def _generate_legal_response_content(self, query: str, search_results: List[Dict[str, Any]], 
                                       case_name: str, response_style: str) -> str:
        """Generate legal response content based on search results"""
        try:
            if not search_results:
                return f"No se encontraron documentos relevantes en el caso {case_name} para responder a la consulta: '{query}'"
            
            # Analyze query type
            query_type = self._classify_legal_query(query)
            
            # Generate response based on query type and style
            if query_type == "procedural":
                return self._generate_procedural_response(query, search_results, response_style)
            elif query_type == "factual":
                return self._generate_factual_response(query, search_results, response_style)
            elif query_type == "legal_interpretation":
                return self._generate_interpretation_response(query, search_results, response_style)
            else:
                return self._generate_general_response(query, search_results, response_style)
                
        except Exception as e:
            logger.error(f"Error generating legal response content: {str(e)}")
            return f"Error al generar respuesta para la consulta: {query}"
    
    def _classify_legal_query(self, query: str) -> str:
        """Classify the type of legal query"""
        query_lower = query.lower()
        
        procedural_keywords = ["cuándo", "plazo", "término", "procedimiento", "etapa", "proceso"]
        factual_keywords = ["qué", "quién", "dónde", "cuánto", "cómo", "hechos", "datos"]
        interpretation_keywords = ["significa", "implica", "consecuencias", "efectos", "interpretación"]
        
        if any(keyword in query_lower for keyword in procedural_keywords):
            return "procedural"
        elif any(keyword in query_lower for keyword in factual_keywords):
            return "factual"
        elif any(keyword in query_lower for keyword in interpretation_keywords):
            return "legal_interpretation"
        else:
            return "general"
    
    def _generate_procedural_response(self, query: str, search_results: List[Dict[str, Any]], 
                                    response_style: str) -> str:
        """Generate response for procedural queries"""
        response = "Según el análisis de los documentos del caso, "
        
        # Find most relevant procedural information
        procedural_docs = [doc for doc in search_results if doc.get("relevance_score", 0) > 0.6]
        
        if procedural_docs:
            main_doc = procedural_docs[0]
            stage = main_doc.get("document", {}).get("stage", "")
            
            if stage:
                stage_term = self.legal_terminology.get(stage.lower(), stage)
                response += f"en la etapa de {stage_term}, "
            
            response += "se puede determinar lo siguiente:\n\n"
            
            # Add relevant content
            for i, doc in enumerate(procedural_docs[:3], 1):
                content = doc.get("content", "")
                if content:
                    preview = content[:200] + "..." if len(content) > 200 else content
                    response += f"{i}. {preview}\n\n"
        else:
            response += "no se encontró información específica sobre el procedimiento consultado."
        
        return response
    
    def _generate_factual_response(self, query: str, search_results: List[Dict[str, Any]], 
                                 response_style: str) -> str:
        """Generate response for factual queries"""
        response = "Basándome en los documentos analizados, "
        
        # Extract factual information
        factual_docs = [doc for doc in search_results if doc.get("relevance_score", 0) > 0.5]
        
        if factual_docs:
            response += "se pueden identificar los siguientes hechos relevantes:\n\n"
            
            for i, doc in enumerate(factual_docs[:3], 1):
                doc_info = doc.get("document", {})
                content = doc.get("content", "")
                
                response += f"**Fuente {i}:** {doc_info.get('filename', 'Documento')} "
                response += f"({doc_info.get('stage', 'Sin etapa')})\n"
                
                if content:
                    preview = content[:250] + "..." if len(content) > 250 else content
                    response += f"{preview}\n\n"
        else:
            response += "no se encontraron datos específicos que respondan directamente a la consulta."
        
        return response
    
    def _generate_interpretation_response(self, query: str, search_results: List[Dict[str, Any]], 
                                        response_style: str) -> str:
        """Generate response for legal interpretation queries"""
        response = "Desde una perspectiva legal y considerando la documentación del caso, "
        
        relevant_docs = [doc for doc in search_results if doc.get("relevance_score", 0) > 0.4]
        
        if relevant_docs:
            response += "se puede interpretar lo siguiente:\n\n"
            
            # Group by legal stage for better interpretation
            stages_found = {}
            for doc in relevant_docs:
                stage = doc.get("document", {}).get("stage", "general")
                if stage not in stages_found:
                    stages_found[stage] = []
                stages_found[stage].append(doc)
            
            for stage, docs in stages_found.items():
                stage_term = self.legal_terminology.get(stage.lower(), stage)
                response += f"**En la etapa de {stage_term}:**\n"
                
                main_doc = docs[0]  # Most relevant doc for this stage
                content = main_doc.get("content", "")
                if content:
                    preview = content[:200] + "..." if len(content) > 200 else content
                    response += f"{preview}\n\n"
        else:
            response += "la información disponible no permite realizar una interpretación específica."
        
        return response
    
    def _generate_general_response(self, query: str, search_results: List[Dict[str, Any]], 
                                 response_style: str) -> str:
        """Generate general response for other query types"""
        response = f"En relación a su consulta '{query}', "
        
        if search_results:
            response += "el análisis de los documentos del caso revela:\n\n"
            
            # Show top 3 most relevant results
            top_results = sorted(search_results, key=lambda x: x.get("relevance_score", 0), reverse=True)[:3]
            
            for i, doc in enumerate(top_results, 1):
                doc_info = doc.get("document", {})
                content = doc.get("content", "")
                relevance = doc.get("relevance_score", 0)
                
                response += f"**Resultado {i}** (Relevancia: {relevance:.2f})\n"
                response += f"Documento: {doc_info.get('filename', 'Sin nombre')}\n"
                response += f"Etapa: {doc_info.get('stage', 'No especificada')}\n"
                
                if content:
                    preview = content[:200] + "..." if len(content) > 200 else content
                    response += f"Contenido: {preview}\n\n"
        else:
            response += "no se encontraron documentos relevantes en el caso."
        
        return response
    
    def _create_legal_summary(self, search_results: List[Dict[str, Any]], query: str) -> str:
        """Create legal summary of findings"""
        if not search_results:
            return "No se encontraron documentos relevantes para la consulta."
        
        # Count documents by stage
        stage_counts = {}
        total_relevance = 0
        
        for result in search_results:
            stage = result.get("document", {}).get("stage", "Sin etapa")
            stage_counts[stage] = stage_counts.get(stage, 0) + 1
            total_relevance += result.get("relevance_score", 0)
        
        avg_relevance = total_relevance / len(search_results) if search_results else 0
        
        summary = f"Se analizaron {len(search_results)} documentos con una relevancia promedio de {avg_relevance:.2f}. "
        
        if stage_counts:
            stages_text = ", ".join([f"{count} en {stage}" for stage, count in stage_counts.items()])
            summary += f"Distribución por etapas: {stages_text}."
        
        return summary
    
    def _generate_legal_recommendations(self, search_results: List[Dict[str, Any]], query: str) -> List[str]:
        """Generate legal recommendations based on search results"""
        recommendations = []
        
        if not search_results:
            recommendations.append("Considerar ampliar la búsqueda o revisar la documentación del caso")
            return recommendations
        
        # Analyze relevance distribution
        high_relevance = [r for r in search_results if r.get("relevance_score", 0) > 0.7]
        medium_relevance = [r for r in search_results if 0.4 <= r.get("relevance_score", 0) <= 0.7]
        
        if high_relevance:
            recommendations.append("Revisar en detalle los documentos de alta relevancia identificados")
        
        if medium_relevance:
            recommendations.append("Considerar el análisis de documentos de relevancia media para información complementaria")
        
        # Stage-based recommendations
        stages_found = set()
        for result in search_results:
            stage = result.get("document", {}).get("stage")
            if stage:
                stages_found.add(stage)
        
        if len(stages_found) > 1:
            recommendations.append("Analizar la consistencia de información entre las diferentes etapas procesales")
        
        # Add general legal recommendations
        recommendations.append("Verificar la vigencia y aplicabilidad de la información encontrada")
        recommendations.append("Considerar consultar con un profesional legal para interpretación específica")
        
        return recommendations
    
    def _assess_response_confidence(self, search_results: List[Dict[str, Any]], 
                                  search_metadata: Dict[str, Any]) -> str:
        """Assess confidence level of the response"""
        if not search_results:
            return "Baja"
        
        avg_relevance = sum(r.get("relevance_score", 0) for r in search_results) / len(search_results)
        
        # Check if multiple search levels were used
        search_levels = search_metadata.get("search_levels_used", [])
        
        if avg_relevance > 0.7 and "Level 3 (Vectors)" in search_levels:
            return "Alta"
        elif avg_relevance > 0.5:
            return "Media"
        else:
            return "Baja"
    
    def _format_professional_response(self, content: str, sources: List[Dict[str, Any]], 
                                    case_name: str, query: str, summary: str, 
                                    recommendations: List[str], confidence_level: str) -> Dict[str, Any]:
        """Format response in professional legal style"""
        try:
            # Create professional header
            formatted_response = f"## RESPUESTA LEGAL PROFESIONAL\n"
            formatted_response += f"**Caso:** {case_name}\n"
            formatted_response += f"**Consulta:** {query}\n"
            formatted_response += f"**Fecha:** {datetime.now().strftime('%d de %B de %Y')}\n"
            formatted_response += f"**Nivel de Confianza:** {confidence_level}\n\n"
            
            # Add main content
            formatted_response += "### ANÁLISIS\n\n"
            formatted_response += content + "\n\n"
            
            # Add summary
            if summary:
                formatted_response += "### RESUMEN EJECUTIVO\n\n"
                formatted_response += summary + "\n\n"
            
            # Add recommendations
            if recommendations:
                formatted_response += "### RECOMENDACIONES PROFESIONALES\n\n"
                for i, rec in enumerate(recommendations, 1):
                    formatted_response += f"{i}. {rec}\n"
                formatted_response += "\n"
            
            # Add sources
            if sources:
                formatted_response += "### FUENTES CONSULTADAS\n\n"
                for i, source in enumerate(sources, 1):
                    doc_info = source.get("document", {})
                    formatted_response += f"[{i}] {doc_info.get('filename', 'Documento sin nombre')} "
                    formatted_response += f"({doc_info.get('stage', 'Sin etapa')}) - "
                    formatted_response += f"Relevancia: {source.get('relevance_score', 0):.2f}\n"
            
            # Add legal disclaimer
            formatted_response += "\n---\n\n"
            formatted_response += "**AVISO LEGAL:** Esta respuesta se basa en el análisis automatizado de documentos del caso. "
            formatted_response += "Se recomienda la revisión por parte de un profesional del derecho antes de tomar "
            formatted_response += "decisiones legales basadas en esta información.\n"
            
            return {
                "success": True,
                "formatted_response": formatted_response,
                "format_type": "professional_legal",
                "confidence_level": confidence_level
            }
            
        except Exception as e:
            logger.error(f"Error formatting professional response: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format_type": "professional_legal"
            }
    
    def _format_technical_response(self, content: str, sources: List[Dict[str, Any]], 
                                 case_name: str, query: str, search_metadata: Dict[str, Any], 
                                 confidence_level: str) -> Dict[str, Any]:
        """Format response in technical style with detailed metadata"""
        try:
            formatted_response = f"## RESPUESTA TÉCNICA\n"
            formatted_response += f"**Caso:** {case_name}\n"
            formatted_response += f"**Query:** {query}\n"
            formatted_response += f"**Timestamp:** {datetime.now().isoformat()}\n\n"
            
            # Technical metadata
            formatted_response += "### METADATOS DE BÚSQUEDA\n\n"
            formatted_response += f"- **Niveles de búsqueda utilizados:** {', '.join(search_metadata.get('search_levels_used', []))}\n"
            formatted_response += f"- **Resultados encontrados:** {len(sources)}\n"
            formatted_response += f"- **Confianza:** {confidence_level}\n"
            
            if search_metadata.get("vector_search"):
                vs_meta = search_metadata["vector_search"]
                formatted_response += f"- **Búsqueda vectorial:** {vs_meta.get('results_count', 0)} resultados\n"
            
            if search_metadata.get("json_search"):
                js_meta = search_metadata["json_search"]
                formatted_response += f"- **Búsqueda JSON:** {js_meta.get('summaries_generated', 0)} resúmenes generados\n"
            
            formatted_response += "\n"
            
            # Content
            formatted_response += "### CONTENIDO DE RESPUESTA\n\n"
            formatted_response += content + "\n\n"
            
            # Detailed source analysis
            if sources:
                formatted_response += "### ANÁLISIS DETALLADO DE FUENTES\n\n"
                for i, source in enumerate(sources, 1):
                    doc_info = source.get("document", {})
                    formatted_response += f"**Fuente {i}:**\n"
                    formatted_response += f"- Archivo: {doc_info.get('filename', 'N/A')}\n"
                    formatted_response += f"- Etapa: {doc_info.get('stage', 'N/A')}\n"
                    formatted_response += f"- Sub-etapa: {doc_info.get('sub_stage', 'N/A')}\n"
                    formatted_response += f"- Relevancia: {source.get('relevance_score', 0):.4f}\n"
                    formatted_response += f"- Tipo de búsqueda: {source.get('search_type', 'N/A')}\n\n"
            
            return {
                "success": True,
                "formatted_response": formatted_response,
                "format_type": "technical",
                "search_metadata": search_metadata
            }
            
        except Exception as e:
            logger.error(f"Error formatting technical response: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format_type": "technical"
            }
    
    def _create_analysis_header(self, analysis_type: str, case_name: str) -> str:
        """Create header for analysis report"""
        return f"# INFORME DE ANÁLISIS LEGAL\n## Tipo: {analysis_type.title()}\n## Caso: {case_name}\n\n"
    
    def _describe_analysis_methodology(self, analysis_type: str, analysis_results: Dict[str, Any]) -> str:
        """Describe the methodology used for analysis"""
        methodology = "## METODOLOGÍA\n\n"
        
        if analysis_type == "progression":
            methodology += "Se realizó un análisis de la progresión del caso a través de las etapas procesales, "
            methodology += "evaluando la completitud de la documentación y la coherencia temporal.\n\n"
        elif analysis_type == "contradictions":
            methodology += "Se aplicaron algoritmos de detección de contradicciones para identificar "
            methodology += "inconsistencias entre documentos de diferentes etapas procesales.\n\n"
        elif analysis_type == "entities":
            methodology += "Se realizó un mapeo de entidades (personas, organizaciones, fechas, montos) "
            methodology += "a través de las diferentes etapas del proceso legal.\n\n"
        else:
            methodology += f"Se aplicó análisis especializado de tipo {analysis_type} sobre la documentación del caso.\n\n"
        
        return methodology
    
    def _format_analysis_findings(self, analysis_results: Dict[str, Any]) -> str:
        """Format analysis findings section"""
        findings = "## HALLAZGOS\n\n"
        
        # Extract key findings based on analysis type
        if "stage_progression" in analysis_results:
            findings += "### Progresión por Etapas\n\n"
            for stage_info in analysis_results["stage_progression"]:
                stage = stage_info.get("stage", "")
                doc_count = stage_info.get("document_count", 0)
                completion = stage_info.get("completion_status", {}).get("completion_level", "none")
                
                findings += f"- **{stage}:** {doc_count} documentos, nivel de completitud: {completion}\n"
            findings += "\n"
        
        if "potential_contradictions" in analysis_results:
            contradictions = analysis_results["potential_contradictions"]
            if contradictions:
                findings += "### Contradicciones Identificadas\n\n"
                for contradiction in contradictions[:5]:  # Show top 5
                    findings += f"- {contradiction.get('description', 'Contradicción detectada')}\n"
                findings += "\n"
        
        if "cross_stage_relationships" in analysis_results:
            relationships = analysis_results["cross_stage_relationships"]
            if relationships:
                findings += "### Relaciones Entre Etapas\n\n"
                for rel in relationships[:3]:  # Show top 3
                    entity = rel.get("entity", "")
                    stages = rel.get("stages", [])
                    findings += f"- **{entity}** aparece en: {', '.join(stages)}\n"
                findings += "\n"
        
        return findings
    
    def _analyze_legal_implications(self, analysis_results: Dict[str, Any]) -> str:
        """Analyze legal implications of findings"""
        implications = "## IMPLICACIONES LEGALES\n\n"
        
        # General implications based on findings
        if analysis_results.get("consistency_score", 1.0) < 0.7:
            implications += "- **Inconsistencias Detectadas:** Se identificaron posibles contradicciones "
            implications += "que requieren revisión legal detallada.\n\n"
        
        if analysis_results.get("completeness_assessment", {}).get("overall_score", 1.0) < 0.6:
            implications += "- **Documentación Incompleta:** El caso presenta gaps en la documentación "
            implications += "que podrían afectar la solidez del expediente.\n\n"
        
        implications += "- **Recomendación General:** Se sugiere revisión por parte de un profesional "
        implications += "legal para evaluar el impacto de los hallazgos identificados.\n\n"
        
        return implications
    
    def _generate_procedural_recommendations(self, analysis_results: Dict[str, Any]) -> str:
        """Generate procedural recommendations"""
        recommendations = "## RECOMENDACIONES PROCESALES\n\n"
        
        # Based on progression analysis
        if "progression_insights" in analysis_results:
            insights = analysis_results["progression_insights"]
            for i, insight in enumerate(insights, 1):
                recommendations += f"{i}. {insight}\n"
            recommendations += "\n"
        
        # General procedural recommendations
        recommendations += "### Recomendaciones Generales\n\n"
        recommendations += "1. Verificar la completitud de la documentación en cada etapa procesal\n"
        recommendations += "2. Revisar la consistencia de la información entre documentos\n"
        recommendations += "3. Considerar la actualización de documentos desactualizados\n"
        recommendations += "4. Evaluar la necesidad de documentación adicional\n\n"
        
        return recommendations
    
    def _create_analysis_conclusion(self, analysis_results: Dict[str, Any]) -> str:
        """Create conclusion section for analysis"""
        conclusion = "## CONCLUSIÓN\n\n"
        
        # Summarize key points
        total_docs = len(analysis_results.get("sources", []))
        conclusion += f"El análisis de {total_docs} documentos del caso revela "
        
        if analysis_results.get("consistency_score", 1.0) > 0.8:
            conclusion += "un alto nivel de consistencia en la documentación. "
        elif analysis_results.get("consistency_score", 1.0) > 0.6:
            conclusion += "un nivel moderado de consistencia con algunas áreas de atención. "
        else:
            conclusion += "inconsistencias significativas que requieren atención inmediata. "
        
        conclusion += "Se recomienda la revisión detallada de los hallazgos identificados "
        conclusion += "y la implementación de las recomendaciones procesales sugeridas.\n\n"
        
        return conclusion
    
    def _generate_case_recommendations(self, case_overview: Dict[str, Any]) -> List[str]:
        """Generate recommendations for case management"""
        recommendations = []
        
        documents = case_overview.get("documents", [])
        stage_summary = case_overview.get("stage_summary", {})
        vector_status = case_overview.get("vector_status", {})
        
        # Document-based recommendations
        if len(documents) < 5:
            recommendations.append("Considerar la incorporación de documentación adicional para fortalecer el expediente")
        
        # Stage-based recommendations
        empty_stages = [stage for stage, info in stage_summary.items() 
                       if isinstance(info, dict) and info.get("document_count", 0) == 0]
        
        if empty_stages:
            recommendations.append(f"Revisar la necesidad de documentación en las etapas: {', '.join(empty_stages[:3])}")
        
        # Vector status recommendations
        if not vector_status.get("available"):
            recommendations.append("Procesar documentos para búsqueda semántica avanzada")
        
        # General recommendations
        recommendations.append("Mantener actualizada la documentación del caso")
        recommendations.append("Realizar revisiones periódicas de la consistencia documental")
        
        return recommendations

# Public legal response formatting functions
def format_legal_query_response(query: str, analysis_results: Dict[str, Any], 
                              case_name: str, response_style: str = "professional") -> Dict[str, Any]:
    """
    Format response to legal query with professional language
    
    Args:
        query: Original legal query
        analysis_results: Results from legal analysis
        case_name: Name of the legal case
        response_style: Style of response ("professional", "conversational", "technical")
        
    Returns:
        Dictionary with formatted legal response
    """
    try:
        formatter = LegalResponseFormatter()
        return formatter.format_legal_query_response(query, analysis_results, case_name, response_style)
        
    except Exception as e:
        logger.error(f"Error in legal query response formatting: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "query": query,
            "case_name": case_name
        }

def format_comprehensive_legal_report(analysis_type: str, analysis_results: Dict[str, Any], 
                                    case_name: str, **kwargs) -> Dict[str, Any]:
    """
    Format comprehensive legal analysis report
    
    Args:
        analysis_type: Type of analysis performed
        analysis_results: Results from legal analysis
        case_name: Name of the legal case
        **kwargs: Additional formatting options
        
    Returns:
        Dictionary with formatted legal analysis report
    """
    try:
        formatter = LegalResponseFormatter()
        return formatter.format_legal_analysis_report(analysis_type, analysis_results, case_name, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in comprehensive legal report formatting: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "analysis_type": analysis_type,
            "case_name": case_name
        }

def format_case_executive_summary(case_overview: Dict[str, Any], case_name: str, **kwargs) -> Dict[str, Any]:
    """
    Format executive summary of a legal case
    
    Args:
        case_overview: Overview data from case analysis
        case_name: Name of the legal case
        **kwargs: Additional formatting options
        
    Returns:
        Dictionary with formatted case summary report
    """
    try:
        formatter = LegalResponseFormatter()
        return formatter.format_case_summary_report(case_overview, case_name, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in case executive summary formatting: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }

# Citation and Reference System
from dataclasses import dataclass, field
from typing import Set
import hashlib

@dataclass
class LegalCitation:
    """Enhanced legal citation with metadata tracking"""
    document_id: str
    filename: str
    stage: str
    sub_stage: Optional[str]
    excerpt: str
    page_reference: Optional[str]
    paragraph_reference: Optional[str]
    relevance_score: float
    document_date: Optional[str]
    citation_context: str
    hash_id: str = field(init=False)
    
    def __post_init__(self):
        """Generate unique hash ID for citation"""
        content = f"{self.filename}_{self.stage}_{self.excerpt[:50]}"
        self.hash_id = hashlib.md5(content.encode()).hexdigest()[:8]

@dataclass
class ReferenceTracker:
    """Tracks references across legal stages and documents"""
    case_name: str
    citations: List[LegalCitation] = field(default_factory=list)
    cross_references: Dict[str, List[str]] = field(default_factory=dict)
    stage_references: Dict[str, List[str]] = field(default_factory=dict)
    
    def add_citation(self, citation: LegalCitation):
        """Add citation and update cross-references"""
        self.citations.append(citation)
        self._update_cross_references(citation)
        self._update_stage_references(citation)
    
    def _update_cross_references(self, citation: LegalCitation):
        """Update cross-reference tracking"""
        doc_key = f"{citation.filename}_{citation.stage}"
        if doc_key not in self.cross_references:
            self.cross_references[doc_key] = []
        self.cross_references[doc_key].append(citation.hash_id)
    
    def _update_stage_references(self, citation: LegalCitation):
        """Update stage-based reference tracking"""
        if citation.stage not in self.stage_references:
            self.stage_references[citation.stage] = []
        self.stage_references[citation.stage].append(citation.hash_id)

class CitationManager:
    """Manages citation generation and reference tracking"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.reference_tracker = ReferenceTracker(case_name)
        self.citation_styles = self._initialize_citation_styles()
    
    def _initialize_citation_styles(self) -> Dict[str, Dict[str, str]]:
        """Initialize different citation styles"""
        return {
            "legal_standard": {
                "format": "[{index}] {filename}. {stage}{sub_stage_text}. {date_text}Relevancia: {relevance:.2f}",
                "excerpt_format": "   \"{excerpt}\"",
                "cross_ref_format": "Ver también: {references}"
            },
            "academic": {
                "format": "{filename} ({stage}{sub_stage_text}, {date_text}relevancia: {relevance:.2f})",
                "excerpt_format": "   Extracto: \"{excerpt}\"",
                "cross_ref_format": "Referencias cruzadas: {references}"
            },
            "brief": {
                "format": "{filename} ({stage}) - {relevance:.2f}",
                "excerpt_format": "\"{excerpt_short}\"",
                "cross_ref_format": "Ver: {references}"
            }
        }
    
    def create_citation_from_source(self, source: Dict[str, Any], context: str = "") -> LegalCitation:
        """
        Create citation from source document
        
        Args:
            source: Source document information
            context: Context in which citation is used
            
        Returns:
            LegalCitation object
        """
        try:
            doc_info = source.get("document", {})
            
            # Generate document ID
            doc_id = f"{self.case_name}_{doc_info.get('filename', 'unknown')}_{doc_info.get('stage', 'none')}"
            
            # Extract excerpt
            content = source.get("content", "")
            excerpt = content[:200] + "..." if len(content) > 200 else content
            
            citation = LegalCitation(
                document_id=doc_id,
                filename=doc_info.get("filename", "Documento sin nombre"),
                stage=doc_info.get("stage", "Sin etapa"),
                sub_stage=doc_info.get("sub_stage"),
                excerpt=excerpt,
                page_reference=None,  # Could be enhanced with page extraction
                paragraph_reference=None,
                relevance_score=source.get("relevance_score", 0.0),
                document_date=doc_info.get("creation_date"),
                citation_context=context
            )
            
            # Add to reference tracker
            self.reference_tracker.add_citation(citation)
            
            return citation
            
        except Exception as e:
            logger.error(f"Error creating citation from source: {str(e)}")
            # Return minimal citation
            return LegalCitation(
                document_id="error",
                filename="Error en citación",
                stage="Error",
                sub_stage=None,
                excerpt="",
                page_reference=None,
                paragraph_reference=None,
                relevance_score=0.0,
                document_date=None,
                citation_context=context
            )
    
    def format_citations(self, citations: List[LegalCitation], style: str = "legal_standard") -> str:
        """
        Format citations according to specified style
        
        Args:
            citations: List of citations to format
            style: Citation style to use
            
        Returns:
            Formatted citations string
        """
        try:
            if style not in self.citation_styles:
                logger.warning(f"Unknown citation style '{style}', using legal_standard")
                style = "legal_standard"
            
            style_config = self.citation_styles[style]
            formatted_citations = ""
            
            for i, citation in enumerate(citations, 1):
                # Prepare citation variables
                sub_stage_text = f", {citation.sub_stage}" if citation.sub_stage else ""
                
                date_text = ""
                if citation.document_date:
                    try:
                        date_obj = datetime.fromisoformat(citation.document_date.replace('Z', '+00:00'))
                        formatted_date = date_obj.strftime("%d/%m/%Y")
                        date_text = f"Fecha: {formatted_date}. "
                    except:
                        pass
                
                # Format main citation
                citation_text = style_config["format"].format(
                    index=i,
                    filename=citation.filename,
                    stage=citation.stage,
                    sub_stage_text=sub_stage_text,
                    date_text=date_text,
                    relevance=citation.relevance_score
                )
                
                formatted_citations += citation_text + "\n"
                
                # Add excerpt if available
                if citation.excerpt and style != "brief":
                    excerpt_text = citation.excerpt
                    if style == "brief":
                        excerpt_text = excerpt_text[:100] + "..." if len(excerpt_text) > 100 else excerpt_text
                    
                    excerpt_formatted = style_config["excerpt_format"].format(
                        excerpt=excerpt_text,
                        excerpt_short=excerpt_text[:100] + "..." if len(excerpt_text) > 100 else excerpt_text
                    )
                    formatted_citations += excerpt_formatted + "\n"
                
                formatted_citations += "\n"
            
            return formatted_citations
            
        except Exception as e:
            logger.error(f"Error formatting citations: {str(e)}")
            return "Error al formatear citaciones"
    
    def generate_cross_references(self, citation: LegalCitation) -> List[str]:
        """
        Generate cross-references for a citation
        
        Args:
            citation: Citation to find cross-references for
            
        Returns:
            List of cross-reference strings
        """
        try:
            cross_refs = []
            
            # Find citations from same document
            same_doc_citations = [
                c for c in self.reference_tracker.citations 
                if c.filename == citation.filename and c.hash_id != citation.hash_id
            ]
            
            if same_doc_citations:
                cross_refs.append(f"Otras referencias del documento {citation.filename}")
            
            # Find citations from same stage
            same_stage_citations = [
                c for c in self.reference_tracker.citations 
                if c.stage == citation.stage and c.hash_id != citation.hash_id
            ]
            
            if same_stage_citations:
                cross_refs.append(f"Referencias relacionadas en etapa {citation.stage}")
            
            # Find citations with similar content (basic similarity)
            similar_citations = self._find_similar_citations(citation)
            if similar_citations:
                cross_refs.append("Referencias con contenido similar")
            
            return cross_refs
            
        except Exception as e:
            logger.error(f"Error generating cross-references: {str(e)}")
            return []
    
    def create_bibliography(self, citations: List[LegalCitation]) -> str:
        """
        Create bibliography section from citations
        
        Args:
            citations: List of citations to include
            
        Returns:
            Formatted bibliography string
        """
        try:
            bibliography = "## BIBLIOGRAFÍA\n\n"
            
            # Group citations by stage
            citations_by_stage = {}
            for citation in citations:
                stage = citation.stage
                if stage not in citations_by_stage:
                    citations_by_stage[stage] = []
                citations_by_stage[stage].append(citation)
            
            # Format by stage
            for stage, stage_citations in citations_by_stage.items():
                bibliography += f"### {stage}\n\n"
                
                # Sort by relevance
                stage_citations.sort(key=lambda x: x.relevance_score, reverse=True)
                
                for citation in stage_citations:
                    bibliography += f"- **{citation.filename}**"
                    
                    if citation.sub_stage:
                        bibliography += f" ({citation.sub_stage})"
                    
                    if citation.document_date:
                        try:
                            date_obj = datetime.fromisoformat(citation.document_date.replace('Z', '+00:00'))
                            formatted_date = date_obj.strftime("%d/%m/%Y")
                            bibliography += f". {formatted_date}"
                        except:
                            pass
                    
                    bibliography += f". Relevancia: {citation.relevance_score:.2f}\n"
                
                bibliography += "\n"
            
            return bibliography
            
        except Exception as e:
            logger.error(f"Error creating bibliography: {str(e)}")
            return "## BIBLIOGRAFÍA\n\nError al generar bibliografía\n"
    
    def track_citation_usage(self, citation: LegalCitation, usage_context: str):
        """
        Track how citations are used across the document
        
        Args:
            citation: Citation being used
            usage_context: Context where citation is used
        """
        try:
            # Update citation context
            if citation.citation_context:
                citation.citation_context += f"; {usage_context}"
            else:
                citation.citation_context = usage_context
            
            logger.info(f"Citation usage tracked: {citation.hash_id} in {usage_context}")
            
        except Exception as e:
            logger.error(f"Error tracking citation usage: {str(e)}")
    
    def validate_citations(self, citations: List[LegalCitation]) -> Dict[str, Any]:
        """
        Validate citations for completeness and accuracy
        
        Args:
            citations: List of citations to validate
            
        Returns:
            Dictionary with validation results
        """
        try:
            validation_results = {
                "total_citations": len(citations),
                "valid_citations": 0,
                "warnings": [],
                "errors": [],
                "completeness_score": 0.0
            }
            
            required_fields = ["filename", "stage", "excerpt"]
            recommended_fields = ["document_date", "relevance_score"]
            
            for citation in citations:
                is_valid = True
                
                # Check required fields
                for field in required_fields:
                    if not getattr(citation, field, None):
                        validation_results["errors"].append(
                            f"Citation {citation.hash_id}: Missing required field '{field}'"
                        )
                        is_valid = False
                
                # Check recommended fields
                for field in recommended_fields:
                    if not getattr(citation, field, None):
                        validation_results["warnings"].append(
                            f"Citation {citation.hash_id}: Missing recommended field '{field}'"
                        )
                
                # Check relevance score range
                if citation.relevance_score < 0 or citation.relevance_score > 1:
                    validation_results["warnings"].append(
                        f"Citation {citation.hash_id}: Relevance score out of range (0-1)"
                    )
                
                # Check excerpt length
                if len(citation.excerpt) < 10:
                    validation_results["warnings"].append(
                        f"Citation {citation.hash_id}: Excerpt too short"
                    )
                
                if is_valid:
                    validation_results["valid_citations"] += 1
            
            # Calculate completeness score
            if citations:
                validation_results["completeness_score"] = validation_results["valid_citations"] / len(citations)
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating citations: {str(e)}")
            return {
                "total_citations": len(citations),
                "valid_citations": 0,
                "warnings": [f"Validation error: {str(e)}"],
                "errors": [],
                "completeness_score": 0.0
            }
    
    def _find_similar_citations(self, citation: LegalCitation) -> List[LegalCitation]:
        """Find citations with similar content"""
        try:
            similar_citations = []
            citation_words = set(citation.excerpt.lower().split())
            
            for other_citation in self.reference_tracker.citations:
                if other_citation.hash_id == citation.hash_id:
                    continue
                
                other_words = set(other_citation.excerpt.lower().split())
                
                # Calculate simple word overlap
                overlap = len(citation_words.intersection(other_words))
                total_words = len(citation_words.union(other_words))
                
                if total_words > 0:
                    similarity = overlap / total_words
                    if similarity > 0.3:  # 30% similarity threshold
                        similar_citations.append(other_citation)
            
            return similar_citations
            
        except Exception as e:
            logger.error(f"Error finding similar citations: {str(e)}")
            return []
    
    def export_citations(self, format_type: str = "json") -> Union[str, Dict[str, Any]]:
        """
        Export citations in specified format
        
        Args:
            format_type: Export format ("json", "csv", "bibtex")
            
        Returns:
            Exported citations in specified format
        """
        try:
            citations_data = [asdict(citation) for citation in self.reference_tracker.citations]
            
            if format_type == "json":
                return {
                    "case_name": self.case_name,
                    "export_date": datetime.now().isoformat(),
                    "total_citations": len(citations_data),
                    "citations": citations_data,
                    "cross_references": self.reference_tracker.cross_references,
                    "stage_references": self.reference_tracker.stage_references
                }
            elif format_type == "csv":
                # Create CSV-like string
                csv_content = "filename,stage,sub_stage,relevance_score,document_date,excerpt\n"
                for citation in self.reference_tracker.citations:
                    csv_content += f'"{citation.filename}","{citation.stage}","{citation.sub_stage or ""}",{citation.relevance_score},"{citation.document_date or ""}","{citation.excerpt[:100]}"\n'
                return csv_content
            elif format_type == "bibtex":
                # Create BibTeX-like format
                bibtex_content = ""
                for i, citation in enumerate(self.reference_tracker.citations, 1):
                    bibtex_content += f"@misc{{citation{i},\n"
                    bibtex_content += f"  title={{{citation.filename}}},\n"
                    bibtex_content += f"  note={{Etapa: {citation.stage}}},\n"
                    if citation.document_date:
                        bibtex_content += f"  year={{{citation.document_date[:4]}}},\n"
                    bibtex_content += f"  relevance={{{citation.relevance_score:.2f}}}\n"
                    bibtex_content += "}\n\n"
                return bibtex_content
            else:
                return {"error": f"Unsupported export format: {format_type}"}
                
        except Exception as e:
            logger.error(f"Error exporting citations: {str(e)}")
            return {"error": str(e)}

class MetadataPreserver:
    """Preserves metadata across different response formats"""
    
    def __init__(self):
        self.metadata_registry = {}
    
    def preserve_source_metadata(self, source: Dict[str, Any], response_id: str):
        """
        Preserve source metadata for response tracking
        
        Args:
            source: Source document with metadata
            response_id: Unique identifier for response
        """
        try:
            if response_id not in self.metadata_registry:
                self.metadata_registry[response_id] = {
                    "sources": [],
                    "creation_date": datetime.now().isoformat(),
                    "metadata_version": "1.0"
                }
            
            # Extract and preserve key metadata
            preserved_metadata = {
                "document_info": source.get("document", {}),
                "search_metadata": {
                    "relevance_score": source.get("relevance_score", 0.0),
                    "search_type": source.get("search_type", "unknown"),
                    "content_preview": source.get("content", "")[:100]
                },
                "processing_metadata": {
                    "preservation_date": datetime.now().isoformat(),
                    "source_hash": hashlib.md5(str(source).encode()).hexdigest()[:8]
                }
            }
            
            self.metadata_registry[response_id]["sources"].append(preserved_metadata)
            
        except Exception as e:
            logger.error(f"Error preserving source metadata: {str(e)}")
    
    def get_preserved_metadata(self, response_id: str) -> Dict[str, Any]:
        """
        Get preserved metadata for a response
        
        Args:
            response_id: Response identifier
            
        Returns:
            Dictionary with preserved metadata
        """
        return self.metadata_registry.get(response_id, {})
    
    def create_metadata_report(self, response_id: str) -> str:
        """
        Create metadata report for a response
        
        Args:
            response_id: Response identifier
            
        Returns:
            Formatted metadata report
        """
        try:
            metadata = self.get_preserved_metadata(response_id)
            
            if not metadata:
                return "No metadata available for this response."
            
            report = f"## REPORTE DE METADATOS\n"
            report += f"**ID de Respuesta:** {response_id}\n"
            report += f"**Fecha de Creación:** {metadata.get('creation_date', 'Desconocida')}\n"
            report += f"**Fuentes Utilizadas:** {len(metadata.get('sources', []))}\n\n"
            
            # Detail each source
            for i, source in enumerate(metadata.get("sources", []), 1):
                doc_info = source.get("document_info", {})
                search_info = source.get("search_metadata", {})
                
                report += f"### Fuente {i}\n"
                report += f"- **Documento:** {doc_info.get('filename', 'Desconocido')}\n"
                report += f"- **Etapa:** {doc_info.get('stage', 'No especificada')}\n"
                report += f"- **Relevancia:** {search_info.get('relevance_score', 0):.2f}\n"
                report += f"- **Tipo de Búsqueda:** {search_info.get('search_type', 'Desconocido')}\n\n"
            
            return report
            
        except Exception as e:
            logger.error(f"Error creating metadata report: {str(e)}")
            return f"Error al generar reporte de metadatos: {str(e)}"

# Public citation and reference functions
def create_legal_citations(sources: List[Dict[str, Any]], case_name: str, 
                         context: str = "") -> List[LegalCitation]:
    """
    Create legal citations from source documents
    
    Args:
        sources: List of source documents
        case_name: Name of the legal case
        context: Context for citations
        
    Returns:
        List of LegalCitation objects
    """
    try:
        citation_manager = CitationManager(case_name)
        citations = []
        
        for source in sources:
            citation = citation_manager.create_citation_from_source(source, context)
            citations.append(citation)
        
        return citations
        
    except Exception as e:
        logger.error(f"Error creating legal citations: {str(e)}")
        return []

def format_legal_citations(citations: List[LegalCitation], style: str = "legal_standard") -> str:
    """
    Format legal citations according to specified style
    
    Args:
        citations: List of citations to format
        style: Citation style ("legal_standard", "academic", "brief")
        
    Returns:
        Formatted citations string
    """
    try:
        if not citations:
            return "No hay citaciones disponibles."
        
        # Use first citation's case name for manager
        case_name = citations[0].document_id.split('_')[0] if citations else "unknown"
        citation_manager = CitationManager(case_name)
        
        return citation_manager.format_citations(citations, style)
        
    except Exception as e:
        logger.error(f"Error formatting legal citations: {str(e)}")
        return f"Error al formatear citaciones: {str(e)}"

def generate_legal_bibliography(citations: List[LegalCitation]) -> str:
    """
    Generate bibliography from legal citations
    
    Args:
        citations: List of citations to include
        
    Returns:
        Formatted bibliography string
    """
    try:
        if not citations:
            return "## BIBLIOGRAFÍA\n\nNo hay citaciones disponibles.\n"
        
        case_name = citations[0].document_id.split('_')[0] if citations else "unknown"
        citation_manager = CitationManager(case_name)
        
        return citation_manager.create_bibliography(citations)
        
    except Exception as e:
        logger.error(f"Error generating legal bibliography: {str(e)}")
        return f"## BIBLIOGRAFÍA\n\nError al generar bibliografía: {str(e)}\n"

def validate_legal_citations(citations: List[LegalCitation]) -> Dict[str, Any]:
    """
    Validate legal citations for completeness and accuracy
    
    Args:
        citations: List of citations to validate
        
    Returns:
        Dictionary with validation results
    """
    try:
        if not citations:
            return {
                "total_citations": 0,
                "valid_citations": 0,
                "warnings": ["No citations to validate"],
                "errors": [],
                "completeness_score": 0.0
            }
        
        case_name = citations[0].document_id.split('_')[0] if citations else "unknown"
        citation_manager = CitationManager(case_name)
        
        return citation_manager.validate_citations(citations)
        
    except Exception as e:
        logger.error(f"Error validating legal citations: {str(e)}")
        return {
            "total_citations": len(citations),
            "valid_citations": 0,
            "warnings": [],
            "errors": [f"Validation error: {str(e)}"],
            "completeness_score": 0.0
        }

# Export Functionality for Multiple Formats
import io
from pathlib import Path
import base64

class DocumentExporter:
    """Handles export functionality for multiple document formats"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.export_templates = self._initialize_export_templates()
    
    def _initialize_export_templates(self) -> Dict[str, Dict[str, str]]:
        """Initialize export templates for different formats"""
        return {
            "pdf": {
                "header": "DOCUMENTO LEGAL - {case_name}",
                "footer": "Generado el {date} | Página {page}",
                "styles": {
                    "title": "font-size: 18pt; font-weight: bold; text-align: center;",
                    "subtitle": "font-size: 14pt; font-weight: bold; margin-top: 20px;",
                    "body": "font-size: 12pt; line-height: 1.5;",
                    "citation": "font-size: 10pt; font-style: italic; margin-left: 20px;"
                }
            },
            "word": {
                "header": "DOCUMENTO LEGAL - {case_name}",
                "footer": "Generado el {date}",
                "styles": {
                    "title": "Heading 1",
                    "subtitle": "Heading 2",
                    "body": "Normal",
                    "citation": "Quote"
                }
            },
            "html": {
                "template": """
                <!DOCTYPE html>
                <html lang="es">
                <head>
                    <meta charset="UTF-8">
                    <title>{title}</title>
                    <style>
                        body {{ font-family: 'Times New Roman', serif; margin: 40px; }}
                        .header {{ text-align: center; border-bottom: 2px solid #000; padding-bottom: 20px; }}
                        .title {{ font-size: 24px; font-weight: bold; }}
                        .subtitle {{ font-size: 18px; margin-top: 30px; font-weight: bold; }}
                        .content {{ margin-top: 20px; line-height: 1.6; }}
                        .citation {{ margin-left: 30px; font-style: italic; font-size: 14px; }}
                        .footer {{ margin-top: 50px; text-align: center; font-size: 12px; color: #666; }}
                    </style>
                </head>
                <body>
                    {content}
                </body>
                </html>
                """
            }
        }
    
    def export_to_pdf(self, content: str, filename: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """
        Export content to PDF format
        
        Args:
            content: Content to export
            filename: Optional filename for export
            **kwargs: Additional export options
            
        Returns:
            Dictionary with export results
        """
        try:
            # For PDF export, we'll create HTML first then convert
            # This is a simplified implementation - in production, you'd use libraries like WeasyPrint or ReportLab
            
            if filename is None:
                filename = f"{self.case_name}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            # Convert markdown-like content to HTML
            html_content = self._convert_to_html(content, **kwargs)
            
            # In a real implementation, you would use a PDF library here
            # For now, we'll return the HTML content and metadata
            
            export_result = {
                "success": True,
                "format": "pdf",
                "filename": filename,
                "content_type": "application/pdf",
                "html_preview": html_content,
                "file_size_estimate": len(html_content.encode('utf-8')),
                "export_date": datetime.now().isoformat(),
                "case_name": self.case_name,
                "export_options": kwargs
            }
            
            # Add PDF-specific metadata
            export_result["pdf_metadata"] = {
                "title": kwargs.get("title", f"Documento Legal - {self.case_name}"),
                "author": kwargs.get("author", "Sistema de Gestión Legal"),
                "subject": kwargs.get("subject", "Reporte Legal Automatizado"),
                "creator": "Legal Case Management System"
            }
            
            return export_result
            
        except Exception as e:
            logger.error(f"Error exporting to PDF: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format": "pdf",
                "filename": filename
            }
    
    def export_to_word(self, content: str, filename: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """
        Export content to Word format
        
        Args:
            content: Content to export
            filename: Optional filename for export
            **kwargs: Additional export options
            
        Returns:
            Dictionary with export results
        """
        try:
            if filename is None:
                filename = f"{self.case_name}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
            
            # Convert content to Word-compatible format
            word_content = self._convert_to_word_format(content, **kwargs)
            
            # In a real implementation, you would use python-docx library here
            export_result = {
                "success": True,
                "format": "word",
                "filename": filename,
                "content_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "word_content": word_content,
                "file_size_estimate": len(word_content.encode('utf-8')),
                "export_date": datetime.now().isoformat(),
                "case_name": self.case_name,
                "export_options": kwargs
            }
            
            # Add Word-specific metadata
            export_result["word_metadata"] = {
                "title": kwargs.get("title", f"Documento Legal - {self.case_name}"),
                "author": kwargs.get("author", "Sistema de Gestión Legal"),
                "company": kwargs.get("company", "Legal Case Management"),
                "comments": kwargs.get("comments", "Documento generado automáticamente")
            }
            
            return export_result
            
        except Exception as e:
            logger.error(f"Error exporting to Word: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format": "word",
                "filename": filename
            }
    
    def export_to_json(self, data: Dict[str, Any], filename: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """
        Export data to JSON format
        
        Args:
            data: Data to export
            filename: Optional filename for export
            **kwargs: Additional export options
            
        Returns:
            Dictionary with export results
        """
        try:
            if filename is None:
                filename = f"{self.case_name}_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            # Prepare JSON data with metadata
            json_data = {
                "export_metadata": {
                    "case_name": self.case_name,
                    "export_date": datetime.now().isoformat(),
                    "export_version": "1.0",
                    "data_type": kwargs.get("data_type", "legal_document")
                },
                "data": data
            }
            
            # Convert to JSON string
            json_content = json.dumps(json_data, indent=2, ensure_ascii=False, default=str)
            
            export_result = {
                "success": True,
                "format": "json",
                "filename": filename,
                "content_type": "application/json",
                "json_content": json_content,
                "file_size": len(json_content.encode('utf-8')),
                "export_date": datetime.now().isoformat(),
                "case_name": self.case_name,
                "record_count": self._count_records(data)
            }
            
            return export_result
            
        except Exception as e:
            logger.error(f"Error exporting to JSON: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format": "json",
                "filename": filename
            }
    
    def export_to_html(self, content: str, filename: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """
        Export content to HTML format
        
        Args:
            content: Content to export
            filename: Optional filename for export
            **kwargs: Additional export options
            
        Returns:
            Dictionary with export results
        """
        try:
            if filename is None:
                filename = f"{self.case_name}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            
            # Convert content to HTML
            html_content = self._convert_to_html(content, **kwargs)
            
            export_result = {
                "success": True,
                "format": "html",
                "filename": filename,
                "content_type": "text/html",
                "html_content": html_content,
                "file_size": len(html_content.encode('utf-8')),
                "export_date": datetime.now().isoformat(),
                "case_name": self.case_name,
                "is_standalone": kwargs.get("standalone", True)
            }
            
            return export_result
            
        except Exception as e:
            logger.error(f"Error exporting to HTML: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "format": "html",
                "filename": filename
            }
    
    def batch_export(self, content: str, formats: List[str], base_filename: Optional[str] = None, 
                    **kwargs) -> Dict[str, Any]:
        """
        Export content to multiple formats
        
        Args:
            content: Content to export
            formats: List of formats to export to
            base_filename: Base filename (extension will be added)
            **kwargs: Additional export options
            
        Returns:
            Dictionary with batch export results
        """
        try:
            if base_filename is None:
                base_filename = f"{self.case_name}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            batch_results = {
                "success": True,
                "base_filename": base_filename,
                "requested_formats": formats,
                "export_results": {},
                "successful_exports": 0,
                "failed_exports": 0,
                "export_date": datetime.now().isoformat()
            }
            
            # Export to each format
            for format_type in formats:
                try:
                    if format_type.lower() == "pdf":
                        result = self.export_to_pdf(content, f"{base_filename}.pdf", **kwargs)
                    elif format_type.lower() == "word":
                        result = self.export_to_word(content, f"{base_filename}.docx", **kwargs)
                    elif format_type.lower() == "html":
                        result = self.export_to_html(content, f"{base_filename}.html", **kwargs)
                    elif format_type.lower() == "json":
                        # For JSON, convert content to structured data
                        data = {"content": content, "metadata": kwargs}
                        result = self.export_to_json(data, f"{base_filename}.json", **kwargs)
                    else:
                        result = {
                            "success": False,
                            "error": f"Unsupported format: {format_type}",
                            "format": format_type
                        }
                    
                    batch_results["export_results"][format_type] = result
                    
                    if result["success"]:
                        batch_results["successful_exports"] += 1
                    else:
                        batch_results["failed_exports"] += 1
                        
                except Exception as e:
                    batch_results["export_results"][format_type] = {
                        "success": False,
                        "error": str(e),
                        "format": format_type
                    }
                    batch_results["failed_exports"] += 1
            
            # Update overall success status
            batch_results["success"] = batch_results["successful_exports"] > 0
            
            return batch_results
            
        except Exception as e:
            logger.error(f"Error in batch export: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "requested_formats": formats
            }
    
    def _convert_to_html(self, content: str, **kwargs) -> str:
        """Convert markdown-like content to HTML"""
        try:
            template = self.export_templates["html"]["template"]
            
            # Basic markdown to HTML conversion
            html_content = content
            
            # Convert headers
            html_content = html_content.replace("# ", '<h1 class="title">')
            html_content = html_content.replace("## ", '<h2 class="subtitle">')
            html_content = html_content.replace("### ", '<h3>')
            
            # Convert bold text
            import re
            html_content = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', html_content)
            
            # Convert line breaks
            html_content = html_content.replace('\n\n', '</p><p>')
            html_content = html_content.replace('\n', '<br>')
            
            # Wrap in paragraphs
            html_content = f'<p>{html_content}</p>'
            
            # Add header
            header_content = f'<div class="header"><h1 class="title">{kwargs.get("title", f"Documento Legal - {self.case_name}")}</h1></div>'
            
            # Add footer
            footer_content = f'<div class="footer">Generado el {datetime.now().strftime("%d de %B de %Y")}</div>'
            
            # Combine all content
            full_content = header_content + f'<div class="content">{html_content}</div>' + footer_content
            
            # Apply template
            final_html = template.format(
                title=kwargs.get("title", f"Documento Legal - {self.case_name}"),
                content=full_content
            )
            
            return final_html
            
        except Exception as e:
            logger.error(f"Error converting to HTML: {str(e)}")
            return f"<html><body><h1>Error</h1><p>{str(e)}</p></body></html>"
    
    def _convert_to_word_format(self, content: str, **kwargs) -> str:
        """Convert content to Word-compatible format"""
        try:
            # For Word export, we'll create a structured text format
            # In a real implementation, you'd use python-docx
            
            word_content = f"DOCUMENTO LEGAL - {self.case_name.upper()}\n"
            word_content += "=" * 50 + "\n\n"
            
            # Add metadata
            word_content += f"Fecha: {datetime.now().strftime('%d de %B de %Y')}\n"
            word_content += f"Caso: {self.case_name}\n"
            if kwargs.get("author"):
                word_content += f"Autor: {kwargs['author']}\n"
            word_content += "\n" + "-" * 50 + "\n\n"
            
            # Add main content
            word_content += content
            
            # Add footer
            word_content += "\n\n" + "=" * 50 + "\n"
            word_content += "Documento generado automáticamente por el Sistema de Gestión de Casos Legales\n"
            word_content += f"Fecha de generación: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
            
            return word_content
            
        except Exception as e:
            logger.error(f"Error converting to Word format: {str(e)}")
            return f"Error al convertir a formato Word: {str(e)}"
    
    def _count_records(self, data: Any) -> int:
        """Count records in data structure"""
        try:
            if isinstance(data, list):
                return len(data)
            elif isinstance(data, dict):
                # Count nested lists and dictionaries
                count = 0
                for value in data.values():
                    if isinstance(value, (list, dict)):
                        count += self._count_records(value)
                    else:
                        count += 1
                return count
            else:
                return 1
        except:
            return 0

class CaseSummaryExporter:
    """Specialized exporter for case summaries and reports"""
    
    def __init__(self, case_name: str):
        self.case_name = case_name
        self.document_exporter = DocumentExporter(case_name)
    
    def export_case_summary(self, case_overview: Dict[str, Any], export_formats: List[str], 
                          **kwargs) -> Dict[str, Any]:
        """
        Export comprehensive case summary
        
        Args:
            case_overview: Case overview data
            export_formats: List of formats to export to
            **kwargs: Additional export options
            
        Returns:
            Dictionary with export results
        """
        try:
            # Generate case summary content
            summary_content = self._generate_case_summary_content(case_overview, **kwargs)
            
            # Export to requested formats
            export_results = self.document_exporter.batch_export(
                content=summary_content,
                formats=export_formats,
                base_filename=f"{self.case_name}_summary",
                title=f"Resumen del Caso {self.case_name}",
                **kwargs
            )
            
            # Add case-specific metadata
            export_results["case_metadata"] = {
                "case_name": self.case_name,
                "total_documents": len(case_overview.get("documents", [])),
                "stages_covered": list(case_overview.get("stage_summary", {}).keys()),
                "export_type": "case_summary"
            }
            
            return export_results
            
        except Exception as e:
            logger.error(f"Error exporting case summary: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name
            }
    
    def export_legal_analysis(self, analysis_results: Dict[str, Any], analysis_type: str, 
                            export_formats: List[str], **kwargs) -> Dict[str, Any]:
        """
        Export legal analysis results
        
        Args:
            analysis_results: Analysis results data
            analysis_type: Type of analysis performed
            export_formats: List of formats to export to
            **kwargs: Additional export options
            
        Returns:
            Dictionary with export results
        """
        try:
            # Generate analysis content
            analysis_content = self._generate_analysis_content(analysis_results, analysis_type, **kwargs)
            
            # Export to requested formats
            export_results = self.document_exporter.batch_export(
                content=analysis_content,
                formats=export_formats,
                base_filename=f"{self.case_name}_{analysis_type}_analysis",
                title=f"Análisis {analysis_type.title()} - Caso {self.case_name}",
                **kwargs
            )
            
            # Add analysis-specific metadata
            export_results["analysis_metadata"] = {
                "case_name": self.case_name,
                "analysis_type": analysis_type,
                "sources_analyzed": len(analysis_results.get("sources", [])),
                "export_type": "legal_analysis"
            }
            
            return export_results
            
        except Exception as e:
            logger.error(f"Error exporting legal analysis: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "analysis_type": analysis_type
            }
    
    def export_search_results(self, search_results: List[Dict[str, Any]], query: str, 
                            export_formats: List[str], **kwargs) -> Dict[str, Any]:
        """
        Export search results
        
        Args:
            search_results: Search results data
            query: Original search query
            export_formats: List of formats to export to
            **kwargs: Additional export options
            
        Returns:
            Dictionary with export results
        """
        try:
            # Generate search results content
            results_content = self._generate_search_results_content(search_results, query, **kwargs)
            
            # Export to requested formats
            export_results = self.document_exporter.batch_export(
                content=results_content,
                formats=export_formats,
                base_filename=f"{self.case_name}_search_results",
                title=f"Resultados de Búsqueda - Caso {self.case_name}",
                **kwargs
            )
            
            # Add search-specific metadata
            export_results["search_metadata"] = {
                "case_name": self.case_name,
                "query": query,
                "results_count": len(search_results),
                "export_type": "search_results"
            }
            
            return export_results
            
        except Exception as e:
            logger.error(f"Error exporting search results: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "case_name": self.case_name,
                "query": query
            }
    
    def _generate_case_summary_content(self, case_overview: Dict[str, Any], **kwargs) -> str:
        """Generate content for case summary export"""
        try:
            content = f"# RESUMEN EJECUTIVO DEL CASO\n## {self.case_name}\n\n"
            
            # Basic information
            documents = case_overview.get("documents", [])
            stage_summary = case_overview.get("stage_summary", {})
            
            content += "## INFORMACIÓN GENERAL\n\n"
            content += f"**Fecha del Reporte:** {datetime.now().strftime('%d de %B de %Y')}\n"
            content += f"**Total de Documentos:** {len(documents)}\n"
            content += f"**Etapas con Documentación:** {len([s for s, info in stage_summary.items() if isinstance(info, dict) and info.get('document_count', 0) > 0])}\n\n"
            
            # Stage breakdown
            content += "## DISTRIBUCIÓN POR ETAPAS\n\n"
            for stage, stage_info in stage_summary.items():
                if isinstance(stage_info, dict) and stage_info.get("document_count", 0) > 0:
                    content += f"### {stage}\n"
                    content += f"- Documentos: {stage_info['document_count']}\n"
                    
                    sub_stages = stage_info.get("sub_stages", {})
                    if sub_stages:
                        content += "- Sub-etapas:\n"
                        for sub_stage, count in sub_stages.items():
                            content += f"  - {sub_stage}: {count}\n"
                    content += "\n"
            
            # Document timeline
            if documents:
                content += "## CRONOLOGÍA PRINCIPAL\n\n"
                dated_docs = [doc for doc in documents if doc.get("creation_date")]
                dated_docs.sort(key=lambda x: x["creation_date"])
                
                for doc in dated_docs[:10]:
                    try:
                        date_obj = datetime.fromisoformat(doc["creation_date"].replace('Z', '+00:00'))
                        formatted_date = date_obj.strftime("%d/%m/%Y")
                        content += f"- **{formatted_date}:** {doc['filename']} ({doc.get('stage', 'Sin etapa')})\n"
                    except:
                        content += f"- {doc['filename']} ({doc.get('stage', 'Sin etapa')})\n"
                
                content += "\n"
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating case summary content: {str(e)}")
            return f"Error al generar contenido del resumen: {str(e)}"
    
    def _generate_analysis_content(self, analysis_results: Dict[str, Any], analysis_type: str, **kwargs) -> str:
        """Generate content for analysis export"""
        try:
            content = f"# ANÁLISIS {analysis_type.upper()}\n## Caso: {self.case_name}\n\n"
            
            # Methodology
            content += "## METODOLOGÍA\n\n"
            content += f"Análisis de tipo {analysis_type} realizado sobre la documentación del caso.\n\n"
            
            # Results
            content += "## RESULTADOS\n\n"
            
            if "stage_progression" in analysis_results:
                content += "### Progresión por Etapas\n\n"
                for stage_info in analysis_results["stage_progression"]:
                    stage = stage_info.get("stage", "")
                    doc_count = stage_info.get("document_count", 0)
                    content += f"- **{stage}:** {doc_count} documentos\n"
                content += "\n"
            
            if "potential_contradictions" in analysis_results:
                contradictions = analysis_results["potential_contradictions"]
                if contradictions:
                    content += "### Contradicciones Identificadas\n\n"
                    for contradiction in contradictions[:5]:
                        content += f"- {contradiction.get('description', 'Contradicción detectada')}\n"
                    content += "\n"
            
            # Conclusions
            content += "## CONCLUSIONES\n\n"
            content += "El análisis revela información importante para la gestión del caso. "
            content += "Se recomienda revisión detallada de los hallazgos identificados.\n\n"
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating analysis content: {str(e)}")
            return f"Error al generar contenido del análisis: {str(e)}"
    
    def _generate_search_results_content(self, search_results: List[Dict[str, Any]], query: str, **kwargs) -> str:
        """Generate content for search results export"""
        try:
            content = f"# RESULTADOS DE BÚSQUEDA\n## Caso: {self.case_name}\n\n"
            
            content += f"**Consulta:** {query}\n"
            content += f"**Resultados encontrados:** {len(search_results)}\n"
            content += f"**Fecha:** {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n"
            
            content += "## DOCUMENTOS RELEVANTES\n\n"
            
            for i, result in enumerate(search_results, 1):
                doc_info = result.get("document", {})
                result_content = result.get("content", "")
                relevance = result.get("relevance_score", 0.0)
                
                content += f"### {i}. {doc_info.get('filename', 'Documento sin nombre')}\n\n"
                content += f"**Etapa:** {doc_info.get('stage', 'No especificada')}\n"
                if doc_info.get('sub_stage'):
                    content += f"**Sub-etapa:** {doc_info.get('sub_stage')}\n"
                content += f"**Relevancia:** {relevance:.2f}\n\n"
                
                if result_content:
                    preview = result_content[:300] + "..." if len(result_content) > 300 else result_content
                    content += f"**Contenido:** {preview}\n\n"
                
                content += "---\n\n"
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating search results content: {str(e)}")
            return f"Error al generar contenido de resultados: {str(e)}"

# Public export functions
def export_legal_document(content: str, case_name: str, export_format: str, 
                         filename: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    """
    Export legal document to specified format
    
    Args:
        content: Document content to export
        case_name: Name of the legal case
        export_format: Format to export to ("pdf", "word", "html", "json")
        filename: Optional filename
        **kwargs: Additional export options
        
    Returns:
        Dictionary with export results
    """
    try:
        exporter = DocumentExporter(case_name)
        
        if export_format.lower() == "pdf":
            return exporter.export_to_pdf(content, filename, **kwargs)
        elif export_format.lower() == "word":
            return exporter.export_to_word(content, filename, **kwargs)
        elif export_format.lower() == "html":
            return exporter.export_to_html(content, filename, **kwargs)
        elif export_format.lower() == "json":
            data = {"content": content, "metadata": kwargs}
            return exporter.export_to_json(data, filename, **kwargs)
        else:
            return {
                "success": False,
                "error": f"Unsupported export format: {export_format}",
                "supported_formats": ["pdf", "word", "html", "json"]
            }
            
    except Exception as e:
        logger.error(f"Error exporting legal document: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "export_format": export_format
        }

def batch_export_legal_document(content: str, case_name: str, export_formats: List[str], 
                               base_filename: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    """
    Export legal document to multiple formats
    
    Args:
        content: Document content to export
        case_name: Name of the legal case
        export_formats: List of formats to export to
        base_filename: Base filename for exports
        **kwargs: Additional export options
        
    Returns:
        Dictionary with batch export results
    """
    try:
        exporter = DocumentExporter(case_name)
        return exporter.batch_export(content, export_formats, base_filename, **kwargs)
        
    except Exception as e:
        logger.error(f"Error in batch export: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "export_formats": export_formats
        }

def export_case_summary_report(case_overview: Dict[str, Any], case_name: str, 
                             export_formats: List[str], **kwargs) -> Dict[str, Any]:
    """
    Export comprehensive case summary report
    
    Args:
        case_overview: Case overview data
        case_name: Name of the legal case
        export_formats: List of formats to export to
        **kwargs: Additional export options
        
    Returns:
        Dictionary with export results
    """
    try:
        exporter = CaseSummaryExporter(case_name)
        return exporter.export_case_summary(case_overview, export_formats, **kwargs)
        
    except Exception as e:
        logger.error(f"Error exporting case summary report: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name
        }

def export_legal_analysis_report(analysis_results: Dict[str, Any], case_name: str, 
                               analysis_type: str, export_formats: List[str], **kwargs) -> Dict[str, Any]:
    """
    Export legal analysis report
    
    Args:
        analysis_results: Analysis results data
        case_name: Name of the legal case
        analysis_type: Type of analysis performed
        export_formats: List of formats to export to
        **kwargs: Additional export options
        
    Returns:
        Dictionary with export results
    """
    try:
        exporter = CaseSummaryExporter(case_name)
        return exporter.export_legal_analysis(analysis_results, analysis_type, export_formats, **kwargs)
        
    except Exception as e:
        logger.error(f"Error exporting legal analysis report: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "case_name": case_name,
            "analysis_type": analysis_type
        }