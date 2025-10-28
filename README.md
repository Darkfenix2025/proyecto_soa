# Sistema de Gestión de Casos Legales

Un sistema inteligente de gestión y análisis conversacional de expedientes jurídicos basado en IA, que permite a los profesionales legales organizar documentos, realizar consultas complejas y obtener análisis detallados de sus casos.

## 🚀 Características Principales

- **Gestión de Casos**: Organización completa de expedientes legales
- **Procesamiento Inteligente**: Análisis automático de documentos PDF con OCR
- **Reconocimiento OCR**: Extracción de texto de documentos escaneados
- **Búsqueda Semántica**: Consultas en lenguaje natural sobre documentos
- **Análisis Comparativo**: Comparación entre etapas procesales
- **Interfaz Conversacional**: Chat inteligente para consultas complejas
- **Monitoreo Integrado**: Dashboard de rendimiento y salud del sistema

## 🛠️ Tecnologías

- **Frontend**: Streamlit
- **IA**: Google Gemini API, Ollama (respaldo)
- **OCR**: Tesseract OCR para documentos escaneados
- **Orquestación**: LangGraph
- **Base de Datos Vectorial**: ChromaDB
- **Procesamiento PDF**: PyMuPDF + OCR híbrido
- **Monitoreo**: Sistema integrado de logs y métricas

## ⚡ Inicio Rápido

### 1. Requisitos Previos

- Python 3.8+ (recomendado: 3.10+)
- 4 GB RAM mínimo (recomendado: 8 GB+)
- Conexión a internet para servicios de IA

### 2. Instalación

```bash
# Clonar repositorio
git clone <repository-url>
cd legal-case-management

# Crear entorno virtual
python -m venv legal_case_env

# Activar entorno virtual
# Windows:
legal_case_env\Scripts\activate
# macOS/Linux:
source legal_case_env/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### 3. Configuración

```bash
# Copiar archivo de configuración
cp .env.example .env

# Editar .env con sus configuraciones
# Mínimo requerido: GOOGLE_API_KEY
```

### 4. Ejecutar

```bash
streamlit run main.py
```

La aplicación estará disponible en: `http://localhost:8501`

## 🔧 Configuración Detallada

### API Keys

#### Google Gemini (Recomendado)
1. Obtener API key en [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Agregar al archivo `.env`:
```env
GOOGLE_API_KEY=your_api_key_here
```

#### Ollama (Alternativo)
1. Instalar desde [ollama.ai](https://ollama.ai)
2. Descargar modelos:
```bash
ollama pull nomic-embed-text
ollama pull llama3.1
```

### Variables de Entorno

```env
# API Keys
GOOGLE_API_KEY=your_google_api_key_here
OLLAMA_BASE_URL=http://localhost:11434

# Configuración de datos
DATA_DIR=./data
```

## 📖 Uso

### 1. Crear Caso
- Acceder a la aplicación web
- En la barra lateral, crear un nuevo caso legal
- Proporcionar un nombre descriptivo

### 2. Cargar Documentos
- Seleccionar el caso creado
- Ir a la pestaña "Cargar Documentos"
- Subir archivos PDF y clasificar por etapa procesal

### 3. Realizar Consultas
- **Búsqueda Simple**: Preguntas directas sobre documentos
- **Análisis Detallado**: Evaluación profunda de argumentos
- **Análisis Comparativo**: Comparación entre etapas procesales
- **Chat Conversacional**: Conversación natural sobre el caso

### 4. Monitorear Sistema
- Dashboard integrado en la barra lateral
- Métricas de rendimiento y uso de IA
- Logs estructurados para diagnóstico

## 🏗️ Arquitectura

### Componentes Principales

- **Startup System**: Inicialización y verificación del sistema
- **Monitoring System**: Logging y métricas de rendimiento
- **Agent Core**: Orquestación con LangGraph
- **Ingestion Module**: Procesamiento de documentos PDF
- **Analysis Tools**: Búsqueda y análisis semántico
- **Reporting Module**: Formateo de respuestas

### Flujo de Datos

1. **Ingesta**: PDF → Texto → Embeddings → ChromaDB
2. **Consulta**: Pregunta → Búsqueda Semántica → Análisis IA → Respuesta
3. **Monitoreo**: Métricas → Logs → Dashboard

## 📊 Etapas Legales Soportadas

- **Traba de Litis**: demanda, contestación, réplica, dúplica, reconvención
- **Medidas Cautelares**: tipos de medidas precautorias
- **Prueba**: documental, informativa, pericial, testimonial, confesional
- **Alegatos**: actora, demandada
- **Sentencia**: resolución judicial
- **Apelación**: recursos de ambas partes
- **Ejecución de Sentencia**: cumplimiento de resolución

## 🔍 Capacidades de Análisis

### Búsqueda Multinivel
- **Nivel 3**: Búsqueda semántica en vectores (principal)
- **Nivel 2**: Búsqueda estructurada en resúmenes JSON
- **Nivel 1**: Búsqueda directa en texto (respaldo)

### Tipos de Consulta
- **Búsqueda**: Encontrar información específica
- **Análisis**: Evaluación detallada con IA
- **Comparación**: Análisis entre etapas procesales

### Funciones Avanzadas
- Detección de contradicciones
- Análisis de solidez de argumentos
- Evaluación de relevancia de evidencia
- Generación de resúmenes ejecutivos

## 📈 Monitoreo y Logs

### Dashboard Integrado
- Métricas de rendimiento en tiempo real
- Estado de servicios de IA
- Uso de recursos del sistema
- Estadísticas de operaciones

### Logs Estructurados
- **Aplicación**: Eventos del sistema
- **Rendimiento**: Métricas de operaciones
- **IA**: Uso de servicios y tokens
- **Errores**: Registro de fallos
- **Sistema**: Salud y recursos

## 🚀 Despliegue

### Desarrollo Local
```bash
streamlit run main.py
```

### Producción
Ver [DEPLOYMENT.md](DEPLOYMENT.md) para instrucciones detalladas de:
- Configuración de servidor
- Docker y docker-compose
- Nginx y SSL
- Monitoreo en producción
- Respaldos y mantenimiento

## 🔧 Solución de Problemas

### Problemas Comunes

**Error de módulos faltantes:**
```bash
pip install -r requirements.txt
```

**API key inválida:**
- Verificar configuración en `.env`
- Regenerar API key en Google AI Studio

**Ollama no disponible:**
```bash
ollama serve
ollama pull nomic-embed-text
```

**Permisos de directorio:**
```bash
chmod -R 755 data/
```

### Diagnóstico del Sistema

```bash
# Verificación completa
python -c "from app.startup import initialize_system; print(initialize_system())"

# Estado de salud
python -c "from app.startup import quick_health_check; print(quick_health_check())"
```

## 📝 Desarrollo

### Estructura del Proyecto

```
legal-case-management/
├── main.py                 # Aplicación Streamlit
├── requirements.txt        # Dependencias
├── .env.example           # Plantilla de configuración
├── app/                   # Módulos principales
│   ├── startup.py         # Inicialización
│   ├── monitoring.py      # Monitoreo
│   ├── agent.py           # Agente LangGraph
│   ├── ingestion.py       # Procesamiento
│   ├── analysis_tools.py  # Análisis
│   └── reporting.py       # Reportes
└── data/                  # Datos y logs
```

### Contribuir

1. Fork del repositorio
2. Crear rama de feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit de cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## 📄 Licencia

[Especificar licencia]

## 🤝 Soporte

Para soporte técnico:
1. Revisar [DEPLOYMENT.md](DEPLOYMENT.md) para solución de problemas
2. Verificar logs en `data/logs/`
3. Crear issue con información detallada

## 🔄 Actualizaciones

### Versión Actual: 1.0.0

**Características:**
- ✅ Sistema de inicialización completo
- ✅ Monitoreo y logging integrado
- ✅ Procesamiento de documentos PDF
- ✅ Búsqueda semántica multinivel
- ✅ Análisis conversacional con IA
- ✅ Dashboard de monitoreo
- ✅ Soporte para múltiples servicios de IA

**Próximas Funcionalidades:**
- 🔄 Exportación de reportes
- 🔄 Análisis de sentimientos
- 🔄 Integración con sistemas legales
- 🔄 API REST para integraciones

---

**Desarrollado con ❤️ para profesionales legales**