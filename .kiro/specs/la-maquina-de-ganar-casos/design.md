# Design Document

## Overview

"La Máquina de Ganar Casos" is architected as an intelligent, self-improving hybrid desktop application that combines Python-based AI agents with a modern Electron frontend. The system specializes in analyzing Argentine civil and labor court cases from Buenos Aires Province and Federal Capital, with advanced capabilities for handling large expedientes and continuous learning from processed cases.

The system features intelligent document chunking based on procedural stages, multi-jurisdictional support, and a global knowledge base that accumulates legal patterns and strategies across all processed cases. This enables the system to provide increasingly accurate analysis and strategic recommendations over time.

The architecture follows a four-tier design with continuous learning capabilities:
- **Presentation Layer**: Electron-based desktop application with HTML/CSS/JavaScript
- **Business Logic Layer**: Python FastAPI server with expanded agent swarms and jurisdiction-specific processing
- **Intelligence Layer**: Continuous learning system with global knowledge base and pattern recognition
- **Data Layer**: PostgreSQL for structured data, ChromaDB for vector embeddings, and global knowledge accumulation

## Architecture

### System Architecture Diagram

```mermaid
graph TB
    subgraph "Desktop Application (Electron)"
        UI[User Interface]
        FolderSelector[Folder Selector]
        BatchProcessor[Batch Processor UI]
        Renderer[Renderer Process]
        Main[Main Process]
    end
    
    subgraph "Python Backend"
        API[FastAPI Server]
        PreProcessor[Enhanced Pre-Processor]
        Orchestrator[Learning-Enhanced Orchestrator]
        JurisdictionDetector[Jurisdiction Detector]
        
        subgraph "Agent Swarms"
            Litis[Litis Enjambre]
            Prueba[Prueba Enjambre]
            Decision[Decision Enjambre]
            Apelacion[Apelacion Enjambre]
            Ejecucion[Ejecucion Enjambre]
            Estrategia[Enhanced Estrategia Enjambre]
        end
        
        Chat[Enhanced Chat Module]
        FileReader[Intelligent File Reader]
        LargeDocHandler[Large Document Handler]
    end
    
    subgraph "Intelligence Layer"
        KnowledgeExtractor[Knowledge Extractor]
        PatternRecognizer[Pattern Recognizer]
        SimilarityEngine[Case Similarity Engine]
        LearningEngine[Continuous Learning Engine]
    end
    
    subgraph "AI Providers"
        Ollama[Ollama Local]
        Gemini[Google Gemini API]
    end
    
    subgraph "Data Storage"
        PG[(PostgreSQL)]
        GlobalKB[(Global Knowledge Base)]
        CaseChroma[(Case-Specific ChromaDB)]
        GlobalChroma[(Global ChromaDB)]
        Files[JSON Files]
    end
    
    UI --> FolderSelector
    UI --> BatchProcessor
    UI --> Renderer
    Renderer --> API
    API --> JurisdictionDetector
    API --> PreProcessor
    PreProcessor --> LargeDocHandler
    LargeDocHandler --> Orchestrator
    Orchestrator --> FileReader
    FileReader --> Litis
    Orchestrator --> Prueba
    Orchestrator --> Decision
    Orchestrator --> Apelacion
    Orchestrator --> Ejecucion
    Orchestrator --> Estrategia
    
    Orchestrator --> KnowledgeExtractor
    KnowledgeExtractor --> PatternRecognizer
    PatternRecognizer --> LearningEngine
    LearningEngine --> GlobalKB
    
    Estrategia --> SimilarityEngine
    SimilarityEngine --> GlobalChroma
    
    Litis --> Ollama
    Litis --> Gemini
    Chat --> CaseChroma
    Chat --> GlobalChroma
    Chat --> Ollama
    
    Orchestrator --> PG
    Orchestrator --> CaseChroma
    KnowledgeExtractor --> GlobalChroma
    Orchestrator --> Files
```

### Communication Flow

1. **File/Folder Selection**: User selects individual files or folders containing concatenated expedientes through Electron UI
2. **Jurisdiction Detection**: System automatically detects case type (civil/labor) and jurisdiction (Buenos Aires/Federal Capital)
3. **Large Document Assessment**: System evaluates document size and complexity for intelligent processing strategy
4. **Enhanced Document Mapping**: Pre-processor maps document structure using accumulated knowledge patterns
5. **Intelligent Chunking**: Large Document Handler applies procedural stage-based chunking for memory efficiency
6. **Knowledge-Enhanced Loading**: Orchestrator loads targeted sections while querying global knowledge base for similar cases
7. **Agent Orchestration**: Master orchestrator dispatches specialized agents with jurisdiction-specific prompts and historical context
8. **AI Processing**: Agents invoke appropriate AI models with enhanced prompts based on accumulated legal knowledge
9. **Knowledge Extraction**: System extracts legal patterns, strategies, and insights for global knowledge base
10. **Multi-Layer Persistence**: Results stored in PostgreSQL, case-specific ChromaDB, global knowledge base, and JSON files
11. **Enhanced Results Display**: Structured analysis with similar case suggestions and strategic recommendations
12. **Intelligent Chat Interaction**: RAG system with access to both case-specific and global legal knowledge

## Components and Interfaces

### Frontend Components (Electron)

#### Main Process (`main.js`)
- **Responsibility**: Application lifecycle, window management, security
- **Key Functions**:
  - `createWindow()`: Initialize main application window
  - `setupIPC()`: Configure inter-process communication
  - `checkBackendConnection()`: Verify Python backend availability

#### Renderer Process (`renderer.js`)
- **Responsibility**: UI logic, API communication, state management, batch processing
- **Key Functions**:
  - `selectFile()`: Handle individual file selection dialog
  - `selectFolder()`: Handle folder selection and expediente scanning
  - `displayFileList()`: Show scanned files with metadata and selection options
  - `startAnalysis()`: Initiate single or batch analysis pipeline
  - `pollProgress()`: Monitor analysis progress for single/multiple files
  - `displayResults()`: Render analysis results with similar case suggestions
  - `handleChat()`: Manage enhanced chat interactions with global knowledge
  - `showSimilarCases()`: Display similar cases and precedents

#### User Interface (`index.html` + `style.css`)
- **Layout Sections**:
  - Dual file/folder selection area with drag-and-drop support
  - Expediente list display with batch selection capabilities
  - Analysis control buttons for single and batch processing
  - Real-time progress log display with per-file tracking
  - Enhanced results dashboard with similar cases and strategic insights
  - Advanced chat interface with source attribution and knowledge base access
  - Knowledge accumulation indicators and system learning status

### Backend Components (Python)

#### FastAPI Server (`api_server.py`)
- **Endpoints**:
  - `POST /analizar`: Start single document analysis
  - `POST /analizar_lote`: Start batch document analysis
  - `POST /escanear_carpeta`: Scan folder for expediente files
  - `GET /status/{job_id}`: Get analysis progress (single or batch)
  - `GET /results/{job_id}`: Retrieve analysis results with similar cases
  - `POST /chat`: Process enhanced chat queries with global knowledge
  - `GET /casos_similares/{job_id}`: Get similar cases and precedents
  - `GET /conocimiento_global`: Get global knowledge base statistics
  - `GET /health`: System health check

#### Enhanced Pre-Processor (`pre_processor.py`)
- **Responsibility**: Intelligent document structure mapping with learning capabilities
- **Key Methods**:
  - `mapear_expediente(ruta_archivo: str, usar_conocimiento: bool = True) -> dict`: Scan file using accumulated patterns
  - `detectar_jurisdiccion(contenido: str) -> dict`: Identify case type and jurisdiction
  - `_buscar_patrones_mejorados()`: Use historical patterns for better boundary detection
  - `_calcular_posiciones_inteligentes()`: Calculate positions with confidence scoring
  - `evaluar_tamaño_documento()`: Assess document size for processing strategy
- **Learning Integration**: Uses accumulated knowledge to improve pattern recognition
- **Enhanced Output Format**: 
  ```json
  {
    "metadata": {"case_type": "laboral", "jurisdiction": "buenos_aires", "confidence": 0.95},
    "size_info": {"total_bytes": 5000000, "processing_strategy": "chunked"},
    "stages": {
      "demanda": {"start": 0, "end": 749999, "confidence": 0.98},
      "contestacion": {"start": 750000, "end": 1200000, "confidence": 0.92}
    }
  }
  ```

#### Learning-Enhanced Orchestrator (`orchestrator.py`)
- **Responsibility**: Coordinate analysis with knowledge integration and learning
- **Key Methods**:
  - `process_document(ruta_archivo: str, batch_mode: bool = False)`: Enhanced analysis pipeline
  - `consultar_casos_similares()`: Query global knowledge base for similar cases
  - `load_stage_content_inteligente()`: Load sections with historical context
  - `dispatch_agents_mejorados()`: Route content with jurisdiction-specific prompts
  - `extraer_conocimiento()`: Extract patterns and insights for global knowledge base
  - `aggregate_results_enriquecidos()`: Combine outputs with strategic recommendations
- **Learning Integration**: Continuously improves analysis based on accumulated knowledge
- **Memory Management**: Intelligent chunking for large documents with stage-based processing

#### Intelligent File Reader (`file_reader.py`)
- **Responsibility**: Efficient partial file reading with jurisdiction awareness
- **Key Methods**:
  - `read_section(file_path: str, start: int, end: int) -> str`: Read specific file section
  - `validate_encoding()`: Ensure proper text encoding handling
  - `handle_boundary_words()`: Manage word boundaries at section edges
  - `detect_jurisdiction_patterns()`: Identify Buenos Aires vs Federal Capital patterns
- **Enhanced Pattern Recognition**:
  - Civil Cases: Vista de la causa, Llamamiento de autos, Alegatos civiles
  - Labor Cases: Audiencia de vista de causa, Homologación, Arbitraje laboral
  - Buenos Aires Province: Province-specific terminology and procedures
  - Federal Capital: Federal jurisdiction procedures and court structures

#### Large Document Handler (`large_doc_handler.py`)
- **Responsibility**: Intelligent processing of large expedientes (>50MB)
- **Key Methods**:
  - `assess_document_size(file_path: str) -> dict`: Evaluate processing strategy
  - `chunk_by_procedural_stages(mapping: dict) -> list`: Create stage-based chunks
  - `monitor_memory_usage()`: Track and optimize memory consumption
  - `create_hierarchical_summary(chunks: list) -> dict`: Generate multi-level summaries
- **Processing Strategies**:
  - Sequential stage processing for memory efficiency
  - Intelligent caching of intermediate results
  - Priority-based processing for relevant stages

#### Jurisdiction Detector (`jurisdiction_detector.py`)
- **Responsibility**: Automatic detection of case type and jurisdiction
- **Key Methods**:
  - `detect_case_type(content: str) -> str`: Identify civil vs labor case
  - `detect_jurisdiction(content: str) -> str`: Identify Buenos Aires vs Federal Capital
  - `extract_court_info(content: str) -> dict`: Extract court and judge information
  - `validate_detection_confidence(results: dict) -> float`: Assess detection accuracy
- **Pattern Libraries**:
  - Civil case indicators and terminology
  - Labor case specific language and procedures
  - Buenos Aires Province court patterns
  - Federal Capital jurisdiction markers

### Agent Swarms (Enjambres)

#### Litis Enjambre (Existing - Enhanced)
- **Agents**: Demanda, Contestación, Réplica, Síntesis
- **Output**: Structured analysis of case pleadings and disputed issues

#### Prueba Enjambre (New)
- **Agents**:
  - `analizar_prueba_testimonial()`: Extract key points from witness testimony
  - `analizar_prueba_pericial()`: Analyze expert witness reports
  - `analizar_prueba_documental()`: Process documentary evidence
- **Output**: Comprehensive evidence analysis with strength assessment

#### Decision Enjambre (New)
- **Agents**:
  - `analizar_alegatos()`: Summarize final arguments from both parties
  - `analizar_sentencia()`: Extract ruling, reasoning, and cost decisions
- **Output**: Decision analysis with appeal potential assessment

#### Apelacion Enjambre (New)
- **Agents**:
  - `analizar_recurso_apelacion()`: Identify and categorize appellant grievances
- **Output**: Appeal analysis with success probability estimation

#### Ejecucion Enjambre (New)
- **Agents**:
  - `analizar_etapa_ejecucion()`: Track collection activities and payment status
- **Output**: Execution stage analysis with recovery recommendations

#### Estrategia Enjambre (Enhanced)
- **Agents**:
  - `generar_analisis_global()`: Meta-analysis with historical case context
  - `sugerir_casos_similares()`: Identify and recommend similar cases
  - `evaluar_precedentes()`: Analyze relevant legal precedents
- **Output**: Enhanced strategic recommendations with similar case insights and precedent analysis

### Intelligence Layer Components

#### Knowledge Extractor (`knowledge_extractor.py`)
- **Responsibility**: Extract and structure legal knowledge from analyzed cases
- **Key Methods**:
  - `extract_legal_patterns(analysis_results: dict) -> dict`: Identify recurring legal patterns
  - `extract_procedural_sequences(stages: dict) -> list`: Map common procedural flows
  - `extract_strategic_insights(estrategia_results: dict) -> dict`: Capture strategic patterns
  - `categorize_case_outcomes(results: dict) -> dict`: Classify case results and success factors
- **Knowledge Categories**:
  - Procedural stage patterns and sequences
  - Legal argument structures and effectiveness
  - Strategic approaches and their outcomes
  - Jurisdictional differences and preferences

#### Pattern Recognizer (`pattern_recognizer.py`)
- **Responsibility**: Identify and learn from legal patterns across cases
- **Key Methods**:
  - `analyze_procedural_patterns(cases: list) -> dict`: Find common procedural sequences
  - `identify_successful_strategies(cases: list) -> dict`: Recognize winning approaches
  - `detect_jurisdictional_preferences(cases: list) -> dict`: Learn court-specific patterns
  - `update_pattern_library(new_patterns: dict)`: Continuously update pattern database
- **Pattern Types**:
  - Successful legal arguments by case type
  - Effective evidence presentation strategies
  - Optimal procedural timing and sequencing
  - Judge and court behavioral patterns

#### Case Similarity Engine (`similarity_engine.py`)
- **Responsibility**: Find and rank similar cases for strategic insights
- **Key Methods**:
  - `find_similar_cases(current_case: dict, threshold: float = 0.8) -> list`: Identify similar cases
  - `calculate_case_similarity(case1: dict, case2: dict) -> float`: Compute similarity score
  - `extract_relevant_precedents(similar_cases: list) -> dict`: Find applicable precedents
  - `generate_strategic_recommendations(similar_cases: list) -> dict`: Suggest strategies
- **Similarity Factors**:
  - Legal issues and disputed points
  - Procedural stage patterns
  - Evidence types and strength
  - Case outcomes and strategic approaches

#### Continuous Learning Engine (`learning_engine.py`)
- **Responsibility**: Continuously improve system performance based on accumulated data
- **Key Methods**:
  - `update_stage_detection_models(feedback: dict)`: Improve procedural stage recognition
  - `refine_strategic_recommendations(outcomes: dict)`: Enhance strategy suggestions
  - `optimize_pattern_recognition(new_data: dict)`: Improve pattern detection accuracy
  - `incorporate_user_feedback(feedback: dict)`: Learn from user corrections and preferences
- **Learning Mechanisms**:
  - Reinforcement learning from case outcomes
  - Pattern frequency analysis and weighting
  - User feedback incorporation and validation
  - Continuous model parameter optimization

### Enhanced Chat Module (RAG System)

#### Enhanced Vector Search Engine
- **Technology**: Dual ChromaDB setup with sentence-transformers embeddings
- **Databases**:
  - Case-specific ChromaDB for individual case queries
  - Global ChromaDB for cross-case knowledge and similar case identification
- **Features**:
  - Multi-level semantic similarity search (case-specific and global)
  - Advanced metadata filtering by procedural stage, jurisdiction, and case type
  - Relevance scoring with confidence intervals
  - Similar case identification and precedent matching

#### Enhanced Query Processing Pipeline
1. **Query Analysis**: Determine if query is case-specific or requires global knowledge
2. **Dual Vectorization**: Convert user question to embeddings for both databases
3. **Multi-Source Search**: Query both case-specific and global knowledge bases
4. **Context Assembly**: Combine retrieved fragments with similar case insights
5. **Knowledge Integration**: Incorporate relevant patterns and precedents
6. **Enhanced Response Generation**: Generate contextual answers with strategic insights
7. **Multi-Source Attribution**: Link answers to specific documents and similar cases

## Data Models

### Enhanced Analysis Result Schema
```json
{
  "job_id": "string",
  "status": "pending|mapping|processing|completed|failed",
  "created_at": "datetime",
  "completed_at": "datetime",
  "document_info": {
    "filename": "string",
    "file_path": "string",
    "size_bytes": "integer",
    "processing_time_seconds": "float",
    "processing_strategy": "normal|chunked|large_document"
  },
  "jurisdiction_info": {
    "case_type": "civil|laboral",
    "jurisdiction": "buenos_aires|capital_federal",
    "court_info": {"object"},
    "detection_confidence": "float"
  },
  "document_mapping": {
    "stages_identified": ["array of strings"],
    "stage_boundaries": {"stage": {"start": "int", "end": "int", "confidence": "float"}},
    "mapping_confidence": "float",
    "total_stages": "integer",
    "knowledge_enhanced": "boolean"
  },
  "analysis_results": {
    "litis": {"object"},
    "prueba": {"object"},
    "decision": {"object"},
    "apelacion": {"object"},
    "ejecucion": {"object"},
    "estrategia": {"object"}
  },
  "similar_cases": [
    {
      "case_id": "string",
      "similarity_score": "float",
      "key_similarities": ["array of strings"],
      "strategic_insights": "string"
    }
  ],
  "extracted_knowledge": {
    "legal_patterns": ["array of objects"],
    "procedural_insights": ["array of objects"],
    "strategic_recommendations": ["array of objects"]
  },
  "chat_enabled": "boolean",
  "vector_collection_id": "string",
  "global_knowledge_updated": "boolean"
}
```

### Enhanced Chat Message Schema
```json
{
  "message_id": "string",
  "job_id": "string",
  "user_query": "string",
  "system_response": "string",
  "query_type": "case_specific|global_knowledge|similar_cases",
  "retrieved_sources": [
    {
      "chunk_id": "string",
      "content": "string",
      "stage": "string",
      "relevance_score": "float",
      "source_type": "current_case|similar_case|global_knowledge"
    }
  ],
  "similar_cases_referenced": [
    {
      "case_id": "string",
      "relevance": "string",
      "key_insights": "string"
    }
  ],
  "knowledge_base_insights": ["array of strings"],
  "timestamp": "datetime"
}
```

### Enhanced Vector Document Schema
```json
{
  "chunk_id": "string",
  "job_id": "string",
  "content": "string",
  "embedding": ["array of floats"],
  "metadata": {
    "stage": "string",
    "chunk_index": "integer",
    "source_file": "string",
    "case_type": "civil|laboral",
    "jurisdiction": "buenos_aires|capital_federal",
    "legal_concepts": ["array of strings"],
    "processed_at": "datetime"
  }
}
```

### Global Knowledge Schema
```json
{
  "knowledge_id": "string",
  "knowledge_type": "legal_pattern|procedural_sequence|strategic_insight",
  "content": {
    "pattern_description": "string",
    "frequency": "integer",
    "success_rate": "float",
    "applicable_contexts": ["array of strings"]
  },
  "source_cases": ["array of case_ids"],
  "jurisdiction_specific": "boolean",
  "case_type_specific": "boolean",
  "confidence_score": "float",
  "last_updated": "datetime",
  "usage_count": "integer"
}
```

### Case Similarity Schema
```json
{
  "similarity_id": "string",
  "case_a_id": "string",
  "case_b_id": "string",
  "similarity_score": "float",
  "similarity_factors": {
    "legal_issues": "float",
    "procedural_stages": "float",
    "evidence_types": "float",
    "strategic_approaches": "float"
  },
  "key_similarities": ["array of strings"],
  "strategic_insights": "string",
  "computed_at": "datetime"
}
```

### Batch Processing Schema
```json
{
  "batch_id": "string",
  "status": "pending|processing|completed|failed",
  "created_at": "datetime",
  "completed_at": "datetime",
  "folder_path": "string",
  "total_files": "integer",
  "processed_files": "integer",
  "failed_files": "integer",
  "individual_jobs": [
    {
      "job_id": "string",
      "filename": "string",
      "status": "string",
      "processing_time": "float"
    }
  ],
  "batch_summary": {
    "total_cases_by_type": {"civil": "int", "laboral": "int"},
    "total_cases_by_jurisdiction": {"buenos_aires": "int", "capital_federal": "int"},
    "knowledge_patterns_discovered": "integer",
    "similar_cases_identified": "integer"
  }
}
```

## Error Handling

### Frontend Error Management
- **Connection Errors**: Display backend connectivity status
- **File Validation**: Check file format and size before upload
- **Analysis Failures**: Show detailed error messages with retry options
- **Chat Errors**: Handle query failures gracefully with fallback responses

### Backend Error Handling
- **Agent Failures**: Isolate failed agents, continue with successful ones
- **AI Provider Errors**: Automatic fallback between Ollama and Gemini
- **Storage Errors**: Retry mechanisms for database and file operations
- **Resource Exhaustion**: Queue management and resource monitoring

### Error Recovery Strategies
- **Partial Analysis**: Allow completion with subset of successful agents
- **Checkpoint System**: Save intermediate results to enable resume
- **Graceful Degradation**: Maintain core functionality when components fail
- **User Notification**: Clear error communication with actionable guidance

## Testing Strategy

### Unit Testing
- **Agent Functions**: Test each agent with sample legal documents
- **API Endpoints**: Validate request/response handling and error cases
- **Vector Operations**: Test embedding generation and similarity search
- **UI Components**: Test user interactions and state management

### Integration Testing
- **End-to-End Pipeline**: Full document analysis workflow
- **AI Provider Integration**: Test both Ollama and Gemini connections
- **Database Operations**: Verify data persistence and retrieval
- **Frontend-Backend Communication**: Test API integration

### Performance Testing
- **Document Processing**: Test with various document sizes
- **Concurrent Analysis**: Multiple simultaneous document processing
- **Vector Search Performance**: Query response time optimization
- **Memory Usage**: Monitor resource consumption during analysis

### User Acceptance Testing
- **Legal Professional Workflow**: Test with real legal documents
- **UI/UX Validation**: Ensure intuitive interface design
- **Analysis Quality**: Validate accuracy of legal analysis outputs
- **Chat Functionality**: Test conversational interaction quality

## Security Considerations

### Data Protection
- **Local Processing**: Sensitive legal documents processed locally
- **API Key Security**: Secure storage of external API credentials
- **Data Encryption**: Encrypt stored analysis results and embeddings
- **Access Control**: Implement user authentication for multi-user scenarios

### System Security
- **Electron Security**: Implement context isolation and secure defaults
- **API Security**: Rate limiting and input validation
- **File System Access**: Restrict file operations to designated directories
- **Network Security**: HTTPS for external API communications

## Performance Optimization

### Memory Efficiency
- **Streaming File Processing**: Process large documents without loading entire content
- **Selective Content Loading**: Load only required document sections for analysis
- **Chunk-based Pre-processing**: Scan documents in configurable chunk sizes
- **Memory Monitoring**: Track and optimize memory usage during processing

### Processing Efficiency
- **Parallel Agent Execution**: Concurrent processing of independent stages
- **Model Selection**: Automatic selection of appropriate AI models by task complexity
- **Caching Strategy**: Cache frequently accessed analysis results and document mappings
- **Resource Management**: Monitor and optimize memory usage

### User Experience
- **Progressive Loading**: Display results as they become available
- **Background Processing**: Non-blocking analysis execution
- **Responsive UI**: Maintain interface responsiveness during processing
- **Offline Capability**: Core functionality available without internet connection

## Deployment Architecture

### Development Environment
- **Python Backend**: Local development server with hot reload
- **Electron Frontend**: Development build with debugging enabled
- **Database Setup**: Local PostgreSQL and ChromaDB instances
- **AI Models**: Local Ollama installation with required models

### Production Packaging
- **Electron Distribution**: Platform-specific installers (Windows, macOS, Linux)
- **Python Bundling**: Embedded Python runtime with all dependencies
- **Database Packaging**: Portable database files for user data
- **Model Distribution**: Optional local model downloads during installation

### System Requirements
- **Minimum Hardware**: 8GB RAM, 4GB storage, dual-core processor
- **Recommended Hardware**: 16GB RAM, 10GB storage, quad-core processor
- **Operating Systems**: Windows 10+, macOS 10.15+, Ubuntu 18.04+
- **Network**: Internet connection for API providers and model downloads