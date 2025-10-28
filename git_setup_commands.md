# Comandos para subir el proyecto a GitHub

## Paso 1: Inicializar repositorio Git local

```bash
# Inicializar repositorio Git
git init

# Configurar usuario (si no está configurado globalmente)
git config user.name "Tu Nombre"
git config user.email "tu.email@ejemplo.com"
```

## Paso 2: Agregar archivos al repositorio

```bash
# Agregar todos los archivos (el .gitignore excluirá los no deseados)
git add .

# Verificar qué archivos se van a incluir
git status

# Hacer el primer commit
git commit -m "feat: Initial commit - Legal Case Management System

- Complete legal case management system with AI integration
- Streamlit web interface for case management
- Document processing with PDF text extraction
- Semantic search with ChromaDB vector database
- AI-powered analysis with Google Gemini and Ollama support
- Comprehensive monitoring and logging system
- Multi-level search system (raw, JSON, vectors)
- Conversational chat interface for legal queries
- Stage-based document organization
- Performance monitoring dashboard
- Complete deployment documentation"
```

## Paso 3: Crear y cambiar a nueva branch

```bash
# Crear y cambiar a la branch 'legal-case-management'
git checkout -b legal-case-management

# Verificar que estás en la branch correcta
git branch
```

## Paso 4: Conectar con el repositorio remoto

```bash
# Agregar el repositorio remoto
git remote add origin https://github.com/Darkfenix2025/proyecto_soa.git

# Verificar que se agregó correctamente
git remote -v
```

## Paso 5: Subir la branch al repositorio

```bash
# Subir la branch al repositorio remoto
git push -u origin legal-case-management
```

## Comandos adicionales útiles

### Para futuras actualizaciones:
```bash
# Agregar cambios
git add .

# Hacer commit con mensaje descriptivo
git commit -m "feat: descripción de los cambios"

# Subir cambios
git push
```

### Para sincronizar con main (si es necesario):
```bash
# Cambiar a main
git checkout main

# Actualizar main
git pull origin main

# Volver a tu branch
git checkout legal-case-management

# Hacer merge de main (si es necesario)
git merge main
```

### Para crear Pull Request:
1. Ve a GitHub: https://github.com/Darkfenix2025/proyecto_soa
2. Verás un botón "Compare & pull request" para tu branch
3. Agrega descripción del proyecto
4. Crea el Pull Request

## Estructura del proyecto que se subirá:

```
legal-case-management/
├── .gitignore                 # Archivos a ignorar
├── .env.example              # Plantilla de configuración
├── requirements.txt          # Dependencias Python
├── README.md                 # Documentación principal
├── DEPLOYMENT.md             # Guía de despliegue
├── TROUBLESHOOTING.md        # Guía de solución de problemas
├── main.py                   # Aplicación principal Streamlit
├── app/                      # Módulos de la aplicación
│   ├── __init__.py
│   ├── config.py            # Configuración del sistema
│   ├── startup.py           # Procedimientos de inicio
│   ├── monitoring.py        # Sistema de monitoreo
│   ├── agent.py             # Agente principal LangGraph
│   ├── ingestion.py         # Procesamiento de documentos
│   ├── analysis_tools.py    # Herramientas de análisis
│   ├── reporting.py         # Formateo de respuestas
│   └── ocr_processor.py     # Procesamiento OCR
├── .kiro/                   # Especificaciones del proyecto
│   └── specs/
│       └── legal-case-management/
│           ├── requirements.md
│           ├── design.md
│           └── tasks.md
└── OCR_SETUP.md            # Configuración OCR
```

## Notas importantes:

1. **El archivo .env NO se sube** (está en .gitignore por seguridad)
2. **Los datos de casos NO se suben** (directorio data/ excluido)
3. **Los logs NO se suben** (archivos .log excluidos)
4. **Las dependencias se instalan con**: `pip install -r requirements.txt`
5. **La configuración se hace copiando**: `cp .env.example .env`