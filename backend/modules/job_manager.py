# backend/modules/job_manager.py
import uuid
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, asdict
import json
import os

class JobStatus(Enum):
    """Job status enumeration."""
    PENDING = "pending"
    MAPPING = "mapping"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class JobInfo:
    """Information about a processing job."""
    job_id: str
    status: JobStatus
    ruta_archivo: str
    filename: str
    size_bytes: int
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_stage: Optional[str] = None
    progress_percentage: float = 0.0
    error_message: Optional[str] = None
    results_path: Optional[str] = None

class JobManager:
    """Manages analysis jobs and their status."""
    
    def __init__(self):
        self.jobs: Dict[str, JobInfo] = {}
        self.job_logs: Dict[str, List[str]] = {}
        self.results_dir = "outputs/job_results"
        os.makedirs(self.results_dir, exist_ok=True)
    
    def create_job(self, ruta_archivo: str) -> str:
        """
        Creates a new analysis job.
        
        Args:
            ruta_archivo: Path to the file to be analyzed
            
        Returns:
            Unique job ID
        """
        job_id = str(uuid.uuid4())
        
        # Get file info
        filename = os.path.basename(ruta_archivo)
        size_bytes = os.path.getsize(ruta_archivo) if os.path.exists(ruta_archivo) else 0
        
        job_info = JobInfo(
            job_id=job_id,
            status=JobStatus.PENDING,
            ruta_archivo=ruta_archivo,
            filename=filename,
            size_bytes=size_bytes,
            created_at=datetime.now()
        )
        
        self.jobs[job_id] = job_info
        self.job_logs[job_id] = []
        
        self.log_message(job_id, f"Job created for file: {filename} ({size_bytes} bytes)")
        return job_id
    
    def update_job_status(self, job_id: str, status: JobStatus, 
                         current_stage: Optional[str] = None,
                         progress: Optional[float] = None,
                         error_message: Optional[str] = None,
                         stage_details: Optional[Dict[str, Any]] = None):
        """
        Updates job status and progress.
        
        Args:
            job_id: Job identifier
            status: New job status
            current_stage: Current processing stage
            progress: Progress percentage (0-100)
            error_message: Error message if status is FAILED
            stage_details: Additional details about the current stage
        """
        if job_id not in self.jobs:
            return
        
        job = self.jobs[job_id]
        old_status = job.status
        old_stage = job.current_stage
        job.status = status
        
        if current_stage:
            job.current_stage = current_stage
        
        if progress is not None:
            # Ensure progress only increases (except for resets)
            if progress >= job.progress_percentage or progress == 0:
                job.progress_percentage = min(100.0, max(0.0, progress))
        
        if error_message:
            job.error_message = error_message
        
        # Store stage details for enhanced monitoring
        if not hasattr(job, 'stage_details'):
            job.stage_details = {}
        if stage_details:
            job.stage_details[current_stage or 'unknown'] = {
                'timestamp': datetime.now().isoformat(),
                'details': stage_details
            }
        
        # Update timestamps
        if status == JobStatus.PROCESSING and old_status == JobStatus.PENDING:
            job.started_at = datetime.now()
        elif status in [JobStatus.COMPLETED, JobStatus.FAILED]:
            job.completed_at = datetime.now()
        
        # Enhanced logging
        log_msg = f"Status: {old_status.value} -> {status.value}"
        if current_stage and current_stage != old_stage:
            log_msg += f" | Stage: {current_stage}"
        if progress is not None:
            log_msg += f" | Progress: {progress:.1f}%"
        if stage_details:
            log_msg += f" | Details: {stage_details}"
        
        self.log_message(job_id, log_msg)
        
        # Log stage transitions
        if current_stage and current_stage != old_stage:
            self.log_message(job_id, f"Iniciando etapa: {current_stage}")
    
    def update_stage_progress(self, job_id: str, stage: str, stage_progress: float, 
                             stage_message: Optional[str] = None):
        """
        Updates progress within a specific stage.
        
        Args:
            job_id: Job identifier
            stage: Current stage name
            stage_progress: Progress within the stage (0-100)
            stage_message: Optional message about stage progress
        """
        if job_id not in self.jobs:
            return
        
        # Calculate overall progress based on stage weights
        stage_weights = {
            'mapping': 10,      # 0-10%
            'demanda': 15,      # 10-25%
            'contestacion': 15, # 25-40%
            'replica': 10,      # 40-50%
            'prueba': 20,       # 50-70%
            'alegatos': 10,     # 70-80%
            'sentencia': 10,    # 80-90%
            'apelacion': 5,     # 90-95%
            'ejecucion': 5,     # 95-100%
            'estrategia': 0     # Final synthesis
        }
        
        # Calculate base progress for this stage
        stage_order = list(stage_weights.keys())
        if stage in stage_order:
            stage_index = stage_order.index(stage)
            base_progress = sum(stage_weights[s] for s in stage_order[:stage_index])
            stage_weight = stage_weights[stage]
            
            # Calculate overall progress
            overall_progress = base_progress + (stage_progress / 100.0 * stage_weight)
            
            self.update_job_status(
                job_id, 
                JobStatus.PROCESSING, 
                current_stage=stage,
                progress=overall_progress
            )
            
            if stage_message:
                self.log_message(job_id, f"{stage}: {stage_message} ({stage_progress:.1f}%)")
    
    def add_stage_log(self, job_id: str, stage: str, message: str, level: str = "info"):
        """
        Adds a stage-specific log message.
        
        Args:
            job_id: Job identifier
            stage: Stage name
            message: Log message
            level: Log level (info, warning, error)
        """
        formatted_message = f"[{stage.upper()}] {message}"
        self.log_message(job_id, formatted_message)
    
    def log_message(self, job_id: str, message: str):
        """
        Adds a log message for a job.
        
        Args:
            job_id: Job identifier
            message: Log message
        """
        if job_id not in self.job_logs:
            self.job_logs[job_id] = []
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.job_logs[job_id].append(log_entry)
        
        # Keep only last 100 log entries
        if len(self.job_logs[job_id]) > 100:
            self.job_logs[job_id] = self.job_logs[job_id][-100:]
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Gets current job status and information.
        
        Args:
            job_id: Job identifier
            
        Returns:
            Job status dictionary or None if job not found
        """
        if job_id not in self.jobs:
            return None
        
        job = self.jobs[job_id]
        
        # Calculate processing time
        processing_time = None
        if job.started_at and job.completed_at:
            processing_time = (job.completed_at - job.started_at).total_seconds()
        elif job.started_at:
            processing_time = (datetime.now() - job.started_at).total_seconds()
        
        # Calculate estimated time remaining
        estimated_remaining = None
        if job.started_at and job.progress_percentage > 5:
            elapsed = (datetime.now() - job.started_at).total_seconds()
            estimated_total = (elapsed / job.progress_percentage) * 100
            estimated_remaining = max(0, estimated_total - elapsed)
        
        # Get stage details
        stage_details = getattr(job, 'stage_details', {})
        
        # Determine health status
        health_status = self._calculate_job_health(job)
        
        return {
            "job_id": job.job_id,
            "status": job.status.value,
            "filename": job.filename,
            "size_bytes": job.size_bytes,
            "created_at": job.created_at.isoformat(),
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "current_stage": job.current_stage,
            "progress_percentage": job.progress_percentage,
            "processing_time_seconds": processing_time,
            "estimated_remaining_seconds": estimated_remaining,
            "error_message": job.error_message,
            "results_available": job.results_path is not None,
            "recent_logs": self.job_logs.get(job_id, [])[-15:],  # Last 15 log entries
            "stage_details": stage_details,
            "health_status": health_status,
            "total_log_entries": len(self.job_logs.get(job_id, [])),
            "last_update": datetime.now().isoformat()
        }
    
    def _calculate_job_health(self, job: JobInfo) -> Dict[str, Any]:
        """
        Calculates job health metrics.
        
        Args:
            job: Job information
            
        Returns:
            Health status dictionary
        """
        health = {
            "status": "healthy",
            "issues": [],
            "warnings": []
        }
        
        # Check for stalled progress
        if job.started_at and job.status == JobStatus.PROCESSING:
            elapsed = (datetime.now() - job.started_at).total_seconds()
            
            if elapsed > 1800:  # 30 minutes
                health["warnings"].append("Long running analysis")
            
            if elapsed > 3600:  # 1 hour
                health["issues"].append("Analysis may be stalled")
                health["status"] = "degraded"
        
        # Check for error patterns in logs
        job_logs = self.job_logs.get(job.job_id, [])
        recent_errors = [log for log in job_logs[-10:] if "ERROR" in log or "error" in log.lower()]
        
        if len(recent_errors) > 3:
            health["issues"].append("Multiple recent errors detected")
            health["status"] = "degraded"
        
        return health
    
    def save_job_results(self, job_id: str, results: Dict[str, Any]) -> str:
        """
        Saves job results to file.
        
        Args:
            job_id: Job identifier
            results: Analysis results to save
            
        Returns:
            Path to saved results file
        """
        if job_id not in self.jobs:
            raise ValueError(f"Job {job_id} not found")
        
        results_filename = f"{job_id}_results.json"
        results_path = os.path.join(self.results_dir, results_filename)
        
        # Add job metadata to results
        job_info = self.jobs[job_id]
        results_with_metadata = {
            "job_info": asdict(job_info),
            "analysis_results": results,
            "saved_at": datetime.now().isoformat()
        }
        
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(results_with_metadata, f, indent=2, ensure_ascii=False, default=str)
        
        # Update job with results path
        self.jobs[job_id].results_path = results_path
        self.log_message(job_id, f"Results saved to: {results_path}")
        
        return results_path
    
    def get_job_results(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves saved job results.
        
        Args:
            job_id: Job identifier
            
        Returns:
            Job results or None if not found
        """
        if job_id not in self.jobs:
            return None
        
        job = self.jobs[job_id]
        if not job.results_path or not os.path.exists(job.results_path):
            return None
        
        try:
            with open(job.results_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.log_message(job_id, f"Error loading results: {str(e)}")
            return None
    
    def cleanup_old_jobs(self, max_age_hours: int = 24):
        """
        Removes old completed jobs and their files.
        
        Args:
            max_age_hours: Maximum age in hours for keeping jobs
        """
        cutoff_time = datetime.now().timestamp() - (max_age_hours * 3600)
        jobs_to_remove = []
        
        for job_id, job in self.jobs.items():
            if job.completed_at and job.completed_at.timestamp() < cutoff_time:
                jobs_to_remove.append(job_id)
                
                # Remove results file
                if job.results_path and os.path.exists(job.results_path):
                    try:
                        os.remove(job.results_path)
                    except Exception as e:
                        print(f"Error removing results file {job.results_path}: {e}")
        
        # Remove from memory
        for job_id in jobs_to_remove:
            del self.jobs[job_id]
            if job_id in self.job_logs:
                del self.job_logs[job_id]
        
        if jobs_to_remove:
            print(f"Cleaned up {len(jobs_to_remove)} old jobs")

# Global job manager instance
job_manager = JobManager()