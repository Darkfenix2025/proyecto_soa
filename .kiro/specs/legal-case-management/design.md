# Design Document

## Overview

El sistema de gestión y análisis conversacional de expedientes jurídicos es una aplicación web basada en Streamlit que integra múltiples tecnologías de IA para proporcionar una solución completa de gestión documental legal. La arquitectura se basa en tres componentes principales: ingesta y procesamiento de documentos, almacenamiento vectorial persistente, y un agente conversacional inteligente basado en LangGraph.

## Architecture

### High-Level Architecture with MCP Servers

```mermaid
graph TB
    UI[Streamlit UI] --> OA[Orchestrator Agent]
    
    OA --> MCP1[MCP 1: Ingestion Server]
    OA --> MCP2[MCP 2: Analysis Server]
    OA --> MCP3[MCP 3: Reports Server]
    
    subgraph "MCP 1: Ingestion & Vectorization"
        MCP1 --> PDF[PDF Processor]
        MCP1 --> CHUNK[Text Chunker]
        MCP1 --> EMB[Embedding Generator]
        MCP1 --> STORE[Vector Store Manager]
    end
    
    subgraph "MCP 2: Analysis & Search"
        MCP2 --> SEARCH[Semantic Search]
        MCP2 --> FILTER[Stage Filter]
        MCP2 --> REASON[Reasoning Engine]
        MCP2 --> EVAL[Document Evaluator]
    end
    
    subgraph "MCP 3: Reports & Formatting"
        MCP3 --> FORMAT[Response Formatter]
        MCP3 --> TEMPLATE[Template Engine]
        MCP3 --> EXPORT[Export Manager]
    end
    
    STORE --> CDB[ChromaDB]
    SEARCH --> CDB
    FILTER --> CDB
    
    subgraph "External Services"
        GAPI[Google Gemini API]
        OL[Ollama Local]
    end
    
    EMB --> OL
    REASON --> GAPI
    FORMAT --> GAPI
```

### MCP-Based Component Architecture

La aplicación utiliza una arquitectura distribuida basada en 3 servidores MCP especializados:

1. **Presentation Layer**: Interfaz Streamlit (`main.py`)
2. **Orchestration Layer**: Agente orquestador que coordina los servidores MCP (`agent.py`)
3. **MCP Servers Layer**: Tres servidores especializados
   - **MCP 1**: Ingesta y Vectorización
   - **MCP 2**: Análisis y Búsqueda
   - **MCP 3**: Reportes y Formateo
4. **Configuration Layer**: Gestión de configuración y API keys (`config.py`)
5. **Data Layer**: ChromaDB para persistencia vectorial

## Components and Interfaces

### 1. Configuration Module (`app/config.py`)

**Purpose**: Centralizar la configuración del sistema, gestión de credenciales y configuración de servidores MCP.

**Key Components**:
- Environment variable management for API keys
- System constants definition
- MCP server configuration
- Model configuration parameters

**Interface**:
```python
# Environment Variables
GOOGLE_API_KEY: str  # Primary AI service
OLLAMA_BASE_URL: str = "http://localhost:11434"  # Fallback AI service

# AI Model Configuration with Fallback
AI_CONFIG = {
    "primary": {
        "provider": "gemini",
        "model": "gemini-pro",
        "embedding_model": "text-embedding-004"
    },
    "fallback": {
        "provider": "ollama",
        "model": "llama3.1",
        "embedding_model": "nomic-embed-text"
    }
}

# System Constants
DATA_DIR: str = "./data"
STORAGE_LEVELS = ["raw", "json", "vectors"]

# MCP Server Configuration
MCP_SERVERS: Dict[str, Dict] = {
    "ingestion": {"host": "localhost", "port": 8001},
    "analysis": {"host": "localhost", "port": 8002},
    "reports": {"host": "localhost", "port": 8003}
}

# Legal Process Stages
LEGAL_STAGES: Dict[str, List[str]]
```

### 2. MCP Server 1: Ingestion and Vectorization (`mcp_servers/ingestion_server.py`)

**Purpose**: Servidor especializado en recibir, procesar y vectorizar documentos PDF.

**MCP Tools Exposed**:

- `setup_case_directories`
  - Creates directory structure for new cases
  - Initializes ChromaDB collections
  - Returns setup confirmation

- `ingest_document`
  - Receives PDF file and stage metadata
  - **Level 1**: Stores original PDF in raw directory
  - **Level 2**: Extracts text and creates structured JSON summary
  - **Level 3**: Generates embeddings and stores in ChromaDB
  - Uses AI fallback system (Gemini → Ollama) for processing
  - Returns ingestion statistics for all three levels

- `create_json_summary`
  - Processes extracted text into structured JSON format
  - Includes metadata, key entities, and document structure
  - Enables precise text-based searches as fallback
  - Stores in json directory with stage information

- `validate_case_exists`
  - Checks if case directory and collection exist
  - Returns validation status

**Three-Level Processing Pipeline**:
1. **PDF Reception**: Validate and store original in raw directory
2. **Text Extraction**: Extract full text using PyMuPDF
3. **Level 2 Processing**: Create structured JSON summary with AI analysis
4. **Level 3 Processing**: Intelligent chunking with overlap for vectorization
5. **Embedding Generation**: Use AI fallback system (Gemini → Ollama)
6. **Multi-Level Storage**: Store in json directory and ChromaDB
7. **Metadata Enrichment**: Add stage, processing level, and AI model info

### 3. MCP Server 2: Analysis and Search (`mcp_servers/analysis_server.py`)

**Purpose**: Servidor especializado en búsqueda semántica y análisis de documentos con filtrado por etapas.

**MCP Tools Exposed**:

- `semantic_search_by_stage`
  - **Primary**: Semantic search in vector database (Level 3)
  - **Fallback**: Structured search in JSON summaries (Level 2)
  - **Last Resort**: Text search in raw extractions (Level 1)
  - Filters results by stage metadata across all levels
  - Returns ranked relevant documents with source level indication

- `cross_stage_analysis`
  - Compares information across different legal stages
  - Identifies contradictions and consistencies
  - Performs comparative analysis
  - Returns structured analysis results

- `evaluate_document_relevance`
  - Assesses document relevance using Gemini
  - Filters low-quality results
  - Provides relevance scoring
  - Returns filtered document set

- `extract_legal_entities`
  - Identifies legal entities, dates, and key facts
  - Extracts structured information from documents
  - Returns entity-relationship mappings

**Advanced Search Capabilities with Multi-Level Fallback**:
- **Level 3 (Vectors)**: Semantic similarity with legal context understanding
- **Level 2 (JSON)**: Structured queries on summarized content
- **Level 1 (Raw)**: Direct text matching for exact phrase searches
- Stage-specific filtering across all storage levels
- Multi-stage comparative queries with intelligent routing
- Contradiction detection using multi-level analysis

**AI Service Fallback System**:
- **Primary**: Gemini API for advanced reasoning and analysis
- **Fallback**: Ollama local models when Gemini is unavailable
- **Hybrid Mode**: Use Gemini for reasoning, Ollama for embeddings
- Automatic failover detection and recovery
- Performance monitoring and service health checks

### 4. MCP Server 3: Reports and Formatting (`mcp_servers/reports_server.py`)

**Purpose**: Servidor especializado en formatear respuestas y generar reportes estructurados.

**MCP Tools Exposed**:

- `format_legal_response`
  - Formats analysis results into legal document structure
  - Applies legal writing conventions
  - Includes citations and references
  - Returns professionally formatted response

- `generate_case_summary`
  - Creates comprehensive case summaries
  - Organizes information by legal stages
  - Highlights key findings and contradictions
  - Returns structured summary report

- `create_comparative_report`
  - Generates comparative analysis reports
  - Formats cross-stage comparisons
  - Includes visual elements and tables
  - Returns formatted comparative analysis

- `export_findings`
  - Exports results in multiple formats (PDF, Word, JSON)
  - Maintains legal document formatting
  - Includes metadata and timestamps
  - Returns export confirmation and file paths

### 5. Orchestrator Agent Module (`app/agent.py`)

**Purpose**: Coordinar la interacción entre los servidores MCP y gestionar el flujo de trabajo completo.

**Graph State Definition**:
```python
class GraphState(TypedDict):
    question: str
    case_name: str
    stage_filters: List[str]
    raw_documents: List[Document]
    analyzed_documents: List[Document]
    formatted_response: str
    mcp_results: Dict[str, Any]
```

**Orchestration Nodes**:

1. **ingestion_node(state: GraphState) -> GraphState**
   - Calls MCP 1 for document processing
   - Handles file upload and vectorization
   - Updates state with ingestion results

2. **analysis_node(state: GraphState) -> GraphState**
   - Calls MCP 2 for semantic search and analysis
   - Performs stage-specific or cross-stage queries
   - Updates state with analysis results

3. **formatting_node(state: GraphState) -> GraphState**
   - Calls MCP 3 for response formatting
   - Generates professional legal responses
   - Updates state with formatted output

4. **routing_node(state: GraphState) -> str**
   - Determines which MCP servers to call
   - Routes based on query type and requirements
   - Manages workflow orchestration

**Workflow Examples**:

*Document Upload Flow*:
```
User Upload → Orchestrator → MCP 1 (Ingestion) → Confirmation
```

*Simple Query Flow*:
```
User Question → Orchestrator → MCP 2 (Analysis) → MCP 3 (Formatting) → Response
```

*Complex Cross-Stage Analysis Flow*:
```
User Question → Orchestrator → MCP 2 (Multi-stage Analysis) → MCP 3 (Comparative Report) → Response
```

### 6. Main Application Module (`app/main.py`)

**Purpose**: Proporcionar interfaz web completa usando Streamlit que interactúa con el agente orquestador.

**UI Sections**:

1. **Case Management Section**
   - Text input for new case creation (calls MCP 1 via orchestrator)
   - Selectbox for existing case selection
   - Case creation confirmation and validation
   - Display of case statistics and document counts

2. **Document Upload Section** (conditional on case selection)
   - File uploader with PDF validation
   - Hierarchical stage selection dropdown with legal categories
   - Processing progress indicators showing MCP 1 activity
   - Upload confirmation with ingestion statistics
   - Real-time feedback from ingestion server

3. **Advanced Query Interface** (conditional on case selection)
   - Query type selection (single stage, cross-stage analysis, contradiction detection)
   - Stage filter selection for targeted searches
   - Complex query builder for legal analysis
   - Query examples and templates

4. **Conversational Interface** (conditional on case selection)
   - Chat history display with session persistence
   - User input field for questions
   - Real-time response generation via orchestrator
   - Context-aware conversation flow
   - Display of which MCP servers were used for each response

## Data Models

### Three-Level Data Storage Architecture
```
data/
├── {case_name}/
│   ├── raw/           # Level 1: Original PDF files (exact copies)
│   ├── json/          # Level 2: Structured JSON summaries for precise searches
│   └── vectors/       # Level 3: ChromaDB vectorized storage for semantic search
```

**Storage Level Benefits**:
- **Level 1 (Raw)**: Preserves original documents for legal authenticity
- **Level 2 (JSON)**: Enables precise text searches and structured queries
- **Level 3 (Vectors)**: Provides semantic similarity and AI-powered analysis

### MCP Communication Schema
```python
# MCP 1 Request Schema
{
    "tool": "ingest_document",
    "case_name": str,
    "document_path": str,
    "stage_tag": str,
    "sub_stage": str,
    "metadata": Dict[str, Any]
}

# MCP 2 Request Schema
{
    "tool": "semantic_search_by_stage",
    "case_name": str,
    "query": str,
    "stage_filters": List[str],
    "search_type": str,  # "single_stage", "cross_stage", "contradiction_analysis"
    "max_results": int
}

# MCP 3 Request Schema
{
    "tool": "format_legal_response",
    "analysis_results": Dict[str, Any],
    "format_type": str,  # "conversational", "formal_report", "comparative_analysis"
    "include_citations": bool
}
```

### Enhanced Document Metadata Schema
```python
{
    "etapa": str,              # Main legal stage
    "sub_etapa": str,          # Sub-category (if applicable)
    "archivo_origen": str,     # Source filename
    "fecha_procesamiento": str, # Processing timestamp
    "fragmento_id": str,       # Unique fragment identifier
    "pagina_origen": int,      # Source page number
    "mcp_server_id": str,      # Which MCP server processed this
    "storage_levels": {        # Multi-level storage information
        "raw": {"path": str, "size": int},
        "json": {"path": str, "summary_length": int, "entities": List[str]},
        "vectors": {"collection": str, "embedding_model": str, "vector_id": str}
    },
    "ai_processing": {         # AI service information
        "primary_service": str,    # "gemini" or "ollama"
        "fallback_used": bool,     # Whether fallback was triggered
        "processing_time": float,  # Time taken for processing
        "model_versions": Dict[str, str]  # Models used for each step
    },
    "chunk_index": int,        # Position within document
    "relevance_score": float   # Calculated by MCP 2
}
```

### JSON Summary Structure (Level 2)
```python
{
    "document_info": {
        "filename": str,
        "stage": str,
        "sub_stage": str,
        "processing_date": str,
        "total_pages": int
    },
    "content_summary": {
        "main_topics": List[str],
        "key_entities": {
            "persons": List[str],
            "dates": List[str],
            "legal_references": List[str],
            "amounts": List[str]
        },
        "document_structure": List[Dict],  # Sections and subsections
        "full_text": str,  # Complete extracted text
        "page_breaks": List[int]  # Page boundary markers
    },
    "legal_analysis": {
        "document_type": str,
        "legal_significance": str,
        "related_stages": List[str],
        "potential_contradictions": List[str]
    }
}
```

### Legal Process Stages Hierarchy
```python
LEGAL_STAGES = {
    "Traba de Litis": [
        "demanda", "contestación", "réplica", "dúplica", 
        "reconvención", "contestación reconvención"
    ],
    "Medidas Cautelares": ["tipo_medida"],
    "Prueba": [
        "documental", "informativa", "pericial", "testimonial",
        "impugnaciones_testimonios", "impugnaciones_pericias", "confesional"
    ],
    "Alegatos": ["actora", "demandada"],
    "Sentencia": [],
    "Apelación": ["actora", "demandada"],
    "Ejecución de Sentencia": []
}
```

## MCP Workflow Patterns

### Pattern 1: Three-Level Document Ingestion Workflow
```mermaid
sequenceDiagram
    participant U as User
    participant UI as Streamlit UI
    participant O as Orchestrator
    participant MCP1 as MCP 1 (Ingestion)
    participant G as Gemini API
    participant OL as Ollama Local
    participant FS as File System
    participant DB as ChromaDB
    
    U->>UI: Upload litis.pdf + "Traba de Litis"
    UI->>O: Document upload request
    O->>MCP1: ingest_document(case, pdf, "traba_de_litis")
    
    Note over MCP1: Level 1: Raw Storage
    MCP1->>FS: Store original PDF in raw/
    
    Note over MCP1: Level 2: JSON Summary
    MCP1->>MCP1: Extract text with PyMuPDF
    MCP1->>G: Create structured summary
    alt Gemini Available
        G->>MCP1: JSON summary with analysis
    else Gemini Unavailable
        MCP1->>OL: Fallback to Ollama
        OL->>MCP1: Basic JSON summary
    end
    MCP1->>FS: Store JSON in json/
    
    Note over MCP1: Level 3: Vector Storage
    MCP1->>MCP1: Chunk text for embeddings
    MCP1->>G: Generate embeddings
    alt Gemini Available
        G->>MCP1: High-quality embeddings
    else Gemini Unavailable
        MCP1->>OL: Fallback embeddings
        OL->>MCP1: Local embeddings
    end
    MCP1->>DB: Store vectors with metadata
    
    MCP1->>O: Multi-level ingestion complete + stats
    O->>UI: Success with storage level details
    UI->>U: Display comprehensive upload success
```

### Pattern 2: Multi-Level Cross-Stage Analysis Workflow
```mermaid
sequenceDiagram
    participant U as User
    participant UI as Streamlit UI
    participant O as Orchestrator
    participant MCP2 as MCP 2 (Analysis)
    participant MCP3 as MCP 3 (Reports)
    participant G as Gemini API
    participant OL as Ollama Local
    participant DB as ChromaDB
    participant FS as File System
    
    U->>UI: "Find contradictions between testimonies and initial claims"
    UI->>O: Complex query request
    O->>MCP2: cross_stage_analysis(query, ["prueba", "traba_de_litis"])
    
    Note over MCP2: Level 3: Vector Search (Primary)
    MCP2->>DB: Semantic search stage="prueba" + testimonies
    MCP2->>DB: Semantic search stage="traba_de_litis" + claims
    
    alt Vector Search Successful
        MCP2->>G: Analyze contradictions with context
        alt Gemini Available
            G->>MCP2: Advanced contradiction analysis
        else Gemini Unavailable
            MCP2->>OL: Fallback analysis
            OL->>MCP2: Basic contradiction detection
        end
    else Vector Search Insufficient
        Note over MCP2: Level 2: JSON Fallback
        MCP2->>FS: Search JSON summaries for precise matches
        MCP2->>MCP2: Structured text analysis
        alt Still Insufficient
            Note over MCP2: Level 1: Raw Text Fallback
            MCP2->>FS: Direct text search in raw extractions
        end
    end
    
    MCP2->>O: Multi-level analysis results
    O->>MCP3: format_legal_response(results, "comparative_analysis")
    MCP3->>G: Format professional response
    alt Gemini Available
        G->>MCP3: Professionally formatted analysis
    else Gemini Unavailable
        MCP3->>OL: Basic formatting
        OL->>MCP3: Simple formatted response
    end
    MCP3->>O: Formatted response with source levels
    O->>UI: Final response with confidence indicators
    UI->>U: Display analysis with data source transparency
```

### Pattern 3: Stage-Specific Query Workflow
```mermaid
sequenceDiagram
    participant U as User
    participant UI as Streamlit UI
    participant O as Orchestrator
    participant MCP2 as MCP 2 (Analysis)
    participant MCP3 as MCP 3 (Reports)
    participant DB as ChromaDB
    
    U->>UI: "What evidence was presented in the prueba stage?"
    UI->>O: Stage-specific query
    O->>MCP2: semantic_search_by_stage(query, ["prueba"])
    MCP2->>DB: Search with stage filter
    MCP2->>O: Relevant documents
    O->>MCP3: format_legal_response(docs, "conversational")
    MCP3->>O: Formatted response
    O->>UI: Final answer
    UI->>U: Display evidence summary
```

## Error Handling

### Document Processing Errors
- PDF corruption or unreadable files
- Insufficient text content for processing
- ChromaDB connection failures
- Embedding generation timeouts

### API Integration Errors
- Google API key validation and quota limits
- Ollama service availability
- Network connectivity issues
- Model loading failures

### User Input Validation
- Case name format and uniqueness validation
- File type and size restrictions
- Stage selection validation
- Query input sanitization

### Recovery Strategies
- Graceful degradation for service unavailability
- Retry mechanisms for transient failures
- User-friendly error messages with actionable guidance
- Logging for debugging and monitoring

## Testing Strategy

### Unit Testing Focus Areas
1. **Configuration Module**
   - Environment variable loading
   - Constants validation
   - API key security

2. **Document Ingestion**
   - PDF text extraction accuracy
   - Chunking algorithm effectiveness
   - Embedding generation consistency
   - ChromaDB storage integrity

3. **Conversational Agent**
   - Graph state transitions
   - Node execution logic
   - Retrieval accuracy
   - Response generation quality

### Integration Testing
1. **End-to-End Document Processing**
   - Complete ingestion pipeline
   - Cross-component data flow
   - Persistence verification

2. **Conversational Flow**
   - Question-answer accuracy
   - Context preservation
   - Multi-turn conversations

### Performance Testing
1. **Document Processing Performance**
   - Large PDF handling
   - Batch processing efficiency
   - Memory usage optimization

2. **Query Response Time**
   - Retrieval speed
   - Generation latency
   - Concurrent user handling

### User Acceptance Testing
1. **Legal Professional Workflow**
   - Case creation and management
   - Document upload and categorization
   - Complex legal queries

2. **Interface Usability**
   - Navigation intuitiveness
   - Error handling clarity
   - Response comprehensiveness

## Security Considerations

### API Key Management
- Environment variable storage
- No hardcoded credentials
- Secure key rotation procedures

### Data Privacy
- Local data storage (no cloud transmission)
- Case data isolation
- Secure file handling

### Input Validation
- PDF file validation
- Query sanitization
- Path traversal prevention

## Performance Optimization

### Vector Storage Optimization
- Efficient ChromaDB indexing
- Optimal chunk size configuration
- Memory-efficient embedding storage

### Query Performance
- Retrieval result caching
- Similarity search optimization
- Response generation streaming

### Resource Management
- Memory usage monitoring
- Concurrent processing limits
- Garbage collection optimization