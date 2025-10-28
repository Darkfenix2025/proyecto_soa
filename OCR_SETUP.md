# Configuración de OCR - Sistema de Gestión de Casos Legales

## Introducción

El sistema incluye capacidades de OCR (Reconocimiento Óptico de Caracteres) para procesar documentos PDF escaneados. Esto es especialmente importante para documentos legales que pueden estar en formato de imagen.

## Características del OCR

- **Detección automática**: El sistema detecta si un PDF es escaneado o tiene texto seleccionable
- **Extracción híbrida**: Combina extracción regular de PDF con OCR cuando es necesario
- **Multi-idioma**: Soporte para español e inglés simultáneamente
- **Alta calidad**: Procesamiento a 300 DPI para mejor precisión
- **Estimación de confianza**: Evalúa la calidad del texto extraído

## Instalación de Tesseract OCR

### Windows

#### Opción 1: Instalador Oficial (Recomendado)

1. **Descargar Tesseract**:
   - Ir a: https://github.com/UB-Mannheim/tesseract/wiki
   - Descargar la versión más reciente para Windows (64-bit)
   - Ejemplo: `tesseract-ocr-w64-setup-5.3.3.20231005.exe`

2. **Instalar Tesseract**:
   - Ejecutar el instalador como administrador
   - Instalar en la ubicación por defecto: `C:\Program Files\Tesseract-OCR`
   - **IMPORTANTE**: Marcar la opción "Add to PATH" durante la instalación

3. **Verificar instalación**:
   ```cmd
   tesseract --version
   ```

#### Opción 2: Chocolatey

```powershell
# Instalar Chocolatey si no está instalado
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Instalar Tesseract
choco install tesseract
```

#### Opción 3: Scoop

```powershell
# Instalar Scoop si no está instalado
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
irm get.scoop.sh | iex

# Instalar Tesseract
scoop install tesseract
```

### macOS

#### Opción 1: Homebrew (Recomendado)

```bash
# Instalar Homebrew si no está instalado
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Instalar Tesseract
brew install tesseract

# Instalar idiomas adicionales (opcional)
brew install tesseract-lang
```

#### Opción 2: MacPorts

```bash
sudo port install tesseract
```

### Linux (Ubuntu/Debian)

```bash
# Actualizar paquetes
sudo apt update

# Instalar Tesseract y idiomas
sudo apt install tesseract-ocr tesseract-ocr-spa tesseract-ocr-eng

# Verificar instalación
tesseract --version
```

### Linux (CentOS/RHEL/Fedora)

```bash
# CentOS/RHEL
sudo yum install epel-release
sudo yum install tesseract tesseract-langpack-spa tesseract-langpack-eng

# Fedora
sudo dnf install tesseract tesseract-langpack-spa tesseract-langpack-eng
```

## Instalación de Poppler (Opcional)

Poppler mejora la conversión de PDF a imágenes para OCR.

### Windows

1. **Descargar Poppler**:
   - Ir a: https://github.com/oschwartz10612/poppler-windows/releases
   - Descargar la versión más reciente
   - Extraer a `C:\poppler` o similar

2. **Agregar al PATH**:
   - Agregar `C:\poppler\bin` a las variables de entorno PATH

### macOS

```bash
brew install poppler
```

### Linux

```bash
# Ubuntu/Debian
sudo apt install poppler-utils

# CentOS/RHEL/Fedora
sudo yum install poppler-utils  # CentOS/RHEL
sudo dnf install poppler-utils  # Fedora
```

## Verificación de la Instalación

### Verificación Manual

```bash
# Verificar Tesseract
tesseract --version

# Verificar idiomas disponibles
tesseract --list-langs

# Verificar Poppler (opcional)
pdftoppm -h
```

### Verificación desde el Sistema

```python
# Ejecutar desde el directorio del proyecto
python -c "
from app.ocr_processor import check_ocr_availability
import json

status = check_ocr_availability()
print(json.dumps(status, indent=2))
"
```

## Configuración de Idiomas

### Idiomas Soportados

El sistema está configurado por defecto para usar:
- **Español**: `spa`
- **Inglés**: `eng`

### Agregar Idiomas Adicionales

#### Windows
Los idiomas se instalan automáticamente con Tesseract. Para idiomas adicionales:

1. Descargar paquetes de idioma desde: https://github.com/tesseract-ocr/tessdata
2. Copiar archivos `.traineddata` a: `C:\Program Files\Tesseract-OCR\tessdata\`

#### macOS/Linux
```bash
# Ubuntu/Debian - idiomas adicionales
sudo apt install tesseract-ocr-fra  # Francés
sudo apt install tesseract-ocr-deu  # Alemán
sudo apt install tesseract-ocr-ita  # Italiano

# macOS - con Homebrew
brew install tesseract-lang  # Instala todos los idiomas
```

### Configurar Idiomas en el Sistema

Para cambiar los idiomas de OCR, modificar en `app/ocr_processor.py`:

```python
# Cambiar la línea:
def extract_text_with_ocr(self, pdf_path: str, language: str = 'spa+eng'):

# Por ejemplo, para francés e inglés:
def extract_text_with_ocr(self, pdf_path: str, language: str = 'fra+eng'):
```

## Solución de Problemas

### Error: "tesseract is not installed"

**Causa**: Tesseract no está instalado o no está en PATH

**Solución**:
1. Verificar instalación: `tesseract --version`
2. Si no está instalado, seguir las instrucciones de instalación
3. Si está instalado pero no en PATH, agregar la ruta manualmente

### Error: "No module named 'pytesseract'"

**Causa**: Dependencias de Python no instaladas

**Solución**:
```bash
pip install pytesseract Pillow pdf2image
```

### Error: "Unable to get page count"

**Causa**: Poppler no está instalado o no está en PATH

**Solución**:
1. Instalar Poppler siguiendo las instrucciones
2. O el sistema usará PyMuPDF como respaldo (menos eficiente)

### Error: "Permission denied"

**Causa**: Permisos insuficientes para acceder a Tesseract

**Solución**:
1. **Windows**: Ejecutar como administrador o cambiar permisos
2. **Linux/macOS**: Verificar permisos del usuario

### Baja Calidad de OCR

**Causas y Soluciones**:

1. **Imagen de baja calidad**:
   - El sistema usa 300 DPI automáticamente
   - Verificar que el PDF original tenga buena calidad

2. **Idioma incorrecto**:
   - Verificar que el idioma configurado coincida con el documento
   - Usar múltiples idiomas: `'spa+eng'`

3. **Documento complejo**:
   - OCR funciona mejor con texto simple
   - Documentos con tablas complejas pueden tener resultados variables

### Rendimiento Lento

**Optimizaciones**:

1. **Instalar Poppler**: Mejora la conversión PDF → imagen
2. **Usar SSD**: El procesamiento de imágenes es intensivo en I/O
3. **Más RAM**: Documentos grandes requieren más memoria
4. **CPU más rápida**: OCR es intensivo en CPU

## Configuración Avanzada

### Personalizar Configuración de OCR

En `app/ocr_processor.py`, modificar los parámetros de OCR:

```python
# Configuración actual
page_text = pytesseract.image_to_string(
    image, 
    lang=language,
    config='--psm 1 --oem 3'
)

# Opciones de configuración:
# --psm (Page Segmentation Mode):
#   0 = Orientation and script detection (OSD) only
#   1 = Automatic page segmentation with OSD (default)
#   3 = Fully automatic page segmentation, but no OSD
#   6 = Uniform block of text
#   8 = Single word
#   13 = Raw line. Treat the image as a single text line

# --oem (OCR Engine Mode):
#   0 = Legacy engine only
#   1 = Neural nets LSTM engine only
#   2 = Legacy + LSTM engines
#   3 = Default, based on what is available (recommended)
```

### Configurar DPI

```python
# En _pdf_to_images(), cambiar DPI:
images = pdf2image.convert_from_path(
    pdf_path,
    dpi=300,  # Cambiar a 150 para más velocidad, 600 para más calidad
    poppler_path=self.poppler_path
)
```

## Monitoreo de OCR

### Métricas Disponibles

El sistema proporciona métricas de OCR:

- **Método de extracción**: Regular PDF vs OCR
- **Confianza estimada**: Calidad del texto extraído
- **Tiempo de procesamiento**: Duración del OCR
- **Estadísticas de caracteres**: Cantidad de texto extraído

### Ver Estadísticas

Las estadísticas de OCR se muestran en:
1. **Dashboard de monitoreo**: Métricas en tiempo real
2. **Logs del sistema**: Detalles de procesamiento
3. **Interfaz de carga**: Información por documento

## Mejores Prácticas

### Para Documentos Legales

1. **Calidad de escaneo**: Usar al menos 300 DPI
2. **Contraste**: Asegurar buen contraste entre texto y fondo
3. **Orientación**: Documentos deben estar correctamente orientados
4. **Idioma**: Configurar idiomas apropiados para el contenido

### Para Rendimiento

1. **Procesar por lotes**: Cargar múltiples documentos juntos
2. **Monitorear recursos**: OCR consume CPU y memoria
3. **Usar SSD**: Para mejor rendimiento de I/O
4. **Verificar resultados**: Revisar confianza de OCR

### Para Precisión

1. **Documentos limpios**: Evitar documentos con manchas o ruido
2. **Texto claro**: Fuentes legibles funcionan mejor
3. **Configuración apropiada**: Ajustar parámetros según tipo de documento
4. **Validación manual**: Revisar resultados críticos

## Integración con el Sistema

### Flujo de Procesamiento

1. **Detección automática**: Sistema detecta si PDF es escaneado
2. **Extracción híbrida**: Intenta extracción regular primero
3. **OCR cuando necesario**: Usa OCR si extracción regular falla
4. **Fallback**: Usa extracción regular como respaldo si OCR falla
5. **Métricas**: Registra estadísticas de procesamiento

### Configuración del Sistema

El OCR se integra automáticamente:
- No requiere configuración adicional
- Se activa automáticamente cuando es necesario
- Proporciona métricas y logging
- Incluye verificaciones de salud del sistema

---

## Soporte

Para problemas con OCR:

1. **Verificar instalación**: Usar comandos de verificación
2. **Revisar logs**: Buscar errores en logs del sistema
3. **Probar manualmente**: Usar Tesseract directamente
4. **Consultar documentación**: Revisar documentación de Tesseract

**Enlaces útiles**:
- [Tesseract Documentation](https://tesseract-ocr.github.io/)
- [Tesseract GitHub](https://github.com/tesseract-ocr/tesseract)
- [pytesseract Documentation](https://pypi.org/project/pytesseract/)
- [pdf2image Documentation](https://pypi.org/project/pdf2image/)