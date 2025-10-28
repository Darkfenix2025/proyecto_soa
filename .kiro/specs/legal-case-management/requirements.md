# Requirements Document

## Introduction

El sistema de gestión y análisis conversacional de expedientes jurídicos es una aplicación basada en IA que permite a los usuarios crear casos legales, cargar documentos PDF de diferentes etapas procesales, y realizar consultas conversacionales complejas sobre el contenido de los expedientes. El sistema utiliza LangGraph para el procesamiento conversacional, ChromaDB para almacenamiento vectorial, y Streamlit para la interfaz de usuario.

## Glossary

- **Legal_Case_System**: El sistema completo de gestión y análisis conversacional de expedientes jurídicos
- **Case**: Una entidad que representa un expediente jurídico completo con sus documentos asociados
- **Document**: Un archivo PDF que representa una etapa procesal específica dentro de un caso
- **Stage_Tag**: Una etiqueta que identifica la etapa procesal de un documento según las siguientes categorías: Traba de Litis (demanda, contestación, réplica, dúplica, reconvención, contestación reconvención), Medidas Cautelares, Prueba (documental, informativa, pericial, testimonial, impugnaciones testimonios, impugnaciones pericias, confesional), Alegatos (actora, demandada), Sentencia, Apelación (actora, demandada), Ejecución de Sentencia
- **Vector_Store**: Base de datos ChromaDB que almacena representaciones vectoriales de los documentos
- **Conversational_Agent**: Agente basado en LangGraph que responde preguntas sobre los expedientes
- **Document_Fragment**: Fragmento de texto extraído de un documento PDF para procesamiento vectorial
- **Retriever**: Componente que busca información relevante en el almacén vectorial

## Requirements

### Requirement 1

**User Story:** As a legal professional, I want to create new legal cases, so that I can organize and manage different legal proceedings separately.

#### Acceptance Criteria

1. WHEN a user provides a case name, THE Legal_Case_System SHALL create a new Case with the specified name
2. THE Legal_Case_System SHALL create a directory structure for each Case containing subdirectories for raw documents, JSON summaries, and vector storage
3. THE Legal_Case_System SHALL validate that the case name is unique before creating the Case
4. THE Legal_Case_System SHALL display confirmation when a Case is successfully created
5. THE Legal_Case_System SHALL store all Case data in a persistent data directory

### Requirement 2

**User Story:** As a legal professional, I want to upload PDF documents to specific cases with stage tags, so that I can build a comprehensive digital record of legal proceedings.

#### Acceptance Criteria

1. WHEN a user selects a Case and uploads a PDF document, THE Legal_Case_System SHALL store the original document in the Case's raw directory
2. THE Legal_Case_System SHALL extract text content from the uploaded PDF document
3. WHEN processing a document, THE Legal_Case_System SHALL divide the extracted text into manageable Document_Fragments
4. THE Legal_Case_System SHALL associate each Document with a Stage_Tag selected from the predefined legal process stages: Traba de Litis, Medidas Cautelares, Prueba, Alegatos, Sentencia, Apelación, or Ejecución de Sentencia
5. THE Legal_Case_System SHALL generate vector embeddings for each Document_Fragment using the configured embedding model

### Requirement 3

**User Story:** As a legal professional, I want the system to automatically store document information in multiple formats, so that I can access both original files and processed data efficiently.

#### Acceptance Criteria

1. THE Legal_Case_System SHALL store each uploaded document in three formats: original PDF, structured JSON summary, and vector representation
2. THE Legal_Case_System SHALL create embeddings using OllamaEmbeddings with the nomic-embed-text model
3. THE Legal_Case_System SHALL store vector embeddings in a persistent ChromaDB collection specific to each Case
4. THE Legal_Case_System SHALL include metadata for each Document_Fragment containing the Stage_Tag and source filename
5. THE Legal_Case_System SHALL maintain data persistence across application restarts

### Requirement 4

**User Story:** As a legal professional, I want to ask complex questions about my legal cases through a conversational interface, so that I can quickly find relevant information across multiple documents and stages.

#### Acceptance Criteria

1. WHEN a user selects a Case, THE Legal_Case_System SHALL provide access to a conversational interface for that specific Case
2. WHEN a user asks a question, THE Conversational_Agent SHALL retrieve relevant Document_Fragments from the Case's Vector_Store
3. THE Conversational_Agent SHALL evaluate the relevance of retrieved documents before generating responses
4. THE Conversational_Agent SHALL generate comprehensive answers using the Gemini language model
5. THE Legal_Case_System SHALL maintain conversation history within the user session

### Requirement 5

**User Story:** As a legal professional, I want to switch between different cases and manage multiple legal proceedings, so that I can work efficiently on various matters.

#### Acceptance Criteria

1. THE Legal_Case_System SHALL display a list of all existing Cases for user selection
2. WHEN a user selects a different Case, THE Legal_Case_System SHALL switch the context to the selected Case
3. THE Legal_Case_System SHALL show case-specific document upload and conversation interfaces only when a Case is selected
4. THE Legal_Case_System SHALL maintain separate data and conversation contexts for each Case
5. THE Legal_Case_System SHALL prevent cross-contamination of data between different Cases

### Requirement 6

**User Story:** As a legal professional, I want the system to handle API keys and configuration securely, so that I can use external AI services without exposing sensitive credentials.

#### Acceptance Criteria

1. THE Legal_Case_System SHALL load the Google API key from environment variables
2. THE Legal_Case_System SHALL define configuration constants for data directories and model specifications
3. THE Legal_Case_System SHALL validate that required API keys are available before initializing AI services
4. IF required API keys are missing, THEN THE Legal_Case_System SHALL display appropriate error messages
5. THE Legal_Case_System SHALL use secure methods for credential management throughout the application

### Requirement 7

**User Story:** As a legal professional, I want the system to provide a user-friendly web interface, so that I can easily interact with all system features without technical complexity.

#### Acceptance Criteria

1. THE Legal_Case_System SHALL provide a Streamlit-based web interface for all user interactions
2. THE Legal_Case_System SHALL organize the interface into logical sections for case management, document upload, and conversation
3. THE Legal_Case_System SHALL provide clear visual feedback for all user actions and system processes
4. THE Legal_Case_System SHALL handle file uploads with appropriate validation and error handling
5. THE Legal_Case_System SHALL display conversation history in a chat-like interface format

### Requirement 8

**User Story:** As a legal professional, I want to categorize documents according to specific legal process stages, so that I can organize case information following standard legal procedures.

#### Acceptance Criteria

1. THE Legal_Case_System SHALL provide predefined Stage_Tags organized in seven main categories: Traba de Litis, Medidas Cautelares, Prueba, Alegatos, Sentencia, Apelación, and Ejecución de Sentencia
2. WHEN selecting Traba de Litis, THE Legal_Case_System SHALL offer sub-categories: demanda, contestación, réplica, dúplica, reconvención, contestación reconvención
3. WHEN selecting Medidas Cautelares, THE Legal_Case_System SHALL allow specification of the type of precautionary measure
4. WHEN selecting Prueba, THE Legal_Case_System SHALL offer sub-categories: documental, informativa, pericial, testimonial, impugnaciones testimonios, impugnaciones pericias, confesional
5. WHEN selecting Alegatos or Apelación, THE Legal_Case_System SHALL distinguish between actora and demandada perspectives
6. THE Legal_Case_System SHALL provide a dropdown selection for Stage_Tags with the complete list of legal process stages and their sub-categories