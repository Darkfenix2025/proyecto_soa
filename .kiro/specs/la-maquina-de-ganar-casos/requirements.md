# Requirements Document

## Introduction

"La Máquina de Ganar Casos" is a comprehensive desktop application designed to analyze complete legal case files from Argentine civil and labor courts (expedientes judiciales laborales y civiles), structure them intelligently, and enable conversational interaction with the processed documents. The system specializes in analyzing cases from Buenos Aires Province and Federal Capital courts, understanding their specific procedural stages and legal frameworks.

The system combines advanced AI agents with a modern Electron-based desktop interface to provide lawyers with powerful case analysis capabilities, strategic insights, and document interaction tools. The application supports folder-based expediente selection, allowing users to point to directories containing concatenated legal documents for batch processing.

The application extends the existing Python-based legal analysis system by adding a complete desktop frontend, expanding the agent swarm architecture for both civil and labor jurisdictions, and implementing a full RAG (Retrieval-Augmented Generation) system for document interaction.

## Requirements

### Requirement 1: Desktop Application Infrastructure

**User Story:** As a lawyer, I want a modern desktop application interface so that I can easily interact with the legal analysis system without using command-line tools.

#### Acceptance Criteria

1. WHEN the application starts THEN the system SHALL display an Electron-based desktop interface with HTML/CSS/JavaScript frontend
2. WHEN the application initializes THEN the system SHALL establish communication between the Electron frontend and Python backend via FastAPI server
3. WHEN the user opens the application THEN the system SHALL show a clean, professional interface with file selection, analysis, and results areas
4. IF the Python backend is not running THEN the system SHALL display appropriate error messages and connection status

### Requirement 2: File and Folder Processing Pipeline

**User Story:** As a lawyer, I want to select either individual expediente files or entire folders containing multiple concatenated cases so that I can efficiently process my legal documents in the most convenient way.

#### Acceptance Criteria

1. WHEN the user selects a .txt file containing a legal case THEN the system SHALL validate the file format and size
2. WHEN the user selects a folder THEN the system SHALL scan for concatenated .txt expediente files and display them for selection
3. WHEN the user clicks "Analizar Expediente" or "Procesar Seleccionados" THEN the system SHALL initiate the complete analysis pipeline using the existing orchestrator
4. WHEN analysis begins THEN the system SHALL display real-time progress logs in the GUI, showing progress for each file being processed
5. WHEN analysis completes THEN the system SHALL update the interface with structured results including case summary, procedural stages, and strategic recommendations
6. WHEN processing multiple files THEN the system SHALL provide a consolidated dashboard showing all processed cases with individual access to each analysis
7. IF analysis fails THEN the system SHALL display clear error messages and allow retry for individual files or the entire batch

### Requirement 3: Expanded Agent Swarm Architecture

**User Story:** As a legal analyst, I want the system to analyze all procedural stages of a case (not just the initial pleadings) so that I can get comprehensive insights into the entire case lifecycle.

#### Acceptance Criteria

1. WHEN processing evidence stage documents THEN the system SHALL analyze testimonial, expert, and documentary evidence using specialized agents
2. WHEN processing decision documents THEN the system SHALL extract key arguments, rulings, and cost decisions from judgments
3. WHEN processing appeal documents THEN the system SHALL identify and summarize appellant grievances and arguments
4. WHEN processing execution stage documents THEN the system SHALL track payment demands, garnishments, and collection activities
5. WHEN all stages are analyzed THEN the system SHALL generate a comprehensive strategic analysis with risk assessment and next steps

### Requirement 4: Conversational Document Interaction (RAG System)

**User Story:** As a lawyer, I want to ask questions about the analyzed case in natural language so that I can quickly find specific information and get contextual answers.

#### Acceptance Criteria

1. WHEN analysis is complete THEN the system SHALL enable a chat interface for document interaction
2. WHEN the user asks a question THEN the system SHALL use vector similarity search to find relevant document fragments
3. WHEN relevant fragments are found THEN the system SHALL generate contextual answers using the retrieved information
4. WHEN the user asks follow-up questions THEN the system SHALL maintain conversation context and provide coherent responses
5. IF no relevant information is found THEN the system SHALL inform the user that the question cannot be answered from the available documents

### Requirement 5: Intelligent Data Persistence and Continuous Learning

**User Story:** As a legal professional, I want the system to learn from each case analysis and build a comprehensive knowledge base so that future analyses become more accurate and insightful based on accumulated experience.

#### Acceptance Criteria

1. WHEN a case is analyzed THEN the system SHALL store structured JSON results with case metadata including jurisdiction, case type, procedural stages identified, and key legal concepts
2. WHEN document chunks are processed THEN the system SHALL store vector embeddings in a global knowledge base that accumulates across all processed cases
3. WHEN the user returns to a previously analyzed case THEN the system SHALL load existing analysis results and enable chat functionality with access to both case-specific and global knowledge
4. WHEN multiple cases are processed THEN the system SHALL identify patterns, similar cases, and recurring legal strategies across the knowledge base
5. WHEN analyzing new cases THEN the system SHALL leverage accumulated knowledge to provide more accurate procedural stage detection and strategic recommendations
6. WHEN similar cases are found THEN the system SHALL suggest relevant precedents and strategies from previously analyzed cases
7. IF storage operations fail THEN the system SHALL log errors and attempt recovery without losing analysis progress or accumulated knowledge

### Requirement 6: Multi-Provider AI Integration

**User Story:** As a system administrator, I want to configure different AI providers (local and remote) so that I can optimize performance and cost based on task requirements.

#### Acceptance Criteria

1. WHEN the system starts THEN it SHALL support both Ollama (local) and Google Gemini (API) providers
2. WHEN processing different task types THEN the system SHALL automatically select appropriate models (fast vs. complex reasoning)
3. WHEN using API providers THEN the system SHALL securely read API keys from environment configuration
4. WHEN a provider is unavailable THEN the system SHALL gracefully fallback or display appropriate error messages
5. IF model selection fails THEN the system SHALL use default fallback models and log the issue

### Requirement 7: Comprehensive Prompt System

**User Story:** As a legal AI specialist, I want all agent prompts to follow the established "Dual Architecture" philosophy so that the system maintains consistent high-quality legal reasoning across all analysis stages.

#### Acceptance Criteria

1. WHEN creating new agent prompts THEN the system SHALL base them on the existing prompt_v6_0.txt structure and philosophy
2. WHEN agents process different procedural stages THEN each SHALL have specialized prompts optimized for their specific analysis tasks
3. WHEN prompts are executed THEN they SHALL produce structured JSON outputs with clearly defined schemas
4. WHEN the strategic analysis agent runs THEN it SHALL synthesize all previous analyses into actionable recommendations
5. IF prompt loading fails THEN the system SHALL log the error and prevent execution of the affected agent

### Requirement 8: Real-time Progress Monitoring

**User Story:** As a user, I want to see real-time progress of the analysis process so that I understand what the system is doing and can estimate completion time.

#### Acceptance Criteria

1. WHEN analysis starts THEN the system SHALL display a progress log area in the GUI
2. WHEN each analysis stage begins THEN the system SHALL update the log with current stage information
3. WHEN agents complete their tasks THEN the system SHALL show completion status and timing information
4. WHEN errors occur THEN the system SHALL display them in the log with clear error descriptions
5. IF the process takes longer than expected THEN the system SHALL continue showing progress without timing out

### Requirement 9: Results Dashboard and Visualization

**User Story:** As a lawyer, I want to see analysis results in a well-organized dashboard so that I can quickly understand the case status and identify key action items.

#### Acceptance Criteria

1. WHEN analysis completes THEN the system SHALL display results in a structured dashboard layout
2. WHEN showing case summary THEN the system SHALL highlight current procedural status, key risks, and recommended actions
3. WHEN displaying procedural stages THEN the system SHALL organize information chronologically with clear stage identification
4. WHEN presenting strategic recommendations THEN the system SHALL prioritize actionable items and next steps
5. IF results are incomplete THEN the system SHALL clearly indicate which analyses succeeded and which failed

### Requirement 10: Multi-Jurisdiction and Case Type Support

**User Story:** As a lawyer practicing in Argentina, I want the system to correctly analyze both civil and labor cases from Buenos Aires Province and Federal Capital so that I can use the same tool for all my case types.

#### Acceptance Criteria

1. WHEN the user selects a case file THEN the system SHALL automatically detect whether it's a civil or labor case
2. WHEN processing Buenos Aires Province cases THEN the system SHALL recognize province-specific procedural stages and terminology
3. WHEN processing Federal Capital cases THEN the system SHALL adapt to federal jurisdiction procedures and court structures
4. WHEN analyzing civil cases THEN the system SHALL identify civil-specific stages like "vista de la causa", "llamamiento de autos", and civil evidence procedures
5. WHEN analyzing labor cases THEN the system SHALL recognize labor-specific stages like "audiencia de vista de causa", "homologación", and labor arbitration procedures
6. WHEN the case type is ambiguous THEN the system SHALL prompt the user to specify the jurisdiction and case type
7. IF jurisdiction-specific patterns are not found THEN the system SHALL use generic Argentine procedural analysis as fallback

### Requirement 11: Large Expediente Management and Intelligent Chunking

**User Story:** As a legal professional working with large expedientes (often 500+ pages), I want the system to intelligently divide these documents into manageable procedural stages so that analysis is efficient and memory usage is optimized.

#### Acceptance Criteria

1. WHEN processing expedientes larger than 50MB THEN the system SHALL use intelligent chunking based on procedural stage boundaries rather than arbitrary size limits
2. WHEN procedural stages are identified THEN the system SHALL prioritize processing based on case relevance and user-defined importance
3. WHEN memory usage approaches system limits THEN the system SHALL process stages sequentially and cache results to disk
4. WHEN a large expediente is processed THEN the system SHALL create a hierarchical summary structure with stage-level and document-level abstracts
5. WHEN similar procedural patterns are detected THEN the system SHALL use accumulated knowledge to improve stage boundary detection accuracy
6. IF stage detection fails for large sections THEN the system SHALL fall back to content-based chunking while maintaining procedural context
7. WHEN processing completes THEN the system SHALL provide a navigable document map showing all identified stages and their relationships

### Requirement 12: Continuous Learning and Knowledge Accumulation

**User Story:** As a legal AI system, I want to continuously improve my analysis capabilities by learning from each processed case so that I become more accurate and insightful over time.

#### Acceptance Criteria

1. WHEN a case analysis is completed THEN the system SHALL extract and store key legal patterns, procedural sequences, and strategic insights in a global knowledge base
2. WHEN processing new cases THEN the system SHALL query the accumulated knowledge to identify similar cases, relevant precedents, and proven strategies
3. WHEN procedural stage detection occurs THEN the system SHALL use historical patterns to improve boundary detection accuracy and reduce false positives
4. WHEN strategic recommendations are generated THEN the system SHALL incorporate lessons learned from similar cases and their outcomes
5. WHEN the knowledge base grows THEN the system SHALL automatically identify emerging legal trends and pattern changes across processed cases
6. WHEN user feedback is provided THEN the system SHALL incorporate corrections and improvements into the learning model
7. IF knowledge base queries become slow THEN the system SHALL implement intelligent indexing and caching to maintain performance

### Requirement 13: Folder-Based Expediente Management

**User Story:** As a legal professional, I want to select a folder containing concatenated expediente files so that I can process multiple cases efficiently without selecting files individually.

#### Acceptance Criteria

1. WHEN the user clicks "Seleccionar Carpeta" THEN the system SHALL open a folder selection dialog
2. WHEN a folder is selected THEN the system SHALL scan for .txt files containing concatenated expedientes
3. WHEN multiple expediente files are found THEN the system SHALL display a list with file names, sizes, and estimated case types
4. WHEN the user selects files from the list THEN the system SHALL allow batch processing or individual case selection
5. WHEN processing multiple files THEN the system SHALL show progress for each file separately
6. IF no valid expediente files are found THEN the system SHALL display a helpful message explaining the expected file format
7. WHEN batch processing completes THEN the system SHALL provide a summary dashboard showing results for all processed cases

### Requirement 14: System Architecture and Modularity

**User Story:** As a developer, I want the system to maintain clean separation between frontend, backend, and AI components so that the system is maintainable and extensible.

#### Acceptance Criteria

1. WHEN the system is deployed THEN it SHALL maintain clear separation between Electron frontend and Python backend
2. WHEN new agent types are added THEN they SHALL follow the established enjambre (swarm) pattern for organization
3. WHEN API endpoints are called THEN they SHALL provide consistent JSON responses with proper error handling
4. WHEN the system scales THEN it SHALL support concurrent processing and multiple case analyses
5. IF components fail THEN the system SHALL isolate failures and maintain functionality in unaffected areas