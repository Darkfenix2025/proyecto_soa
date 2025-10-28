# Implementation Plan

- [x] 1. Set up project structure and core configuration





  - Create modular directory structure for the legal case management system
  - Set up requirements.txt with all necessary dependencies
  - Implement configuration module with AI fallback system
  - _Requirements: 6.1, 6.2, 6.3_

- [x] 1.1 Create modular project directory structure


  - Create app/ directory with __init__.py
  - Create data/ directory for three-level storage
  - Set up modular structure for ingestion, analysis, and reporting modules
  - _Requirements: 6.1_

- [x] 1.2 Implement requirements.txt with core dependencies


  - Add Streamlit, LangGraph, LangChain dependencies
  - Include ChromaDB, PyMuPDF, and AI service libraries
  - Remove MCP protocol dependencies (not needed for modular approach)
  - _Requirements: 6.1_

- [x] 1.3 Create configuration module with AI fallback system


  - Implement environment variable loading for API keys
  - Define AI service configuration with Gemini primary and Ollama fallback
  - Define legal process stages hierarchy
  - Set up data directory and storage level constants
  - _Requirements: 6.1, 6.2, 6.3_

- [x] 2. Implement ingestion module for document processing





  - Create ingestion.py module with two-level document processing (raw + vectors)
  - Implement PDF processing pipeline with AI fallback
  - Set up ChromaDB integration with persistent storage
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 3.1, 3.2, 3.3, 3.4, 3.5_


- [x] 2.1 Create ingestion module foundation

  - Implement case directory setup with three-level structure
  - Create validation functions for case existence and document formats
  - Set up basic ingestion functions for direct Python calls
  - _Requirements: 1.1, 1.2, 1.3_

- [x] 2.2 Implement streamlined document processing pipeline


  - Level 1: Store original PDF files in raw directory
  - Level 3: Extract text, generate embeddings and store in ChromaDB
  - Make Level 2 (JSON summaries) an on-demand function for analysis module
  - _Requirements: 2.1, 2.2, 2.3, 3.1, 3.2_

- [x] 2.3 Integrate AI services with fallback system


  - Implement Gemini API integration for text analysis and embeddings
  - Create Ollama fallback for when Gemini is unavailable
  - Add automatic failover detection within ingestion functions
  - _Requirements: 2.5, 3.3, 6.1, 6.2_

- [x] 2.4 Implement ChromaDB persistent storage functions


  - Set up case-specific ChromaDB collections
  - Store document fragments with stage metadata
  - Implement efficient indexing for legal document retrieval
  - _Requirements: 3.4, 3.5_

- [ ]* 2.5 Create unit tests for ingestion module
  - Test PDF processing and text extraction functions
  - Verify two-level storage functionality
  - Test AI service fallback mechanisms
  - _Requirements: 2.1, 2.2, 2.3, 3.1, 3.2, 3.3_

- [x] 3. Implement analysis_tools module for search and reasoning



  - Create analysis_tools.py module with multi-level search capabilities
  - Implement stage-specific and cross-stage analysis functions
  - Set up semantic search with fallback to text searches and on-demand JSON generation
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 5.4, 5.5_

- [x] 3.1 Create analysis module foundation


  - Implement case-specific retriever creation functions
  - Create ChromaDB and file system access functions
  - Set up analysis tools for direct Python function calls
  - _Requirements: 4.1, 4.2_

- [x] 3.2 Implement multi-level search system with on-demand JSON


  - Level 3: Semantic search in vector database (primary)
  - Level 2: On-demand JSON summary generation when vector search insufficient
  - Level 1: Direct text search in raw extractions (last resort)
  - _Requirements: 4.2, 4.3_

- [x] 3.3 Create stage-specific search functionality


  - Implement filtering by legal process stages
  - Support sub-stage filtering for detailed queries
  - Create metadata-based search optimization
  - _Requirements: 4.2, 8.1, 8.2, 8.3, 8.4, 8.5_

- [x] 3.4 Implement cross-stage analysis capabilities


  - Create comparative analysis between different legal stages
  - Implement contradiction detection algorithms
  - Build entity relationship mapping across stages
  - _Requirements: 4.3, 4.4_

- [x] 3.5 Integrate document relevance evaluation


  - Use AI services to assess document relevance
  - Implement scoring and filtering mechanisms
  - Create quality control for search results
  - _Requirements: 4.3, 4.4_

- [x] 3.6 Create on-demand JSON summary generation


  - Implement function to generate structured JSON summaries when needed
  - Call from analysis functions when vector search needs enhancement
  - Cache generated summaries for future use
  - _Requirements: 4.2, 4.3_

- [ ]* 3.7 Create unit tests for analysis module
  - Test multi-level search functionality
  - Verify stage filtering and cross-stage analysis
  - Test on-demand JSON generation and AI service integration
  - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [x] 4. Implement reporting module for response formatting



  - Create reporting.py module for professional response formatting
  - Implement legal document formatting and citation systems
  - Set up export functionality for multiple formats
  - _Requirements: 4.4, 7.3, 7.4_

- [x] 4.1 Create reporting module foundation


  - Implement template system for legal document formatting
  - Create response structure definitions
  - Set up formatting functions for direct Python calls
  - _Requirements: 7.3, 7.4_

- [x] 4.2 Implement legal response formatting functions


  - Create conversational response formatter
  - Implement formal legal report generator
  - Build comparative analysis report templates
  - _Requirements: 4.4, 7.4_

- [x] 4.3 Create citation and reference system


  - Implement automatic citation generation from source documents
  - Create reference tracking across legal stages
  - Build metadata preservation in formatted responses
  - _Requirements: 4.4, 7.4_

- [x] 4.4 Implement export functionality


  - Support multiple export formats (PDF, Word, JSON)
  - Maintain legal document formatting standards
  - Create batch export capabilities for case summaries
  - _Requirements: 7.4_

- [ ]* 4.5 Create unit tests for reporting module
  - Test response formatting functionality
  - Verify citation and reference systems
  - Test export functionality across formats
  - _Requirements: 7.3, 7.4_

- [ ] 5. Implement core agent with LangGraph orchestration





  - Create agent.py as the core orchestrator that coordinates all modules
  - Implement LangGraph workflow for complex legal queries
  - Set up state management and routing logic with direct function calls
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [x] 5.1 Create LangGraph state definition and nodes


  - Define GraphState with case context and module results
  - Implement ingestion node that calls ingestion.py functions directly
  - Create analysis node that calls analysis_tools.py functions directly
  - Build formatting node that calls reporting.py functions directly
  - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [x] 5.2 Implement direct module communication


  - Import and call functions from ingestion, analysis_tools, and reporting modules
  - Implement error handling and retry logic for function calls
  - Set up module availability checking
  - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [x] 5.3 Create workflow routing and orchestration


  - Implement conditional routing based on query type
  - Create workflow patterns for different legal analysis scenarios
  - Build state management for multi-step processes
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [x] 5.4 Implement graph compilation and execution


  - Create graph compilation with optimized execution paths
  - Implement sequential processing with proper error handling
  - Set up logging for workflow execution
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [ ]* 5.5 Create integration tests for core agent
  - Test end-to-end workflows with all modules
  - Verify error handling and fallback mechanisms
  - Test complex legal analysis scenarios
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [x] 6. Implement Streamlit user interface





  - Create comprehensive web interface for legal case management
  - Implement case management, document upload, and conversational features
  - Integrate with core agent for seamless user experience
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 2.3, 2.4, 5.1, 5.2, 5.3, 5.4, 5.5, 7.1, 7.2, 7.3, 7.4, 7.5, 7.6_

- [x] 6.1 Create case management interface


  - Implement new case creation with validation using ingestion module functions
  - Create case selection dropdown with existing cases
  - Display case statistics and document counts
  - Show three-level storage information
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 5.1, 5.2_


- [x] 6.2 Implement document upload interface

  - Create PDF file uploader with validation
  - Implement hierarchical legal stage selection
  - Show real-time processing progress from ingestion module
  - Display upload confirmation with storage level details
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 8.1, 8.2, 8.3, 8.4, 8.5, 7.1, 7.2, 7.4_

- [x] 6.3 Create advanced query interface


  - Implement query type selection (single stage, cross-stage, contradiction analysis)
  - Create stage filter selection for targeted searches
  - Build complex query builder for legal analysis
  - Provide query examples and templates
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 7.2, 7.3_

- [x] 6.4 Implement conversational chat interface


  - Create chat history display with session persistence
  - Implement real-time response generation via core agent
  - Show which modules were used for each response
  - Display confidence indicators and data source transparency
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 7.3, 7.4, 7.5_

- [x] 6.5 Integrate error handling and user feedback


  - Implement comprehensive error handling for all operations
  - Create user-friendly error messages with actionable guidance
  - Show AI service status (Gemini/Ollama availability)
  - Provide fallback notifications when services are degraded
  - _Requirements: 6.4, 7.1, 7.2, 7.3, 7.4_

- [ ]* 6.6 Create UI integration tests
  - Test case management workflows
  - Verify document upload and processing flows
  - Test conversational interface with various query types
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [x] 7. System integration and deployment preparation




  - Integrate all modules and test end-to-end functionality
  - Set up logging, monitoring, and error handling
  - Create deployment documentation and startup procedures
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 7.1 Create application startup procedures


  - Implement single application startup with all modules
  - Create AI service availability checks (Gemini/Ollama)
  - Set up data directory initialization
  - _Requirements: 6.1, 6.2, 6.3_

- [x] 7.2 Implement comprehensive logging and monitoring


  - Set up structured logging across all modules
  - Create performance monitoring for AI service usage
  - Implement error tracking and module execution monitoring
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [x] 7.3 Create deployment documentation


  - Write installation and setup instructions
  - Document API key configuration and AI service setup
  - Create troubleshooting guide for common issues
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [ ]* 7.4 Perform end-to-end system testing
  - Test complete legal case workflows
  - Verify AI service fallback mechanisms
  - Test modular integration and performance
  - _Requirements: 1.1, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1_