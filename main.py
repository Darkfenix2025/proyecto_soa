"""
Main Streamlit application for Legal Case Management System
Provides comprehensive web interface for legal case management
"""

import streamlit as st
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add app directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

# Import startup procedures and modules with comprehensive error handling
try:
    from app.startup import initialize_system, quick_health_check
    from app.monitoring import get_monitoring_system
    from app.config import (
        validate_configuration, 
        LEGAL_STAGES, 
        DATA_DIR,
        STORAGE_LEVELS
    )
    from app.ingestion import (
        create_case,
        get_case_list,
        get_case_status,
        validate_document
    )
    from app.analysis_tools import (
        get_case_overview,
        validate_case_for_analysis
    )
    from app.agent import LegalCaseAgent
except ImportError as e:
    st.error("❌ **Error Crítico de Importación**")
    st.error(f"No se pudieron cargar los módulos del sistema: {str(e)}")
    
    with st.expander("🔧 Guía de Solución"):
        st.markdown("""
        **Posibles causas y soluciones:**
        
        1. **Módulos faltantes**: Verifique que todos los archivos estén en la carpeta `app/`
        2. **Dependencias**: Ejecute `pip install -r requirements.txt`
        3. **Estructura de directorios**: Asegúrese de que existe `app/__init__.py`
        4. **Permisos**: Verifique permisos de lectura en los archivos
        
        **Estructura esperada:**
        ```
        proyecto/
        ├── main.py
        ├── requirements.txt
        └── app/
            ├── __init__.py
            ├── config.py
            ├── ingestion.py
            ├── analysis_tools.py
            ├── reporting.py
            ├── agent.py
            └── startup.py
        ```
        """)
    
    st.stop()

# Page configuration
st.set_page_config(
    page_title="Sistema de Gestión de Casos Legales",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize system with comprehensive startup procedures
if 'system_initialized' not in st.session_state:
    st.session_state.system_initialized = False

if not st.session_state.system_initialized:
    with st.spinner("🚀 Inicializando sistema..."):
        # Execute comprehensive startup sequence
        startup_result = initialize_system()
        
        # Store startup results in session state
        st.session_state.startup_result = startup_result
        
        if startup_result["startup_successful"]:
            st.session_state.system_initialized = True
            
            # Initialize agent after successful startup
            try:
                st.session_state.agent = LegalCaseAgent()
                st.success(f"✅ Sistema inicializado correctamente en {startup_result['startup_time_seconds']:.2f} segundos")
                
                # Show startup summary if there are warnings
                if startup_result["summary"]["warnings_count"] > 0:
                    with st.expander("⚠️ Advertencias del Sistema"):
                        for warning in startup_result["summary"]["warnings"]:
                            st.warning(f"• {warning}")
                
            except Exception as e:
                st.error("❌ **Error al Inicializar el Agente Legal**")
                st.error(f"El sistema se inició pero falló la inicialización del agente: {str(e)}")
                st.stop()
        else:
            # Startup failed - show detailed error information
            st.error("❌ **Error Crítico en la Inicialización del Sistema**")
            st.error("El sistema no pudo inicializarse correctamente")
            
            with st.expander("🔧 Información Detallada de Diagnóstico", expanded=True):
                # Show errors
                if startup_result["summary"]["errors"]:
                    st.markdown("**Errores críticos:**")
                    for error in startup_result["summary"]["errors"]:
                        st.error(f"• {error}")
                
                # Show warnings
                if startup_result["summary"]["warnings"]:
                    st.markdown("**Advertencias:**")
                    for warning in startup_result["summary"]["warnings"]:
                        st.warning(f"• {warning}")
                
                # Show system status
                if "system_status" in startup_result:
                    st.markdown("**Estado de componentes:**")
                    
                    # AI Services status
                    ai_services = startup_result["system_status"].get("ai_services", {})
                    if ai_services:
                        st.markdown("*Servicios de IA:*")
                        for service, status in ai_services.items():
                            available = status.get("available", False)
                            icon = "✅" if available else "❌"
                            reason = status.get("reason", "")
                            st.text(f"  {icon} {service.title()}: {'Disponible' if available else f'No disponible ({reason})'}")
                    
                    # Data directories status
                    data_dirs = startup_result["system_status"].get("data_directories", {})
                    if data_dirs:
                        st.markdown("*Directorios de datos:*")
                        for directory, status in data_dirs.items():
                            writable = status.get("writable", False)
                            icon = "✅" if writable else "❌"
                            st.text(f"  {icon} {directory}: {'Escribible' if writable else 'No escribible'}")
                    
                    # Modules status
                    modules = startup_result["system_status"].get("modules", {})
                    if modules:
                        st.markdown("*Módulos:*")
                        available_count = len([m for m in modules.values() if m.get("available", False)])
                        total_count = len(modules)
                        st.text(f"  Disponibles: {available_count}/{total_count}")
                
                # Show recommendations
                if startup_result.get("recommendations"):
                    st.markdown("**Recomendaciones:**")
                    for rec in startup_result["recommendations"]:
                        st.info(f"💡 {rec}")
            
            # Provide recovery options
            st.markdown("### 🔄 Opciones de Recuperación")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("🔄 Reintentar Inicialización", help="Intentar inicializar el sistema nuevamente"):
                    st.session_state.system_initialized = False
                    if 'startup_result' in st.session_state:
                        del st.session_state.startup_result
                    st.rerun()
            
            with col2:
                if st.button("🏥 Verificación Rápida", help="Realizar verificación rápida del sistema"):
                    quick_check = quick_health_check()
                    if quick_check["healthy"]:
                        st.success("✅ Verificación rápida exitosa - intente reinicializar")
                    else:
                        st.error(f"❌ Problemas detectados: {quick_check.get('error', 'Estado no saludable')}")
            
            with col3:
                if st.button("📋 Ver Log Completo", help="Mostrar log completo de inicialización"):
                    if startup_result["summary"].get("initialization_log"):
                        st.text_area(
                            "Log de Inicialización",
                            value="\n".join(startup_result["summary"]["initialization_log"]),
                            height=200
                        )
            
            st.stop()

# Initialize error tracking
if 'error_log' not in st.session_state:
    st.session_state.error_log = []

if 'user_feedback' not in st.session_state:
    st.session_state.user_feedback = []

if 'selected_case' not in st.session_state:
    st.session_state.selected_case = None

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'processing_status' not in st.session_state:
    st.session_state.processing_status = {}

# Initialize monitoring system
if 'monitoring' not in st.session_state:
    st.session_state.monitoring = get_monitoring_system()

def main():
    """Main application function with comprehensive error handling"""
    
    try:
        # Application header
        st.title("⚖️ Sistema de Gestión de Casos Legales")
        
        # System health check and status display
        system_health = check_system_health()
        display_system_health_status(system_health)
        
        st.markdown("---")
        
        # Sidebar for navigation and case management
        with st.sidebar:
            st.header("📁 Gestión de Casos")
            
            # Case management interface
            case_management_section()
            
            st.markdown("---")
            
            # System status
            system_status_section()
            
            st.markdown("---")
            
            # Monitoring dashboard
            monitoring_dashboard_section()
            
            st.markdown("---")
            
            # Error reporting and feedback section
            error_feedback_section()
        
        # Main content area
        if st.session_state.selected_case:
            # Case-specific interface
            case_interface()
        else:
            # Welcome screen
            welcome_screen()
            
    except Exception as e:
        handle_critical_error("main_application", str(e))
        st.error("❌ **Error Crítico en la Aplicación**")
        st.error(f"Se produjo un error inesperado: {str(e)}")
        
        with st.expander("🔧 Información de Diagnóstico"):
            st.markdown("**Detalles del error:**")
            st.code(str(e))
            
            st.markdown("**Acciones recomendadas:**")
            st.markdown("1. Actualice la página (F5)")
            st.markdown("2. Verifique la configuración del sistema")
            st.markdown("3. Revise los logs de error")
            st.markdown("4. Contacte al administrador si el problema persiste")
            
            # Show recent errors
            if st.session_state.error_log:
                st.markdown("**Errores recientes:**")
                for error_entry in st.session_state.error_log[-3:]:
                    st.text(f"• {error_entry['timestamp']}: {error_entry['error']}")
        
        # Provide fallback options
        st.markdown("### 🔄 Opciones de Recuperación")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔄 Reiniciar Sesión", help="Limpiar estado y reiniciar"):
                clear_session_state()
                st.rerun()
        
        with col2:
            if st.button("🏠 Ir al Inicio", help="Volver a la pantalla principal"):
                st.session_state.selected_case = None
                st.rerun()
        
        with col3:
            if st.button("📊 Ver Estado", help="Mostrar información del sistema"):
                show_system_diagnostics()

def case_management_section():
    """Case management interface in sidebar"""
    
    # New case creation
    st.subheader("➕ Crear Nuevo Caso")
    
    with st.form("new_case_form"):
        new_case_name = st.text_input(
            "Nombre del Caso",
            placeholder="Ej: Caso Smith vs Jones 2024",
            help="Ingrese un nombre descriptivo para el nuevo caso legal"
        )
        
        create_case_btn = st.form_submit_button("Crear Caso", type="primary")
        
        if create_case_btn and new_case_name:
            create_new_case(new_case_name)
    
    st.markdown("---")
    
    # Existing cases selection
    st.subheader("📋 Casos Existentes")
    
    try:
        existing_cases = get_case_list()
        
        if existing_cases:
            # Case selection dropdown
            selected_case = st.selectbox(
                "Seleccionar Caso",
                options=[""] + existing_cases,
                index=0 if not st.session_state.selected_case else (
                    existing_cases.index(st.session_state.selected_case) + 1 
                    if st.session_state.selected_case in existing_cases else 0
                ),
                help="Seleccione un caso para trabajar con él"
            )
            
            if selected_case and selected_case != st.session_state.selected_case:
                st.session_state.selected_case = selected_case
                st.session_state.chat_history = []  # Clear chat history when switching cases
                st.rerun()
            
            # Display case statistics if case is selected
            if st.session_state.selected_case:
                display_case_statistics(st.session_state.selected_case)
        else:
            st.info("No hay casos creados. Cree un nuevo caso para comenzar.")
            
    except Exception as e:
        st.error(f"Error al cargar casos: {str(e)}")

def create_new_case(case_name: str):
    """Create a new legal case"""
    
    try:
        with st.spinner(f"Creando caso '{case_name}'..."):
            result = create_case(case_name)
            
            if result["success"]:
                st.success(f"✅ Caso '{case_name}' creado exitosamente")
                st.session_state.selected_case = case_name
                st.rerun()
            else:
                st.error(f"❌ Error al crear el caso: {result['error']}")
                
    except Exception as e:
        st.error(f"❌ Error inesperado: {str(e)}")

def display_case_statistics(case_name: str):
    """Display statistics for the selected case"""
    
    try:
        case_status = get_case_status(case_name)
        
        if case_status["exists"]:
            st.markdown("### 📊 Estadísticas del Caso")
            
            # Document counts by storage level
            doc_counts = case_status.get("document_counts", {})
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "Documentos",
                    doc_counts.get("raw", 0),
                    help="Documentos PDF originales"
                )
            
            with col2:
                st.metric(
                    "Resúmenes",
                    doc_counts.get("json", 0),
                    help="Resúmenes estructurados JSON"
                )
            
            with col3:
                st.metric(
                    "Vectores",
                    doc_counts.get("vectors", 0),
                    help="Fragmentos vectorizados"
                )
            
            # Three-level storage information
            st.markdown("#### 🗂️ Información de Almacenamiento")
            
            storage_paths = case_status.get("storage_paths", {})
            for level in STORAGE_LEVELS:
                if level in storage_paths:
                    path = storage_paths[level]
                    count = doc_counts.get(level, 0)
                    
                    level_names = {
                        "raw": "Nivel 1 - Documentos Originales",
                        "json": "Nivel 2 - Resúmenes Estructurados", 
                        "vectors": "Nivel 3 - Base de Datos Vectorial"
                    }
                    
                    st.text(f"{level_names.get(level, level)}: {count} elementos")
            
            # Case metadata
            case_info = case_status.get("case_info", {})
            if case_info:
                created_date = case_info.get("created_date", "")
                if created_date:
                    try:
                        date_obj = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                        formatted_date = date_obj.strftime("%d/%m/%Y %H:%M")
                        st.text(f"Creado: {formatted_date}")
                    except:
                        st.text(f"Creado: {created_date}")
        else:
            st.error(f"Error: {case_status.get('error', 'Caso no válido')}")
            
    except Exception as e:
        st.error(f"Error al obtener estadísticas: {str(e)}")

def system_status_section():
    """Display system status information"""
    
    st.subheader("🔧 Estado del Sistema")
    
    try:
        config_status = validate_configuration()
        
        # Configuration status indicators
        status_items = [
            ("Google API Key", config_status.get("google_api_key", False)),
            ("Directorio de Datos", config_status.get("data_directory", False)),
            ("Configuración Legal", config_status.get("legal_stages", False)),
            ("Configuración IA", config_status.get("ai_config", False))
        ]
        
        for item_name, status in status_items:
            if status:
                st.success(f"✅ {item_name}")
            else:
                st.error(f"❌ {item_name}")
        
        # Data directory info
        if os.path.exists(DATA_DIR):
            st.text(f"📁 Datos: {DATA_DIR}")
        else:
            st.warning("⚠️ Directorio de datos no encontrado")
            
    except Exception as e:
        st.error(f"Error al verificar estado: {str(e)}")

def monitoring_dashboard_section():
    """Display monitoring dashboard in sidebar"""
    
    st.subheader("📊 Monitoreo del Sistema")
    
    try:
        monitoring = st.session_state.monitoring
        
        # Get comprehensive status
        status = monitoring.get_comprehensive_status()
        
        # Performance metrics
        performance = status.get("performance", {})
        if performance:
            st.markdown("**Rendimiento:**")
            
            # Success rate
            success_rate = performance.get("success_rate", 0.0)
            if success_rate >= 0.9:
                st.success(f"✅ Éxito: {success_rate:.1%}")
            elif success_rate >= 0.7:
                st.warning(f"⚠️ Éxito: {success_rate:.1%}")
            else:
                st.error(f"❌ Éxito: {success_rate:.1%}")
            
            # Response time
            avg_response = performance.get("average_response_time", 0.0)
            st.text(f"⏱️ Respuesta: {avg_response:.2f}s")
            
            # Memory usage
            memory_mb = performance.get("current_memory_mb", 0.0)
            st.text(f"💾 Memoria: {memory_mb:.1f} MB")
        
        # AI Services status
        ai_services = status.get("ai_services", {})
        if ai_services:
            st.markdown("**Servicios IA:**")
            
            for service, service_stats in ai_services.items():
                if not service_stats.get("no_data", False):
                    available = service_stats.get("availability", False)
                    calls = service_stats.get("total_calls", 0)
                    
                    if available:
                        st.success(f"✅ {service.title()}: {calls} llamadas")
                    else:
                        st.error(f"❌ {service.title()}: No disponible")
        
        # System health
        system_health = status.get("system_health", {})
        health_status = system_health.get("status", "unknown")
        
        if health_status == "healthy":
            st.success("🟢 Sistema Saludable")
        elif health_status == "warning":
            st.warning("🟡 Sistema con Advertencias")
        elif health_status == "critical":
            st.error("🔴 Sistema Crítico")
        else:
            st.info("⚪ Estado Desconocido")
        
        # Show detailed monitoring button
        if st.button("📈 Ver Detalles", help="Ver dashboard completo de monitoreo"):
            show_detailed_monitoring_dashboard()
            
    except Exception as e:
        st.error(f"Error en monitoreo: {str(e)}")

def show_detailed_monitoring_dashboard():
    """Show detailed monitoring dashboard"""
    
    st.markdown("### 📈 Dashboard Detallado de Monitoreo")
    
    try:
        monitoring = st.session_state.monitoring
        status = monitoring.get_comprehensive_status()
        
        # Create tabs for different monitoring aspects
        tab1, tab2, tab3, tab4 = st.tabs([
            "📊 Rendimiento", 
            "🤖 Servicios IA", 
            "🏥 Salud del Sistema",
            "📋 Operaciones"
        ])
        
        with tab1:
            # Performance monitoring
            performance = status.get("performance", {})
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric(
                    "Operaciones Totales",
                    performance.get("total_operations", 0)
                )
                
                st.metric(
                    "Tasa de Éxito",
                    f"{performance.get('success_rate', 0.0):.1%}"
                )
            
            with col2:
                st.metric(
                    "Tiempo Promedio",
                    f"{performance.get('average_response_time', 0.0):.2f}s"
                )
                
                st.metric(
                    "Operaciones/min",
                    f"{performance.get('operations_per_minute', 0.0):.1f}"
                )
            
            with col3:
                st.metric(
                    "Memoria Actual",
                    f"{performance.get('current_memory_mb', 0.0):.1f} MB"
                )
                
                st.metric(
                    "CPU Actual",
                    f"{performance.get('current_cpu_percent', 0.0):.1f}%"
                )
        
        with tab2:
            # AI Services monitoring
            ai_services = status.get("ai_services", {})
            token_usage = status.get("token_usage", {})
            
            if ai_services:
                for service, service_stats in ai_services.items():
                    if not service_stats.get("no_data", False):
                        st.markdown(f"#### {service.title()}")
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.text(f"Llamadas totales: {service_stats.get('total_calls', 0)}")
                            st.text(f"Llamadas exitosas: {service_stats.get('successful_calls', 0)}")
                            st.text(f"Llamadas fallidas: {service_stats.get('failed_calls', 0)}")
                        
                        with col2:
                            st.text(f"Tasa de éxito: {service_stats.get('success_rate', 0.0):.1%}")
                            st.text(f"Tiempo promedio: {service_stats.get('average_response_time', 0.0):.2f}s")
                            st.text(f"Tokens usados: {service_stats.get('total_tokens_used', 0)}")
            
            # Token usage summary
            if token_usage:
                st.markdown("#### Resumen de Uso de Tokens")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric(
                        "Tokens Totales",
                        token_usage.get("total_tokens_used", 0)
                    )
                
                with col2:
                    st.metric(
                        "Costo Estimado",
                        f"${token_usage.get('estimated_cost_usd', 0.0):.4f}"
                    )
        
        with tab3:
            # System health monitoring
            system_health = status.get("system_health", {})
            
            if system_health.get("status") != "no_data":
                current_metrics = system_health.get("current_metrics", {})
                averages = system_health.get("averages", {})
                
                st.markdown("#### Métricas Actuales")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    cpu_percent = current_metrics.get("cpu_percent", 0.0)
                    st.metric("CPU", f"{cpu_percent:.1f}%")
                    
                    if cpu_percent > 80:
                        st.error("⚠️ CPU alta")
                    elif cpu_percent > 60:
                        st.warning("⚠️ CPU moderada")
                
                with col2:
                    memory_percent = current_metrics.get("memory_percent", 0.0)
                    st.metric("Memoria", f"{memory_percent:.1f}%")
                    
                    if memory_percent > 85:
                        st.error("⚠️ Memoria alta")
                    elif memory_percent > 70:
                        st.warning("⚠️ Memoria moderada")
                
                with col3:
                    disk_percent = current_metrics.get("disk_usage_percent", 0.0)
                    st.metric("Disco", f"{disk_percent:.1f}%")
                    
                    if disk_percent > 90:
                        st.error("⚠️ Disco lleno")
                    elif disk_percent > 80:
                        st.warning("⚠️ Disco alto")
                
                # AI Services availability
                ai_services_available = current_metrics.get("ai_services_available", {})
                if ai_services_available:
                    st.markdown("#### Disponibilidad de Servicios IA")
                    
                    for service, available in ai_services_available.items():
                        if available:
                            st.success(f"✅ {service.title()}: Disponible")
                        else:
                            st.error(f"❌ {service.title()}: No disponible")
                
                # Data directory status
                data_accessible = current_metrics.get("data_directory_accessible", False)
                if data_accessible:
                    st.success("✅ Directorio de datos: Accesible")
                else:
                    st.error("❌ Directorio de datos: No accesible")
        
        with tab4:
            # Operation statistics
            operation_stats = status.get("operation_statistics", {})
            
            if operation_stats:
                st.markdown("#### Estadísticas por Operación")
                
                for operation, stats in operation_stats.items():
                    with st.expander(f"📊 {operation}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.text(f"Llamadas totales: {stats.get('total_calls', 0)}")
                            st.text(f"Tiempo promedio: {stats.get('average_duration', 0.0):.2f}s")
                            st.text(f"Tiempo mínimo: {stats.get('min_duration', 0.0):.2f}s")
                        
                        with col2:
                            st.text(f"Tiempo máximo: {stats.get('max_duration', 0.0):.2f}s")
                            st.text(f"Tiempo total: {stats.get('total_duration', 0.0):.2f}s")
            else:
                st.info("No hay estadísticas de operaciones disponibles")
    
    except Exception as e:
        st.error(f"Error mostrando dashboard detallado: {str(e)}")
        logger.error(f"Error in detailed monitoring dashboard: {str(e)}")

def welcome_screen():
    """Display welcome screen when no case is selected"""
    
    st.markdown("""
    ## 👋 Bienvenido al Sistema de Gestión de Casos Legales
    
    Este sistema le permite:
    
    ### 📁 Gestión de Casos
    - Crear y organizar casos legales
    - Estructura de almacenamiento de tres niveles
    - Seguimiento de documentos y estadísticas
    
    ### 📄 Procesamiento de Documentos
    - Carga de documentos PDF por etapas procesales
    - Extracción automática de texto
    - Generación de embeddings vectoriales
    - Almacenamiento inteligente multinivel
    
    ### 🔍 Análisis Conversacional
    - Búsquedas semánticas avanzadas
    - Análisis por etapas procesales
    - Comparaciones entre etapas
    - Detección de contradicciones
    
    ### 📊 Reportes y Exportación
    - Respuestas profesionales formateadas
    - Citaciones automáticas
    - Exportación en múltiples formatos
    
    ---
    
    **Para comenzar:**
    1. Cree un nuevo caso en la barra lateral
    2. O seleccione un caso existente
    3. Comience a cargar documentos y realizar consultas
    """)
    
    # System capabilities overview
    st.markdown("### 🚀 Capacidades del Sistema")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **Tecnologías Integradas:**
        - 🤖 Google Gemini AI
        - 🦙 Ollama (respaldo local)
        - 🔍 ChromaDB vectorial
        - 📊 LangGraph orquestación
        - 🌐 Streamlit interfaz web
        """)
    
    with col2:
        st.markdown("""
        **Etapas Legales Soportadas:**
        - ⚖️ Traba de Litis
        - 🛡️ Medidas Cautelares  
        - 🔍 Prueba
        - 📝 Alegatos
        - ⚖️ Sentencia
        - 📈 Apelación
        - ⚖️ Ejecución de Sentencia
        """)

def case_interface():
    """Main interface when a case is selected"""
    
    case_name = st.session_state.selected_case
    
    # Case header
    st.header(f"📁 Caso: {case_name}")
    
    # Create tabs for different functionalities
    tab1, tab2, tab3, tab4 = st.tabs([
        "📄 Cargar Documentos", 
        "🔍 Consultas Avanzadas", 
        "💬 Chat Conversacional",
        "📊 Información del Caso"
    ])
    
    with tab1:
        document_upload_interface()
    
    with tab2:
        advanced_query_interface()
    
    with tab3:
        conversational_chat_interface()
    
    with tab4:
        case_information_interface()

def document_upload_interface():
    """Document upload interface with PDF validation and hierarchical stage selection"""
    
    st.markdown("### 📄 Carga de Documentos")
    
    case_name = st.session_state.selected_case
    
    # Document upload form
    with st.form("document_upload_form", clear_on_submit=True):
        st.markdown("#### Seleccionar Documento")
        
        # PDF file uploader
        uploaded_file = st.file_uploader(
            "Cargar Documento PDF",
            type=['pdf'],
            help="Seleccione un archivo PDF para cargar al caso",
            accept_multiple_files=False
        )
        
        # Hierarchical legal stage selection
        st.markdown("#### Clasificación Procesal")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Main stage selection
            selected_stage = st.selectbox(
                "Etapa Procesal Principal",
                options=list(LEGAL_STAGES.keys()),
                help="Seleccione la etapa procesal principal del documento"
            )
        
        with col2:
            # Sub-stage selection (conditional)
            sub_stages = LEGAL_STAGES.get(selected_stage, [])
            selected_sub_stage = None
            
            if sub_stages:
                selected_sub_stage = st.selectbox(
                    "Sub-etapa Específica",
                    options=[""] + sub_stages,
                    help=f"Seleccione la sub-etapa específica para {selected_stage}"
                )
                if selected_sub_stage == "":
                    selected_sub_stage = None
            else:
                st.info("Esta etapa no tiene sub-etapas específicas")
        
        # Additional metadata
        st.markdown("#### Información Adicional (Opcional)")
        
        document_notes = st.text_area(
            "Notas del Documento",
            placeholder="Agregue cualquier nota o descripción adicional sobre este documento...",
            help="Información adicional que puede ser útil para el análisis"
        )
        
        # Upload button
        upload_btn = st.form_submit_button(
            "📤 Cargar Documento", 
            type="primary",
            use_container_width=True
        )
        
        # Process upload
        if upload_btn and uploaded_file is not None:
            process_document_upload(
                uploaded_file, 
                case_name, 
                selected_stage, 
                selected_sub_stage,
                document_notes
            )
    
    # Display upload history and status
    display_upload_status()

def process_document_upload(uploaded_file, case_name: str, stage: str, 
                          sub_stage: Optional[str], notes: str):
    """Process the uploaded document with real-time progress"""
    
    try:
        # Create temporary file
        import tempfile
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_file_path = tmp_file.name
        
        # Validate file before processing
        st.markdown("#### 🔍 Validación del Documento")
        
        with st.spinner("Validando documento..."):
            from app.ingestion import validate_document
            validation_result = validate_document(tmp_file_path, stage, sub_stage)
        
        if not validation_result["overall_valid"]:
            st.error("❌ Validación fallida:")
            for error in validation_result["errors"]:
                st.error(f"• {error}")
            
            # Clean up temp file
            os.unlink(tmp_file_path)
            return
        
        st.success("✅ Documento válido")
        
        # Show file information
        file_size_mb = len(uploaded_file.getvalue()) / (1024 * 1024)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Archivo", uploaded_file.name)
        with col2:
            st.metric("Tamaño", f"{file_size_mb:.2f} MB")
        with col3:
            st.metric("Etapa", f"{stage}" + (f" - {sub_stage}" if sub_stage else ""))
        
        # Process document with real-time progress
        st.markdown("#### ⚙️ Procesamiento del Documento")
        
        # Create progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Step 1: Document ingestion
        status_text.text("🔄 Iniciando procesamiento...")
        progress_bar.progress(10)
        
        try:
            # Use the agent to process document ingestion
            agent = st.session_state.agent
            
            status_text.text("📄 Procesando documento con IA...")
            progress_bar.progress(30)
            
            # Process document ingestion
            ingestion_result = agent.process_document_ingestion(
                case_name, tmp_file_path, stage, sub_stage
            )
            
            progress_bar.progress(70)
            status_text.text("✅ Procesamiento completado")
            
            # Display results
            if ingestion_result["success"]:
                progress_bar.progress(100)
                status_text.text("🎉 ¡Documento cargado exitosamente!")
                
                st.success("✅ Documento procesado y almacenado correctamente")
                
                # Show processing details
                with st.expander("📊 Detalles del Procesamiento"):
                    st.markdown("**Resultado del procesamiento:**")
                    st.text(ingestion_result.get("final_response", "Procesamiento completado"))
                    
                    # Processing metadata
                    metadata = ingestion_result.get("processing_metadata", {})
                    if metadata:
                        st.markdown("**Metadatos del procesamiento:**")
                        for step, step_data in metadata.items():
                            if isinstance(step_data, dict):
                                st.text(f"• {step.title()}: {step_data.get('timestamp', 'N/A')}")
                    
                    # Ingestion results
                    ing_results = ingestion_result.get("ingestion_results", {})
                    if ing_results and ing_results.get("success"):
                        summary = ing_results.get("summary", {})
                        if summary:
                            st.markdown("**Estadísticas de procesamiento:**")
                            st.text(f"• Fragmentos creados: {summary.get('chunks_created', 0)}")
                            st.text(f"• Embeddings generados: {summary.get('embeddings_generated', 0)}")
                            st.text(f"• Vectores almacenados: {summary.get('vectors_stored', 0)}")
                            st.text(f"• Servicio de IA: {summary.get('ai_service_used', 'N/A')}")
                
                # Update processing status in session state
                if 'upload_history' not in st.session_state:
                    st.session_state.upload_history = []
                
                st.session_state.upload_history.append({
                    "filename": uploaded_file.name,
                    "case_name": case_name,
                    "stage": stage,
                    "sub_stage": sub_stage,
                    "upload_time": datetime.now().isoformat(),
                    "status": "success",
                    "file_size_mb": file_size_mb,
                    "notes": notes
                })
                
                # Auto-refresh case statistics
                st.rerun()
                
            else:
                progress_bar.progress(100)
                status_text.text("❌ Error en el procesamiento")
                
                st.error("❌ Error al procesar el documento:")
                
                errors = ingestion_result.get("errors", [])
                for error in errors:
                    st.error(f"• {error}")
                
                # Show final response if available
                final_response = ingestion_result.get("final_response", "")
                if final_response:
                    st.text(final_response)
                
                # Update processing status with error
                if 'upload_history' not in st.session_state:
                    st.session_state.upload_history = []
                
                st.session_state.upload_history.append({
                    "filename": uploaded_file.name,
                    "case_name": case_name,
                    "stage": stage,
                    "sub_stage": sub_stage,
                    "upload_time": datetime.now().isoformat(),
                    "status": "error",
                    "file_size_mb": file_size_mb,
                    "notes": notes,
                    "errors": errors
                })
        
        except Exception as e:
            progress_bar.progress(100)
            status_text.text("❌ Error crítico")
            st.error(f"❌ Error crítico durante el procesamiento: {str(e)}")
            logger.error(f"Critical error in document processing: {str(e)}")
        
        finally:
            # Clean up temporary file
            try:
                os.unlink(tmp_file_path)
            except:
                pass
    
    except Exception as e:
        st.error(f"❌ Error al procesar la carga: {str(e)}")
        logger.error(f"Error in document upload processing: {str(e)}")

def display_upload_status():
    """Display upload history and current processing status"""
    
    st.markdown("---")
    st.markdown("### 📋 Historial de Cargas")
    
    if 'upload_history' in st.session_state and st.session_state.upload_history:
        # Filter history for current case
        case_name = st.session_state.selected_case
        case_uploads = [
            upload for upload in st.session_state.upload_history 
            if upload.get("case_name") == case_name
        ]
        
        if case_uploads:
            # Sort by upload time (most recent first)
            case_uploads.sort(key=lambda x: x.get("upload_time", ""), reverse=True)
            
            for i, upload in enumerate(case_uploads):
                with st.expander(
                    f"{'✅' if upload['status'] == 'success' else '❌'} "
                    f"{upload['filename']} - {upload['stage']}"
                    f"{' - ' + upload['sub_stage'] if upload.get('sub_stage') else ''}"
                ):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.text(f"Archivo: {upload['filename']}")
                        st.text(f"Etapa: {upload['stage']}")
                        if upload.get('sub_stage'):
                            st.text(f"Sub-etapa: {upload['sub_stage']}")
                        st.text(f"Tamaño: {upload['file_size_mb']:.2f} MB")
                    
                    with col2:
                        upload_time = upload.get('upload_time', '')
                        if upload_time:
                            try:
                                date_obj = datetime.fromisoformat(upload_time.replace('Z', '+00:00'))
                                formatted_time = date_obj.strftime("%d/%m/%Y %H:%M:%S")
                                st.text(f"Cargado: {formatted_time}")
                            except:
                                st.text(f"Cargado: {upload_time}")
                        
                        st.text(f"Estado: {'Exitoso' if upload['status'] == 'success' else 'Error'}")
                    
                    if upload.get('notes'):
                        st.markdown(f"**Notas:** {upload['notes']}")
                    
                    if upload['status'] == 'error' and upload.get('errors'):
                        st.markdown("**Errores:**")
                        for error in upload['errors']:
                            st.text(f"• {error}")
        else:
            st.info("No hay cargas registradas para este caso.")
    else:
        st.info("No hay historial de cargas disponible.")
    
    # Clear history button
    if st.button("🗑️ Limpiar Historial", help="Eliminar el historial de cargas (no afecta los documentos almacenados)"):
        if 'upload_history' in st.session_state:
            # Only clear history for current case
            case_name = st.session_state.selected_case
            st.session_state.upload_history = [
                upload for upload in st.session_state.upload_history 
                if upload.get("case_name") != case_name
            ]
            st.success("✅ Historial limpiado")
            st.rerun()

def advanced_query_interface():
    """Advanced query interface with query type selection and stage filtering"""
    
    st.markdown("### 🔍 Consultas Avanzadas")
    
    case_name = st.session_state.selected_case
    
    # Query configuration section
    st.markdown("#### ⚙️ Configuración de Consulta")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Query type selection
        query_type = st.selectbox(
            "Tipo de Consulta",
            options=[
                ("search", "🔍 Búsqueda Simple"),
                ("analysis", "📊 Análisis Detallado"),
                ("comparison", "⚖️ Análisis Comparativo")
            ],
            format_func=lambda x: x[1],
            help="Seleccione el tipo de análisis que desea realizar"
        )[0]
    
    with col2:
        # Search scope
        search_scope = st.selectbox(
            "Alcance de Búsqueda",
            options=[
                ("all", "🌐 Todo el Caso"),
                ("single_stage", "📋 Etapa Específica"),
                ("multiple_stages", "📚 Múltiples Etapas")
            ],
            format_func=lambda x: x[1],
            help="Defina el alcance de la búsqueda"
        )[0]
    
    # Stage filter selection (conditional)
    selected_stages = []
    
    if search_scope in ["single_stage", "multiple_stages"]:
        st.markdown("#### 📋 Filtros por Etapa Procesal")
        
        if search_scope == "single_stage":
            # Single stage selection
            col1, col2 = st.columns(2)
            
            with col1:
                main_stage = st.selectbox(
                    "Etapa Principal",
                    options=list(LEGAL_STAGES.keys()),
                    help="Seleccione la etapa procesal a analizar"
                )
                selected_stages.append(main_stage)
            
            with col2:
                # Sub-stage selection
                sub_stages = LEGAL_STAGES.get(main_stage, [])
                if sub_stages:
                    sub_stage = st.selectbox(
                        "Sub-etapa (Opcional)",
                        options=["Todas"] + sub_stages,
                        help=f"Seleccione una sub-etapa específica de {main_stage}"
                    )
                    if sub_stage != "Todas":
                        selected_stages.append(sub_stage)
                else:
                    st.info("Esta etapa no tiene sub-etapas específicas")
        
        elif search_scope == "multiple_stages":
            # Multiple stage selection
            if query_type == "comparison":
                st.info("💡 Para análisis comparativo, seleccione exactamente 2 etapas")
                max_stages = 2
            else:
                max_stages = len(LEGAL_STAGES)
            
            selected_main_stages = st.multiselect(
                "Etapas a Incluir",
                options=list(LEGAL_STAGES.keys()),
                help=f"Seleccione hasta {max_stages} etapas procesales",
                max_selections=max_stages
            )
            selected_stages.extend(selected_main_stages)
    
    # Query input section
    st.markdown("#### ❓ Consulta")
    
    # Query examples based on type
    if query_type == "search":
        example_queries = [
            "¿Qué evidencia se presentó en el caso?",
            "Buscar referencias a contratos",
            "¿Cuáles son los hechos principales?",
            "Encontrar menciones de testigos"
        ]
    elif query_type == "analysis":
        example_queries = [
            "Analizar la solidez de los argumentos presentados",
            "¿Qué contradicciones existen en las declaraciones?",
            "Evaluar la calidad de la evidencia documental",
            "¿Cuáles son los puntos débiles del caso?"
        ]
    else:  # comparison
        example_queries = [
            "Comparar las versiones entre demanda y contestación",
            "¿Hay contradicciones entre la prueba testimonial y documental?",
            "Analizar la evolución de los argumentos",
            "Comparar alegatos de ambas partes"
        ]
    
    # Query input with examples
    col1, col2 = st.columns([3, 1])
    
    with col1:
        user_query = st.text_area(
            "Su Consulta",
            placeholder="Escriba su pregunta o consulta legal aquí...",
            help="Formule su consulta de manera clara y específica",
            height=100
        )
    
    with col2:
        st.markdown("**Ejemplos:**")
        for example in example_queries[:3]:  # Show first 3 examples
            if st.button(f"💡 {example[:30]}...", key=f"example_{hash(example)}", help=example):
                st.session_state.example_query = example
                st.rerun()
    
    # Use example query if selected
    if 'example_query' in st.session_state:
        user_query = st.session_state.example_query
        del st.session_state.example_query
        st.rerun()
    
    # Advanced options
    with st.expander("🔧 Opciones Avanzadas"):
        col1, col2 = st.columns(2)
        
        with col1:
            max_results = st.slider(
                "Máximo de Resultados",
                min_value=5,
                max_value=50,
                value=10,
                help="Número máximo de documentos a retornar"
            )
            
            confidence_threshold = st.slider(
                "Umbral de Confianza",
                min_value=0.0,
                max_value=1.0,
                value=0.3,
                step=0.1,
                help="Umbral mínimo de relevancia para incluir resultados"
            )
        
        with col2:
            include_metadata = st.checkbox(
                "Incluir Metadatos Detallados",
                value=True,
                help="Incluir información técnica sobre el procesamiento"
            )
            
            format_style = st.selectbox(
                "Estilo de Respuesta",
                options=[
                    ("professional", "🎓 Profesional"),
                    ("conversational", "💬 Conversacional"),
                    ("technical", "🔬 Técnico")
                ],
                format_func=lambda x: x[1],
                help="Estilo de formateo para la respuesta"
            )[0]
    
    # Execute query button
    st.markdown("---")
    
    execute_btn = st.button(
        f"🚀 Ejecutar {['Búsqueda', 'Análisis', 'Comparación'][['search', 'analysis', 'comparison'].index(query_type)]}",
        type="primary",
        use_container_width=True,
        disabled=not user_query.strip()
    )
    
    # Process query
    if execute_btn and user_query.strip():
        execute_advanced_query(
            user_query.strip(),
            query_type,
            selected_stages,
            max_results,
            confidence_threshold,
            include_metadata,
            format_style
        )
    
    # Display query templates
    display_query_templates()

def execute_advanced_query(query: str, query_type: str, stage_filters: List[str],
                         max_results: int, confidence_threshold: float,
                         include_metadata: bool, format_style: str):
    """Execute the advanced query with the specified parameters"""
    
    case_name = st.session_state.selected_case
    
    st.markdown("---")
    st.markdown("### 📊 Resultados de la Consulta")
    
    # Validation for comparison queries
    if query_type == "comparison" and len(stage_filters) != 2:
        st.error("❌ El análisis comparativo requiere exactamente 2 etapas procesales")
        return
    
    try:
        # Create progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Execute query using the agent
        agent = st.session_state.agent
        
        status_text.text("🔄 Procesando consulta...")
        progress_bar.progress(20)
        
        # Prepare stage filters (limit to first 2 for comparison)
        if query_type == "comparison":
            stage_filters = stage_filters[:2]
        
        status_text.text("🔍 Analizando documentos...")
        progress_bar.progress(50)
        
        # Execute query
        query_result = agent.process_legal_query(
            case_name=case_name,
            query=query,
            query_type=query_type,
            stage_filters=stage_filters if stage_filters else None
        )
        
        progress_bar.progress(80)
        status_text.text("📝 Formateando respuesta...")
        
        progress_bar.progress(100)
        status_text.text("✅ Consulta completada")
        
        # Display results
        if query_result["success"]:
            st.success("✅ Consulta ejecutada exitosamente")
            
            # Main response
            final_response = query_result.get("final_response", "")
            if final_response:
                st.markdown("#### 📋 Respuesta")
                st.markdown(final_response)
            
            # Detailed results if requested
            if include_metadata:
                with st.expander("🔍 Información Detallada del Procesamiento"):
                    
                    # Processing metadata
                    processing_metadata = query_result.get("processing_metadata", {})
                    if processing_metadata:
                        st.markdown("**Metadatos del procesamiento:**")
                        
                        for step, step_data in processing_metadata.items():
                            if isinstance(step_data, dict):
                                st.markdown(f"**{step.title()}:**")
                                for key, value in step_data.items():
                                    if key != "timestamp":
                                        st.text(f"• {key}: {value}")
                    
                    # Analysis results
                    analysis_results = query_result.get("analysis_results", {})
                    if analysis_results:
                        st.markdown("**Resultados del análisis:**")
                        
                        if analysis_results.get("results"):
                            st.text(f"• Documentos encontrados: {len(analysis_results['results'])}")
                            
                            # Show search levels used
                            search_levels = analysis_results.get("search_levels_used", [])
                            if search_levels:
                                st.text(f"• Niveles de búsqueda utilizados: {', '.join(search_levels)}")
                        
                        # Search metadata
                        search_metadata = analysis_results.get("search_metadata", {})
                        if search_metadata:
                            for search_type, metadata in search_metadata.items():
                                if isinstance(metadata, dict):
                                    st.text(f"• {search_type}: {metadata.get('results_count', 0)} resultados")
                    
                    # Formatted response details
                    formatted_response = query_result.get("formatted_response", {})
                    if formatted_response:
                        st.markdown("**Detalles del formateo:**")
                        st.text(f"• Tipo de formato: {formatted_response.get('format_type', 'N/A')}")
                        
                        response_metadata = formatted_response.get("metadata", {})
                        if response_metadata:
                            st.text(f"• Fuentes consultadas: {response_metadata.get('sources_count', 0)}")
                            st.text(f"• Nivel de confianza: {response_metadata.get('confidence_level', 'N/A')}")
            
            # Save query to history
            save_query_to_history(query, query_type, stage_filters, query_result)
            
        else:
            st.error("❌ Error al ejecutar la consulta:")
            
            errors = query_result.get("errors", [])
            for error in errors:
                st.error(f"• {error}")
            
            # Show final response even if there were errors
            final_response = query_result.get("final_response", "")
            if final_response:
                st.markdown("#### ⚠️ Información Disponible")
                st.markdown(final_response)
    
    except Exception as e:
        progress_bar.progress(100)
        status_text.text("❌ Error en la consulta")
        st.error(f"❌ Error inesperado al ejecutar la consulta: {str(e)}")
        logger.error(f"Error in advanced query execution: {str(e)}")

def save_query_to_history(query: str, query_type: str, stage_filters: List[str], result: Dict[str, Any]):
    """Save query to session history"""
    
    if 'query_history' not in st.session_state:
        st.session_state.query_history = []
    
    case_name = st.session_state.selected_case
    
    query_record = {
        "query": query,
        "query_type": query_type,
        "case_name": case_name,
        "stage_filters": stage_filters,
        "timestamp": datetime.now().isoformat(),
        "success": result["success"],
        "response_preview": result.get("final_response", "")[:200] + "..." if result.get("final_response") else ""
    }
    
    st.session_state.query_history.insert(0, query_record)  # Add to beginning
    
    # Keep only last 20 queries
    if len(st.session_state.query_history) > 20:
        st.session_state.query_history = st.session_state.query_history[:20]

def display_query_templates():
    """Display query templates and examples"""
    
    st.markdown("---")
    st.markdown("### 📚 Plantillas de Consulta")
    
    # Query templates organized by category
    templates = {
        "🔍 Búsquedas Básicas": [
            "¿Qué documentos mencionan [término específico]?",
            "Buscar todas las referencias a [persona/entidad]",
            "¿Cuáles son los hechos principales del caso?",
            "Encontrar evidencia relacionada con [tema específico]"
        ],
        "📊 Análisis Detallado": [
            "Analizar la solidez de los argumentos de la parte actora",
            "¿Qué contradicciones existen en las declaraciones testimoniales?",
            "Evaluar la calidad y relevancia de la prueba documental",
            "¿Cuáles son las fortalezas y debilidades del caso?"
        ],
        "⚖️ Análisis Comparativo": [
            "Comparar las versiones de los hechos entre demanda y contestación",
            "¿Hay contradicciones entre la prueba testimonial y la documental?",
            "Analizar la evolución de los argumentos a lo largo del proceso",
            "Comparar los alegatos de ambas partes"
        ],
        "🎯 Consultas Específicas por Etapa": [
            "¿Qué se alega en la demanda inicial?",
            "¿Cuáles son las defensas planteadas en la contestación?",
            "¿Qué evidencia se presentó durante el período probatorio?",
            "¿Cuáles son las conclusiones de la sentencia?"
        ]
    }
    
    # Display templates in expandable sections
    for category, template_list in templates.items():
        with st.expander(category):
            for template in template_list:
                col1, col2 = st.columns([4, 1])
                
                with col1:
                    st.text(template)
                
                with col2:
                    if st.button("📋", key=f"copy_{hash(template)}", help="Copiar plantilla"):
                        st.session_state.template_query = template
                        st.success("✅ Plantilla copiada")
    
    # Query history
    if 'query_history' in st.session_state and st.session_state.query_history:
        st.markdown("### 📜 Historial de Consultas")
        
        # Filter history for current case
        case_name = st.session_state.selected_case
        case_queries = [
            q for q in st.session_state.query_history 
            if q.get("case_name") == case_name
        ]
        
        if case_queries:
            for i, query_record in enumerate(case_queries[:5]):  # Show last 5 queries
                with st.expander(
                    f"{'✅' if query_record['success'] else '❌'} "
                    f"{query_record['query'][:50]}..." if len(query_record['query']) > 50 
                    else query_record['query']
                ):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.text(f"Tipo: {query_record['query_type']}")
                        if query_record.get('stage_filters'):
                            st.text(f"Etapas: {', '.join(query_record['stage_filters'])}")
                    
                    with col2:
                        timestamp = query_record.get('timestamp', '')
                        if timestamp:
                            try:
                                date_obj = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                                formatted_time = date_obj.strftime("%d/%m/%Y %H:%M")
                                st.text(f"Fecha: {formatted_time}")
                            except:
                                st.text(f"Fecha: {timestamp}")
                    
                    if query_record.get('response_preview'):
                        st.markdown(f"**Vista previa:** {query_record['response_preview']}")
                    
                    # Repeat query button
                    if st.button(f"🔄 Repetir Consulta", key=f"repeat_{i}"):
                        st.session_state.repeat_query = query_record
                        st.rerun()
        else:
            st.info("No hay consultas registradas para este caso.")
    
    # Handle template/repeat query
    if 'template_query' in st.session_state:
        st.info(f"💡 Plantilla copiada: {st.session_state.template_query}")
        del st.session_state.template_query
    
    if 'repeat_query' in st.session_state:
        st.info(f"🔄 Repitiendo consulta: {st.session_state.repeat_query['query']}")
        del st.session_state.repeat_query

def conversational_chat_interface():
    """Conversational chat interface with session persistence and real-time responses"""
    
    st.markdown("### 💬 Chat Conversacional")
    
    case_name = st.session_state.selected_case
    
    # Initialize chat history for this case if not exists
    chat_key = f"chat_history_{case_name}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = []
        # Add welcome message
        st.session_state[chat_key].append({
            "role": "assistant",
            "content": f"¡Hola! Soy tu asistente legal para el caso **{case_name}**. Puedes hacerme preguntas sobre los documentos del caso, solicitar análisis específicos, o pedirme que compare información entre diferentes etapas procesales.\n\n¿En qué puedo ayudarte hoy?",
            "timestamp": datetime.now().isoformat(),
            "modules_used": ["system"],
            "confidence": "high"
        })
    
    # Chat interface layout
    col1, col2 = st.columns([3, 1])
    
    with col2:
        # Chat controls and information
        st.markdown("#### 🎛️ Controles del Chat")
        
        # Clear chat button
        if st.button("🗑️ Limpiar Chat", help="Eliminar todo el historial de conversación"):
            st.session_state[chat_key] = []
            st.rerun()
        
        # Export chat button
        if st.button("📤 Exportar Chat", help="Descargar el historial de conversación"):
            export_chat_history(case_name)
        
        # Chat statistics
        st.markdown("#### 📊 Estadísticas")
        chat_history = st.session_state[chat_key]
        user_messages = [msg for msg in chat_history if msg["role"] == "user"]
        assistant_messages = [msg for msg in chat_history if msg["role"] == "assistant"]
        
        st.metric("Mensajes del Usuario", len(user_messages))
        st.metric("Respuestas del Asistente", len(assistant_messages))
        
        # AI service status
        st.markdown("#### 🤖 Estado de Servicios IA")
        display_ai_service_status()
        
        # Quick actions
        st.markdown("#### ⚡ Acciones Rápidas")
        
        quick_actions = [
            ("📋 Resumen del caso", "Dame un resumen general de este caso legal"),
            ("📄 Listar documentos", "¿Qué documentos están disponibles en este caso?"),
            ("🔍 Buscar evidencia", "¿Qué evidencia principal se ha presentado?"),
            ("⚖️ Analizar argumentos", "Analiza los argumentos principales de ambas partes")
        ]
        
        for action_name, action_query in quick_actions:
            if st.button(action_name, key=f"quick_{hash(action_query)}", use_container_width=True):
                # Add user message and process
                add_user_message(case_name, action_query)
                process_chat_message(case_name, action_query)
                st.rerun()
    
    with col1:
        # Chat history display
        st.markdown("#### 💬 Conversación")
        
        # Create chat container
        chat_container = st.container()
        
        with chat_container:
            display_chat_history(case_name)
        
        # Chat input
        st.markdown("---")
        
        # Message input form
        with st.form("chat_input_form", clear_on_submit=True):
            col_input, col_send = st.columns([4, 1])
            
            with col_input:
                user_input = st.text_area(
                    "Escribe tu mensaje:",
                    placeholder="Pregunta sobre el caso, solicita análisis, o pide comparaciones...",
                    height=80,
                    label_visibility="collapsed"
                )
            
            with col_send:
                send_button = st.form_submit_button(
                    "📤 Enviar",
                    type="primary",
                    use_container_width=True
                )
            
            # Advanced options
            with st.expander("🔧 Opciones Avanzadas"):
                col_opt1, col_opt2 = st.columns(2)
                
                with col_opt1:
                    response_style = st.selectbox(
                        "Estilo de Respuesta",
                        options=[
                            ("conversational", "💬 Conversacional"),
                            ("professional", "🎓 Profesional"),
                            ("technical", "🔬 Técnico")
                        ],
                        format_func=lambda x: x[1],
                        index=0
                    )[0]
                    
                    include_sources = st.checkbox(
                        "Incluir Fuentes",
                        value=True,
                        help="Mostrar qué documentos se consultaron"
                    )
                
                with col_opt2:
                    max_context = st.slider(
                        "Contexto Máximo",
                        min_value=3,
                        max_value=15,
                        value=8,
                        help="Número de documentos a considerar"
                    )
                    
                    confidence_level = st.selectbox(
                        "Nivel de Confianza",
                        options=["low", "medium", "high"],
                        index=1,
                        format_func=lambda x: {"low": "🟡 Bajo", "medium": "🟠 Medio", "high": "🟢 Alto"}[x]
                    )
        
        # Process message
        if send_button and user_input.strip():
            add_user_message(case_name, user_input.strip())
            process_chat_message(
                case_name, 
                user_input.strip(),
                response_style=response_style,
                include_sources=include_sources,
                max_context=max_context,
                confidence_level=confidence_level
            )
            st.rerun()

def display_chat_history(case_name: str):
    """Display the chat history with proper formatting"""
    
    chat_key = f"chat_history_{case_name}"
    chat_history = st.session_state.get(chat_key, [])
    
    if not chat_history:
        st.info("No hay mensajes en la conversación. ¡Comienza haciendo una pregunta!")
        return
    
    # Display messages in reverse order (newest first) but render in correct order
    for i, message in enumerate(chat_history):
        role = message["role"]
        content = message["content"]
        timestamp = message.get("timestamp", "")
        modules_used = message.get("modules_used", [])
        confidence = message.get("confidence", "medium")
        
        # Format timestamp
        formatted_time = ""
        if timestamp:
            try:
                date_obj = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                formatted_time = date_obj.strftime("%H:%M")
            except:
                formatted_time = timestamp
        
        if role == "user":
            # User message
            st.markdown(
                f"""
                <div style="display: flex; justify-content: flex-end; margin: 10px 0;">
                    <div style="background-color: #0066cc; color: white; padding: 10px 15px; 
                                border-radius: 15px 15px 5px 15px; max-width: 70%; 
                                box-shadow: 0 2px 5px rgba(0,0,0,0.1);">
                        <div style="font-size: 14px; margin-bottom: 5px;">
                            <strong>👤 Tú</strong>
                            <span style="float: right; font-size: 12px; opacity: 0.8;">{formatted_time}</span>
                        </div>
                        <div>{content}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        
        else:
            # Assistant message
            confidence_colors = {
                "high": "#28a745",
                "medium": "#ffc107", 
                "low": "#dc3545"
            }
            confidence_color = confidence_colors.get(confidence, "#6c757d")
            
            st.markdown(
                f"""
                <div style="display: flex; justify-content: flex-start; margin: 10px 0;">
                    <div style="background-color: #f8f9fa; color: #333; padding: 10px 15px; 
                                border-radius: 15px 15px 15px 5px; max-width: 80%; 
                                box-shadow: 0 2px 5px rgba(0,0,0,0.1); border-left: 4px solid {confidence_color};">
                        <div style="font-size: 14px; margin-bottom: 5px;">
                            <strong>🤖 Asistente Legal</strong>
                            <span style="float: right; font-size: 12px; opacity: 0.6;">{formatted_time}</span>
                        </div>
                        <div style="margin-bottom: 8px;">{content}</div>
                """,
                unsafe_allow_html=True
            )
            
            # Show modules used and confidence
            if modules_used or confidence != "medium":
                info_parts = []
                
                if modules_used and modules_used != ["system"]:
                    modules_text = ", ".join(modules_used)
                    info_parts.append(f"📊 Módulos: {modules_text}")
                
                if confidence != "medium":
                    confidence_text = {"high": "🟢 Alta", "medium": "🟠 Media", "low": "🟡 Baja"}[confidence]
                    info_parts.append(f"Confianza: {confidence_text}")
                
                if info_parts:
                    st.markdown(
                        f"""
                        <div style="font-size: 12px; color: #6c757d; margin-top: 5px; 
                                    padding-top: 5px; border-top: 1px solid #dee2e6;">
                            {" | ".join(info_parts)}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
            
            st.markdown("</div></div>", unsafe_allow_html=True)

def add_user_message(case_name: str, message: str):
    """Add user message to chat history"""
    
    chat_key = f"chat_history_{case_name}"
    
    if chat_key not in st.session_state:
        st.session_state[chat_key] = []
    
    st.session_state[chat_key].append({
        "role": "user",
        "content": message,
        "timestamp": datetime.now().isoformat()
    })

def process_chat_message(case_name: str, message: str, **options):
    """Process user message and generate assistant response"""
    
    chat_key = f"chat_history_{case_name}"
    
    try:
        # Show processing indicator
        with st.spinner("🤖 Procesando tu consulta..."):
            
            # Determine query type based on message content
            query_type = determine_query_type(message)
            
            # Use the agent to process the query
            agent = st.session_state.agent
            
            # Process the legal query
            result = agent.process_legal_query(
                case_name=case_name,
                query=message,
                query_type=query_type,
                stage_filters=None  # Let the system determine automatically
            )
            
            # Determine modules used
            modules_used = []
            if result.get("analysis_results"):
                modules_used.append("analysis")
            if result.get("formatted_response"):
                modules_used.append("reporting")
            if not modules_used:
                modules_used = ["agent"]
            
            # Determine confidence level
            confidence = determine_response_confidence(result)
            
            # Get response content
            response_content = result.get("final_response", "")
            
            if not response_content:
                if result.get("success"):
                    response_content = "He procesado tu consulta, pero no pude generar una respuesta específica. ¿Podrías reformular tu pregunta?"
                else:
                    errors = result.get("errors", [])
                    response_content = f"Lo siento, encontré algunos problemas al procesar tu consulta:\n\n"
                    for error in errors:
                        response_content += f"• {error}\n"
                    response_content += "\n¿Podrías intentar con una pregunta diferente?"
            
            # Add assistant response to chat
            st.session_state[chat_key].append({
                "role": "assistant",
                "content": response_content,
                "timestamp": datetime.now().isoformat(),
                "modules_used": modules_used,
                "confidence": confidence,
                "query_type": query_type,
                "success": result.get("success", False)
            })
    
    except Exception as e:
        logger.error(f"Error processing chat message: {str(e)}")
        
        # Add error response
        st.session_state[chat_key].append({
            "role": "assistant",
            "content": f"Lo siento, ocurrió un error inesperado al procesar tu consulta: {str(e)}\n\nPor favor, intenta nuevamente con una pregunta diferente.",
            "timestamp": datetime.now().isoformat(),
            "modules_used": ["error_handler"],
            "confidence": "low",
            "success": False
        })

def determine_query_type(message: str) -> str:
    """Determine the appropriate query type based on message content"""
    
    message_lower = message.lower()
    
    # Keywords for different query types
    comparison_keywords = [
        "comparar", "diferencia", "contradicción", "vs", "versus", 
        "entre", "ambas partes", "discrepancia", "conflicto"
    ]
    
    analysis_keywords = [
        "analizar", "análisis", "evaluar", "evaluación", "solidez",
        "fortaleza", "debilidad", "calidad", "relevancia", "importancia"
    ]
    
    # Check for comparison indicators
    if any(keyword in message_lower for keyword in comparison_keywords):
        return "comparison"
    
    # Check for analysis indicators
    if any(keyword in message_lower for keyword in analysis_keywords):
        return "analysis"
    
    # Default to search
    return "search"

def determine_response_confidence(result: Dict[str, Any]) -> str:
    """Determine confidence level based on query results"""
    
    if not result.get("success"):
        return "low"
    
    analysis_results = result.get("analysis_results", {})
    
    if analysis_results:
        results_count = len(analysis_results.get("results", []))
        
        if results_count >= 5:
            return "high"
        elif results_count >= 2:
            return "medium"
        else:
            return "low"
    
    return "medium"

def display_ai_service_status():
    """Display current AI service status"""
    
    try:
        # Check configuration
        config_status = validate_configuration()
        
        # Google API status
        if config_status.get("google_api_key"):
            st.success("🟢 Gemini API")
        else:
            st.warning("🟡 Gemini API (No configurado)")
        
        # Ollama status (simplified check)
        st.info("🔵 Ollama (Respaldo)")
        
        # ChromaDB status
        st.success("🟢 ChromaDB")
        
    except Exception as e:
        st.error(f"❌ Error verificando servicios: {str(e)}")

def export_chat_history(case_name: str):
    """Export chat history to downloadable format"""
    
    chat_key = f"chat_history_{case_name}"
    chat_history = st.session_state.get(chat_key, [])
    
    if not chat_history:
        st.warning("No hay historial de chat para exportar")
        return
    
    try:
        # Create export content
        export_content = f"# Historial de Chat - Caso: {case_name}\n\n"
        export_content += f"Exportado el: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n"
        export_content += "---\n\n"
        
        for i, message in enumerate(chat_history, 1):
            role = "Usuario" if message["role"] == "user" else "Asistente Legal"
            timestamp = message.get("timestamp", "")
            
            if timestamp:
                try:
                    date_obj = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    formatted_time = date_obj.strftime("%d/%m/%Y %H:%M:%S")
                except:
                    formatted_time = timestamp
            else:
                formatted_time = "Sin fecha"
            
            export_content += f"## Mensaje {i} - {role}\n"
            export_content += f"**Fecha:** {formatted_time}\n\n"
            
            if message["role"] == "assistant":
                modules = message.get("modules_used", [])
                confidence = message.get("confidence", "medium")
                
                if modules and modules != ["system"]:
                    export_content += f"**Módulos utilizados:** {', '.join(modules)}\n"
                export_content += f"**Nivel de confianza:** {confidence}\n\n"
            
            export_content += f"{message['content']}\n\n"
            export_content += "---\n\n"
        
        # Offer download
        st.download_button(
            label="📥 Descargar Chat",
            data=export_content,
            file_name=f"chat_history_{case_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
            mime="text/markdown",
            help="Descargar el historial completo de la conversación"
        )
        
        st.success("✅ Historial preparado para descarga")
        
    except Exception as e:
        st.error(f"❌ Error al exportar historial: {str(e)}")
        logger.error(f"Error exporting chat history: {str(e)}")

def case_information_interface():
    """Case information interface"""
    
    case_name = st.session_state.selected_case
    
    st.markdown("### 📊 Información Detallada del Caso")
    
    try:
        # Get comprehensive case overview
        with st.spinner("Cargando información del caso..."):
            case_overview = get_case_overview(case_name)
        
        if "error" not in case_overview:
            # Case metadata
            metadata = case_overview.get("metadata", {})
            if metadata and "error" not in metadata:
                st.markdown("#### 📋 Metadatos del Caso")
                
                case_info = metadata.get("case_info", {})
                if case_info:
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.text(f"Nombre: {case_info.get('case_name', 'N/A')}")
                        st.text(f"Nombre sanitizado: {case_info.get('sanitized_name', 'N/A')}")
                    
                    with col2:
                        created_date = case_info.get('created_date', '')
                        if created_date:
                            try:
                                date_obj = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                                formatted_date = date_obj.strftime("%d/%m/%Y %H:%M")
                                st.text(f"Fecha de creación: {formatted_date}")
                            except:
                                st.text(f"Fecha de creación: {created_date}")
                        
                        doc_count = case_info.get('document_count', 0)
                        st.text(f"Documentos: {doc_count}")
            
            # Documents list
            documents = case_overview.get("documents", [])
            if documents:
                st.markdown("#### 📄 Documentos en el Caso")
                
                for i, doc in enumerate(documents, 1):
                    with st.expander(f"{i}. {doc.get('filename', 'Documento sin nombre')}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.text(f"Etapa: {doc.get('stage', 'No especificada')}")
                            if doc.get('sub_stage'):
                                st.text(f"Sub-etapa: {doc.get('sub_stage')}")
                            
                            file_size = doc.get('file_size', 0)
                            if file_size:
                                size_mb = file_size / (1024 * 1024)
                                st.text(f"Tamaño: {size_mb:.2f} MB")
                        
                        with col2:
                            creation_date = doc.get('creation_date', '')
                            if creation_date:
                                try:
                                    date_obj = datetime.fromisoformat(creation_date.replace('Z', '+00:00'))
                                    formatted_date = date_obj.strftime("%d/%m/%Y %H:%M")
                                    st.text(f"Creado: {formatted_date}")
                                except:
                                    st.text(f"Creado: {creation_date}")
                            
                            mod_date = doc.get('modification_date', '')
                            if mod_date:
                                try:
                                    date_obj = datetime.fromisoformat(mod_date.replace('Z', '+00:00'))
                                    formatted_date = date_obj.strftime("%d/%m/%Y %H:%M")
                                    st.text(f"Modificado: {formatted_date}")
                                except:
                                    st.text(f"Modificado: {mod_date}")
            else:
                st.info("No hay documentos en este caso.")
            
            # Vector status
            vector_status = case_overview.get("vector_status", {})
            if vector_status:
                st.markdown("#### 🔍 Estado de la Base de Datos Vectorial")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    available = vector_status.get("available", False)
                    st.metric("Disponible", "✅ Sí" if available else "❌ No")
                
                with col2:
                    collection_exists = vector_status.get("collection_exists", False)
                    st.metric("Colección", "✅ Existe" if collection_exists else "❌ No existe")
                
                with col3:
                    doc_count = vector_status.get("document_count", 0)
                    st.metric("Fragmentos", doc_count)
            
            # Analysis capabilities
            capabilities = case_overview.get("analysis_capabilities", {})
            if capabilities:
                st.markdown("#### 🚀 Capacidades de Análisis")
                
                cap_items = [
                    ("Búsqueda semántica", capabilities.get("semantic_search", False)),
                    ("Búsqueda en texto", capabilities.get("raw_text_search", False)),
                    ("Filtrado por etapas", capabilities.get("stage_filtering", False)),
                    ("Análisis entre etapas", capabilities.get("cross_stage_analysis", False)),
                    ("Generación de resúmenes", capabilities.get("json_summary_generation", False)),
                    ("Análisis con IA", capabilities.get("ai_enhanced_analysis", False))
                ]
                
                col1, col2 = st.columns(2)
                
                for i, (cap_name, available) in enumerate(cap_items):
                    target_col = col1 if i % 2 == 0 else col2
                    
                    with target_col:
                        if available:
                            st.success(f"✅ {cap_name}")
                        else:
                            st.error(f"❌ {cap_name}")
            
            # Stage summary
            stage_summary = case_overview.get("stage_summary", {})
            if stage_summary:
                st.markdown("#### ⚖️ Resumen por Etapas Procesales")
                
                for stage, stage_info in stage_summary.items():
                    if isinstance(stage_info, dict) and "error" not in stage_info:
                        doc_count = stage_info.get("document_count", 0)
                        if doc_count > 0:
                            with st.expander(f"{stage} ({doc_count} documentos)"):
                                sub_stages = stage_info.get("sub_stages", {})
                                if sub_stages:
                                    st.markdown("**Sub-etapas:**")
                                    for sub_stage, sub_count in sub_stages.items():
                                        st.text(f"• {sub_stage}: {sub_count} documentos")
                                else:
                                    st.text("Sin sub-etapas específicas")
        else:
            st.error(f"Error al cargar información del caso: {case_overview.get('error', 'Error desconocido')}")
            
    except Exception as e:
        st.error(f"Error inesperado al cargar información: {str(e)}")

# Error Handling and User Feedback Functions

def check_system_health() -> Dict[str, Any]:
    """Comprehensive system health check"""
    
    health_status = {
        "overall_status": "healthy",
        "components": {},
        "warnings": [],
        "errors": [],
        "timestamp": datetime.now().isoformat()
    }
    
    try:
        # Check configuration
        config_status = validate_configuration()
        health_status["components"]["configuration"] = {
            "status": "healthy" if all(config_status.values()) else "degraded",
            "details": config_status
        }
        
        if not all(config_status.values()):
            health_status["warnings"].append("Algunos componentes de configuración no están disponibles")
        
        # Check agent initialization
        try:
            agent_status = st.session_state.agent is not None
            health_status["components"]["agent"] = {
                "status": "healthy" if agent_status else "error",
                "details": {"initialized": agent_status}
            }
            
            if not agent_status:
                health_status["errors"].append("Agente legal no inicializado")
        except:
            health_status["components"]["agent"] = {
                "status": "error",
                "details": {"initialized": False}
            }
            health_status["errors"].append("Error verificando estado del agente")
        
        # Check data directory
        data_dir_exists = os.path.exists(DATA_DIR)
        health_status["components"]["data_directory"] = {
            "status": "healthy" if data_dir_exists else "error",
            "details": {"exists": data_dir_exists, "path": DATA_DIR}
        }
        
        if not data_dir_exists:
            health_status["errors"].append(f"Directorio de datos no encontrado: {DATA_DIR}")
        
        # Check cases availability
        try:
            cases = get_case_list()
            health_status["components"]["cases"] = {
                "status": "healthy",
                "details": {"count": len(cases), "cases": cases}
            }
        except Exception as e:
            health_status["components"]["cases"] = {
                "status": "error",
                "details": {"error": str(e)}
            }
            health_status["errors"].append(f"Error accediendo a casos: {str(e)}")
        
        # Determine overall status
        if health_status["errors"]:
            health_status["overall_status"] = "error"
        elif health_status["warnings"]:
            health_status["overall_status"] = "degraded"
        
    except Exception as e:
        health_status["overall_status"] = "error"
        health_status["errors"].append(f"Error en verificación de salud: {str(e)}")
    
    return health_status

def display_system_health_status(health_status: Dict[str, Any]):
    """Display system health status in the UI"""
    
    overall_status = health_status.get("overall_status", "unknown")
    
    # Status indicator in header
    if overall_status == "healthy":
        st.success("🟢 Sistema Operativo")
    elif overall_status == "degraded":
        st.warning("🟡 Sistema con Advertencias")
    else:
        st.error("🔴 Sistema con Errores")
    
    # Show critical errors prominently
    errors = health_status.get("errors", [])
    if errors:
        with st.expander("⚠️ Errores del Sistema", expanded=True):
            for error in errors:
                st.error(f"• {error}")
            
            st.markdown("**Acciones recomendadas:**")
            st.markdown("• Verifique la configuración")
            st.markdown("• Revise los permisos de archivos")
            st.markdown("• Contacte al administrador")
    
    # Show warnings if any
    warnings = health_status.get("warnings", [])
    if warnings:
        with st.expander("⚠️ Advertencias del Sistema"):
            for warning in warnings:
                st.warning(f"• {warning}")

def handle_critical_error(component: str, error_message: str):
    """Handle critical errors with logging and user notification"""
    
    try:
        # Log error
        error_entry = {
            "timestamp": datetime.now().isoformat(),
            "component": component,
            "error": error_message,
            "severity": "critical"
        }
        
        st.session_state.error_log.append(error_entry)
        
        # Keep only last 50 errors
        if len(st.session_state.error_log) > 50:
            st.session_state.error_log = st.session_state.error_log[-50:]
        
        # Log to system logger
        logger.error(f"Critical error in {component}: {error_message}")
        
    except Exception as e:
        # Fallback logging
        logger.error(f"Error in error handler: {str(e)}")

def handle_user_error(component: str, error_message: str, user_action: str = ""):
    """Handle user-facing errors with actionable guidance"""
    
    try:
        # Log error
        error_entry = {
            "timestamp": datetime.now().isoformat(),
            "component": component,
            "error": error_message,
            "user_action": user_action,
            "severity": "user"
        }
        
        st.session_state.error_log.append(error_entry)
        
        # Provide user-friendly error message
        st.error(f"❌ {error_message}")
        
        if user_action:
            st.info(f"💡 **Sugerencia:** {user_action}")
        
        # Log to system logger
        logger.warning(f"User error in {component}: {error_message}")
        
    except Exception as e:
        logger.error(f"Error in user error handler: {str(e)}")

def error_feedback_section():
    """Error reporting and user feedback section in sidebar"""
    
    st.subheader("🐛 Reportar Problemas")
    
    # Error reporting form
    with st.expander("📝 Reportar Error"):
        with st.form("error_report_form"):
            error_type = st.selectbox(
                "Tipo de Problema",
                options=[
                    "Error de funcionalidad",
                    "Error de interfaz",
                    "Problema de rendimiento",
                    "Sugerencia de mejora",
                    "Otro"
                ]
            )
            
            error_description = st.text_area(
                "Descripción del Problema",
                placeholder="Describa detalladamente el problema encontrado...",
                height=100
            )
            
            steps_to_reproduce = st.text_area(
                "Pasos para Reproducir (Opcional)",
                placeholder="1. Haga clic en...\n2. Seleccione...\n3. El error ocurre cuando...",
                height=80
            )
            
            submit_error = st.form_submit_button("📤 Enviar Reporte")
            
            if submit_error and error_description:
                save_user_feedback("error_report", {
                    "type": error_type,
                    "description": error_description,
                    "steps": steps_to_reproduce,
                    "case": st.session_state.selected_case
                })
                st.success("✅ Reporte enviado. ¡Gracias por su retroalimentación!")
    
    # User feedback form
    with st.expander("💬 Enviar Comentarios"):
        with st.form("feedback_form"):
            feedback_type = st.selectbox(
                "Tipo de Comentario",
                options=[
                    "Experiencia general",
                    "Funcionalidad específica",
                    "Sugerencia de mejora",
                    "Felicitación",
                    "Otro"
                ]
            )
            
            feedback_rating = st.slider(
                "Calificación General",
                min_value=1,
                max_value=5,
                value=3,
                help="1 = Muy malo, 5 = Excelente"
            )
            
            feedback_text = st.text_area(
                "Sus Comentarios",
                placeholder="Comparta su experiencia, sugerencias o comentarios...",
                height=100
            )
            
            submit_feedback = st.form_submit_button("📤 Enviar Comentarios")
            
            if submit_feedback and feedback_text:
                save_user_feedback("general_feedback", {
                    "type": feedback_type,
                    "rating": feedback_rating,
                    "text": feedback_text,
                    "case": st.session_state.selected_case
                })
                st.success("✅ Comentarios enviados. ¡Gracias por su retroalimentación!")
    
    # Show recent errors count
    error_count = len([e for e in st.session_state.error_log if e.get("severity") == "critical"])
    if error_count > 0:
        st.metric("Errores Recientes", error_count)
        
        if st.button("🔍 Ver Errores", help="Ver log de errores recientes"):
            show_error_log()

def save_user_feedback(feedback_type: str, feedback_data: Dict[str, Any]):
    """Save user feedback to session state"""
    
    try:
        feedback_entry = {
            "timestamp": datetime.now().isoformat(),
            "type": feedback_type,
            "data": feedback_data,
            "session_id": id(st.session_state)  # Simple session identifier
        }
        
        st.session_state.user_feedback.append(feedback_entry)
        
        # Keep only last 100 feedback entries
        if len(st.session_state.user_feedback) > 100:
            st.session_state.user_feedback = st.session_state.user_feedback[-100:]
        
        # Log feedback
        logger.info(f"User feedback received: {feedback_type}")
        
    except Exception as e:
        logger.error(f"Error saving user feedback: {str(e)}")

def show_error_log():
    """Display error log in a modal-like expander"""
    
    st.markdown("### 📋 Log de Errores Recientes")
    
    if not st.session_state.error_log:
        st.info("No hay errores registrados")
        return
    
    # Filter and sort errors
    recent_errors = sorted(
        st.session_state.error_log,
        key=lambda x: x.get("timestamp", ""),
        reverse=True
    )[:10]  # Show last 10 errors
    
    for i, error_entry in enumerate(recent_errors, 1):
        timestamp = error_entry.get("timestamp", "")
        component = error_entry.get("component", "unknown")
        error_msg = error_entry.get("error", "")
        severity = error_entry.get("severity", "unknown")
        
        # Format timestamp
        formatted_time = ""
        if timestamp:
            try:
                date_obj = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                formatted_time = date_obj.strftime("%d/%m/%Y %H:%M:%S")
            except:
                formatted_time = timestamp
        
        # Color code by severity
        if severity == "critical":
            st.error(f"🔴 **Error {i}** ({formatted_time})")
        else:
            st.warning(f"🟡 **Error {i}** ({formatted_time})")
        
        st.text(f"Componente: {component}")
        st.text(f"Mensaje: {error_msg}")
        
        if i < len(recent_errors):
            st.markdown("---")
    
    # Clear errors button
    if st.button("🗑️ Limpiar Log de Errores"):
        st.session_state.error_log = []
        st.success("✅ Log de errores limpiado")
        st.rerun()

def show_system_diagnostics():
    """Show comprehensive system diagnostics"""
    
    st.markdown("### 🔧 Diagnósticos del Sistema")
    
    # System health
    health_status = check_system_health()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 🏥 Estado de Salud")
        
        overall_status = health_status.get("overall_status", "unknown")
        status_colors = {
            "healthy": "🟢",
            "degraded": "🟡", 
            "error": "🔴",
            "unknown": "⚪"
        }
        
        st.markdown(f"{status_colors.get(overall_status, '⚪')} **Estado General:** {overall_status}")
        
        # Component status
        components = health_status.get("components", {})
        for comp_name, comp_data in components.items():
            comp_status = comp_data.get("status", "unknown")
            st.text(f"{status_colors.get(comp_status, '⚪')} {comp_name}: {comp_status}")
    
    with col2:
        st.markdown("#### 📊 Estadísticas de Sesión")
        
        # Session statistics
        st.text(f"Errores registrados: {len(st.session_state.error_log)}")
        st.text(f"Comentarios enviados: {len(st.session_state.user_feedback)}")
        
        # Case statistics
        if st.session_state.selected_case:
            st.text(f"Caso actual: {st.session_state.selected_case}")
            
            # Chat statistics
            chat_key = f"chat_history_{st.session_state.selected_case}"
            if chat_key in st.session_state:
                chat_count = len(st.session_state[chat_key])
                st.text(f"Mensajes de chat: {chat_count}")
        
        # Upload history
        if 'upload_history' in st.session_state:
            upload_count = len(st.session_state.upload_history)
            st.text(f"Documentos cargados: {upload_count}")
    
    # Environment information
    st.markdown("#### 🌐 Información del Entorno")
    
    env_info = {
        "Python Path": sys.path[0] if sys.path else "N/A",
        "Data Directory": DATA_DIR,
        "Storage Levels": ", ".join(STORAGE_LEVELS),
        "Legal Stages": len(LEGAL_STAGES)
    }
    
    for key, value in env_info.items():
        st.text(f"{key}: {value}")

def clear_session_state():
    """Clear session state for fresh start"""
    
    try:
        # Keep essential items
        agent = st.session_state.get('agent')
        
        # Clear all session state
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        
        # Restore essential items
        if agent:
            st.session_state.agent = agent
        
        # Reinitialize essential state
        st.session_state.error_log = []
        st.session_state.user_feedback = []
        st.session_state.selected_case = None
        st.session_state.chat_history = []
        st.session_state.processing_status = {}
        
        logger.info("Session state cleared and reinitialized")
        
    except Exception as e:
        logger.error(f"Error clearing session state: {str(e)}")

def provide_fallback_notifications():
    """Provide fallback notifications when services are degraded"""
    
    try:
        # Check AI service availability
        config_status = validate_configuration()
        
        if not config_status.get("google_api_key"):
            st.warning("""
            ⚠️ **Servicio de IA Degradado**
            
            Google Gemini API no está configurado. El sistema utilizará:
            - Ollama como servicio de respaldo (si está disponible)
            - Funcionalidades limitadas de análisis
            - Búsqueda básica en documentos
            
            Para funcionalidad completa, configure la API key de Google.
            """)
        
        # Check data directory
        if not os.path.exists(DATA_DIR):
            st.error("""
            ❌ **Directorio de Datos No Disponible**
            
            El directorio de datos no existe. Esto afectará:
            - Creación de nuevos casos
            - Carga de documentos
            - Acceso a casos existentes
            
            El sistema intentará crear el directorio automáticamente.
            """)
        
        # Check for recent errors
        recent_errors = [
            e for e in st.session_state.error_log 
            if e.get("severity") == "critical"
        ]
        
        if len(recent_errors) > 3:
            st.warning(f"""
            ⚠️ **Múltiples Errores Detectados**
            
            Se han registrado {len(recent_errors)} errores críticos recientes.
            Esto puede indicar problemas del sistema.
            
            Considere:
            - Reiniciar la sesión
            - Verificar la configuración
            - Contactar al administrador
            """)
    
    except Exception as e:
        logger.error(f"Error in fallback notifications: {str(e)}")

if __name__ == "__main__":
    main()