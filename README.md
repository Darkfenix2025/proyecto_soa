# La Máquina de Ganar Casos

A comprehensive desktop application for analyzing legal case files using AI agents.

## Project Structure

```
proyecto_enjambre/
├── frontend/                 # Electron desktop application
│   ├── src/                 # Frontend source code
│   ├── assets/              # Static assets (icons, images)
│   └── package.json         # Node.js dependencies
├── backend/                 # Python backend services
│   ├── api/                 # FastAPI server modules
│   └── modules/             # Core backend modules
├── enjambres/               # AI agent swarms
├── utils/                   # Utility modules
├── prompts/                 # AI agent prompts
├── tests/                   # Test suites
│   ├── unit/               # Unit tests
│   └── integration/        # Integration tests
├── docs/                   # Documentation
├── outputs/                # Analysis outputs
└── chroma_db/              # Vector database storage
```

## Core Components

### Backend Modules
- `base_agent.py`: Base classes for AI agents and swarms
- `document_interfaces.py`: Interfaces for document processing
- `config.py`: Configuration management
- `job_manager.py`: Analysis job tracking and management

### Agent Swarms (Enjambres)
- **Litis**: Analyzes pleadings (demanda, contestación, réplica)
- **Prueba**: Analyzes evidence (testimonial, expert, documentary)
- **Decision**: Analyzes judgments and final arguments
- **Apelacion**: Analyzes appeals and grievances
- **Ejecucion**: Analyzes execution stage activities
- **Estrategia**: Provides strategic meta-analysis

### Frontend (Electron)
- Modern desktop interface with HTML/CSS/JavaScript
- Real-time progress monitoring
- Interactive results dashboard
- Conversational chat interface (RAG)

## Key Features

1. **Memory-Efficient Processing**: Processes large legal documents without loading entire content into memory
2. **Multi-Stage Analysis**: Comprehensive analysis of all procedural stages
3. **AI Agent Swarms**: Specialized agents for different types of legal analysis
4. **Conversational Interface**: Chat with analyzed documents using RAG technology
5. **Real-Time Monitoring**: Live progress tracking and logging
6. **Cross-Platform**: Desktop application for Windows, macOS, and Linux

## Technology Stack

- **Backend**: Python 3.10+, FastAPI, AsyncIO
- **Frontend**: Electron.js, HTML/CSS/JavaScript
- **AI Models**: Ollama (local), Google Gemini (API)
- **Databases**: PostgreSQL (structured data), ChromaDB (vector embeddings)
- **Processing**: Sentence Transformers, LangChain

## Getting Started

### Prerequisites
- Python 3.10 or higher
- Node.js 18 or higher
- Ollama installed locally (for local AI models)

### Installation

1. **Backend Setup**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Frontend Setup**:
   ```bash
   cd frontend
   npm install
   ```

3. **Environment Configuration**:
   - Copy `.env.example` to `.env`
   - Configure AI provider settings
   - Set database connection strings

### Development

1. **Start Backend**:
   ```bash
   python -m uvicorn backend.api.server:app --reload
   ```

2. **Start Frontend**:
   ```bash
   cd frontend
   npm run dev
   ```

## Architecture

The application follows a three-tier architecture:

1. **Presentation Layer**: Electron desktop application
2. **Business Logic Layer**: Python FastAPI server with AI agent swarms
3. **Data Layer**: PostgreSQL + ChromaDB for persistent storage

## Contributing

Please read the development documentation in `docs/` for detailed information about the architecture, coding standards, and contribution guidelines.

## License

This project is licensed under the MIT License - see the LICENSE file for details.