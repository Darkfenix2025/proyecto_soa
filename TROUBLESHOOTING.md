# Guía de Solución de Problemas

## Tabla de Contenidos

1. [Problemas de Instalación](#problemas-de-instalación)
2. [Problemas de Configuración](#problemas-de-configuración)
3. [Problemas de Servicios de IA](#problemas-de-servicios-de-ia)
4. [Problemas de Base de Datos](#problemas-de-base-de-datos)
5. [Problemas de Rendimiento](#problemas-de-rendimiento)
6. [Problemas de la Interfaz](#problemas-de-la-interfaz)
7. [Diagnóstico del Sistema](#diagnóstico-del-sistema)
8. [Logs y Monitoreo](#logs-y-monitoreo)
9. [Recuperación de Datos](#recuperación-de-datos)
10. [Contacto de Soporte](#contacto-de-soporte)

## Problemas de Instalación

### Error: ModuleNotFoundError

**Síntoma:**
```
ModuleNotFoundError: No module named 'streamlit'
```

**Causas Posibles:**
- Entorno virtual no activado
- Dependencias no instaladas
- Versión incorrecta de Python

**Soluciones:**

1. **Verificar entorno virtual:**
```bash
# Verificar que el entorno esté activado
which python  # Linux/macOS
where python  # Windows

# Activar entorno virtual si no está activado
source legal_case_env/bin/activate  # Linux/macOS
legal_case_env\Scripts\activate     # Windows
```

2. **Reinstalar dependencias:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

3. **Verificar versión de Python:**
```bash
python --version  # Debe ser 3.8+
```

### Error: Permission Denied

**Síntoma:**
```
PermissionError: [Errno 13] Permission denied
```

**Soluciones:**

1. **Linux/macOS:**
```bash
# Cambiar permisos del directorio
chmod -R 755 legal-case-management/
chown -R $USER:$USER legal-case-management/
```

2. **Windows:**
- Ejecutar terminal como administrador
- O cambiar ubicación del proyecto a directorio con permisos

### Error: Python Version

**Síntoma:**
```
SyntaxError: invalid syntax (features require Python 3.8+)
```

**Soluciones:**

1. **Instalar Python 3.8+:**
```bash
# Ubuntu/Debian
sudo apt install python3.10 python3.10-pip python3.10-venv

# macOS (con Homebrew)
brew install python@3.10

# Windows: Descargar desde python.org
```

2. **Crear entorno con versión específica:**
```bash
python3.10 -m venv legal_case_env
```

## Problemas de Configuración

### Error: Environment Variables Not Found

**Síntoma:**
```
KeyError: 'GOOGLE_API_KEY'
```

**Soluciones:**

1. **Verificar archivo .env:**
```bash
# Verificar que existe
ls -la .env

# Ver contenido (sin mostrar API keys)
cat .env | grep -v "API_KEY"
```

2. **Crear archivo .env:**
```bash
cp .env.example .env
# Editar .env con sus configuraciones
```

3. **Verificar formato del archivo .env:**
```env
# Correcto
GOOGLE_API_KEY=your_api_key_here

# Incorrecto (no usar espacios alrededor del =)
GOOGLE_API_KEY = your_api_key_here
```

### Error: Invalid Configuration

**Síntoma:**
Sistema reporta configuración inválida en el dashboard

**Soluciones:**

1. **Ejecutar diagnóstico de configuración:**
```bash
python -c "
from app.config import validate_configuration
status = validate_configuration()
for component, valid in status.items():
    print(f'{'✅' if valid else '❌'} {component}')
"
```

2. **Verificar directorios:**
```bash
# Crear directorios faltantes
mkdir -p data/chromadb data/logs
```

## Problemas de Servicios de IA

### Google Gemini API No Disponible

**Síntoma:**
```
google.api_core.exceptions.Unauthenticated: 401 Request is missing required authentication credential
```

**Soluciones:**

1. **Verificar API Key:**
```bash
# Verificar que la API key esté configurada
echo $GOOGLE_API_KEY  # Linux/macOS
echo %GOOGLE_API_KEY%  # Windows

# Verificar en archivo .env
grep GOOGLE_API_KEY .env
```

2. **Regenerar API Key:**
- Ir a [Google AI Studio](https://makersuite.google.com/app/apikey)
- Crear nueva API key
- Actualizar archivo .env

3. **Verificar permisos de API:**
- Verificar que la API key tenga permisos para Gemini
- Verificar límites de uso no excedidos

4. **Probar conexión:**
```bash
python -c "
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))

try:
    models = list(genai.list_models())
    print(f'✅ Gemini API funciona. {len(models)} modelos disponibles.')
except Exception as e:
    print(f'❌ Error: {e}')
"
```

### Ollama No Disponible

**Síntoma:**
```
requests.exceptions.ConnectionError: ('Connection aborted.', RemoteDisconnected('Remote end closed connection without response'))
```

**Soluciones:**

1. **Verificar que Ollama esté ejecutándose:**
```bash
# Verificar servicio
curl http://localhost:11434/api/tags

# Si no responde, iniciar Ollama
ollama serve
```

2. **Verificar modelos descargados:**
```bash
ollama list

# Descargar modelos necesarios si faltan
ollama pull nomic-embed-text
ollama pull llama3.1
```

3. **Verificar puerto:**
```bash
# Verificar que puerto 11434 esté libre
netstat -an | grep 11434  # Linux/macOS
netstat -an | findstr 11434  # Windows
```

4. **Reinstalar Ollama (si es necesario):**
```bash
# macOS
brew uninstall ollama
brew install ollama

# Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Windows: Descargar desde ollama.ai
```

### Error: Token Limit Exceeded

**Síntoma:**
```
google.api_core.exceptions.ResourceExhausted: 429 Quota exceeded
```

**Soluciones:**

1. **Verificar límites de API:**
- Revisar cuota en Google Cloud Console
- Esperar reset de límites (generalmente diario)

2. **Configurar respaldo a Ollama:**
```env
# En .env, asegurar que Ollama esté configurado
OLLAMA_BASE_URL=http://localhost:11434
```

3. **Reducir uso de tokens:**
- Procesar documentos más pequeños
- Usar consultas más específicas

## Problemas de Base de Datos

### ChromaDB Corrupta

**Síntoma:**
```
sqlite3.DatabaseError: database disk image is malformed
```

**Soluciones:**

1. **Respaldar datos existentes:**
```bash
mv data/chromadb data/chromadb.backup.$(date +%Y%m%d)
```

2. **Recrear base de datos:**
```bash
mkdir -p data/chromadb
```

3. **Recargar documentos:**
- Los documentos originales están en `data/*/raw/`
- Usar la interfaz para recargar documentos importantes

### Error: Database Locked

**Síntoma:**
```
sqlite3.OperationalError: database is locked
```

**Soluciones:**

1. **Cerrar todas las instancias de la aplicación:**
```bash
# Encontrar procesos de Streamlit
ps aux | grep streamlit  # Linux/macOS
tasklist | findstr streamlit  # Windows

# Terminar procesos
kill -9 <PID>  # Linux/macOS
taskkill /F /PID <PID>  # Windows
```

2. **Verificar archivos de bloqueo:**
```bash
# Eliminar archivos de bloqueo si existen
rm -f data/chromadb/*.lock
```

### Error: Disk Space Full

**Síntoma:**
```
OSError: [Errno 28] No space left on device
```

**Soluciones:**

1. **Verificar espacio disponible:**
```bash
df -h  # Linux/macOS
dir  # Windows
```

2. **Limpiar archivos temporales:**
```bash
# Limpiar logs antiguos
find data/logs/ -name "*.log*" -mtime +30 -delete

# Comprimir logs
find data/logs/ -name "*.log" -mtime +7 -exec gzip {} \;
```

3. **Mover datos a ubicación con más espacio:**
```bash
# Cambiar DATA_DIR en .env
DATA_DIR=/path/to/larger/disk/data
```

## Problemas de Rendimiento

### Aplicación Muy Lenta

**Síntomas:**
- Tiempos de respuesta > 30 segundos
- Interfaz no responde
- Uso alto de CPU/memoria

**Soluciones:**

1. **Verificar recursos del sistema:**
```bash
# Linux/macOS
top
htop

# Windows
taskmgr
```

2. **Optimizar configuración:**
```env
# En .env, reducir tamaños de chunk
CHUNK_SIZE=500
MAX_CHUNKS_PER_DOCUMENT=200
```

3. **Limpiar base de datos:**
```bash
# Verificar tamaño de ChromaDB
du -sh data/chromadb/

# Si es muy grande, considerar recrear
```

4. **Usar modelos más ligeros:**
```bash
# Cambiar a modelo más ligero de Ollama
ollama pull llama3.1:8b  # Versión más pequeña
```

### Memory Error

**Síntoma:**
```
MemoryError: Unable to allocate array
```

**Soluciones:**

1. **Aumentar memoria virtual:**
```bash
# Linux: Aumentar swap
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

2. **Procesar documentos más pequeños:**
- Dividir PDFs grandes en secciones
- Procesar documentos uno por vez

3. **Cerrar otras aplicaciones:**
- Liberar memoria cerrando programas innecesarios

### Timeout Errors

**Síntoma:**
```
TimeoutError: Request timed out
```

**Soluciones:**

1. **Aumentar timeouts:**
```env
# En .env
AI_REQUEST_TIMEOUT=60
```

2. **Verificar conexión de red:**
```bash
# Probar conectividad
ping google.com
curl -I https://generativelanguage.googleapis.com
```

## Problemas de la Interfaz

### Streamlit No Inicia

**Síntoma:**
```
streamlit: command not found
```

**Soluciones:**

1. **Verificar instalación:**
```bash
pip show streamlit
pip install streamlit
```

2. **Verificar PATH:**
```bash
which streamlit  # Linux/macOS
where streamlit  # Windows
```

### Puerto en Uso

**Síntoma:**
```
OSError: [Errno 98] Address already in use
```

**Soluciones:**

1. **Usar puerto diferente:**
```bash
streamlit run main.py --server.port=8502
```

2. **Encontrar y terminar proceso:**
```bash
# Linux/macOS
lsof -i :8501
kill -9 <PID>

# Windows
netstat -ano | findstr :8501
taskkill /F /PID <PID>
```

### Error de Carga de Archivos

**Síntoma:**
Archivos PDF no se cargan o procesan

**Soluciones:**

1. **Verificar formato de archivo:**
- Solo archivos PDF son soportados
- Verificar que el PDF no esté corrupto

2. **Verificar tamaño de archivo:**
```env
# En .env, aumentar límite si es necesario
MAX_UPLOAD_SIZE_MB=100
```

3. **Verificar permisos:**
```bash
# Verificar permisos de directorio de datos
ls -la data/
chmod -R 755 data/
```

## Diagnóstico del Sistema

### Verificación Completa

```bash
# Ejecutar diagnóstico completo
python -c "
from app.startup import initialize_system
result = initialize_system()

print('=== DIAGNÓSTICO DEL SISTEMA ===')
print(f'Estado: {'✅ OK' if result['startup_successful'] else '❌ ERROR'}')
print(f'Tiempo de inicio: {result['startup_time_seconds']:.2f}s')

if result['summary']['errors']:
    print('\n❌ ERRORES:')
    for error in result['summary']['errors']:
        print(f'  • {error}')

if result['summary']['warnings']:
    print('\n⚠️ ADVERTENCIAS:')
    for warning in result['summary']['warnings']:
        print(f'  • {warning}')

if result.get('recommendations'):
    print('\n💡 RECOMENDACIONES:')
    for rec in result['recommendations']:
        print(f'  • {rec}')
"
```

### Verificación Rápida

```bash
# Verificación rápida de salud
python -c "
from app.startup import quick_health_check
result = quick_health_check()

print('=== VERIFICACIÓN RÁPIDA ===')
print(f'Sistema saludable: {'✅ SÍ' if result['healthy'] else '❌ NO'}')
print(f'Configuración: {'✅ OK' if result['configuration'] else '❌ ERROR'}')
print(f'Servicios IA: {'✅ OK' if result['ai_services'] else '❌ ERROR'}')
print(f'Directorios: {'✅ OK' if result['data_directories'] else '❌ ERROR'}')

if 'error' in result:
    print(f'Error: {result['error']}')
"
```

### Verificación de Componentes

```bash
# Verificar módulos
python -c "
modules = [
    'streamlit', 'langchain', 'langgraph', 'chromadb', 
    'google.generativeai', 'requests', 'fitz'
]

print('=== VERIFICACIÓN DE MÓDULOS ===')
for module in modules:
    try:
        if module == 'fitz':
            import fitz
        else:
            __import__(module)
        print(f'✅ {module}')
    except ImportError:
        print(f'❌ {module} - No instalado')
    except Exception as e:
        print(f'⚠️ {module} - Error: {e}')
"
```

## Logs y Monitoreo

### Ubicaciones de Logs

```bash
# Logs principales
data/logs/application/app.log      # Eventos de aplicación
data/logs/performance/performance.log  # Métricas de rendimiento
data/logs/ai_services/ai_usage.log     # Uso de servicios IA
data/logs/errors/errors.log            # Errores del sistema
data/logs/system/system.log            # Salud del sistema
```

### Análisis de Logs

```bash
# Ver errores recientes
tail -n 50 data/logs/errors/errors.log

# Buscar errores específicos
grep -i "timeout" data/logs/errors/errors.log
grep -i "memory" data/logs/errors/errors.log
grep -i "connection" data/logs/errors/errors.log

# Ver rendimiento por operación
grep "document_ingestion" data/logs/performance/performance.log | tail -10

# Ver uso de servicios IA
grep "gemini" data/logs/ai_services/ai_usage.log | tail -10
```

### Monitoreo en Tiempo Real

```bash
# Seguir logs en tiempo real
tail -f data/logs/application/app.log

# Monitorear errores
tail -f data/logs/errors/errors.log

# Monitorear rendimiento
tail -f data/logs/performance/performance.log
```

### Dashboard de Monitoreo

Acceder al dashboard integrado:
1. Abrir la aplicación web
2. En la barra lateral, buscar "📊 Monitoreo del Sistema"
3. Hacer clic en "📈 Ver Detalles" para dashboard completo

## Recuperación de Datos

### Respaldo de Emergencia

```bash
# Crear respaldo completo
tar -czf emergency_backup_$(date +%Y%m%d_%H%M%S).tar.gz data/ .env

# Respaldar solo casos
tar -czf cases_backup_$(date +%Y%m%d_%H%M%S).tar.gz data/*/
```

### Restaurar desde Respaldo

```bash
# Restaurar respaldo completo
tar -xzf emergency_backup_YYYYMMDD_HHMMSS.tar.gz

# Restaurar solo casos
tar -xzf cases_backup_YYYYMMDD_HHMMSS.tar.gz
```

### Recuperar Documentos

Si se pierde la base de datos vectorial pero se conservan los PDFs originales:

1. Los documentos originales están en `data/[case_name]/raw/`
2. Usar la interfaz web para recargar documentos
3. El sistema recreará automáticamente los vectores

### Migrar Datos

```bash
# Mover datos a nueva ubicación
mv data/ /new/location/data/

# Actualizar configuración
echo "DATA_DIR=/new/location/data" >> .env
```

## Contacto de Soporte

### Información a Recopilar

Antes de solicitar soporte, recopilar:

1. **Información del sistema:**
```bash
python --version
pip list | grep -E "(streamlit|langchain|chromadb)"
uname -a  # Linux/macOS
systeminfo  # Windows
```

2. **Logs relevantes:**
```bash
# Últimos 50 errores
tail -n 50 data/logs/errors/errors.log

# Diagnóstico del sistema
python -c "from app.startup import initialize_system; print(initialize_system())"
```

3. **Configuración (sin API keys):**
```bash
cat .env | grep -v "API_KEY"
```

### Pasos para Reportar Problema

1. **Verificar documentación:**
   - Revisar esta guía de solución de problemas
   - Consultar [DEPLOYMENT.md](DEPLOYMENT.md)

2. **Intentar soluciones básicas:**
   - Reiniciar aplicación
   - Verificar configuración
   - Revisar logs

3. **Crear reporte detallado:**
   - Descripción del problema
   - Pasos para reproducir
   - Información del sistema
   - Logs relevantes
   - Soluciones intentadas

### Recursos Adicionales

- **Documentación**: [README.md](README.md)
- **Despliegue**: [DEPLOYMENT.md](DEPLOYMENT.md)
- **Configuración**: `.env.example`

---

## Comandos de Diagnóstico Rápido

```bash
# Verificación completa
python -c "from app.startup import initialize_system; result = initialize_system(); print('✅ OK' if result['startup_successful'] else '❌ ERROR')"

# Estado de servicios
curl -s http://localhost:11434/api/tags > /dev/null && echo "✅ Ollama OK" || echo "❌ Ollama ERROR"

# Espacio en disco
df -h data/ 2>/dev/null || dir data\

# Memoria disponible
free -h 2>/dev/null || echo "Verificar memoria manualmente"

# Procesos de Streamlit
ps aux | grep streamlit 2>/dev/null || tasklist | findstr streamlit

# Logs de errores recientes
tail -n 10 data/logs/errors/errors.log 2>/dev/null || echo "No hay logs de errores"
```

---

**Nota**: Esta guía se actualiza regularmente con nuevos problemas y soluciones identificados.