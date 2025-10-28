"""
Comprehensive logging and monitoring system for Legal Case Management System
Provides structured logging, performance monitoring, and error tracking
"""

import os
import json
import logging
import time
import psutil
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from pathlib import Path
from functools import wraps
from dataclasses import dataclass, asdict
import threading
from collections import defaultdict, deque

# Import configuration
from .config import DATA_DIR, AI_CONFIG

# Configure monitoring logger
monitoring_logger = logging.getLogger("monitoring")

@dataclass
class PerformanceMetric:
    """Data class for performance metrics"""
    timestamp: str
    operation: str
    duration_seconds: float
    success: bool
    memory_usage_mb: float
    cpu_percent: float
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class AIServiceMetric:
    """Data class for AI service usage metrics"""
    timestamp: str
    service: str  # "gemini" or "ollama"
    operation: str  # "embedding", "generation", "analysis"
    tokens_used: Optional[int] = None
    response_time_seconds: float = 0.0
    success: bool = True
    error_message: Optional[str] = None
    model_used: Optional[str] = None

@dataclass
class SystemHealthMetric:
    """Data class for system health metrics"""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    active_processes: int
    ai_services_available: Dict[str, bool]
    data_directory_accessible: bool
    error_count_last_hour: int

class StructuredLogger:
    """Structured logging system with multiple output formats"""
    
    def __init__(self, log_directory: str = None):
        self.log_directory = log_directory or os.path.join(DATA_DIR, "logs")
        self.setup_log_directory()
        self.setup_loggers()
        
    def setup_log_directory(self):
        """Create log directory structure"""
        try:
            Path(self.log_directory).mkdir(parents=True, exist_ok=True)
            
            # Create subdirectories for different log types
            for subdir in ["application", "performance", "ai_services", "errors", "system"]:
                Path(os.path.join(self.log_directory, subdir)).mkdir(exist_ok=True)
                
        except Exception as e:
            print(f"Warning: Could not create log directory: {e}")
    
    def setup_loggers(self):
        """Setup different loggers for different purposes"""
        
        # Application logger
        self.app_logger = self._create_logger(
            "application",
            os.path.join(self.log_directory, "application", "app.log"),
            logging.INFO
        )
        
        # Performance logger
        self.perf_logger = self._create_logger(
            "performance", 
            os.path.join(self.log_directory, "performance", "performance.log"),
            logging.INFO
        )
        
        # AI services logger
        self.ai_logger = self._create_logger(
            "ai_services",
            os.path.join(self.log_directory, "ai_services", "ai_usage.log"),
            logging.INFO
        )
        
        # Error logger
        self.error_logger = self._create_logger(
            "errors",
            os.path.join(self.log_directory, "errors", "errors.log"),
            logging.ERROR
        )
        
        # System logger
        self.system_logger = self._create_logger(
            "system",
            os.path.join(self.log_directory, "system", "system.log"),
            logging.INFO
        )
    
    def _create_logger(self, name: str, log_file: str, level: int) -> logging.Logger:
        """Create a configured logger"""
        
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        # Remove existing handlers to avoid duplicates
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
        
        # File handler with rotation
        try:
            from logging.handlers import RotatingFileHandler
            
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            )
            
            # JSON formatter for structured logging
            formatter = logging.Formatter(
                '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s", "module": "%(module)s", "function": "%(funcName)s", "line": %(lineno)d}'
            )
            
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
            
        except Exception as e:
            # Fallback to console logging
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
            logger.addHandler(console_handler)
            print(f"Warning: Could not setup file logging for {name}: {e}")
        
        return logger
    
    def log_application_event(self, event: str, details: Dict[str, Any] = None, level: str = "info"):
        """Log application events"""
        
        log_data = {
            "event": event,
            "details": details or {},
            "timestamp": datetime.now().isoformat()
        }
        
        message = json.dumps(log_data)
        
        if level.lower() == "error":
            self.app_logger.error(message)
        elif level.lower() == "warning":
            self.app_logger.warning(message)
        else:
            self.app_logger.info(message)
    
    def log_performance_metric(self, metric: PerformanceMetric):
        """Log performance metrics"""
        
        message = json.dumps(asdict(metric))
        self.perf_logger.info(message)
    
    def log_ai_service_usage(self, metric: AIServiceMetric):
        """Log AI service usage"""
        
        message = json.dumps(asdict(metric))
        self.ai_logger.info(message)
    
    def log_error(self, error: Exception, context: Dict[str, Any] = None):
        """Log errors with context"""
        
        error_data = {
            "error_type": type(error).__name__,
            "error_message": str(error),
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        }
        
        message = json.dumps(error_data)
        self.error_logger.error(message)
    
    def log_system_health(self, metric: SystemHealthMetric):
        """Log system health metrics"""
        
        message = json.dumps(asdict(metric))
        self.system_logger.info(message)

class PerformanceMonitor:
    """Performance monitoring system with metrics collection"""
    
    def __init__(self, logger: StructuredLogger):
        self.logger = logger
        self.metrics_buffer = deque(maxlen=1000)  # Keep last 1000 metrics
        self.operation_stats = defaultdict(list)
        self.start_time = datetime.now()
        
    def monitor_operation(self, operation_name: str):
        """Decorator to monitor operation performance"""
        
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                start_time = time.time()
                start_memory = self._get_memory_usage()
                start_cpu = self._get_cpu_percent()
                
                success = True
                error_message = None
                result = None
                
                try:
                    result = func(*args, **kwargs)
                    return result
                    
                except Exception as e:
                    success = False
                    error_message = str(e)
                    raise
                    
                finally:
                    end_time = time.time()
                    duration = end_time - start_time
                    end_memory = self._get_memory_usage()
                    end_cpu = self._get_cpu_percent()
                    
                    # Create performance metric
                    metric = PerformanceMetric(
                        timestamp=datetime.now().isoformat(),
                        operation=operation_name,
                        duration_seconds=duration,
                        success=success,
                        memory_usage_mb=end_memory,
                        cpu_percent=end_cpu,
                        error_message=error_message,
                        metadata={
                            "function_name": func.__name__,
                            "args_count": len(args),
                            "kwargs_count": len(kwargs),
                            "memory_delta_mb": end_memory - start_memory,
                            "cpu_delta_percent": end_cpu - start_cpu
                        }
                    )
                    
                    # Store and log metric
                    self.metrics_buffer.append(metric)
                    self.operation_stats[operation_name].append(duration)
                    self.logger.log_performance_metric(metric)
            
            return wrapper
        return decorator
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB"""
        try:
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024
        except:
            return 0.0
    
    def _get_cpu_percent(self) -> float:
        """Get current CPU usage percentage"""
        try:
            return psutil.cpu_percent(interval=0.1)
        except:
            return 0.0
    
    def get_operation_statistics(self, operation_name: str = None) -> Dict[str, Any]:
        """Get performance statistics for operations"""
        
        if operation_name:
            durations = self.operation_stats.get(operation_name, [])
            if not durations:
                return {"operation": operation_name, "no_data": True}
            
            return {
                "operation": operation_name,
                "total_calls": len(durations),
                "average_duration": sum(durations) / len(durations),
                "min_duration": min(durations),
                "max_duration": max(durations),
                "total_duration": sum(durations)
            }
        else:
            # Return statistics for all operations
            stats = {}
            for op_name, durations in self.operation_stats.items():
                if durations:
                    stats[op_name] = {
                        "total_calls": len(durations),
                        "average_duration": sum(durations) / len(durations),
                        "min_duration": min(durations),
                        "max_duration": max(durations),
                        "total_duration": sum(durations)
                    }
            
            return stats
    
    def get_recent_metrics(self, count: int = 50) -> List[Dict[str, Any]]:
        """Get recent performance metrics"""
        
        recent_metrics = list(self.metrics_buffer)[-count:]
        return [asdict(metric) for metric in recent_metrics]
    
    def get_system_performance_summary(self) -> Dict[str, Any]:
        """Get overall system performance summary"""
        
        uptime = (datetime.now() - self.start_time).total_seconds()
        
        # Calculate success rate
        total_operations = len(self.metrics_buffer)
        successful_operations = len([m for m in self.metrics_buffer if m.success])
        success_rate = successful_operations / total_operations if total_operations > 0 else 0.0
        
        # Calculate average response time
        all_durations = [m.duration_seconds for m in self.metrics_buffer]
        avg_response_time = sum(all_durations) / len(all_durations) if all_durations else 0.0
        
        return {
            "uptime_seconds": uptime,
            "total_operations": total_operations,
            "success_rate": success_rate,
            "average_response_time": avg_response_time,
            "current_memory_mb": self._get_memory_usage(),
            "current_cpu_percent": self._get_cpu_percent(),
            "operations_per_minute": (total_operations / uptime * 60) if uptime > 0 else 0.0
        }

class AIServiceMonitor:
    """Monitor AI service usage and performance"""
    
    def __init__(self, logger: StructuredLogger):
        self.logger = logger
        self.service_metrics = defaultdict(list)
        self.token_usage = defaultdict(int)
        self.service_availability = {}
        
    def monitor_ai_service(self, service: str, operation: str, model: str = None):
        """Decorator to monitor AI service calls"""
        
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                start_time = time.time()
                success = True
                error_message = None
                tokens_used = None
                
                try:
                    result = func(*args, **kwargs)
                    
                    # Try to extract token usage from result
                    if isinstance(result, dict):
                        tokens_used = result.get("tokens_used") or result.get("usage", {}).get("total_tokens")
                    
                    return result
                    
                except Exception as e:
                    success = False
                    error_message = str(e)
                    raise
                    
                finally:
                    end_time = time.time()
                    response_time = end_time - start_time
                    
                    # Create AI service metric
                    metric = AIServiceMetric(
                        timestamp=datetime.now().isoformat(),
                        service=service,
                        operation=operation,
                        tokens_used=tokens_used,
                        response_time_seconds=response_time,
                        success=success,
                        error_message=error_message,
                        model_used=model
                    )
                    
                    # Store and log metric
                    self.service_metrics[service].append(metric)
                    if tokens_used:
                        self.token_usage[service] += tokens_used
                    
                    self.logger.log_ai_service_usage(metric)
                    
                    # Update service availability
                    self.service_availability[service] = success
            
            return wrapper
        return decorator
    
    def get_service_statistics(self, service: str = None) -> Dict[str, Any]:
        """Get AI service usage statistics"""
        
        if service:
            metrics = self.service_metrics.get(service, [])
            if not metrics:
                return {"service": service, "no_data": True}
            
            successful_calls = [m for m in metrics if m.success]
            failed_calls = [m for m in metrics if not m.success]
            
            response_times = [m.response_time_seconds for m in metrics]
            
            return {
                "service": service,
                "total_calls": len(metrics),
                "successful_calls": len(successful_calls),
                "failed_calls": len(failed_calls),
                "success_rate": len(successful_calls) / len(metrics) if metrics else 0.0,
                "average_response_time": sum(response_times) / len(response_times) if response_times else 0.0,
                "total_tokens_used": self.token_usage.get(service, 0),
                "availability": self.service_availability.get(service, False)
            }
        else:
            # Return statistics for all services
            stats = {}
            for service_name in self.service_metrics.keys():
                stats[service_name] = self.get_service_statistics(service_name)
            
            return stats
    
    def get_token_usage_summary(self) -> Dict[str, Any]:
        """Get token usage summary across all services"""
        
        total_tokens = sum(self.token_usage.values())
        
        return {
            "total_tokens_used": total_tokens,
            "tokens_by_service": dict(self.token_usage),
            "estimated_cost_usd": self._estimate_cost(total_tokens),
            "usage_period": "session"  # Could be extended to track daily/monthly
        }
    
    def _estimate_cost(self, total_tokens: int) -> float:
        """Estimate cost based on token usage (rough approximation)"""
        
        # Very rough cost estimation - would need actual pricing models
        # This is just for monitoring purposes
        cost_per_1k_tokens = 0.002  # Approximate cost
        return (total_tokens / 1000) * cost_per_1k_tokens

class SystemHealthMonitor:
    """Monitor overall system health and resources"""
    
    def __init__(self, logger: StructuredLogger):
        self.logger = logger
        self.health_history = deque(maxlen=100)  # Keep last 100 health checks
        self.error_counts = defaultdict(int)
        self.monitoring_active = False
        self.monitoring_thread = None
        
    def start_monitoring(self, interval_seconds: int = 60):
        """Start continuous system health monitoring"""
        
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(interval_seconds,),
            daemon=True
        )
        self.monitoring_thread.start()
    
    def stop_monitoring(self):
        """Stop continuous monitoring"""
        
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
    
    def _monitoring_loop(self, interval_seconds: int):
        """Main monitoring loop"""
        
        while self.monitoring_active:
            try:
                health_metric = self._collect_health_metrics()
                self.health_history.append(health_metric)
                self.logger.log_system_health(health_metric)
                
                time.sleep(interval_seconds)
                
            except Exception as e:
                self.logger.log_error(e, {"context": "health_monitoring_loop"})
                time.sleep(interval_seconds)
    
    def _collect_health_metrics(self) -> SystemHealthMetric:
        """Collect current system health metrics"""
        
        try:
            # System resource metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Process count
            active_processes = len(psutil.pids())
            
            # AI services availability (simplified check)
            ai_services_available = {
                "gemini": self._check_service_availability("gemini"),
                "ollama": self._check_service_availability("ollama")
            }
            
            # Data directory accessibility
            data_directory_accessible = os.path.exists(DATA_DIR) and os.access(DATA_DIR, os.W_OK)
            
            # Error count in last hour
            one_hour_ago = datetime.now() - timedelta(hours=1)
            error_count_last_hour = sum(
                1 for timestamp, count in self.error_counts.items()
                if datetime.fromisoformat(timestamp) > one_hour_ago
            )
            
            return SystemHealthMetric(
                timestamp=datetime.now().isoformat(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_usage_percent=disk.percent,
                active_processes=active_processes,
                ai_services_available=ai_services_available,
                data_directory_accessible=data_directory_accessible,
                error_count_last_hour=error_count_last_hour
            )
            
        except Exception as e:
            # Return minimal health metric on error
            return SystemHealthMetric(
                timestamp=datetime.now().isoformat(),
                cpu_percent=0.0,
                memory_percent=0.0,
                disk_usage_percent=0.0,
                active_processes=0,
                ai_services_available={"gemini": False, "ollama": False},
                data_directory_accessible=False,
                error_count_last_hour=0
            )
    
    def _check_service_availability(self, service: str) -> bool:
        """Check if a service is available (simplified)"""
        
        try:
            if service == "gemini":
                from .config import GOOGLE_API_KEY
                return GOOGLE_API_KEY is not None
            elif service == "ollama":
                from .config import OLLAMA_BASE_URL
                import requests
                response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
                return response.status_code == 200
            
            return False
            
        except:
            return False
    
    def record_error(self, error_type: str = "general"):
        """Record an error occurrence"""
        
        timestamp = datetime.now().isoformat()
        self.error_counts[timestamp] += 1
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get system health summary"""
        
        if not self.health_history:
            return {"status": "no_data", "message": "No health data available"}
        
        latest_health = self.health_history[-1]
        
        # Calculate averages over recent history
        recent_metrics = list(self.health_history)[-10:]  # Last 10 readings
        
        avg_cpu = sum(m.cpu_percent for m in recent_metrics) / len(recent_metrics)
        avg_memory = sum(m.memory_percent for m in recent_metrics) / len(recent_metrics)
        avg_disk = sum(m.disk_usage_percent for m in recent_metrics) / len(recent_metrics)
        
        # Determine overall health status
        health_status = "healthy"
        
        if avg_cpu > 80 or avg_memory > 85 or avg_disk > 90:
            health_status = "critical"
        elif avg_cpu > 60 or avg_memory > 70 or avg_disk > 80:
            health_status = "warning"
        elif not latest_health.data_directory_accessible:
            health_status = "critical"
        elif not any(latest_health.ai_services_available.values()):
            health_status = "warning"
        
        return {
            "status": health_status,
            "timestamp": latest_health.timestamp,
            "current_metrics": asdict(latest_health),
            "averages": {
                "cpu_percent": avg_cpu,
                "memory_percent": avg_memory,
                "disk_usage_percent": avg_disk
            },
            "monitoring_active": self.monitoring_active,
            "health_checks_count": len(self.health_history)
        }

class MonitoringSystem:
    """Main monitoring system that coordinates all monitoring components"""
    
    def __init__(self, log_directory: str = None, enable_continuous_monitoring: bool = True):
        self.logger = StructuredLogger(log_directory)
        self.performance_monitor = PerformanceMonitor(self.logger)
        self.ai_service_monitor = AIServiceMonitor(self.logger)
        self.system_health_monitor = SystemHealthMonitor(self.logger)
        
        # Start continuous monitoring if enabled
        if enable_continuous_monitoring:
            self.system_health_monitor.start_monitoring(interval_seconds=300)  # Every 5 minutes
        
        self.logger.log_application_event("monitoring_system_initialized", {
            "continuous_monitoring": enable_continuous_monitoring
        })
    
    def get_comprehensive_status(self) -> Dict[str, Any]:
        """Get comprehensive system status from all monitors"""
        
        return {
            "timestamp": datetime.now().isoformat(),
            "performance": self.performance_monitor.get_system_performance_summary(),
            "ai_services": self.ai_service_monitor.get_service_statistics(),
            "token_usage": self.ai_service_monitor.get_token_usage_summary(),
            "system_health": self.system_health_monitor.get_health_summary(),
            "operation_statistics": self.performance_monitor.get_operation_statistics()
        }
    
    def shutdown(self):
        """Shutdown monitoring system"""
        
        self.system_health_monitor.stop_monitoring()
        self.logger.log_application_event("monitoring_system_shutdown")

# Global monitoring instance
_monitoring_instance = None

def get_monitoring_system() -> MonitoringSystem:
    """Get or create global monitoring system instance"""
    
    global _monitoring_instance
    
    if _monitoring_instance is None:
        _monitoring_instance = MonitoringSystem()
    
    return _monitoring_instance

# Convenience decorators for easy use
def monitor_performance(operation_name: str):
    """Decorator for monitoring operation performance"""
    
    monitoring = get_monitoring_system()
    return monitoring.performance_monitor.monitor_operation(operation_name)

def monitor_ai_service(service: str, operation: str, model: str = None):
    """Decorator for monitoring AI service usage"""
    
    monitoring = get_monitoring_system()
    return monitoring.ai_service_monitor.monitor_ai_service(service, operation, model)

# Export main classes and functions
__all__ = [
    "MonitoringSystem",
    "StructuredLogger", 
    "PerformanceMonitor",
    "AIServiceMonitor",
    "SystemHealthMonitor",
    "PerformanceMetric",
    "AIServiceMetric", 
    "SystemHealthMetric",
    "get_monitoring_system",
    "monitor_performance",
    "monitor_ai_service"
]