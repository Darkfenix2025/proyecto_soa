# Guía de Despliegue - Sistema de Gestión de Casos Legales

## Tabla de Contenidos

1. [Requisitos del Sistema](#requisitos-del-sistema)
2. [Instalación](#instalación)
3. [Configuración](#configuración)
4. [Servicios de IA](#servicios-de-ia)
5. [Despliegue](#despliegue)
6. [Verificación](#verificación)
7. [Monitoreo](#monitoreo)
8. [Solución de Problemas](#solución-de-problemas)
9. [Mantenimiento](#mantenimiento)

## Requisitos del Sistema

### Requisitos Mínimos

- **Sistema Operativo**: Windows 10/11, macOS 10.15+, Ubuntu 18.04+
- **Python**: 3.8 o superior (recomendado: 3.10+)
- **RAM**: 4 GB mínimo (recomendado: 8 GB+)
- **Almacenamiento**: 2 GB espacio libre (más espacio para documentos)
- **Red**: Conexión a internet para servicios de IA

### Requisitos Recomendados

- **Python**: 3.10 o 3.11
- **RAM**: 16 GB para mejor rendimiento
- **CPU**: 4 núcleos o más
- **Almacenamiento**: SSD para mejor rendimiento de base de datos

### Dependencias del Sistema

#### Windows
```powershell
# Instalar Python desde python.org o Microsoft Store
# Instalar Git (opcional, para clonación de repositorio)
```

#### macOS
```bash
# Instalar Homebrew (si no está instalado)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Instalar Python
brew install python@3.10

# Instalar Git (opcional)
brew install git
```

#### Ubuntu/Debian
```bash
# Actualizar paquetes
sudo apt update

# Instalar Python y pip
sudo apt install python3.10 python3.10-pip python3.10-venv

# Instalar dependencias del sistema
sudo apt install build-essential libssl-dev libffi-dev python3-dev

# Instalar Git (opcional)
sudo apt install git
```

## Instalación

### 1. Obtener el Código

#### Opción A: Descarga Directa
1. Descargar el archivo ZIP del proyecto
2. Extraer en el directorio deseado
3. Navegar al directorio del proyecto

#### Opción B: Clonación con Git
```bash
git clone <repository-url>
cd legal-case-management
```

### 2. Crear Entorno Virtual

```bash
# Crear entorno virtual
python -m venv legal_case_env

# Activar entorno virtual
# Windows
legal_case_env\Scripts\activate

# macOS/Linux
source legal_case_env/bin/activate
```

### 3. Instalar Dependencias

```bash
# Actualizar pip
pip install --upgrade pip

# Instalar dependencias del proyecto
pip install -r requirements.txt
```

### 4. Verificar Instalación

```bash
# Verificar que Python puede importar los módulos principales
python -c "import streamlit, langchain, chromadb; print('Dependencias instaladas correctamente')"
```

## Configuración

### 1. Variables de Entorno

Crear un archivo `.env` en el directorio raíz del proyecto:

```bash
# Copiar archivo de ejemplo
cp .env.example .env
```

Editar el archivo `.env` con sus configuraciones:

```env
# API Keys - Configurar al menos una
GOOGLE_API_KEY=your_google_api_key_here
OLLAMA_BASE_URL=http://localhost:11434

# Configuración de Datos
DATA_DIR=./data

# Configuración de Logging (opcional)
LOG_LEVEL=INFO
LOG_DIR=./data/logs

# Configuración de ChromaDB (opcional)
CHROMADB_PERSIST_DIR=./data/chromadb
```

### 2. Configuración de API Keys

#### Google Gemini API (Recomendado)

1. Ir a [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Crear una nueva API key
3. Copiar la API key al archivo `.env`

```env
GOOGLE_API_KEY=AIzaSyC-your-actual-api-key-here
```

#### Ollama (Alternativo/Respaldo)

1. Instalar Ollama desde [ollama.ai](https://ollama.ai)
2. Descargar modelos necesarios:

```bash
# Modelo de embeddings (requerido)
ollama pull nomic-embed-text

# Modelo de generación (recomendado)
ollama pull llama3.1
```

3. Verificar que Ollama esté ejecutándose:

```bash
curl http://localhost:11434/api/tags
```

### 3. Estructura de Directorios

El sistema creará automáticamente la siguiente estructura:

```
data/
├── chromadb/          # Base de datos vectorial
├── logs/              # Archivos de log
│   ├── application/
│   ├── performance/
│   ├── ai_services/
│   ├── errors/
│   └── system/
└── [case_names]/      # Directorios de casos
    ├── raw/           # Documentos PDF originales
    ├── json/          # Resúmenes estructurados
    └── vectors/       # Metadatos vectoriales
```

## Servicios de IA

### Configuración de Google Gemini

#### Obtener API Key

1. Visitar [Google AI Studio](https://makersuite.google.com/)
2. Iniciar sesión con cuenta de Google
3. Crear nuevo proyecto (si es necesario)
4. Generar API key
5. Configurar límites de uso (recomendado)

#### Configuración en el Sistema

```env
GOOGLE_API_KEY=AIzaSyC-your-actual-api-key-here
```

#### Verificación

```bash
# Ejecutar verificación de API
python -c "
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))

try:
    models = list(genai.list_models())
    print(f'✅ Google Gemini API configurada correctamente. {len(models)} modelos disponibles.')
except Exception as e:
    print(f'❌ Error en Google Gemini API: {e}')
"
```

### Configuración de Ollama

#### Instalación

**Windows:**
1. Descargar desde [ollama.ai/download](https://ollama.ai/download)
2. Ejecutar el instalador
3. Ollama se ejecutará automáticamente como servicio

**macOS:**
```bash
# Con Homebrew
brew install ollama

# Iniciar servicio
brew services start ollama
```

**Linux:**
```bash
# Instalación con curl
curl -fsSL https://ollama.ai/install.sh | sh

# Iniciar servicio
sudo systemctl start ollama
sudo systemctl enable ollama
```

#### Descargar Modelos

```bash
# Modelo de embeddings (obligatorio)
ollama pull nomic-embed-text

# Modelos de generación (elegir uno)
ollama pull llama3.1        # Recomendado para uso general
ollama pull llama3.1:8b     # Versión más ligera
ollama pull mistral         # Alternativa rápida
```

#### Verificación

```bash
# Verificar servicio
curl http://localhost:11434/api/tags

# Verificar modelos
ollama list
```

### Configuración Híbrida (Recomendada)

Para mejor rendimiento y confiabilidad:

1. **Gemini**: Para análisis complejos y generación de respuestas
2. **Ollama**: Para embeddings y como respaldo

```env
GOOGLE_API_KEY=your_google_api_key
OLLAMA_BASE_URL=http://localhost:11434
```

## Despliegue

### 1. Despliegue Local (Desarrollo)

```bash
# Activar entorno virtual
source legal_case_env/bin/activate  # Linux/macOS
# o
legal_case_env\Scripts\activate     # Windows

# Ejecutar aplicación
streamlit run main.py
```

La aplicación estará disponible en: `http://localhost:8501`

### 2. Despliegue en Servidor

#### Configuración del Servidor

```bash
# Instalar dependencias adicionales para producción
pip install gunicorn supervisor

# Crear usuario del sistema (Linux)
sudo useradd -m -s /bin/bash legalcase
sudo su - legalcase
```

#### Configuración con Supervisor (Linux)

Crear archivo `/etc/supervisor/conf.d/legalcase.conf`:

```ini
[program:legalcase]
command=/home/legalcase/legal_case_env/bin/streamlit run main.py --server.port=8501 --server.address=0.0.0.0
directory=/home/legalcase/legal-case-management
user=legalcase
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/legalcase.log
environment=PATH="/home/legalcase/legal_case_env/bin"
```

```bash
# Recargar supervisor
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start legalcase
```

#### Configuración con Nginx (Opcional)

Crear archivo `/etc/nginx/sites-available/legalcase`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
# Habilitar sitio
sudo ln -s /etc/nginx/sites-available/legalcase /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 3. Despliegue con Docker

#### Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar archivos de dependencias
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código de la aplicación
COPY . .

# Crear directorio de datos
RUN mkdir -p data

# Exponer puerto
EXPOSE 8501

# Comando de inicio
CMD ["streamlit", "run", "main.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

#### docker-compose.yml

```yaml
version: '3.8'

services:
  legalcase:
    build: .
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      - OLLAMA_BASE_URL=http://ollama:11434
    depends_on:
      - ollama

  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    command: serve

volumes:
  ollama_data:
```

#### Comandos de Docker

```bash
# Construir y ejecutar
docker-compose up -d

# Ver logs
docker-compose logs -f legalcase

# Descargar modelos de Ollama
docker-compose exec ollama ollama pull nomic-embed-text
docker-compose exec ollama ollama pull llama3.1
```

## Verificación

### 1. Verificación Automática

El sistema incluye verificaciones automáticas al inicio:

```bash
# Ejecutar verificación completa
python -c "
from app.startup import initialize_system
result = initialize_system()
print('✅ Sistema inicializado correctamente' if result['startup_successful'] else '❌ Errores en inicialización')
"
```

### 2. Verificación Manual

#### Verificar Configuración

```bash
# Verificar variables de entorno
python -c "
from app.config import validate_configuration
status = validate_configuration()
for component, valid in status.items():
    print(f'{'✅' if valid else '❌'} {component}')
"
```

#### Verificar Servicios de IA

```bash
# Verificar Google Gemini
python -c "
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
try:
    genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
    models = list(genai.list_models())
    print('✅ Google Gemini: Disponible')
except:
    print('❌ Google Gemini: No disponible')
"

# Verificar Ollama
curl -s http://localhost:11434/api/tags > /dev/null && echo "✅ Ollama: Disponible" || echo "❌ Ollama: No disponible"
```

#### Verificar Base de Datos

```bash
# Verificar ChromaDB
python -c "
import chromadb
try:
    client = chromadb.PersistentClient(path='./data/chromadb')
    print('✅ ChromaDB: Disponible')
except Exception as e:
    print(f'❌ ChromaDB: Error - {e}')
"
```

### 3. Pruebas Funcionales

#### Crear Caso de Prueba

1. Acceder a la aplicación web
2. Crear un nuevo caso llamado "Prueba Sistema"
3. Cargar un documento PDF de prueba
4. Realizar una consulta simple
5. Verificar que se obtiene respuesta

#### Verificar Logs

```bash
# Ver logs de aplicación
tail -f data/logs/application/app.log

# Ver logs de rendimiento
tail -f data/logs/performance/performance.log

# Ver logs de errores
tail -f data/logs/errors/errors.log
```

## Monitoreo

### 1. Dashboard Integrado

El sistema incluye un dashboard de monitoreo accesible desde la interfaz web:

- **Rendimiento**: Métricas de operaciones y tiempos de respuesta
- **Servicios IA**: Uso de tokens y disponibilidad
- **Salud del Sistema**: CPU, memoria, disco
- **Operaciones**: Estadísticas detalladas por función

### 2. Logs Estructurados

Los logs se almacenan en formato JSON para facilitar el análisis:

```bash
# Analizar logs con jq (si está instalado)
cat data/logs/application/app.log | jq '.timestamp, .event, .details'

# Buscar errores
grep -r "ERROR" data/logs/
```

### 3. Métricas del Sistema

#### Verificar Uso de Recursos

```bash
# Memoria y CPU (Linux/macOS)
ps aux | grep streamlit

# Espacio en disco
df -h data/

# Tamaño de base de datos
du -sh data/chromadb/
```

#### Monitoreo Continuo

Para monitoreo en producción, considerar:

- **Prometheus + Grafana**: Para métricas avanzadas
- **ELK Stack**: Para análisis de logs
- **Uptime monitoring**: Para disponibilidad

### 4. Alertas

Configurar alertas para:

- **Uso de memoria > 85%**
- **Uso de disco > 90%**
- **Errores críticos en logs**
- **Servicios de IA no disponibles**
- **Tasa de éxito < 90%**

## Solución de Problemas

### Problemas Comunes

#### 1. Error de Importación de Módulos

**Síntoma**: `ModuleNotFoundError` al ejecutar la aplicación

**Solución**:
```bash
# Verificar entorno virtual activado
which python

# Reinstalar dependencias
pip install -r requirements.txt

# Verificar versión de Python
python --version  # Debe ser 3.8+
```

#### 2. Error de API Key de Google

**Síntoma**: `google.api_core.exceptions.Unauthenticated`

**Solución**:
```bash
# Verificar API key en .env
cat .env | grep GOOGLE_API_KEY

# Verificar permisos de API key en Google Cloud Console
# Regenerar API key si es necesario
```

#### 3. Ollama No Disponible

**Síntoma**: `Connection refused` al conectar con Ollama

**Solución**:
```bash
# Verificar que Ollama esté ejecutándose
curl http://localhost:11434/api/tags

# Iniciar Ollama (si no está ejecutándose)
ollama serve

# Verificar modelos descargados
ollama list
```

#### 4. Error de Permisos en Directorio de Datos

**Síntoma**: `PermissionError` al crear archivos

**Solución**:
```bash
# Verificar permisos
ls -la data/

# Corregir permisos (Linux/macOS)
chmod -R 755 data/
chown -R $USER:$USER data/

# Windows: Ejecutar como administrador o cambiar ubicación
```

#### 5. ChromaDB Corrupta

**Síntoma**: Errores al acceder a la base de datos vectorial

**Solución**:
```bash
# Respaldar datos existentes
mv data/chromadb data/chromadb.backup

# Recrear base de datos (se perderán vectores)
mkdir data/chromadb

# Recargar documentos si es necesario
```

#### 6. Memoria Insuficiente

**Síntoma**: `MemoryError` o rendimiento muy lento

**Solución**:
- Cerrar otras aplicaciones
- Aumentar memoria virtual/swap
- Procesar documentos más pequeños
- Usar modelos más ligeros de Ollama

#### 7. Puerto en Uso

**Síntoma**: `Address already in use` al iniciar Streamlit

**Solución**:
```bash
# Encontrar proceso usando puerto 8501
lsof -i :8501  # Linux/macOS
netstat -ano | findstr :8501  # Windows

# Terminar proceso o usar puerto diferente
streamlit run main.py --server.port=8502
```

### Logs de Diagnóstico

#### Habilitar Logging Detallado

```env
# En archivo .env
LOG_LEVEL=DEBUG
```

#### Ubicaciones de Logs

- **Aplicación**: `data/logs/application/app.log`
- **Rendimiento**: `data/logs/performance/performance.log`
- **IA**: `data/logs/ai_services/ai_usage.log`
- **Errores**: `data/logs/errors/errors.log`
- **Sistema**: `data/logs/system/system.log`

#### Análisis de Logs

```bash
# Errores recientes
tail -n 100 data/logs/errors/errors.log

# Rendimiento por operación
grep "document_ingestion" data/logs/performance/performance.log

# Uso de servicios IA
grep "gemini" data/logs/ai_services/ai_usage.log
```

### Contacto de Soporte

Para problemas no resueltos:

1. **Recopilar información**:
   - Versión de Python: `python --version`
   - Sistema operativo: `uname -a` (Linux/macOS) o `systeminfo` (Windows)
   - Logs relevantes
   - Pasos para reproducir el problema

2. **Verificar documentación actualizada**
3. **Buscar en issues conocidos**
4. **Crear reporte detallado**

## Mantenimiento

### Tareas Regulares

#### Diarias
- Verificar logs de errores
- Monitorear uso de recursos
- Verificar disponibilidad de servicios IA

#### Semanales
- Limpiar logs antiguos
- Verificar espacio en disco
- Revisar métricas de rendimiento
- Actualizar modelos de Ollama (si es necesario)

#### Mensuales
- Actualizar dependencias de Python
- Revisar configuración de seguridad
- Optimizar base de datos ChromaDB
- Revisar y archivar casos antiguos

### Respaldos

#### Datos Críticos a Respaldar

```bash
# Crear respaldo completo
tar -czf backup_$(date +%Y%m%d).tar.gz data/ .env

# Respaldar solo casos
tar -czf cases_backup_$(date +%Y%m%d).tar.gz data/*/

# Respaldar configuración
cp .env .env.backup
```

#### Automatización de Respaldos

**Script de respaldo (Linux/macOS)**:
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/path/to/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# Crear directorio de respaldo
mkdir -p "$BACKUP_DIR"

# Respaldar datos
tar -czf "$BACKUP_DIR/legalcase_backup_$DATE.tar.gz" data/ .env

# Limpiar respaldos antiguos (mantener últimos 7 días)
find "$BACKUP_DIR" -name "legalcase_backup_*.tar.gz" -mtime +7 -delete

echo "Respaldo completado: legalcase_backup_$DATE.tar.gz"
```

**Cron job para respaldo automático**:
```bash
# Editar crontab
crontab -e

# Agregar línea para respaldo diario a las 2 AM
0 2 * * * /path/to/backup.sh
```

### Actualizaciones

#### Actualizar Dependencias

```bash
# Verificar dependencias desactualizadas
pip list --outdated

# Actualizar dependencias específicas
pip install --upgrade streamlit langchain chromadb

# Actualizar todas las dependencias (con precaución)
pip install --upgrade -r requirements.txt
```

#### Actualizar Modelos de IA

```bash
# Actualizar modelos de Ollama
ollama pull nomic-embed-text
ollama pull llama3.1

# Verificar nuevos modelos disponibles
ollama list
```

### Optimización

#### Base de Datos ChromaDB

```bash
# Verificar tamaño de base de datos
du -sh data/chromadb/

# Optimizar (recrear índices)
python -c "
import chromadb
client = chromadb.PersistentClient(path='./data/chromadb')
# Implementar lógica de optimización según necesidades
"
```

#### Limpieza de Logs

```bash
# Limpiar logs antiguos (más de 30 días)
find data/logs/ -name "*.log*" -mtime +30 -delete

# Comprimir logs antiguos
find data/logs/ -name "*.log" -mtime +7 -exec gzip {} \;
```

#### Monitoreo de Rendimiento

- Revisar métricas de tiempo de respuesta
- Identificar operaciones lentas
- Optimizar consultas frecuentes
- Ajustar configuración según uso

### Seguridad

#### Mejores Prácticas

1. **API Keys**:
   - Rotar API keys regularmente
   - Usar variables de entorno, no hardcodear
   - Configurar límites de uso

2. **Acceso a Archivos**:
   - Permisos mínimos necesarios
   - Validar uploads de archivos
   - Sanitizar nombres de archivos

3. **Red**:
   - Usar HTTPS en producción
   - Configurar firewall apropiadamente
   - Limitar acceso por IP si es necesario

4. **Datos**:
   - Encriptar datos sensibles
   - Respaldos seguros
   - Políticas de retención

#### Auditoría

```bash
# Revisar logs de acceso
grep "legal_query" data/logs/application/app.log

# Verificar intentos de acceso no autorizados
grep "ERROR" data/logs/errors/errors.log

# Monitorear uso de recursos
grep "memory_usage_mb" data/logs/performance/performance.log
```

---

## Apéndices

### A. Estructura Completa de Archivos

```
legal-case-management/
├── main.py                 # Aplicación principal Streamlit
├── requirements.txt        # Dependencias Python
├── .env.example           # Plantilla de configuración
├── .env                   # Configuración (no incluir en git)
├── DEPLOYMENT.md          # Esta guía
├── README.md              # Documentación básica
├── app/                   # Módulos de la aplicación
│   ├── __init__.py
│   ├── config.py          # Configuración del sistema
│   ├── startup.py         # Procedimientos de inicio
│   ├── monitoring.py      # Sistema de monitoreo
│   ├── agent.py           # Agente principal LangGraph
│   ├── ingestion.py       # Procesamiento de documentos
│   ├── analysis_tools.py  # Herramientas de análisis
│   └── reporting.py       # Formateo de respuestas
├── data/                  # Directorio de datos (creado automáticamente)
│   ├── chromadb/         # Base de datos vectorial
│   ├── logs/             # Archivos de log
│   └── [casos]/          # Directorios de casos
└── tests/                # Pruebas (opcional)
```

### B. Variables de Entorno Completas

```env
# API Keys
GOOGLE_API_KEY=your_google_api_key_here
OLLAMA_BASE_URL=http://localhost:11434

# Configuración de Datos
DATA_DIR=./data
CHROMADB_PERSIST_DIR=./data/chromadb

# Configuración de Logging
LOG_LEVEL=INFO
LOG_DIR=./data/logs

# Configuración de Streamlit (opcional)
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Configuración de Rendimiento (opcional)
MAX_UPLOAD_SIZE_MB=50
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
MAX_CHUNKS_PER_DOCUMENT=500

# Configuración de IA (opcional)
AI_REQUEST_TIMEOUT=30
AI_MAX_RETRIES=3
AI_RETRY_DELAY=1
```

### C. Comandos de Diagnóstico Rápido

```bash
# Verificación completa del sistema
python -c "
from app.startup import initialize_system
result = initialize_system()
print('Sistema:', '✅ OK' if result['startup_successful'] else '❌ ERROR')
print('Tiempo:', f'{result[\"startup_time_seconds\"]:.2f}s')
if result['summary']['errors']:
    print('Errores:', result['summary']['errors'])
if result['summary']['warnings']:
    print('Advertencias:', result['summary']['warnings'])
"

# Estado de servicios
python -c "
from app.monitoring import get_monitoring_system
monitoring = get_monitoring_system()
status = monitoring.get_comprehensive_status()
print('Rendimiento:', f'{status[\"performance\"][\"success_rate\"]:.1%} éxito')
print('Memoria:', f'{status[\"performance\"][\"current_memory_mb\"]:.1f} MB')
print('Salud:', status['system_health']['status'])
"

# Verificar logs recientes
tail -n 20 data/logs/errors/errors.log
```

### D. Soluciones Rápidas

| Problema | Comando de Solución |
|----------|-------------------|
| Dependencias faltantes | `pip install -r requirements.txt` |
| Puerto ocupado | `streamlit run main.py --server.port=8502` |
| Permisos de datos | `chmod -R 755 data/` |
| ChromaDB corrupta | `rm -rf data/chromadb && mkdir data/chromadb` |
| Logs llenos | `find data/logs/ -name "*.log" -mtime +7 -delete` |
| Ollama no responde | `ollama serve` |
| API key inválida | Verificar y regenerar en Google AI Studio |

---

**Nota**: Esta guía se actualiza regularmente. Verificar la versión más reciente antes del despliegue en producción.