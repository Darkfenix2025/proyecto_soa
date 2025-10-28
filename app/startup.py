"""
Application startup procedures for Legal Case Management System
Handles system initialization, AI service checks, and data directory setup
"""

import os
import sys
import logging
import time
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path

# Import configuration and modules
from .config import (
    validate_configuration,
    GOOGLE_API_KEY,
    OLLAMA_BASE_URL,
    AI_CONFIG,
    DATA_DIR,
    STORAGE_LEVELS,
    CHROMADB_CONFIG,
    get_ai_service_config
)

# Configure startup logging
startup_logger = logging.getLogger("startup")
startup_logger.setLevel(logging.INFO)

class StartupError(Exception):
    """Custom exception for startup-related errors"""
    pass

class SystemStartup:
    """Handles comprehensive system startup procedures"""
    
    def __init__(self):
        self.startup_time = datetime.now()
        self.initialization_log = []
        self.warnings = []
        self.errors = []
        self.ai_services_status = {}
        self.data_directories_status = {}
        self.modules_status = {}
        
    def execute_startup_sequence(self) -> Dict[str, Any]:
        """
        Execute complete startup sequence with comprehensive checks
        
        Returns:
            Dictionary with startup results and system status
        """
        startup_logger.info("Starting Legal Case Management System initialization")
        
        try:
            # Phase 1: Environment and Configuration Validation
            self._log_step("Phase 1: Environment and Configuration Validation")
            config_result = self._validate_environment_and_config()
            
            # Phase 2: Data Directory Initialization
            self._log_step("Phase 2: Data Directory Initialization")
            data_result = self._initialize_data_directories()
            
            # Phase 3: AI Services Availability Check
            self._log_step("Phase 3: AI Services Availability Check")
            ai_result = self._check_ai_services_availability()
            
            # Phase 4: Module Dependencies Validation
            self._log_step("Phase 4: Module Dependencies Validation")
            modules_result = self._validate_module_dependencies()
            
            # Phase 5: System Health Assessment
            self._log_step("Phase 5: System Health Assessment")
            health_result = self._assess_system_health()
            
            # Compile startup results
            startup_result = self._compile_startup_results(
                config_result, data_result, ai_result, modules_result, health_result
            )
            
            # Log completion
            total_time = (datetime.now() - self.startup_time).total_seconds()
            startup_logger.info(f"System initialization completed in {total_time:.2f} seconds")
            
            return startup_result
            
        except Exception as e:
            startup_logger.error(f"Critical error during startup: {str(e)}")
            return self._create_error_result(str(e))
    
    def _validate_environment_and_config(self) -> Dict[str, Any]:
        """Validate environment variables and configuration"""
        
        try:
            self._log_step("Validating environment variables")
            
            # Check Python version
            python_version = sys.version_info
            if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
                self.warnings.append(f"Python version {python_version.major}.{python_version.minor} may not be fully supported. Recommended: Python 3.8+")
            
            # Validate configuration
            config_status = validate_configuration()
            
            # Check critical environment variables
            env_checks = {
                "GOOGLE_API_KEY": GOOGLE_API_KEY is not None and len(GOOGLE_API_KEY.strip()) > 0,
                "OLLAMA_BASE_URL": OLLAMA_BASE_URL is not None,
                "DATA_DIR": DATA_DIR is not None
            }
            
            # Log environment status
            for env_var, status in env_checks.items():
                if status:
                    self._log_step(f"✅ {env_var}: Configured")
                else:
                    self._log_step(f"⚠️ {env_var}: Not configured or invalid")
                    if env_var == "GOOGLE_API_KEY":
                        self.warnings.append("Google API Key not configured - AI functionality will be limited")
            
            # Validate AI configuration
            primary_config = get_ai_service_config(use_fallback=False)
            fallback_config = get_ai_service_config(use_fallback=True)
            
            ai_config_valid = (
                primary_config.get("provider") == "gemini" and
                fallback_config.get("provider") == "ollama"
            )
            
            if not ai_config_valid:
                self.errors.append("AI configuration is invalid")
            
            # Check OCR availability
            try:
                from .ocr_processor import check_ocr_availability
                ocr_status = check_ocr_availability()
                
                if ocr_status["ocr_available"]:
                    self._log_step("✅ OCR: Available")
                else:
                    self._log_step("⚠️ OCR: Not available")
                    self.warnings.append("OCR not available - scanned documents may not be processed correctly")
                    
            except Exception as e:
                self._log_step(f"⚠️ OCR: Error checking - {str(e)}")
                self.warnings.append(f"OCR status check failed: {str(e)}")
            
            return {
                "success": len(self.errors) == 0,
                "config_status": config_status,
                "env_checks": env_checks,
                "ai_config_valid": ai_config_valid,
                "python_version": f"{python_version.major}.{python_version.minor}.{python_version.micro}"
            }
            
        except Exception as e:
            error_msg = f"Environment validation failed: {str(e)}"
            self.errors.append(error_msg)
            startup_logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    def _initialize_data_directories(self) -> Dict[str, Any]:
        """Initialize data directory structure"""
        
        try:
            self._log_step("Initializing data directory structure")
            
            # Create main data directory
            data_path = Path(DATA_DIR)
            data_path.mkdir(parents=True, exist_ok=True)
            self._log_step(f"✅ Main data directory: {DATA_DIR}")
            
            # Create ChromaDB directory
            chromadb_path = Path(CHROMADB_CONFIG["persist_directory"])
            chromadb_path.mkdir(parents=True, exist_ok=True)
            self._log_step(f"✅ ChromaDB directory: {CHROMADB_CONFIG['persist_directory']}")
            
            # Verify directory permissions
            directories_status = {}
            
            for directory in [DATA_DIR, CHROMADB_CONFIG["persist_directory"]]:
                dir_path = Path(directory)
                
                status = {
                    "exists": dir_path.exists(),
                    "readable": os.access(directory, os.R_OK) if dir_path.exists() else False,
                    "writable": os.access(directory, os.W_OK) if dir_path.exists() else False,
                    "size_mb": self._get_directory_size(directory) if dir_path.exists() else 0
                }
                
                directories_status[directory] = status
                
                if not status["writable"]:
                    self.warnings.append(f"Directory {directory} may not be writable")
            
            self.data_directories_status = directories_status
            
            return {
                "success": True,
                "directories_created": [DATA_DIR, CHROMADB_CONFIG["persist_directory"]],
                "directories_status": directories_status
            }
            
        except Exception as e:
            error_msg = f"Data directory initialization failed: {str(e)}"
            self.errors.append(error_msg)
            startup_logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    def _check_ai_services_availability(self) -> Dict[str, Any]:
        """Check availability of AI services (Gemini and Ollama)"""
        
        try:
            self._log_step("Checking AI services availability")
            
            ai_services = {}
            
            # Check Google Gemini API
            gemini_status = self._check_gemini_availability()
            ai_services["gemini"] = gemini_status
            
            # Check Ollama availability
            ollama_status = self._check_ollama_availability()
            ai_services["ollama"] = ollama_status
            
            # Determine overall AI availability
            primary_available = gemini_status.get("available", False)
            fallback_available = ollama_status.get("available", False)
            
            overall_status = {
                "primary_service": "gemini",
                "primary_available": primary_available,
                "fallback_service": "ollama", 
                "fallback_available": fallback_available,
                "any_service_available": primary_available or fallback_available,
                "recommended_service": "gemini" if primary_available else "ollama" if fallback_available else None
            }
            
            # Log AI service status
            if primary_available:
                self._log_step("✅ Google Gemini API: Available")
            else:
                self._log_step("⚠️ Google Gemini API: Not available")
                self.warnings.append("Google Gemini API not available - using fallback service")
            
            if fallback_available:
                self._log_step("✅ Ollama: Available")
            else:
                self._log_step("⚠️ Ollama: Not available")
                if not primary_available:
                    self.warnings.append("No AI services available - functionality will be severely limited")
            
            self.ai_services_status = ai_services
            
            return {
                "success": True,
                "services": ai_services,
                "overall_status": overall_status
            }
            
        except Exception as e:
            error_msg = f"AI services check failed: {str(e)}"
            self.errors.append(error_msg)
            startup_logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    def _check_gemini_availability(self) -> Dict[str, Any]:
        """Check Google Gemini API availability"""
        
        try:
            if not GOOGLE_API_KEY:
                return {
                    "available": False,
                    "reason": "API key not configured",
                    "configured": False
                }
            
            # Try to import and initialize Gemini
            try:
                import google.generativeai as genai
                
                # Configure with API key
                genai.configure(api_key=GOOGLE_API_KEY)
                
                # Try to list models (lightweight check)
                models = list(genai.list_models())
                
                return {
                    "available": True,
                    "configured": True,
                    "models_count": len(models),
                    "api_key_valid": True
                }
                
            except ImportError:
                return {
                    "available": False,
                    "reason": "Google AI library not installed",
                    "configured": True
                }
            except Exception as e:
                return {
                    "available": False,
                    "reason": f"API error: {str(e)}",
                    "configured": True,
                    "api_key_valid": False
                }
                
        except Exception as e:
            return {
                "available": False,
                "reason": f"Check failed: {str(e)}",
                "configured": False
            }
    
    def _check_ollama_availability(self) -> Dict[str, Any]:
        """Check Ollama service availability"""
        
        try:
            import requests
            
            # Try to connect to Ollama API
            try:
                response = requests.get(
                    f"{OLLAMA_BASE_URL}/api/tags",
                    timeout=5
                )
                
                if response.status_code == 200:
                    models_data = response.json()
                    models = models_data.get("models", [])
                    
                    # Check for required embedding model
                    embedding_model_available = any(
                        "nomic-embed-text" in model.get("name", "") 
                        for model in models
                    )
                    
                    return {
                        "available": True,
                        "url": OLLAMA_BASE_URL,
                        "models_count": len(models),
                        "embedding_model_available": embedding_model_available,
                        "models": [model.get("name", "") for model in models[:5]]  # First 5 models
                    }
                else:
                    return {
                        "available": False,
                        "reason": f"HTTP {response.status_code}",
                        "url": OLLAMA_BASE_URL
                    }
                    
            except requests.exceptions.ConnectionError:
                return {
                    "available": False,
                    "reason": "Connection refused - Ollama service not running",
                    "url": OLLAMA_BASE_URL
                }
            except requests.exceptions.Timeout:
                return {
                    "available": False,
                    "reason": "Connection timeout",
                    "url": OLLAMA_BASE_URL
                }
            except Exception as e:
                return {
                    "available": False,
                    "reason": f"Request failed: {str(e)}",
                    "url": OLLAMA_BASE_URL
                }
                
        except ImportError:
            return {
                "available": False,
                "reason": "Requests library not available",
                "url": OLLAMA_BASE_URL
            }
        except Exception as e:
            return {
                "available": False,
                "reason": f"Check failed: {str(e)}",
                "url": OLLAMA_BASE_URL
            }
    
    def _validate_module_dependencies(self) -> Dict[str, Any]:
        """Validate that all required modules can be imported"""
        
        try:
            self._log_step("Validating module dependencies")
            
            required_modules = [
                ("streamlit", "Streamlit web framework"),
                ("langchain", "LangChain framework"),
                ("langgraph", "LangGraph orchestration"),
                ("chromadb", "ChromaDB vector database"),
                ("PyMuPDF", "PDF processing (fitz)"),
                ("google.generativeai", "Google AI (optional)"),
                ("requests", "HTTP requests"),
                ("pathlib", "Path utilities"),
                ("typing", "Type hints"),
                ("datetime", "Date/time utilities"),
                ("json", "JSON processing"),
                ("os", "Operating system interface"),
                ("logging", "Logging utilities")
            ]
            
            modules_status = {}
            critical_missing = []
            optional_missing = []
            
            for module_name, description in required_modules:
                try:
                    if module_name == "PyMuPDF":
                        import fitz  # PyMuPDF imports as fitz
                        modules_status[module_name] = {
                            "available": True,
                            "description": description,
                            "version": getattr(fitz, "__version__", "unknown")
                        }
                    else:
                        module = __import__(module_name)
                        modules_status[module_name] = {
                            "available": True,
                            "description": description,
                            "version": getattr(module, "__version__", "unknown")
                        }
                    
                    self._log_step(f"✅ {module_name}: Available")
                    
                except ImportError:
                    modules_status[module_name] = {
                        "available": False,
                        "description": description,
                        "error": "Module not found"
                    }
                    
                    self._log_step(f"❌ {module_name}: Not available")
                    
                    # Categorize missing modules
                    if module_name in ["google.generativeai"]:
                        optional_missing.append(module_name)
                        self.warnings.append(f"Optional module {module_name} not available: {description}")
                    else:
                        critical_missing.append(module_name)
                        self.errors.append(f"Critical module {module_name} not available: {description}")
                
                except Exception as e:
                    modules_status[module_name] = {
                        "available": False,
                        "description": description,
                        "error": str(e)
                    }
                    
                    self._log_step(f"⚠️ {module_name}: Error - {str(e)}")
                    self.warnings.append(f"Module {module_name} has issues: {str(e)}")
            
            self.modules_status = modules_status
            
            return {
                "success": len(critical_missing) == 0,
                "modules_status": modules_status,
                "critical_missing": critical_missing,
                "optional_missing": optional_missing,
                "total_modules": len(required_modules),
                "available_modules": len([m for m in modules_status.values() if m["available"]])
            }
            
        except Exception as e:
            error_msg = f"Module validation failed: {str(e)}"
            self.errors.append(error_msg)
            startup_logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    def _assess_system_health(self) -> Dict[str, Any]:
        """Assess overall system health and readiness"""
        
        try:
            self._log_step("Assessing system health")
            
            # Calculate health scores
            config_score = 1.0 if len(self.errors) == 0 else 0.5 if len(self.warnings) == 0 else 0.0
            
            ai_score = 1.0 if self.ai_services_status.get("gemini", {}).get("available", False) else \
                      0.7 if self.ai_services_status.get("ollama", {}).get("available", False) else 0.0
            
            data_score = 1.0 if all(
                status.get("writable", False) 
                for status in self.data_directories_status.values()
            ) else 0.5
            
            modules_score = len([m for m in self.modules_status.values() if m["available"]]) / len(self.modules_status) if self.modules_status else 0.0
            
            # Overall health score (weighted average)
            overall_score = (
                config_score * 0.3 +
                ai_score * 0.3 +
                data_score * 0.2 +
                modules_score * 0.2
            )
            
            # Determine health status
            if overall_score >= 0.9:
                health_status = "excellent"
            elif overall_score >= 0.7:
                health_status = "good"
            elif overall_score >= 0.5:
                health_status = "fair"
            elif overall_score >= 0.3:
                health_status = "poor"
            else:
                health_status = "critical"
            
            # System readiness assessment
            ready_for_production = (
                len(self.errors) == 0 and
                overall_score >= 0.7 and
                (self.ai_services_status.get("gemini", {}).get("available", False) or
                 self.ai_services_status.get("ollama", {}).get("available", False))
            )
            
            # Generate recommendations
            recommendations = self._generate_health_recommendations(overall_score)
            
            return {
                "success": True,
                "overall_score": overall_score,
                "health_status": health_status,
                "ready_for_production": ready_for_production,
                "component_scores": {
                    "configuration": config_score,
                    "ai_services": ai_score,
                    "data_directories": data_score,
                    "modules": modules_score
                },
                "recommendations": recommendations
            }
            
        except Exception as e:
            error_msg = f"Health assessment failed: {str(e)}"
            self.errors.append(error_msg)
            startup_logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    def _generate_health_recommendations(self, overall_score: float) -> List[str]:
        """Generate health improvement recommendations"""
        
        recommendations = []
        
        try:
            # Configuration recommendations
            if not GOOGLE_API_KEY:
                recommendations.append("Configure Google API Key for full AI functionality")
            
            # AI services recommendations
            if not self.ai_services_status.get("gemini", {}).get("available", False):
                if not self.ai_services_status.get("ollama", {}).get("available", False):
                    recommendations.append("Install and configure at least one AI service (Gemini or Ollama)")
                else:
                    recommendations.append("Consider configuring Google Gemini API for enhanced AI capabilities")
            
            # Data directory recommendations
            for directory, status in self.data_directories_status.items():
                if not status.get("writable", False):
                    recommendations.append(f"Ensure write permissions for directory: {directory}")
            
            # Module recommendations
            critical_missing = [
                name for name, status in self.modules_status.items() 
                if not status["available"] and name not in ["google.generativeai"]
            ]
            
            if critical_missing:
                recommendations.append(f"Install missing critical modules: {', '.join(critical_missing)}")
            
            # Performance recommendations
            if overall_score < 0.7:
                recommendations.append("System health is below optimal - review configuration and dependencies")
            
            # General recommendations
            if len(self.warnings) > 5:
                recommendations.append("Multiple warnings detected - review system configuration")
            
            if not recommendations:
                recommendations.append("System is healthy and ready for operation")
            
        except Exception as e:
            startup_logger.error(f"Error generating recommendations: {str(e)}")
            recommendations.append("Unable to generate specific recommendations due to analysis error")
        
        return recommendations
    
    def _compile_startup_results(self, config_result: Dict, data_result: Dict, 
                                ai_result: Dict, modules_result: Dict, 
                                health_result: Dict) -> Dict[str, Any]:
        """Compile comprehensive startup results"""
        
        total_time = (datetime.now() - self.startup_time).total_seconds()
        
        return {
            "startup_successful": len(self.errors) == 0,
            "startup_time_seconds": total_time,
            "timestamp": self.startup_time.isoformat(),
            "phases": {
                "configuration": config_result,
                "data_directories": data_result,
                "ai_services": ai_result,
                "modules": modules_result,
                "health_assessment": health_result
            },
            "summary": {
                "errors_count": len(self.errors),
                "warnings_count": len(self.warnings),
                "errors": self.errors,
                "warnings": self.warnings,
                "initialization_log": self.initialization_log,
                "overall_health": health_result.get("health_status", "unknown"),
                "ready_for_production": health_result.get("ready_for_production", False)
            },
            "system_status": {
                "ai_services": self.ai_services_status,
                "data_directories": self.data_directories_status,
                "modules": self.modules_status
            },
            "recommendations": health_result.get("recommendations", [])
        }
    
    def _create_error_result(self, error_message: str) -> Dict[str, Any]:
        """Create error result for failed startup"""
        
        total_time = (datetime.now() - self.startup_time).total_seconds()
        
        return {
            "startup_successful": False,
            "startup_time_seconds": total_time,
            "timestamp": self.startup_time.isoformat(),
            "critical_error": error_message,
            "summary": {
                "errors_count": len(self.errors) + 1,
                "warnings_count": len(self.warnings),
                "errors": self.errors + [error_message],
                "warnings": self.warnings,
                "initialization_log": self.initialization_log
            },
            "recommendations": [
                "Review system configuration",
                "Check error logs for details",
                "Ensure all dependencies are installed",
                "Verify environment variables"
            ]
        }
    
    def _log_step(self, message: str):
        """Log initialization step"""
        
        timestamp = datetime.now().isoformat()
        log_entry = f"[{timestamp}] {message}"
        
        self.initialization_log.append(log_entry)
        startup_logger.info(message)
    
    def _get_directory_size(self, directory: str) -> float:
        """Get directory size in MB"""
        
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(directory):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.exists(filepath):
                        total_size += os.path.getsize(filepath)
            
            return total_size / (1024 * 1024)  # Convert to MB
            
        except Exception:
            return 0.0

# Convenience functions for easy integration

def initialize_system() -> Dict[str, Any]:
    """
    Initialize the Legal Case Management System
    
    Returns:
        Dictionary with initialization results
    """
    startup = SystemStartup()
    return startup.execute_startup_sequence()

def quick_health_check() -> Dict[str, Any]:
    """
    Perform quick system health check
    
    Returns:
        Dictionary with health status
    """
    try:
        # Quick configuration check
        config_status = validate_configuration()
        
        # Quick AI services check
        ai_available = GOOGLE_API_KEY is not None
        
        # Quick data directory check
        data_available = os.path.exists(DATA_DIR)
        
        overall_healthy = (
            all(config_status.values()) and
            (ai_available or True) and  # AI is optional for basic functionality
            data_available
        )
        
        return {
            "healthy": overall_healthy,
            "configuration": all(config_status.values()),
            "ai_services": ai_available,
            "data_directories": data_available,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "healthy": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

def get_startup_recommendations() -> List[str]:
    """
    Get startup recommendations for system improvement
    
    Returns:
        List of recommendation strings
    """
    try:
        startup = SystemStartup()
        
        # Perform lightweight checks
        config_status = validate_configuration()
        
        recommendations = []
        
        if not config_status.get("google_api_key", False):
            recommendations.append("Configure Google API Key in environment variables")
        
        if not config_status.get("data_directory", False):
            recommendations.append("Ensure data directory is accessible and writable")
        
        if not os.path.exists(DATA_DIR):
            recommendations.append(f"Create data directory: {DATA_DIR}")
        
        if not recommendations:
            recommendations.append("System configuration appears to be complete")
        
        return recommendations
        
    except Exception as e:
        return [f"Unable to generate recommendations: {str(e)}"]

# Export main functions
__all__ = [
    "SystemStartup",
    "initialize_system", 
    "quick_health_check",
    "get_startup_recommendations",
    "StartupError"
]