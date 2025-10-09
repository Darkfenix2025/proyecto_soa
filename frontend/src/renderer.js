// frontend/src/renderer.js
/**
 * Main renderer process script for La Máquina de Ganar Casos
 * Handles UI interactions, state management, and backend communication
 */

// Utility functions
const utils = {
    isValidFileType(fileName) {
        const validExtensions = ['.txt', '.doc', '.docx'];
        const extension = fileName.toLowerCase().substring(fileName.lastIndexOf('.'));
        return validExtensions.includes(extension);
    },

    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    },

    generateId() {
        return 'conv_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    },

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },

    formatTimestamp(date) {
        return new Intl.DateTimeFormat('es-ES', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        }).format(date);
    }
};

// Enhanced Backend API client with retry logic and connection monitoring
const backendAPI = {
    baseURL: 'http://localhost:8000',
    maxRetries: 3,
    retryDelay: 1000, // 1 second
    timeout: 30000, // 30 seconds
    connectionStatus: 'unknown',

    // Connection status callbacks
    onConnectionChange: null,

    async request(method, endpoint, data = null, options = {}) {
        const {
            retries = this.maxRetries,
            timeout = this.timeout,
            skipRetry = false
        } = options;

        const url = `${this.baseURL}${endpoint}`;
        const requestOptions = {
            method: method.toUpperCase(),
            headers: {
                'Content-Type': 'application/json',
            },
            signal: AbortSignal.timeout(timeout)
        };

        if (data) {
            requestOptions.body = JSON.stringify(data);
        }

        let lastError = null;

        for (let attempt = 0; attempt <= retries; attempt++) {
            try {
                const response = await fetch(url, requestOptions);

                // Update connection status on successful request
                this.updateConnectionStatus('connected');

                if (!response.ok) {
                    const errorData = await response.json().catch(() => ({}));
                    const error = new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`);
                    error.status = response.status;
                    error.statusText = response.statusText;
                    error.response = response;
                    throw error;
                }

                return await response.json();

            } catch (error) {
                lastError = error;

                // Handle different types of errors
                if (error.name === 'AbortError' || error.name === 'TimeoutError') {
                    this.updateConnectionStatus('timeout');
                } else if (error.name === 'TypeError' && error.message.includes('fetch')) {
                    this.updateConnectionStatus('disconnected');
                } else if (error.status >= 500) {
                    this.updateConnectionStatus('server_error');
                } else if (error.status >= 400 && error.status < 500) {
                    // Client errors shouldn't be retried
                    this.updateConnectionStatus('connected');
                    throw error;
                }

                // Don't retry on the last attempt or if skipRetry is true
                if (attempt === retries || skipRetry) {
                    break;
                }

                // Wait before retrying with exponential backoff
                const delay = this.retryDelay * Math.pow(2, attempt);
                await this.sleep(delay);

                console.log(`Retrying request to ${endpoint} (attempt ${attempt + 2}/${retries + 1})`);
            }
        }

        // All retries failed
        this.updateConnectionStatus('failed');
        throw lastError;
    },

    async get(endpoint, options = {}) {
        return this.request('GET', endpoint, null, options);
    },

    async post(endpoint, data, options = {}) {
        return this.request('POST', endpoint, data, options);
    },

    async put(endpoint, data, options = {}) {
        return this.request('PUT', endpoint, data, options);
    },

    async delete(endpoint, options = {}) {
        return this.request('DELETE', endpoint, null, options);
    },

    // Specialized methods for specific endpoints
    async analyzeDocument(filePath, provider = 'Ollama') {
        return this.post('/analizar', {
            file_path: filePath,
            provider: provider
        }, { timeout: 60000 }); // Longer timeout for analysis start
    },

    async getAnalysisStatus(jobId) {
        return this.get(`/status/${jobId}`, { skipRetry: true }); // Don't retry status checks
    },

    async getAnalysisResults(jobId) {
        return this.get(`/results/${jobId}`, { timeout: 60000 }); // Longer timeout for results
    },

    async sendChatMessage(question, jobId, conversationId = null) {
        return this.post('/chat', {
            pregunta: question,
            expediente_id: jobId,
            conversation_id: conversationId
        }, { timeout: 45000 }); // Longer timeout for chat
    },

    async checkHealth() {
        return this.get('/health', {
            retries: 1,
            timeout: 5000,
            skipRetry: true
        });
    },

    async listJobs() {
        return this.get('/jobs');
    },

    async deleteJob(jobId) {
        return this.delete(`/jobs/${jobId}`);
    },

    async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);

        const url = `${this.baseURL}/upload`;
        const response = await fetch(url, {
            method: 'POST',
            body: formData,
            signal: AbortSignal.timeout(this.timeout)
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`);
        }

        return await response.json();
    },

    // Connection monitoring
    updateConnectionStatus(status) {
        if (this.connectionStatus !== status) {
            const previousStatus = this.connectionStatus;
            this.connectionStatus = status;

            console.log(`Connection status changed: ${previousStatus} -> ${status}`);

            if (this.onConnectionChange) {
                this.onConnectionChange(status, previousStatus);
            }
        }
    },

    getConnectionStatus() {
        return this.connectionStatus;
    },

    isConnected() {
        return this.connectionStatus === 'connected';
    },

    // Utility methods
    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    },

    // Connection testing
    async testConnection() {
        try {
            await this.checkHealth();
            return true;
        } catch (error) {
            console.error('Connection test failed:', error);
            return false;
        }
    },

    // Periodic connection monitoring
    startConnectionMonitoring(intervalMs = 30000) {
        if (this.connectionMonitorInterval) {
            clearInterval(this.connectionMonitorInterval);
        }

        this.connectionMonitorInterval = setInterval(async () => {
            if (this.connectionStatus === 'disconnected' || this.connectionStatus === 'failed') {
                const isConnected = await this.testConnection();
                if (isConnected) {
                    console.log('Connection restored');
                }
            }
        }, intervalMs);
    },

    stopConnectionMonitoring() {
        if (this.connectionMonitorInterval) {
            clearInterval(this.connectionMonitorInterval);
            this.connectionMonitorInterval = null;
        }
    }
};

// Electron API (would be provided by preload script)
const electronAPI = {
    async selectFile() {
        // Mock implementation - in real app this would use Electron's dialog
        return new Promise((resolve) => {
            const input = document.createElement('input');
            input.type = 'file';
            input.accept = '.txt,.doc,.docx';
            input.onchange = (e) => {
                const file = e.target.files[0];
                if (file) {
                    resolve({
                        success: true,
                        filePath: file.path || file.name, // In real Electron, this would be the full path
                        fileName: file.name
                    });
                } else {
                    resolve({ success: false });
                }
            };
            input.click();
        });
    },

    async showErrorDialog(title, message) {
        alert(`${title}: ${message}`);
    },

    async showInfoDialog(title, message) {
        alert(`${title}: ${message}`);
    }
};

class AppState {
    constructor() {
        this.currentFile = null;
        this.currentJobId = null;
        this.analysisInProgress = false;
        this.analysisResults = null;
        this.connectionStatus = 'disconnected';
        this.chatEnabled = false;
        this.conversationId = null;
        this.conversationHistory = [];
        this.logs = [];

        // Initialize state
        this.init();
    }

    init() {
        console.log('Initializing application state...');

        // Set up API connection monitoring
        backendAPI.onConnectionChange = (newStatus, oldStatus) => {
            this.updateConnectionStatus(newStatus);

            if (newStatus === 'connected' && oldStatus !== 'connected') {
                this.addLog('info', 'Conexión restaurada');
            } else if (newStatus !== 'connected' && oldStatus === 'connected') {
                this.addLog('warning', 'Conexión perdida');
            }
        };

        // Start connection monitoring
        backendAPI.startConnectionMonitoring();

        this.checkBackendConnection();
        this.setupEventListeners();
        this.updateUI();
    }

    async checkBackendConnection() {
        try {
            this.updateConnectionStatus('connecting');
            const response = await backendAPI.checkHealth();

            if (response.status === 'healthy' || response.status === 'degraded') {
                this.updateConnectionStatus('connected');
                this.addLog('info', `Conexión establecida - Estado: ${response.status}`);

                // Log any configuration issues if degraded
                if (response.status === 'degraded' && response.config_errors?.length > 0) {
                    this.addLog('warning', `Configuración degradada: ${response.config_errors.join(', ')}`);
                }
            } else {
                throw new Error(`Backend unhealthy: ${response.status}`);
            }
        } catch (error) {
            const status = backendAPI.getConnectionStatus();
            this.updateConnectionStatus(status);

            let errorMessage = 'Error de conexión';
            if (error.name === 'AbortError' || error.name === 'TimeoutError') {
                errorMessage = 'Timeout de conexión - El servidor no responde';
            } else if (error.message.includes('fetch')) {
                errorMessage = 'No se puede conectar al servidor - Verifique que esté ejecutándose';
            } else if (error.status >= 500) {
                errorMessage = `Error del servidor: ${error.message}`;
            } else {
                errorMessage = `Error de conexión: ${error.message}`;
            }

            this.addLog('error', errorMessage);
            console.error('Backend connection failed:', error);
        }
    }

    updateConnectionStatus(status) {
        this.connectionStatus = status;
        const statusIndicator = document.getElementById('statusIndicator');
        const statusText = document.getElementById('statusText');

        if (statusIndicator && statusText) {
            statusIndicator.className = `status-indicator ${status}`;

            switch (status) {
                case 'connected':
                    statusText.textContent = 'Conectado';
                    break;
                case 'connecting':
                    statusText.textContent = 'Conectando...';
                    break;
                case 'disconnected':
                    statusText.textContent = 'Desconectado';
                    break;
                case 'timeout':
                    statusText.textContent = 'Timeout';
                    break;
                case 'server_error':
                    statusText.textContent = 'Error del servidor';
                    break;
                case 'failed':
                    statusText.textContent = 'Conexión fallida';
                    break;
                default:
                    statusText.textContent = 'Estado desconocido';
            }
        }

        // Update UI elements based on connection status
        this.updateUIForConnectionStatus(status);
    }

    updateUIForConnectionStatus(status) {
        const isConnected = status === 'connected';

        // Enable/disable analysis button based on connection
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn && !this.analysisInProgress) {
            analyzeBtn.disabled = !isConnected || !this.currentFile;
        }

        // Update chat input placeholder and state
        this.handleChatInput();

        // Show/hide connection warning
        const connectionWarning = document.getElementById('connectionWarning');
        if (connectionWarning) {
            connectionWarning.style.display = isConnected ? 'none' : 'block';
        }

        // Show/hide reconnect button
        const reconnectBtn = document.getElementById('reconnectBtn');
        if (reconnectBtn) {
            reconnectBtn.style.display = isConnected ? 'none' : 'inline-block';
        }
    }

    setupEventListeners() {
        // File selection
        const fileUploadArea = document.getElementById('fileUploadArea');
        const selectFileBtn = document.getElementById('selectFileBtn');
        const changeFileBtn = document.getElementById('changeFileBtn');

        if (fileUploadArea) {
            fileUploadArea.addEventListener('click', () => this.selectFile());
            fileUploadArea.addEventListener('dragover', (e) => this.handleDragOver(e));
            fileUploadArea.addEventListener('dragleave', (e) => this.handleDragLeave(e));
            fileUploadArea.addEventListener('drop', (e) => this.handleFileDrop(e));
        }

        if (selectFileBtn) {
            selectFileBtn.addEventListener('click', () => this.selectFile());
        }

        if (changeFileBtn) {
            changeFileBtn.addEventListener('click', () => this.selectFile());
        }

        // Analysis controls
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.addEventListener('click', () => this.startAnalysis());
        }

        // Results actions
        const newAnalysisBtn = document.getElementById('newAnalysisBtn');
        const exportResultsBtn = document.getElementById('exportResultsBtn');

        if (newAnalysisBtn) {
            newAnalysisBtn.addEventListener('click', () => this.startNewAnalysis());
        }

        if (exportResultsBtn) {
            exportResultsBtn.addEventListener('click', () => this.exportResults());
        }

        // Chat interface
        const chatInput = document.getElementById('chatInput');
        const chatSendBtn = document.getElementById('chatSendBtn');

        if (chatInput) {
            chatInput.addEventListener('input', () => this.handleChatInput());
            chatInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.sendChatMessage();
                }
            });
        }

        if (chatSendBtn) {
            chatSendBtn.addEventListener('click', () => this.sendChatMessage());
        }

        // Chat control buttons
        const clearChatBtn = document.getElementById('clearChatBtn');
        const exportChatBtn = document.getElementById('exportChatBtn');

        if (clearChatBtn) {
            clearChatBtn.addEventListener('click', () => this.clearChatHistory());
        }

        if (exportChatBtn) {
            exportChatBtn.addEventListener('click', () => this.exportChatHistory());
        }

        // Log controls
        const clearLogBtn = document.getElementById('clearLogBtn');
        const toggleLogBtn = document.getElementById('toggleLogBtn');

        if (clearLogBtn) {
            clearLogBtn.addEventListener('click', () => this.clearLogs());
        }

        if (toggleLogBtn) {
            toggleLogBtn.addEventListener('click', () => this.toggleLogSection());
        }

        // Reconnection button
        const reconnectBtn = document.getElementById('reconnectBtn');
        if (reconnectBtn) {
            reconnectBtn.addEventListener('click', () => this.attemptReconnection());
        }

        // Progress control buttons
        const pauseAnalysisBtn = document.getElementById('pauseAnalysisBtn');
        const cancelAnalysisBtn = document.getElementById('cancelAnalysisBtn');

        if (pauseAnalysisBtn) {
            pauseAnalysisBtn.addEventListener('click', () => this.pauseAnalysis());
        }

        if (cancelAnalysisBtn) {
            cancelAnalysisBtn.addEventListener('click', () => this.cancelAnalysis());
        }
    }

    async selectFile() {
        try {
            const result = await electronAPI.selectFile();

            if (result.success) {
                // Validate file type
                if (!utils.isValidFileType(result.fileName)) {
                    await electronAPI.showErrorDialog(
                        'Tipo de archivo no válido',
                        'Por favor selecciona un archivo .txt, .doc o .docx'
                    );
                    return;
                }

                // Get file stats
                const fileStats = await this.getFileStats(result.filePath);

                this.currentFile = {
                    path: result.filePath,
                    name: result.fileName,
                    size: fileStats.size,
                    lastModified: fileStats.lastModified
                };

                this.updateFileDisplay();
                this.addLog('info', `Archivo seleccionado: ${result.fileName}`);
            }
        } catch (error) {
            console.error('File selection error:', error);
            await electronAPI.showErrorDialog('Error', `Error al seleccionar archivo: ${error.message}`);
        }
    }

    async getFileStats(filePath) {
        // This would typically use Node.js fs module through IPC
        // For now, return mock data
        return {
            size: Math.floor(Math.random() * 1000000) + 100000, // Random size between 100KB-1MB
            lastModified: new Date().toISOString()
        };
    }

    handleDragOver(e) {
        e.preventDefault();
        e.stopPropagation();
        e.currentTarget.classList.add('dragover');
    }

    handleDragLeave(e) {
        e.preventDefault();
        e.stopPropagation();
        e.currentTarget.classList.remove('dragover');
    }

    async handleFileDrop(e) {
        e.preventDefault();
        e.stopPropagation();
        e.currentTarget.classList.remove('dragover');

        const files = Array.from(e.dataTransfer.files);

        if (files.length === 0) return;

        const file = files[0];

        // Validate file type
        if (!utils.isValidFileType(file.name)) {
            await electronAPI.showErrorDialog(
                'Tipo de archivo no válido',
                'Por favor selecciona un archivo .txt, .doc o .docx'
            );
            return;
        }

        this.currentFile = {
            path: file.path,
            name: file.name,
            size: file.size,
            lastModified: new Date(file.lastModified).toISOString()
        };

        this.updateFileDisplay();
        this.addLog('info', `Archivo arrastrado: ${file.name}`);
    }

    updateFileDisplay() {
        const fileUploadArea = document.getElementById('fileUploadArea');
        const selectedFile = document.getElementById('selectedFile');
        const fileName = document.getElementById('fileName');
        const fileSize = document.getElementById('fileSize');

        if (this.currentFile) {
            if (fileUploadArea) fileUploadArea.style.display = 'none';
            if (selectedFile) selectedFile.style.display = 'block';
            if (fileName) fileName.textContent = this.currentFile.name;
            if (fileSize) fileSize.textContent = utils.formatFileSize(this.currentFile.size);
        } else {
            if (fileUploadArea) fileUploadArea.style.display = 'block';
            if (selectedFile) selectedFile.style.display = 'none';
        }
    }

    async startAnalysis() {
        if (!this.currentFile) {
            await electronAPI.showErrorDialog('Error', 'Por favor selecciona un archivo primero');
            return;
        }

        if (!backendAPI.isConnected()) {
            await electronAPI.showErrorDialog('Error', 'No hay conexión con el backend');
            return;
        }

        try {
            this.analysisInProgress = true;
            this.analysisStartTime = Date.now();
            this.lastProgress = 0;
            this.lastStage = null;
            this.updateAnalysisUI();

            const providerSelect = document.getElementById('providerSelect');
            const provider = providerSelect ? providerSelect.value : 'Ollama';

            this.addLog('info', `Iniciando análisis del expediente con proveedor: ${provider}...`);
            this.showLoadingState('Iniciando análisis...');

            // Start analysis using enhanced API client
            const response = await backendAPI.analyzeDocument(this.currentFile.path, provider);

            this.currentJobId = response.job_id;
            this.addLog('success', `Análisis iniciado - Job ID: ${this.currentJobId}`);

            // Hide initial loading state
            this.hideLoadingState();

            // Start monitoring progress with real-time updates
            this.startProgressMonitoring();

        } catch (error) {
            console.error('Analysis start error:', error);
            this.analysisInProgress = false;
            this.updateAnalysisUI();
            this.hideLoadingState();

            let errorMessage = 'Error al iniciar análisis';
            if (error.status === 404) {
                errorMessage = 'Archivo no encontrado. Verifique la ruta del archivo.';
            } else if (error.status === 400) {
                errorMessage = 'Solicitud inválida. Verifique el formato del archivo.';
            } else if (error.status >= 500) {
                errorMessage = 'Error del servidor. Intente nuevamente en unos momentos.';
            } else if (error.name === 'AbortError' || error.name === 'TimeoutError') {
                errorMessage = 'Timeout al iniciar análisis. El servidor puede estar sobrecargado.';
            } else {
                errorMessage = `Error al iniciar análisis: ${error.message}`;
            }

            this.addLog('error', errorMessage);
            await electronAPI.showErrorDialog('Error', errorMessage);
        }
    }

    async monitorProgress() {
        if (!this.currentJobId || !this.analysisInProgress) return;

        try {
            const status = await backendAPI.getAnalysisStatus(this.currentJobId);

            this.updateProgressDisplay(status);

            if (status.status === 'completed') {
                this.analysisInProgress = false;
                this.stopProgressMonitoring();
                this.hideLoadingState();
                await this.loadResults();
                this.addLog('success', 'Análisis completado exitosamente');

                // Show completion notification with sound
                this.showCompletionNotification();

            } else if (status.status === 'failed') {
                this.analysisInProgress = false;
                this.stopProgressMonitoring();
                this.updateAnalysisUI();
                this.hideLoadingState();

                const errorMessage = status.error_message || 'Error desconocido durante el análisis';
                this.addLog('error', `Análisis falló: ${errorMessage}`);

                // Show error notification with recovery options
                this.showErrorNotification(errorMessage);

            } else if (status.status === 'pending' || status.status === 'processing' || status.status === 'mapping') {
                // Continue monitoring - the interval is managed by startProgressMonitoring

            } else {
                // Unknown status, continue monitoring with longer interval
                this.addLog('warning', `Estado desconocido: ${status.status}`);
            }

        } catch (error) {
            await this.handleProgressError(error);
        }
    }

    getAdaptivePollingInterval() {
        // Adaptive polling interval based on current progress and connection health
        const baseInterval = 2000; // 2 seconds base

        if (this.monitoringRetryCount > 0) {
            // Increase interval if we've had errors
            return Math.min(baseInterval * Math.pow(1.5, this.monitoringRetryCount), 10000);
        }

        if (this.progressStalled) {
            // Reduce polling frequency if progress is stalled
            return 5000; // 5 seconds
        }

        return baseInterval;
    }

    checkProgressHealth() {
        // Check if monitoring is healthy and adjust accordingly
        const now = Date.now();
        const timeSinceLastUpdate = now - this.lastProgressUpdate;

        // If no update for more than 60 seconds, consider it stalled
        if (timeSinceLastUpdate > 60000 && !this.progressStalled) {
            this.progressStalled = true;
            this.addLog('warning', 'Progreso detenido - Reduciendo frecuencia de monitoreo');
        }
    }

    detectProgressStall() {
        // Detect if progress has been stalled for too long
        if (!this.analysisInProgress || !this.currentJobId) return;

        const now = Date.now();
        const timeSinceLastUpdate = now - this.lastProgressUpdate;

        if (timeSinceLastUpdate > 300000) { // 5 minutes
            this.addLog('warning', 'El análisis parece estar detenido. Verificando estado del servidor...');
            this.checkServerHealth();
        }
    }

    async checkServerHealth() {
        try {
            const health = await backendAPI.checkHealth();
            if (health.status === 'healthy') {
                this.addLog('info', 'Servidor funcionando correctamente - El análisis puede estar en una etapa compleja');
            } else {
                this.addLog('warning', `Estado del servidor: ${health.status}`);
            }
        } catch (error) {
            this.addLog('error', 'No se puede verificar el estado del servidor');
        }
    }

    startProgressMonitoring() {
        // Clear any existing monitoring
        this.stopProgressMonitoring();

        // Initialize monitoring state
        this.monitoringRetryCount = 0;
        this.lastProgressUpdate = Date.now();
        this.progressStalled = false;

        // Start monitoring with immediate first check
        this.monitorProgress();

        // Set up adaptive polling with different intervals based on progress
        this.progressMonitorInterval = setInterval(() => {
            if (this.analysisInProgress && this.currentJobId) {
                this.monitorProgress();
                this.checkProgressHealth();
            } else {
                this.stopProgressMonitoring();
            }
        }, this.getAdaptivePollingInterval());

        // Set up stall detection
        this.stallDetectionInterval = setInterval(() => {
            this.detectProgressStall();
        }, 30000); // Check every 30 seconds for stalls
    }

    stopProgressMonitoring() {
        if (this.progressMonitorInterval) {
            clearInterval(this.progressMonitorInterval);
            this.progressMonitorInterval = null;
        }

        if (this.progressMonitorTimeout) {
            clearTimeout(this.progressMonitorTimeout);
            this.progressMonitorTimeout = null;
        }

        if (this.stallDetectionInterval) {
            clearInterval(this.stallDetectionInterval);
            this.stallDetectionInterval = null;
        }

        // Reset monitoring state
        this.monitoringRetryCount = 0;
        this.progressStalled = false;
    }

    async handleProgressError(error, retryCount = 0) {
        const maxRetries = 3;

        console.error(`Progress monitoring error (attempt ${retryCount + 1}):`, error);

        if (error.status === 404) {
            // Job not found - stop monitoring
            this.analysisInProgress = false;
            this.updateAnalysisUI();
            this.hideLoadingState();
            this.addLog('error', 'Job no encontrado - El análisis puede haber sido eliminado');
            this.showNotification('Error', 'El trabajo de análisis no fue encontrado.', 'error');
            return;
        }

        if (!backendAPI.isConnected()) {
            // Connection lost
            this.addLog('warning', 'Conexión perdida durante el monitoreo - Reintentando...');

            if (retryCount < maxRetries) {
                // Try to reconnect and retry
                const reconnected = await backendAPI.testConnection();
                if (reconnected) {
                    this.addLog('info', 'Conexión restaurada - Continuando monitoreo');
                    // Retry after a delay
                    setTimeout(() => this.monitorProgress(), 5000);
                    return;
                }
            }

            // Max retries reached or couldn't reconnect
            this.analysisInProgress = false;
            this.updateAnalysisUI();
            this.hideLoadingState();
            this.addLog('error', 'Conexión perdida durante el análisis - Monitoreo detenido');
            this.showNotification('Conexión perdida', 'Se perdió la conexión durante el análisis. El proceso puede continuar en el servidor.', 'warning');
            return;
        }

        // Other errors - retry with exponential backoff
        if (retryCount < maxRetries) {
            const delay = Math.pow(2, retryCount) * 2000; // 2s, 4s, 8s
            this.addLog('warning', `Error temporal monitoreando progreso - Reintentando en ${delay / 1000}s`);

            this.progressMonitorTimeout = setTimeout(() => {
                this.handleProgressError(error, retryCount + 1);
            }, delay);
        } else {
            // Max retries reached
            this.addLog('error', 'Error persistente monitoreando progreso - Deteniendo monitoreo');
            this.showNotification('Error de monitoreo', 'No se puede obtener el estado del análisis. El proceso puede continuar en el servidor.', 'error');
        }
    }

    updateProgressDisplay(status) {
        const progressSection = document.getElementById('progressSection');
        const progressText = document.getElementById('progressText');
        const progressPercentage = document.getElementById('progressPercentage');
        const progressFill = document.getElementById('progressFill');
        const stageText = document.getElementById('stageText');

        if (progressSection) {
            progressSection.style.display = this.analysisInProgress ? 'block' : 'none';
        }

        // Update progress bar with enhanced animation
        if (status.progress_percentage !== undefined) {
            const progress = Math.round(status.progress_percentage);
            const previousProgress = this.lastProgress || 0;

            if (progressPercentage) {
                progressPercentage.textContent = `${progress}%`;

                // Add progress change indicator
                if (progress > previousProgress) {
                    progressPercentage.classList.add('progress-updated');
                    setTimeout(() => {
                        progressPercentage.classList.remove('progress-updated');
                    }, 1000);
                }
            }

            if (progressFill) {
                progressFill.style.width = `${progress}%`;

                // Enhanced visual feedback for progress changes
                if (progress > previousProgress) {
                    progressFill.style.transition = 'width 0.8s cubic-bezier(0.4, 0, 0.2, 1)';
                    progressFill.classList.add('progress-active');

                    // Add pulse effect for significant progress jumps
                    if (progress - previousProgress >= 5) {
                        progressFill.classList.add('progress-pulse');
                        setTimeout(() => {
                            progressFill.classList.remove('progress-pulse');
                        }, 1000);
                    }
                } else {
                    progressFill.classList.remove('progress-active');
                }

                // Update progress bar color based on stage
                this.updateProgressBarColor(status.status, progress);
            }

            this.lastProgress = progress;
            this.lastProgressUpdate = Date.now();

            // Reset stall detection if progress is moving
            if (progress > previousProgress) {
                this.progressStalled = false;
                this.monitoringRetryCount = 0;
            }
        }

        // Update stage information with enhanced feedback
        if (progressText) {
            const stageDisplayName = this.getStageDisplayName(status.current_stage || status.status);
            progressText.textContent = stageDisplayName;
        }

        if (stageText) {
            const stageDisplayName = this.getStageDisplayName(status.current_stage || status.status);
            stageText.textContent = stageDisplayName;

            // Add stage change animation
            if (status.current_stage && status.current_stage !== this.lastStage) {
                stageText.classList.add('stage-changed');
                setTimeout(() => {
                    stageText.classList.remove('stage-changed');
                }, 2000);
            }
        }

        // Process recent logs from backend with enhanced display
        if (status.recent_logs && Array.isArray(status.recent_logs)) {
            this.processBackendLogs(status.recent_logs);
        }

        // Enhanced stage change handling
        if (status.current_stage && status.current_stage !== this.lastStage) {
            const progress = Math.round(status.progress_percentage || 0);
            this.addLog('info', `${this.getStageDisplayName(status.current_stage)} (${progress}%)`);
            this.lastStage = status.current_stage;

            // Show enhanced stage change notification
            this.showStageChangeNotification(status.current_stage, progress);

            // Update stage progress indicator
            this.updateStageProgressIndicator(status.current_stage);
        }

        // Update estimated time remaining with better accuracy
        this.updateTimeEstimate(status);

        // Update processing statistics
        this.updateProcessingStats(status);
    }

    processBackendLogs(backendLogs) {
        // Process logs from backend and add them to frontend log
        backendLogs.forEach(logEntry => {
            if (typeof logEntry === 'string') {
                this.addLog('info', logEntry);
            } else if (logEntry.level && logEntry.message) {
                this.addLog(logEntry.level.toLowerCase(), logEntry.message);
            }
        });
    }

    getStageDisplayName(stage) {
        const stageNames = {
            'pending': 'Preparando análisis...',
            'mapping': 'Mapeando estructura del documento...',
            'processing': 'Procesando con agentes de IA...',
            'demanda': 'Analizando demanda inicial',
            'contestacion': 'Analizando contestación',
            'replica': 'Analizando réplica',
            'prueba': 'Analizando etapa probatoria',
            'alegatos': 'Analizando alegatos finales',
            'sentencia': 'Analizando sentencia',
            'apelacion': 'Analizando apelación',
            'ejecucion': 'Analizando etapa de ejecución',
            'estrategia': 'Generando análisis estratégico',
            'completed': 'Análisis completado',
            'failed': 'Análisis fallido'
        };

        return stageNames[stage] || stage || 'Procesando...';
    }

    updateProgressBarColor(status, progress) {
        const progressFill = document.getElementById('progressFill');
        if (!progressFill) return;

        // Remove existing color classes
        progressFill.classList.remove('progress-mapping', 'progress-processing', 'progress-completing', 'progress-error');

        // Add appropriate color class based on status and progress
        if (status === 'failed') {
            progressFill.classList.add('progress-error');
        } else if (status === 'mapping') {
            progressFill.classList.add('progress-mapping');
        } else if (progress >= 90) {
            progressFill.classList.add('progress-completing');
        } else {
            progressFill.classList.add('progress-processing');
        }
    }

    showStageChangeNotification(stageName, progress) {
        // Show an enhanced notification for stage changes
        const notification = document.createElement('div');
        notification.className = 'stage-notification animate-in';

        const displayName = this.getStageDisplayName(stageName);

        notification.innerHTML = `
            <div class="stage-notification-content">
                <div class="stage-icon">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M9 12l2 2 4-4"></path>
                        <circle cx="12" cy="12" r="10"></circle>
                    </svg>
                </div>
                <div class="stage-info">
                    <span class="stage-name">${displayName}</span>
                    <span class="stage-progress">${progress}%</span>
                </div>
            </div>
        `;

        // Add to progress section
        const progressSection = document.getElementById('progressSection');
        if (progressSection) {
            // Remove any existing notifications
            const existingNotifications = progressSection.querySelectorAll('.stage-notification');
            existingNotifications.forEach(n => n.remove());

            progressSection.appendChild(notification);

            // Animate out and remove
            setTimeout(() => {
                notification.classList.add('animate-out');
            }, 2500);

            setTimeout(() => {
                if (notification.parentElement) {
                    notification.remove();
                }
            }, 3000);
        }
    }

    updateStageProgressIndicator(currentStage) {
        // Update a visual indicator showing which stages have been completed
        const stageIndicator = document.getElementById('stageProgressIndicator');
        if (!stageIndicator) return;

        const stages = ['demanda', 'contestacion', 'replica', 'prueba', 'alegatos', 'sentencia', 'apelacion', 'ejecucion', 'estrategia'];
        const currentIndex = stages.indexOf(currentStage);

        stageIndicator.innerHTML = '';

        stages.forEach((stage, index) => {
            const stageElement = document.createElement('div');
            stageElement.className = 'stage-indicator-item';

            if (index < currentIndex) {
                stageElement.classList.add('completed');
            } else if (index === currentIndex) {
                stageElement.classList.add('active');
            }

            stageElement.innerHTML = `
                <div class="stage-dot"></div>
                <span class="stage-label">${this.getStageDisplayName(stage)}</span>
            `;

            stageIndicator.appendChild(stageElement);
        });
    }

    updateProcessingStats(status) {
        // Update processing statistics display
        const statsElement = document.getElementById('processingStats');
        if (!statsElement) return;

        const stats = {
            'Tiempo transcurrido': this.formatElapsedTime(),
            'Etapa actual': this.getStageDisplayName(status.current_stage || status.status),
            'Estado': this.formatStatus(status.status),
            'Progreso': `${Math.round(status.progress_percentage || 0)}%`
        };

        if (status.processing_time_seconds) {
            stats['Tiempo de procesamiento'] = this.formatDuration(status.processing_time_seconds);
        }

        statsElement.innerHTML = Object.entries(stats)
            .map(([key, value]) => `
                <div class="stat-item">
                    <span class="stat-label">${key}:</span>
                    <span class="stat-value">${value}</span>
                </div>
            `).join('');
    }

    formatElapsedTime() {
        if (!this.analysisStartTime) return 'N/A';

        const elapsed = Date.now() - this.analysisStartTime;
        return this.formatDuration(elapsed / 1000);
    }

    formatDuration(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = Math.floor(seconds % 60);

        if (hours > 0) {
            return `${hours}h ${minutes}m ${secs}s`;
        } else if (minutes > 0) {
            return `${minutes}m ${secs}s`;
        } else {
            return `${secs}s`;
        }
    }

    formatStatus(status) {
        const statusNames = {
            'pending': 'Pendiente',
            'mapping': 'Mapeando',
            'processing': 'Procesando',
            'completed': 'Completado',
            'failed': 'Fallido'
        };

        return statusNames[status] || status;
    }

    updateTimeEstimate(status) {
        const timeEstimateElement = document.getElementById('timeEstimate');
        if (!timeEstimateElement) return;

        const progress = status.progress_percentage || 0;
        const startTime = this.analysisStartTime;

        if (startTime && progress > 5) {
            const elapsed = Date.now() - startTime;
            const estimatedTotal = (elapsed / progress) * 100;
            const remaining = estimatedTotal - elapsed;

            if (remaining > 0 && progress < 95) {
                const minutes = Math.ceil(remaining / 60000);
                const seconds = Math.ceil((remaining % 60000) / 1000);

                if (minutes > 0) {
                    timeEstimateElement.textContent = `Tiempo estimado restante: ${minutes}m ${seconds}s`;
                } else {
                    timeEstimateElement.textContent = `Tiempo estimado restante: ${seconds}s`;
                }

                // Add confidence indicator based on progress stability
                const confidence = this.calculateTimeEstimateConfidence(progress);
                timeEstimateElement.setAttribute('data-confidence', confidence);
            } else {
                timeEstimateElement.textContent = 'Finalizando...';
            }
        } else if (progress <= 5) {
            timeEstimateElement.textContent = 'Calculando tiempo estimado...';
        } else {
            timeEstimateElement.textContent = 'Tiempo no disponible';
        }
    }

    calculateTimeEstimateConfidence(progress) {
        // Calculate confidence in time estimate based on progress stability
        if (progress < 10) return 'low';
        if (progress < 30) return 'medium';
        if (progress < 70) return 'high';
        return 'very-high';
    }

    showCompletionNotification() {
        // Show enhanced completion notification
        this.showNotification(
            'Análisis Completado',
            'El análisis del expediente ha finalizado exitosamente. Los resultados están disponibles para revisión.',
            'success',
            {
                persistent: true,
                actions: [
                    {
                        text: 'Ver Resultados',
                        action: () => this.scrollToResults()
                    },
                    {
                        text: 'Exportar',
                        action: () => this.exportResults()
                    }
                ]
            }
        );

        // Play completion sound if available
        this.playNotificationSound('success');

        // Show completion animation
        this.showCompletionAnimation();
    }

    showErrorNotification(errorMessage) {
        // Show enhanced error notification with recovery options
        this.showNotification(
            'Análisis Fallido',
            errorMessage,
            'error',
            {
                persistent: true,
                actions: [
                    {
                        text: 'Reintentar',
                        action: () => this.retryAnalysis()
                    },
                    {
                        text: 'Ver Logs',
                        action: () => this.showLogSection()
                    },
                    {
                        text: 'Reportar Error',
                        action: () => this.reportError(errorMessage)
                    }
                ]
            }
        );

        // Play error sound if available
        this.playNotificationSound('error');
    }

    showNotification(title, message, type = 'info', options = {}) {
        // Enhanced notification system
        const notification = document.createElement('div');
        notification.className = `notification notification-${type} ${options.persistent ? 'persistent' : ''}`;

        let actionsHTML = '';
        if (options.actions && options.actions.length > 0) {
            actionsHTML = `
                <div class="notification-actions">
                    ${options.actions.map(action => `
                        <button class="notification-action-btn" data-action="${action.text}">
                            ${action.text}
                        </button>
                    `).join('')}
                </div>
            `;
        }

        notification.innerHTML = `
            <div class="notification-content">
                <div class="notification-icon">
                    ${this.getNotificationIcon(type)}
                </div>
                <div class="notification-text">
                    <div class="notification-title">${title}</div>
                    <div class="notification-message">${message}</div>
                </div>
                <button class="notification-close" aria-label="Cerrar">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
            ${actionsHTML}
        `;

        // Add to notification container
        let container = document.getElementById('notificationContainer');
        if (!container) {
            container = document.createElement('div');
            container.id = 'notificationContainer';
            container.className = 'notification-container';
            document.body.appendChild(container);
        }

        container.appendChild(notification);

        // Add event listeners
        const closeBtn = notification.querySelector('.notification-close');
        closeBtn.addEventListener('click', () => {
            this.removeNotification(notification);
        });

        // Add action listeners
        if (options.actions) {
            options.actions.forEach(action => {
                const btn = notification.querySelector(`[data-action="${action.text}"]`);
                if (btn) {
                    btn.addEventListener('click', () => {
                        action.action();
                        if (!options.persistent) {
                            this.removeNotification(notification);
                        }
                    });
                }
            });
        }

        // Auto-remove non-persistent notifications
        if (!options.persistent) {
            setTimeout(() => {
                this.removeNotification(notification);
            }, 5000);
        }

        // Animate in
        setTimeout(() => {
            notification.classList.add('show');
        }, 100);
    }

    getNotificationIcon(type) {
        const icons = {
            success: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M9 12l2 2 4-4"></path>
                        <circle cx="12" cy="12" r="10"></circle>
                      </svg>`,
            error: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <circle cx="12" cy="12" r="10"></circle>
                      <line x1="15" y1="9" x2="9" y2="15"></line>
                      <line x1="9" y1="9" x2="15" y2="15"></line>
                    </svg>`,
            warning: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>
                        <line x1="12" y1="9" x2="12" y2="13"></line>
                        <line x1="12" y1="17" x2="12.01" y2="17"></line>
                      </svg>`,
            info: `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                     <circle cx="12" cy="12" r="10"></circle>
                     <path d="M12 16v-4"></path>
                     <path d="M12 8h.01"></path>
                   </svg>`
        };

        return icons[type] || icons.info;
    }

    removeNotification(notification) {
        notification.classList.add('hide');
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 300);
    }

    playNotificationSound(type) {
        // Play notification sound if audio is enabled
        try {
            const audio = new Audio();
            if (type === 'success') {
                // Success sound (you would need to add actual audio files)
                // audio.src = 'sounds/success.mp3';
            } else if (type === 'error') {
                // Error sound
                // audio.src = 'sounds/error.mp3';
            }
            // audio.play().catch(() => {}); // Ignore errors if audio fails
        } catch (error) {
            // Ignore audio errors
        }
    }

    showCompletionAnimation() {
        // Show a celebratory animation for completion
        const progressFill = document.getElementById('progressFill');
        if (progressFill) {
            progressFill.classList.add('completion-animation');
            setTimeout(() => {
                progressFill.classList.remove('completion-animation');
            }, 2000);
        }
    }

    scrollToResults() {
        const resultsSection = document.getElementById('resultsSection');
        if (resultsSection) {
            resultsSection.scrollIntoView({ behavior: 'smooth' });
        }
    }

    retryAnalysis() {
        if (this.currentFile) {
            this.startAnalysis();
        }
    }

    showLogSection() {
        const logSection = document.getElementById('logSection');
        if (logSection) {
            logSection.scrollIntoView({ behavior: 'smooth' });
            logSection.classList.add('highlight');
            setTimeout(() => {
                logSection.classList.remove('highlight');
            }, 2000);
        }
    }

    reportError(errorMessage) {
        // Open error reporting (could be email, form, etc.)
        const subject = encodeURIComponent('Error en La Máquina de Ganar Casos');
        const body = encodeURIComponent(`Error reportado:\n\n${errorMessage}\n\nArchivo: ${this.currentFile?.name || 'N/A'}\nFecha: ${new Date().toISOString()}`);

        // This would typically open an email client or error reporting form
        console.log('Error report:', { errorMessage, file: this.currentFile });

        this.showNotification(
            'Error Reportado',
            'La información del error ha sido registrada para revisión.',
            'info'
        );
    }

    async loadResults() {
        if (!this.currentJobId) return;

        try {
            this.showLoadingState('Cargando resultados...');

            const results = await backendAPI.getAnalysisResults(this.currentJobId);
            this.analysisResults = results;

            this.displayResults();
            this.enableChat();
            this.updateAnalysisUI();

            this.addLog('info', 'Resultados cargados exitosamente');

        } catch (error) {
            console.error('Results loading error:', error);

            let errorMessage = 'Error cargando resultados';
            if (error.status === 404) {
                errorMessage = 'Resultados no encontrados - El análisis puede no haber completado correctamente';
            } else if (error.status === 202) {
                errorMessage = 'Análisis aún en progreso - Los resultados no están listos';
            } else if (error.status >= 500) {
                errorMessage = 'Error del servidor al cargar resultados';
            } else {
                errorMessage = `Error cargando resultados: ${error.message}`;
            }

            this.addLog('error', errorMessage);
            this.showNotification('Error', errorMessage, 'error');
        } finally {
            this.hideLoadingState();
        }
    }

    displayResults() {
        const resultsSection = document.getElementById('resultsSection');
        const summaryContent = document.getElementById('summaryContent');
        const stagesList = document.getElementById('stagesList');
        const recommendationsContent = document.getElementById('recommendationsContent');

        if (resultsSection) {
            resultsSection.style.display = 'block';
        }

        if (this.analysisResults) {
            // Display summary
            if (summaryContent) {
                summaryContent.innerHTML = this.generateSummaryHTML();
            }

            // Display stages
            if (stagesList) {
                stagesList.innerHTML = this.generateStagesHTML();
            }

            // Display recommendations
            if (recommendationsContent) {
                recommendationsContent.innerHTML = this.generateRecommendationsHTML();
            }
        }
    }

    generateSummaryHTML() {
        if (!this.analysisResults) return '<p>No hay resultados disponibles</p>';

        const summary = this.analysisResults.strategic_synthesis || {};
        const processing = this.analysisResults.processing_summary || {};

        return `
            <div class="summary-item">
                <h4>Estado del Procesamiento</h4>
                <p><strong>Etapas procesadas:</strong> ${processing.total_stages_processed || 0}</p>
                <p><strong>Análisis exitosos:</strong> ${processing.successful_analyses || 0}</p>
                <p><strong>Análisis fallidos:</strong> ${processing.failed_analyses || 0}</p>
            </div>
            <div class="summary-item">
                <h4>Información del Documento</h4>
                <p><strong>Archivo:</strong> ${this.currentFile?.name || 'N/A'}</p>
                <p><strong>Tamaño:</strong> ${this.currentFile ? utils.formatFileSize(this.currentFile.size) : 'N/A'}</p>
                <p><strong>Etapas identificadas:</strong> ${this.analysisResults.document_mapping?.stages_found || 0}</p>
            </div>
        `;
    }

    generateStagesHTML() {
        if (!this.analysisResults?.stage_analysis) {
            return '<p>No hay análisis de etapas disponible</p>';
        }

        const stages = this.analysisResults.stage_analysis;
        let html = '';

        for (const [stageName, stageData] of Object.entries(stages)) {
            const hasError = stageData.error;
            const statusClass = hasError ? 'stage-error' : 'stage-success';

            html += `
                <div class="stage-item ${statusClass}">
                    <div class="stage-header">
                        <h4>${this.formatStageName(stageName)}</h4>
                        <span class="stage-status">${hasError ? 'Error' : 'Completado'}</span>
                    </div>
                    <div class="stage-content">
                        ${hasError ?
                    `<p class="error-message">${stageData.error}</p>` :
                    this.formatStageContent(stageData)
                }
                    </div>
                </div>
            `;
        }

        return html;
    }

    formatStageName(stageName) {
        const stageNames = {
            'demanda': 'Demanda',
            'contestacion': 'Contestación',
            'replica': 'Réplica',
            'prueba': 'Etapa Probatoria',
            'alegatos': 'Alegatos',
            'sentencia': 'Sentencia',
            'apelacion': 'Apelación',
            'ejecucion': 'Ejecución'
        };

        return stageNames[stageName] || stageName.charAt(0).toUpperCase() + stageName.slice(1);
    }

    formatStageContent(stageData) {
        if (stageData.status === 'not_implemented') {
            return `<p class="info-message">${stageData.message}</p>`;
        }

        let html = '';

        if (stageData.preprocessing?.resumen) {
            html += `<p><strong>Resumen:</strong> ${stageData.preprocessing.resumen}</p>`;
        }

        if (stageData.analysis) {
            html += '<div class="analysis-details">';
            for (const [key, value] of Object.entries(stageData.analysis)) {
                if (typeof value === 'string' && value.length > 0) {
                    html += `<p><strong>${this.formatAnalysisKey(key)}:</strong> ${value}</p>`;
                }
            }
            html += '</div>';
        }

        return html || '<p>Análisis completado sin detalles específicos</p>';
    }

    formatAnalysisKey(key) {
        const keyNames = {
            'objeto_demanda': 'Objeto de la Demanda',
            'actor': 'Actor',
            'demandada': 'Demandada',
            'periodo_laboral': 'Período Laboral',
            'remuneracion': 'Remuneración',
            'conceptos_reclamados': 'Conceptos Reclamados',
            'defensa': 'Defensa',
            'causal_invocada': 'Causal Invocada',
            'hechos_alegados': 'Hechos Alegados'
        };

        return keyNames[key] || key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    }

    generateRecommendationsHTML() {
        if (!this.analysisResults?.strategic_synthesis) {
            return '<p>No hay recomendaciones estratégicas disponibles</p>';
        }

        // This would be populated based on the strategic synthesis results
        return `
            <div class="recommendation-item">
                <h4>Análisis Estratégico</h4>
                <p>El análisis estratégico estará disponible una vez que se implementen todos los enjambres de análisis.</p>
            </div>
            <div class="recommendation-item">
                <h4>Próximos Pasos</h4>
                <ul>
                    <li>Revisar los análisis de cada etapa procesal</li>
                    <li>Utilizar el chat para hacer consultas específicas</li>
                    <li>Exportar los resultados para su revisión</li>
                </ul>
            </div>
        `;
    }

    enableChat() {
        this.chatEnabled = true;
        this.conversationId = utils.generateId();

        const chatStatus = document.getElementById('chatStatus');
        if (chatStatus) {
            chatStatus.innerHTML = '<div class="status-dot"></div><span>Listo para consultas</span>';
        }

        this.addLog('info', 'Chat habilitado para consultas sobre el expediente');
    }

    handleChatInput() {
        const chatInput = document.getElementById('chatInput');
        const chatSendBtn = document.getElementById('chatSendBtn');

        if (chatInput && chatSendBtn) {
            const hasText = chatInput.value.trim().length > 0;
            const canSend = hasText && this.chatEnabled && this.connectionStatus === 'connected';
            chatSendBtn.disabled = !canSend;

            // Update placeholder based on state
            if (!this.chatEnabled) {
                chatInput.placeholder = 'Completa el análisis para habilitar el chat...';
            } else if (this.connectionStatus !== 'connected') {
                chatInput.placeholder = 'Conectando al servidor...';
            } else {
                chatInput.placeholder = 'Escribe tu pregunta sobre el expediente...';
            }
        }
    }

    async sendChatMessage() {
        const chatInput = document.getElementById('chatInput');

        if (!chatInput || !this.chatEnabled || !this.currentJobId) return;

        const message = chatInput.value.trim();
        if (!message) return;

        // Validate message length
        if (message.length > 1000) {
            await electronAPI.showErrorDialog(
                'Mensaje muy largo',
                'Por favor, limita tu pregunta a 1000 caracteres o menos.'
            );
            return;
        }

        try {
            // Clear input and disable send button
            chatInput.value = '';
            this.handleChatInput();

            // Add user message to chat
            this.addChatMessage('user', message);

            // Show typing indicator
            this.showChatTyping(true);

            // Update chat status
            this.updateChatStatus('Procesando consulta...');

            // Send message to backend using enhanced API client
            const response = await backendAPI.sendChatMessage(message, this.currentJobId, this.conversationId);

            // Hide typing indicator
            this.showChatTyping(false);

            // Update chat status
            this.updateChatStatus('Listo para consultas');

            // Add assistant response
            const assistantMessage = response.respuesta || response.response || 'Lo siento, no pude generar una respuesta.';
            const sources = response.fuentes || response.sources || [];

            this.addChatMessage('assistant', assistantMessage, sources);

            // Log successful chat interaction
            this.addLog('info', `Chat: Pregunta procesada (${sources.length} fuentes consultadas)`);

        } catch (error) {
            console.error('Chat error:', error);
            this.showChatTyping(false);
            this.updateChatStatus('Error en la consulta');

            let errorMessage = 'Lo siento, ocurrió un error al procesar tu consulta.';

            if (error.message.includes('404')) {
                errorMessage = 'El análisis no está disponible. Por favor, realiza un nuevo análisis.';
            } else if (error.message.includes('500')) {
                errorMessage = 'Error interno del servidor. Por favor, intenta nuevamente.';
            } else if (error.message.includes('timeout')) {
                errorMessage = 'La consulta tardó demasiado tiempo. Por favor, intenta con una pregunta más específica.';
            }

            this.addChatMessage('assistant', errorMessage, null, true);
            this.addLog('error', `Chat error: ${error.message}`);

            // Reset chat status after a delay
            setTimeout(() => {
                this.updateChatStatus('Listo para consultas');
            }, 3000);
        }
    }

    updateChatStatus(statusText) {
        const chatStatus = document.getElementById('chatStatus');
        if (chatStatus) {
            const statusSpan = chatStatus.querySelector('span');
            if (statusSpan) {
                statusSpan.textContent = statusText;
            }
        }
    }

    addChatMessage(sender, message, sources = null, isError = false) {
        const chatMessages = document.getElementById('chatMessages');
        if (!chatMessages) return;

        // Remove welcome message if it exists
        const welcomeMessage = chatMessages.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }

        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${sender}-message ${isError ? 'error-message' : ''}`;
        messageDiv.setAttribute('data-timestamp', new Date().toISOString());
        messageDiv.setAttribute('data-sender', sender);

        // Escape HTML in message content
        const escapedMessage = utils.escapeHtml(message);
        const formattedMessage = this.formatMessageText(escapedMessage);

        let messageHTML = `
            <div class="message-content">
                <div class="message-text">${formattedMessage}</div>
                <div class="message-time">${utils.formatTimestamp(new Date())}</div>
            </div>
        `;

        // Add sources if available
        if (sources && sources.length > 0) {
            messageHTML += this.formatMessageSources(sources);
        }

        messageDiv.innerHTML = messageHTML;
        chatMessages.appendChild(messageDiv);

        // Limit message history to prevent memory issues
        this.limitChatHistory(chatMessages);

        // Scroll to bottom with smooth animation
        this.scrollChatToBottom(chatMessages);

        // Store message in conversation history
        this.storeChatMessage(sender, message, sources, isError);
    }

    formatMessageText(text) {
        // Convert line breaks to HTML
        return text.replace(/\n/g, '<br>');
    }

    formatMessageSources(sources) {
        let sourcesHTML = '<div class="message-sources">';
        sourcesHTML += '<h5>Fuentes consultadas:</h5>';
        sourcesHTML += '<ul>';

        sources.forEach((source, index) => {
            const stageName = this.formatStageName(source.etapa_procesal || source.stage || 'desconocido');
            const relevance = source.relevancia || source.relevance || 0;
            const fragment = utils.escapeHtml(source.fragmento || source.content || source.text || '');

            sourcesHTML += `
                <li>
                    <div class="source-header">
                        <strong>${stageName}</strong>
                        <span class="relevance-score">Relevancia: ${(relevance * 100).toFixed(1)}%</span>
                    </div>
                    <div class="source-content">
                        <small>${fragment.length > 200 ? fragment.substring(0, 200) + '...' : fragment}</small>
                    </div>
                </li>
            `;
        });

        sourcesHTML += '</ul>';
        sourcesHTML += '</div>';

        return sourcesHTML;
    }

    limitChatHistory(chatMessages, maxMessages = 50) {
        const messages = chatMessages.querySelectorAll('.chat-message');
        if (messages.length > maxMessages) {
            const messagesToRemove = messages.length - maxMessages;
            for (let i = 0; i < messagesToRemove; i++) {
                messages[i].remove();
            }
        }
    }

    scrollChatToBottom(chatMessages) {
        // Smooth scroll to bottom
        chatMessages.scrollTo({
            top: chatMessages.scrollHeight,
            behavior: 'smooth'
        });
    }

    storeChatMessage(sender, message, sources, isError) {
        if (!this.conversationHistory) {
            this.conversationHistory = [];
        }

        const messageData = {
            id: utils.generateId(),
            sender,
            message,
            sources: sources || [],
            isError,
            timestamp: new Date().toISOString(),
            conversationId: this.conversationId
        };

        this.conversationHistory.push(messageData);

        // Limit conversation history
        if (this.conversationHistory.length > 100) {
            this.conversationHistory = this.conversationHistory.slice(-100);
        }
    }

    showChatTyping(show) {
        const chatTyping = document.getElementById('chatTyping');
        if (chatTyping) {
            chatTyping.style.display = show ? 'flex' : 'none';
        }
    }

    updateAnalysisUI() {
        const analyzeBtn = document.getElementById('analyzeBtn');
        const btnText = analyzeBtn?.querySelector('.btn-text');
        const btnSpinner = analyzeBtn?.querySelector('.btn-spinner');
        const fileSection = document.getElementById('fileSection');
        const progressSection = document.getElementById('progressSection');
        const pauseAnalysisBtn = document.getElementById('pauseAnalysisBtn');
        const cancelAnalysisBtn = document.getElementById('cancelAnalysisBtn');

        if (analyzeBtn) {
            analyzeBtn.disabled = this.analysisInProgress || !this.currentFile || !backendAPI.isConnected();
        }

        if (btnText) {
            btnText.textContent = this.analysisInProgress ? 'Analizando...' : 'Analizar Expediente';
        }

        if (btnSpinner) {
            btnSpinner.style.display = this.analysisInProgress ? 'inline-block' : 'none';
        }

        if (progressSection) {
            progressSection.style.display = this.analysisInProgress ? 'block' : 'none';
        }

        // Show/hide progress control buttons
        if (pauseAnalysisBtn) {
            pauseAnalysisBtn.style.display = this.analysisInProgress ? 'inline-block' : 'none';
        }

        if (cancelAnalysisBtn) {
            cancelAnalysisBtn.style.display = this.analysisInProgress ? 'inline-block' : 'none';
        }
    }

    startNewAnalysis() {
        // Reset state
        this.currentFile = null;
        this.currentJobId = null;
        this.analysisInProgress = false;
        this.analysisResults = null;
        this.chatEnabled = false;
        this.conversationId = null;
        this.conversationHistory = [];

        // Hide sections
        const progressSection = document.getElementById('progressSection');
        const resultsSection = document.getElementById('resultsSection');

        if (progressSection) progressSection.style.display = 'none';
        if (resultsSection) resultsSection.style.display = 'none';

        // Update UI
        this.updateFileDisplay();
        this.updateAnalysisUI();

        // Clear chat
        const chatMessages = document.getElementById('chatMessages');
        if (chatMessages) {
            chatMessages.innerHTML = `
                <div class="welcome-message">
                    <div class="message-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
                        </svg>
                    </div>
                    <p>¡Hola! Puedes hacerme preguntas sobre el expediente analizado. Por ejemplo:</p>
                    <ul>
                        <li>"¿Cuál es el estado actual del caso?"</li>
                        <li>"¿Qué pruebas se presentaron?"</li>
                        <li>"¿Cuáles son los puntos controvertidos?"</li>
                    </ul>
                </div>
            `;
        }

        this.addLog('info', 'Nueva sesión de análisis iniciada');
    }

    async exportResults() {
        if (!this.analysisResults) {
            await electronAPI.showErrorDialog('Error', 'No hay resultados para exportar');
            return;
        }

        try {
            // This would typically save to a file
            // For now, just show the data in a dialog
            const resultsJSON = JSON.stringify(this.analysisResults, null, 2);
            console.log('Results to export:', resultsJSON);

            await electronAPI.showInfoDialog(
                'Exportar Resultados',
                'Los resultados se han guardado en la consola. En una implementación completa, se guardarían en un archivo.'
            );

            this.addLog('info', 'Resultados exportados');

        } catch (error) {
            console.error('Export error:', error);
            await electronAPI.showErrorDialog('Error', `Error al exportar: ${error.message}`);
        }
    }

    addLog(level, message) {
        const timestamp = new Date().toLocaleTimeString();
        const logEntry = {
            timestamp,
            level,
            message
        };

        this.logs.push(logEntry);

        // Keep only last 100 logs
        if (this.logs.length > 100) {
            this.logs = this.logs.slice(-100);
        }

        this.updateLogDisplay();
    }

    updateLogDisplay() {
        const logContent = document.getElementById('logContent');
        if (!logContent) return;

        // Show only last 20 logs in UI
        const recentLogs = this.logs.slice(-20);
        const currentLogCount = logContent.children.length;

        // If we have new logs, add them with animation
        if (recentLogs.length > currentLogCount) {
            const newLogs = recentLogs.slice(currentLogCount);

            newLogs.forEach(log => {
                const logEntry = document.createElement('div');
                logEntry.className = 'log-entry new';
                logEntry.innerHTML = `
                    <span class="log-time">[${log.timestamp}]</span>
                    <span class="log-level ${log.level}">${log.level.toUpperCase()}</span>
                    <span class="log-message">${utils.escapeHtml(log.message)}</span>
                `;

                logContent.appendChild(logEntry);

                // Remove 'new' class after animation
                setTimeout(() => {
                    logEntry.classList.remove('new');
                }, 2000);
            });

            // Remove old entries if we have too many
            while (logContent.children.length > 20) {
                logContent.removeChild(logContent.firstChild);
            }
        } else {
            // Full refresh if needed
            logContent.innerHTML = recentLogs.map(log => `
                <div class="log-entry">
                    <span class="log-time">[${log.timestamp}]</span>
                    <span class="log-level ${log.level}">${log.level.toUpperCase()}</span>
                    <span class="log-message">${utils.escapeHtml(log.message)}</span>
                </div>
            `).join('');
        }

        // Auto-scroll to bottom with smooth animation
        logContent.scrollTo({
            top: logContent.scrollHeight,
            behavior: 'smooth'
        });
    }

    clearLogs() {
        this.logs = [];
        this.updateLogDisplay();
        this.addLog('info', 'Registro de actividad limpiado');
    }

    toggleLogSection() {
        const logContent = document.getElementById('logContent');
        const toggleLogBtn = document.getElementById('toggleLogBtn');
        const toggleLogText = document.getElementById('toggleLogText');

        if (logContent && toggleLogText) {
            const isVisible = logContent.style.display !== 'none';
            logContent.style.display = isVisible ? 'none' : 'block';
            toggleLogText.textContent = isVisible ? 'Mostrar' : 'Ocultar';
        }
    }

    updateUI() {
        this.updateFileDisplay();
        this.updateAnalysisUI();
        this.handleChatInput();
    }

    // Chat management methods
    clearChatHistory() {
        const chatMessages = document.getElementById('chatMessages');
        if (chatMessages) {
            chatMessages.innerHTML = `
                <div class="welcome-message">
                    <div class="message-icon">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
                        </svg>
                    </div>
                    <p>¡Hola! Puedes hacerme preguntas sobre el expediente analizado. Por ejemplo:</p>
                    <ul>
                        <li>"¿Cuál es el estado actual del caso?"</li>
                        <li>"¿Qué pruebas se presentaron?"</li>
                        <li>"¿Cuáles son los puntos controvertidos?"</li>
                    </ul>
                </div>
            `;
        }

        this.conversationHistory = [];
        this.addLog('info', 'Historial de chat limpiado');
    }

    exportChatHistory() {
        if (!this.conversationHistory || this.conversationHistory.length === 0) {
            electronAPI.showInfoDialog('Exportar Chat', 'No hay conversación para exportar.');
            return;
        }

        const chatData = {
            conversationId: this.conversationId,
            jobId: this.currentJobId,
            fileName: this.currentFile?.name,
            exportDate: new Date().toISOString(),
            messages: this.conversationHistory
        };

        // In a real implementation, this would save to a file
        console.log('Chat history to export:', JSON.stringify(chatData, null, 2));
        electronAPI.showInfoDialog(
            'Exportar Chat',
            `Conversación exportada con ${this.conversationHistory.length} mensajes. Ver consola para detalles.`
        );

        this.addLog('info', 'Historial de chat exportado');
    }

    getChatStatistics() {
        if (!this.conversationHistory) return null;

        const userMessages = this.conversationHistory.filter(msg => msg.sender === 'user');
        const assistantMessages = this.conversationHistory.filter(msg => msg.sender === 'assistant');
        const errorMessages = this.conversationHistory.filter(msg => msg.isError);

        return {
            totalMessages: this.conversationHistory.length,
            userMessages: userMessages.length,
            assistantMessages: assistantMessages.length,
            errorMessages: errorMessages.length,
            conversationDuration: this.conversationHistory.length > 0 ?
                new Date(this.conversationHistory[this.conversationHistory.length - 1].timestamp) -
                new Date(this.conversationHistory[0].timestamp) : 0
        };
    }

    // Loading state management
    showLoadingState(message = 'Cargando...') {
        const loadingOverlay = document.getElementById('loadingOverlay');
        const loadingMessage = document.getElementById('loadingMessage');

        if (loadingOverlay) {
            loadingOverlay.style.display = 'flex';
        }

        if (loadingMessage) {
            loadingMessage.textContent = message;
        }

        // Disable interactive elements
        this.setUIInteractive(false);
    }

    hideLoadingState() {
        const loadingOverlay = document.getElementById('loadingOverlay');

        if (loadingOverlay) {
            loadingOverlay.style.display = 'none';
        }

        // Re-enable interactive elements
        this.setUIInteractive(true);
    }

    setUIInteractive(interactive) {
        const interactiveElements = document.querySelectorAll('button, input, select, textarea');

        interactiveElements.forEach(element => {
            if (interactive) {
                element.removeAttribute('disabled');
            } else {
                element.setAttribute('disabled', 'true');
            }
        });

        // Special handling for specific elements
        if (interactive) {
            this.updateAnalysisUI();
            this.handleChatInput();
        }
    }

    // Notification system
    showNotification(title, message, type = 'info', duration = 5000) {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <div class="notification-title">${utils.escapeHtml(title)}</div>
                <div class="notification-message">${utils.escapeHtml(message)}</div>
            </div>
            <button class="notification-close" onclick="this.parentElement.remove()">×</button>
        `;

        // Add to notification container
        let container = document.getElementById('notificationContainer');
        if (!container) {
            container = document.createElement('div');
            container.id = 'notificationContainer';
            container.className = 'notification-container';
            document.body.appendChild(container);
        }

        container.appendChild(notification);

        // Auto-remove after duration
        if (duration > 0) {
            setTimeout(() => {
                if (notification.parentElement) {
                    notification.remove();
                }
            }, duration);
        }

        // Add to log
        this.addLog(type === 'error' ? 'error' : 'info', `${title}: ${message}`);
    }

    // Connection recovery methods
    async attemptReconnection() {
        this.addLog('info', 'Intentando reconectar...');
        this.showLoadingState('Reconectando...');

        // Show reconnecting status
        const reconnectBtn = document.getElementById('reconnectBtn');
        if (reconnectBtn) {
            reconnectBtn.disabled = true;
            reconnectBtn.textContent = 'Reconectando...';
        }

        try {
            const isConnected = await backendAPI.testConnection();

            if (isConnected) {
                this.addLog('success', 'Reconexión exitosa');
                this.showNotification('Conexión restaurada', 'La conexión con el servidor ha sido restaurada.', 'success');

                // Resume progress monitoring if analysis was in progress
                if (this.analysisInProgress && this.currentJobId) {
                    this.addLog('info', 'Reanudando monitoreo de progreso...');
                    this.startProgressMonitoring();
                }
            } else {
                this.addLog('error', 'Reconexión fallida');
                this.showNotification('Reconexión fallida', 'No se pudo restaurar la conexión con el servidor.', 'error');
            }
        } catch (error) {
            this.addLog('error', `Error en reconexión: ${error.message}`);
            this.showNotification('Error de reconexión', error.message, 'error');
        } finally {
            this.hideLoadingState();

            // Reset reconnect button
            if (reconnectBtn) {
                reconnectBtn.disabled = false;
                reconnectBtn.textContent = 'Reconectar';
            }
        }
    }

    // Analysis control methods
    async pauseAnalysis() {
        if (!this.currentJobId || !this.analysisInProgress) return;

        try {
            this.addLog('info', 'Pausando análisis...');
            // Note: Backend doesn't support pause yet, so we just stop monitoring
            this.stopProgressMonitoring();
            this.addLog('warning', 'Monitoreo pausado - El análisis continúa en el servidor');
            this.showNotification('Análisis pausado', 'El monitoreo se ha pausado. El análisis continúa en el servidor.', 'warning');

            // Update UI
            const pauseBtn = document.getElementById('pauseAnalysisBtn');
            if (pauseBtn) {
                pauseBtn.textContent = 'Reanudar';
                pauseBtn.onclick = () => this.resumeAnalysis();
            }

        } catch (error) {
            this.addLog('error', `Error pausando análisis: ${error.message}`);
        }
    }

    async resumeAnalysis() {
        if (!this.currentJobId) return;

        try {
            this.addLog('info', 'Reanudando monitoreo...');
            this.startProgressMonitoring();

            // Update UI
            const pauseBtn = document.getElementById('pauseAnalysisBtn');
            if (pauseBtn) {
                pauseBtn.textContent = 'Pausar';
                pauseBtn.onclick = () => this.pauseAnalysis();
            }

        } catch (error) {
            this.addLog('error', `Error reanudando análisis: ${error.message}`);
        }
    }

    async cancelAnalysis() {
        if (!this.currentJobId || !this.analysisInProgress) return;

        const confirmed = confirm('¿Estás seguro de que quieres cancelar el análisis? Esta acción no se puede deshacer.');
        if (!confirmed) return;

        try {
            this.addLog('info', 'Cancelando análisis...');
            this.showLoadingState('Cancelando análisis...');

            // Try to delete the job from backend
            await backendAPI.deleteJob(this.currentJobId);

            // Stop monitoring and reset state
            this.stopProgressMonitoring();
            this.analysisInProgress = false;
            this.currentJobId = null;
            this.updateAnalysisUI();

            this.addLog('warning', 'Análisis cancelado por el usuario');
            this.showNotification('Análisis cancelado', 'El análisis ha sido cancelado exitosamente.', 'warning');

        } catch (error) {
            this.addLog('error', `Error cancelando análisis: ${error.message}`);
            this.showNotification('Error', 'No se pudo cancelar el análisis completamente.', 'error');
        } finally {
            this.hideLoadingState();
        }
    }

    // Cleanup method
    cleanup() {
        // Stop connection monitoring
        backendAPI.stopConnectionMonitoring();

        // Stop progress monitoring
        this.stopProgressMonitoring();

        // Clear any pending timeouts
        if (this.progressMonitorTimeout) {
            clearTimeout(this.progressMonitorTimeout);
        }

        // Clear logs
        this.logs = [];

        console.log('Application state cleaned up');
    }
}

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    console.log('DOM loaded, initializing application...');
    window.appState = new AppState();
});

// Handle app errors
window.addEventListener('error', (event) => {
    console.error('Application error:', event.error);
    if (window.appState) {
        window.appState.addLog('error', `Error de aplicación: ${event.error.message}`);
    }
});

window.addEventListener('unhandledrejection', (event) => {
    console.error('Unhandled promise rejection:', event.reason);
    if (window.appState) {
        window.appState.addLog('error', `Promise rechazada: ${event.reason}`);
    }
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (window.appState) {
        window.appState.cleanup();
    }
});

console.log('La Máquina de Ganar Casos - Renderer Script Loaded');