# backend/api/server.py
import asyncio
import os
import sys
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Add project root to path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.modules import (
    config, 
    job_manager, 
    JobStatus,
    MasterOrchestrator
)
from backend.modules.chat_module import chat_module

# Initialize FastAPI app
app = FastAPI(
    title="La Máquina de Ganar Casos API",
    description="API para análisis de expedientes judiciales laborales con IA",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.api_config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize orchestrator
orchestrator = MasterOrchestrator(proveedor_ia="Ollama")

# Request/Response Models
class AnalysisRequest(BaseModel):
    file_path: str
    provider: Optional[str] = "Ollama"

class AnalysisResponse(BaseModel):
    job_id: str
    status: str
    message: str

class StatusResponse(BaseModel):
    job_id: str
    status: str
    progress_percentage: float
    current_stage: Optional[str]
    recent_logs: list
    error_message: Optional[str] = None

class ChatRequest(BaseModel):
    pregunta: str
    expediente_id: str
    proveedor: Optional[str] = "Ollama"
    max_results: Optional[int] = 5

class ChatResponse(BaseModel):
    respuesta: str
    fuentes: list
    confianza: str
    chunks_utilizados: int
    timestamp: str# Ba
ckground task for document analysis
async def process_document_background(file_path: str, provider: str):
    """Background task to process document analysis."""
    try:
        # Update orchestrator provider if needed
        if orchestrator.proveedor_ia != provider:
            orchestrator.proveedor_ia = provider
        
        # Process the document
        await orchestrator.procesar_documento(file_path)
        
    except Exception as e:
        print(f"ERROR: Background processing failed: {str(e)}")

# API Endpoints
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "La Máquina de Ganar Casos API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "analyze": "/analizar",
            "status": "/status/{job_id}",
            "results": "/results/{job_id}",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check configuration
        is_config_valid, config_errors = config.validate_config()
        
        # Check orchestrator
        orchestrator_stats = orchestrator.get_orchestrator_stats()
        
        return {
            "status": "healthy" if is_config_valid else "degraded",
            "timestamp": datetime.now().isoformat(),
            "config_valid": is_config_valid,
            "config_errors": config_errors,
            "orchestrator": orchestrator_stats,
            "supported_stages": orchestrator.get_supported_stages(),
            "active_jobs": len(job_manager.jobs)
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
        )

@app.post("/analizar", response_model=AnalysisResponse)
async def analyze_document(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Initiate document analysis.
    
    Args:
        request: Analysis request with file path and provider
        background_tasks: FastAPI background tasks
        
    Returns:
        Analysis response with job ID and status
    """
    try:
        # Validate file exists
        if not os.path.exists(request.file_path):
            raise HTTPException(
                status_code=404,
                detail=f"File not found: {request.file_path}"
            )
        
        # Validate provider
        if request.provider not in ["Ollama", "API"]:
            raise HTTPException(
                status_code=400,
                detail="Provider must be 'Ollama' or 'API'"
            )
        
        # Create job
        job_id = job_manager.create_job(request.file_path)
        
        # Add background task
        background_tasks.add_task(
            process_document_background,
            request.file_path,
            request.provider
        )
        
        return AnalysisResponse(
            job_id=job_id,
            status="pending",
            message=f"Analysis started for {os.path.basename(request.file_path)}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start analysis: {str(e)}"
        )

@app.get("/status/{job_id}", response_model=StatusResponse)
async def get_analysis_status(job_id: str):
    """
    Get analysis status and progress.
    
    Args:
        job_id: Unique job identifier
        
    Returns:
        Current job status and progress information
    """
    try:
        status_info = job_manager.get_job_status(job_id)
        
        if not status_info:
            raise HTTPException(
                status_code=404,
                detail=f"Job not found: {job_id}"
            )
        
        return StatusResponse(
            job_id=status_info["job_id"],
            status=status_info["status"],
            progress_percentage=status_info["progress_percentage"],
            current_stage=status_info.get("current_stage"),
            recent_logs=status_info.get("recent_logs", []),
            error_message=status_info.get("error_message")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get status: {str(e)}"
        )

@app.get("/results/{job_id}")
async def get_analysis_results(job_id: str):
    """
    Get complete analysis results.
    
    Args:
        job_id: Unique job identifier
        
    Returns:
        Complete analysis results if available
    """
    try:
        # Check if job exists
        status_info = job_manager.get_job_status(job_id)
        if not status_info:
            raise HTTPException(
                status_code=404,
                detail=f"Job not found: {job_id}"
            )
        
        # Check if job is completed
        if status_info["status"] != "completed":
            raise HTTPException(
                status_code=202,
                detail=f"Analysis not completed yet. Status: {status_info['status']}"
            )
        
        # Get results
        results = job_manager.get_job_results(job_id)
        if not results:
            raise HTTPException(
                status_code=404,
                detail="Results not found or not available"
            )
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get results: {str(e)}"
        )@app
.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a file for analysis.
    
    Args:
        file: Uploaded file
        
    Returns:
        File information and path for analysis
    """
    try:
        # Validate file type
        if not file.filename.endswith(('.txt', '.doc', '.docx')):
            raise HTTPException(
                status_code=400,
                detail="Only .txt, .doc, and .docx files are supported"
            )
        
        # Create uploads directory if it doesn't exist
        uploads_dir = Path("uploads")
        uploads_dir.mkdir(exist_ok=True)
        
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = Path(file.filename).suffix
        unique_filename = f"{timestamp}_{file.filename}"
        file_path = uploads_dir / unique_filename
        
        # Save file
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        return {
            "filename": file.filename,
            "file_path": str(file_path),
            "size_bytes": len(content),
            "upload_timestamp": datetime.now().isoformat(),
            "message": "File uploaded successfully. Use file_path for analysis."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload file: {str(e)}"
        )

@app.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    """
    Delete a job and its results.
    
    Args:
        job_id: Unique job identifier
        
    Returns:
        Deletion confirmation
    """
    try:
        status_info = job_manager.get_job_status(job_id)
        if not status_info:
            raise HTTPException(
                status_code=404,
                detail=f"Job not found: {job_id}"
            )
        
        # Remove from job manager
        if job_id in job_manager.jobs:
            job_info = job_manager.jobs[job_id]
            
            # Remove results file if exists
            if job_info.results_path and os.path.exists(job_info.results_path):
                os.remove(job_info.results_path)
            
            # Remove from memory
            del job_manager.jobs[job_id]
            if job_id in job_manager.job_logs:
                del job_manager.job_logs[job_id]
        
        return {
            "job_id": job_id,
            "message": "Job deleted successfully",
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete job: {str(e)}"
        )

@app.get("/jobs")
async def list_jobs():
    """
    List all jobs with their current status.
    
    Returns:
        List of all jobs and their status
    """
    try:
        jobs_list = []
        
        for job_id in job_manager.jobs.keys():
            status_info = job_manager.get_job_status(job_id)
            if status_info:
                jobs_list.append({
                    "job_id": job_id,
                    "filename": status_info.get("filename", "Unknown"),
                    "status": status_info["status"],
                    "progress_percentage": status_info["progress_percentage"],
                    "created_at": status_info.get("created_at"),
                    "current_stage": status_info.get("current_stage")
                })
        
        return {
            "total_jobs": len(jobs_list),
            "jobs": jobs_list,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list jobs: {str(e)}"
        )

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not Found",
            "detail": str(exc.detail) if hasattr(exc, 'detail') else "Resource not found",
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": "An unexpected error occurred",
            "timestamp": datetime.now().isoformat()
        }
    )

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    print("INFO: [API Server] Starting La Máquina de Ganar Casos API...")
    print(f"INFO: [API Server] Configuration loaded: {config.get_config_dict()}")
    print(f"INFO: [API Server] Orchestrator initialized with provider: {orchestrator.proveedor_ia}")
    
    # Cleanup old jobs on startup
    job_manager.cleanup_old_jobs(max_age_hours=24)
    print("INFO: [API Server] Cleaned up old jobs")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    print("INFO: [API Server] Shutting down La Máquina de Ganar Casos API...")

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "server:app",
        host=config.api_config.host,
        port=config.api_config.port,
        reload=config.api_config.debug,
        log_level="info"
    )@app.post(
"/chat", response_model=ChatResponse)
async def chat_with_expediente(request: ChatRequest):
    """
    Chat with an analyzed legal document using RAG.
    
    Args:
        request: Chat request with question and expediente ID
        
    Returns:
        AI response with sources and confidence level
    """
    try:
        # Validate expediente exists
        available_expedientes = chat_module.get_available_expedientes()
        if request.expediente_id not in available_expedientes:
            raise HTTPException(
                status_code=404,
                detail=f"Expediente not found: {request.expediente_id}. Available: {available_expedientes}"
            )
        
        # Validate provider
        if request.proveedor not in ["Ollama", "API"]:
            raise HTTPException(
                status_code=400,
                detail="Provider must be 'Ollama' or 'API'"
            )
        
        # Process chat request
        response = await chat_module.chatear_con_expediente(
            pregunta_usuario=request.pregunta,
            expediente_id=request.expediente_id,
            proveedor=request.proveedor,
            max_results=request.max_results
        )
        
        # Check for errors in response
        if "error" in response:
            raise HTTPException(
                status_code=500,
                detail=response["error"]
            )
        
        return ChatResponse(**response)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process chat request: {str(e)}"
        )

@app.get("/expedientes")
async def list_available_expedientes():
    """
    List all available expedientes for chat.
    
    Returns:
        List of available expedientes with their information
    """
    try:
        expediente_ids = chat_module.get_available_expedientes()
        expedientes_info = []
        
        for expediente_id in expediente_ids:
            info = chat_module.get_expediente_info(expediente_id)
            if "error" not in info:
                expedientes_info.append(info)
        
        return {
            "total_expedientes": len(expedientes_info),
            "expedientes": expedientes_info,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list expedientes: {str(e)}"
        )

@app.get("/expedientes/{expediente_id}")
async def get_expediente_info_endpoint(expediente_id: str):
    """
    Get detailed information about a specific expediente.
    
    Args:
        expediente_id: Expediente identifier
        
    Returns:
        Detailed expediente information
    """
    try:
        info = chat_module.get_expediente_info(expediente_id)
        
        if "error" in info:
            raise HTTPException(
                status_code=404,
                detail=f"Expediente not found: {expediente_id}"
            )
        
        return info
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get expediente info: {str(e)}"
        )