// tests/frontend/test_progress_monitoring.js
/**
 * Tests for enhanced real-time progress monitoring functionality
 */

// Mock DOM elements for testing
const mockDOM = {
    getElementById: (id) => {
        const mockElements = {
            'progressSection': { style: { display: 'none' } },
            'progressText': { textContent: '' },
            'progressPercentage': { 
                textContent: '', 
                classList: { add: jest.fn(), remove: jest.fn() }
            },
            'progressFill': { 
                style: { width: '0%', transition: '' },
                classList: { add: jest.fn(), remove: jest.fn() }
            },
            'stageText': { 
                textContent: '',
                classList: { add: jest.fn(), remove: jest.fn() }
            },
            'timeEstimate': { 
                textContent: '',
                setAttribute: jest.fn()
            },
            'processingStats': { innerHTML: '' },
            'stageProgressIndicator': { 
                innerHTML: '',
                appendChild: jest.fn(),
                querySelectorAll: () => []
            },
            'notificationContainer': null,
            'pauseAnalysisBtn': { 
                style: { display: 'none' },
                textContent: 'Pausar',
                onclick: null
            },
            'cancelAnalysisBtn': { 
                style: { display: 'none' }
            }
        };
        return mockElements[id] || null;
    },
    createElement: (tag) => ({
        className: '',
        innerHTML: '',
        classList: { add: jest.fn(), remove: jest.fn() },
        appendChild: jest.fn(),
        remove: jest.fn(),
        querySelector: jest.fn(),
        querySelectorAll: () => [],
        addEventListener: jest.fn(),
        setAttribute: jest.fn()
    }),
    body: {
        appendChild: jest.fn()
    }
};

// Mock global objects
global.document = mockDOM;
global.setTimeout = jest.fn((fn, delay) => fn());
global.clearTimeout = jest.fn();
global.clearInterval = jest.fn();
global.setInterval = jest.fn();
global.Date = {
    now: () => 1640995200000, // Fixed timestamp for testing
    prototype: Date.prototype
};
global.console = { log: jest.fn(), error: jest.fn() };
global.confirm = jest.fn(() => true);

// Mock backend API
const mockBackendAPI = {
    getAnalysisStatus: jest.fn(),
    checkHealth: jest.fn(),
    testConnection: jest.fn()
};

// Mock app state class with enhanced progress monitoring
class MockAppState {
    constructor() {
        this.currentJobId = null;
        this.analysisInProgress = false;
        this.analysisStartTime = null;
        this.lastProgress = 0;
        this.lastStage = null;
        this.lastProgressUpdate = Date.now();
        this.progressStalled = false;
        this.monitoringRetryCount = 0;
        this.analysisPaused = false;
        this.logs = [];
        
        // Mock intervals
        this.progressMonitorInterval = null;
        this.stallDetectionInterval = null;
        this.progressMonitorTimeout = null;
    }
    
    // Enhanced progress monitoring methods
    getAdaptivePollingInterval() {
        const baseInterval = 2000;
        
        if (this.monitoringRetryCount > 0) {
            return Math.min(baseInterval * Math.pow(1.5, this.monitoringRetryCount), 10000);
        }
        
        if (this.progressStalled) {
            return 5000;
        }
        
        return baseInterval;
    }
    
    checkProgressHealth() {
        const now = Date.now();
        const timeSinceLastUpdate = now - this.lastProgressUpdate;
        
        if (timeSinceLastUpdate > 60000 && !this.progressStalled) {
            this.progressStalled = true;
            this.addLog('warning', 'Progreso detenido - Reduciendo frecuencia de monitoreo');
        }
    }
    
    detectProgressStall() {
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
            const health = await mockBackendAPI.checkHealth();
            if (health.status === 'healthy') {
                this.addLog('info', 'Servidor funcionando correctamente - El análisis puede estar en una etapa compleja');
            } else {
                this.addLog('warning', `Estado del servidor: ${health.status}`);
            }
        } catch (error) {
            this.addLog('error', 'No se puede verificar el estado del servidor');
        }
    }
    
    updateProgressDisplay(status) {
        const progressSection = mockDOM.getElementById('progressSection');
        const progressText = mockDOM.getElementById('progressText');
        const progressPercentage = mockDOM.getElementById('progressPercentage');
        const progressFill = mockDOM.getElementById('progressFill');
        const stageText = mockDOM.getElementById('stageText');
        
        if (progressSection) {
            progressSection.style.display = this.analysisInProgress ? 'block' : 'none';
        }
        
        // Update progress bar with enhanced animation
        if (status.progress_percentage !== undefined) {
            const progress = Math.round(status.progress_percentage);
            const previousProgress = this.lastProgress || 0;
            
            if (progressPercentage) {
                progressPercentage.textContent = `${progress}%`;
                
                if (progress > previousProgress) {
                    progressPercentage.classList.add('progress-updated');
                }
            }
            
            if (progressFill) {
                progressFill.style.width = `${progress}%`;
                
                if (progress > previousProgress) {
                    progressFill.style.transition = 'width 0.8s cubic-bezier(0.4, 0, 0.2, 1)';
                    progressFill.classList.add('progress-active');
                    
                    if (progress - previousProgress >= 5) {
                        progressFill.classList.add('progress-pulse');
                    }
                }
                
                this.updateProgressBarColor(status.status, progress);
            }
            
            this.lastProgress = progress;
            this.lastProgressUpdate = Date.now();
            
            if (progress > previousProgress) {
                this.progressStalled = false;
                this.monitoringRetryCount = 0;
            }
        }
        
        // Update stage information
        if (progressText) {
            const stageDisplayName = this.getStageDisplayName(status.current_stage || status.status);
            progressText.textContent = stageDisplayName;
        }
        
        if (stageText) {
            const stageDisplayName = this.getStageDisplayName(status.current_stage || status.status);
            stageText.textContent = stageDisplayName;
            
            if (status.current_stage && status.current_stage !== this.lastStage) {
                stageText.classList.add('stage-changed');
            }
        }
        
        // Enhanced stage change handling
        if (status.current_stage && status.current_stage !== this.lastStage) {
            const progress = Math.round(status.progress_percentage || 0);
            this.addLog('info', `${this.getStageDisplayName(status.current_stage)} (${progress}%)`);
            this.lastStage = status.current_stage;
            
            this.showStageChangeNotification(status.current_stage, progress);
            this.updateStageProgressIndicator(status.current_stage);
        }
        
        this.updateTimeEstimate(status);
        this.updateProcessingStats(status);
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
        const progressFill = mockDOM.getElementById('progressFill');
        if (!progressFill) return;
        
        progressFill.classList.remove('progress-mapping', 'progress-processing', 'progress-completing', 'progress-error');
        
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
        const notification = mockDOM.createElement('div');
        notification.className = 'stage-notification animate-in';
        
        const displayName = this.getStageDisplayName(stageName);
        notification.innerHTML = `Stage: ${displayName} - ${progress}%`;
        
        const progressSection = mockDOM.getElementById('progressSection');
        if (progressSection) {
            progressSection.appendChild(notification);
        }
    }
    
    updateStageProgressIndicator(currentStage) {
        const stageIndicator = mockDOM.getElementById('stageProgressIndicator');
        if (!stageIndicator) return;
        
        const stages = ['demanda', 'contestacion', 'replica', 'prueba', 'alegatos', 'sentencia', 'apelacion', 'ejecucion', 'estrategia'];
        const currentIndex = stages.indexOf(currentStage);
        
        stageIndicator.innerHTML = '';
        // Mock implementation for testing
    }
    
    updateTimeEstimate(status) {
        const timeEstimateElement = mockDOM.getElementById('timeEstimate');
        if (!timeEstimateElement) return;
        
        const progress = status.progress_percentage || 0;
        
        if (this.analysisStartTime && progress > 5) {
            const elapsed = Date.now() - this.analysisStartTime;
            const estimatedTotal = (elapsed / progress) * 100;
            const remaining = estimatedTotal - elapsed;
            
            if (remaining > 0 && progress < 95) {
                const minutes = Math.ceil(remaining / 60000);
                timeEstimateElement.textContent = `Tiempo estimado restante: ${minutes} min`;
            } else {
                timeEstimateElement.textContent = 'Finalizando...';
            }
        } else {
            timeEstimateElement.textContent = 'Calculando tiempo estimado...';
        }
    }
    
    updateProcessingStats(status) {
        const statsElement = mockDOM.getElementById('processingStats');
        if (!statsElement) return;
        
        const stats = {
            'Tiempo transcurrido': this.formatElapsedTime(),
            'Etapa actual': this.getStageDisplayName(status.current_stage || status.status),
            'Estado': this.formatStatus(status.status),
            'Progreso': `${Math.round(status.progress_percentage || 0)}%`
        };
        
        statsElement.innerHTML = Object.entries(stats)
            .map(([key, value]) => `${key}: ${value}`)
            .join(' | ');
    }
    
    formatElapsedTime() {
        if (!this.analysisStartTime) return 'N/A';
        const elapsed = Date.now() - this.analysisStartTime;
        return this.formatDuration(elapsed / 1000);
    }
    
    formatDuration(seconds) {
        const minutes = Math.floor(seconds / 60);
        const secs = Math.floor(seconds % 60);
        return minutes > 0 ? `${minutes}m ${secs}s` : `${secs}s`;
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
    
    addLog(level, message) {
        this.logs.push({ level, message, timestamp: new Date().toISOString() });
    }
    
    async pauseAnalysis() {
        this.analysisPaused = true;
        const pauseBtn = mockDOM.getElementById('pauseAnalysisBtn');
        if (pauseBtn) {
            pauseBtn.textContent = 'Reanudar';
        }
        this.addLog('warning', 'Monitoreo pausado');
    }
    
    async cancelAnalysis() {
        this.analysisInProgress = false;
        this.addLog('warning', 'Análisis cancelado por el usuario');
    }
}

// Test suite
describe('Enhanced Progress Monitoring', () => {
    let appState;
    
    beforeEach(() => {
        appState = new MockAppState();
        jest.clearAllMocks();
    });
    
    describe('Adaptive Polling Interval', () => {
        test('should return base interval when no errors', () => {
            const interval = appState.getAdaptivePollingInterval();
            expect(interval).toBe(2000);
        });
        
        test('should increase interval after errors', () => {
            appState.monitoringRetryCount = 2;
            const interval = appState.getAdaptivePollingInterval();
            expect(interval).toBeGreaterThan(2000);
        });
        
        test('should use longer interval when stalled', () => {
            appState.progressStalled = true;
            const interval = appState.getAdaptivePollingInterval();
            expect(interval).toBe(5000);
        });
    });
    
    describe('Progress Health Monitoring', () => {
        test('should detect stalled progress', () => {
            appState.lastProgressUpdate = Date.now() - 70000; // 70 seconds ago
            appState.checkProgressHealth();
            expect(appState.progressStalled).toBe(true);
        });
        
        test('should not mark as stalled if recently updated', () => {
            appState.lastProgressUpdate = Date.now() - 30000; // 30 seconds ago
            appState.checkProgressHealth();
            expect(appState.progressStalled).toBe(false);
        });
    });
    
    describe('Progress Display Updates', () => {
        test('should update progress bar correctly', () => {
            const status = {
                progress_percentage: 45,
                current_stage: 'prueba',
                status: 'processing'
            };
            
            appState.analysisInProgress = true;
            appState.updateProgressDisplay(status);
            
            const progressPercentage = mockDOM.getElementById('progressPercentage');
            const progressFill = mockDOM.getElementById('progressFill');
            
            expect(progressPercentage.textContent).toBe('45%');
            expect(progressFill.style.width).toBe('45%');
        });
        
        test('should handle stage changes', () => {
            const status = {
                progress_percentage: 30,
                current_stage: 'contestacion',
                status: 'processing'
            };
            
            appState.lastStage = 'demanda';
            appState.updateProgressDisplay(status);
            
            expect(appState.lastStage).toBe('contestacion');
            expect(appState.logs.some(log => log.message.includes('contestacion'))).toBe(true);
        });
        
        test('should reset stall detection on progress', () => {
            appState.progressStalled = true;
            appState.monitoringRetryCount = 3;
            appState.lastProgress = 20;
            
            const status = {
                progress_percentage: 25,
                current_stage: 'prueba',
                status: 'processing'
            };
            
            appState.updateProgressDisplay(status);
            
            expect(appState.progressStalled).toBe(false);
            expect(appState.monitoringRetryCount).toBe(0);
        });
    });
    
    describe('Stage Display Names', () => {
        test('should return correct display names', () => {
            expect(appState.getStageDisplayName('demanda')).toBe('Analizando demanda inicial');
            expect(appState.getStageDisplayName('mapping')).toBe('Mapeando estructura del documento...');
            expect(appState.getStageDisplayName('unknown')).toBe('unknown');
        });
    });
    
    describe('Time Estimation', () => {
        test('should calculate time estimate correctly', () => {
            appState.analysisStartTime = Date.now() - 60000; // 1 minute ago
            
            const status = { progress_percentage: 25 };
            appState.updateTimeEstimate(status);
            
            const timeEstimate = mockDOM.getElementById('timeEstimate');
            expect(timeEstimate.textContent).toContain('min');
        });
        
        test('should show finalizing when near completion', () => {
            appState.analysisStartTime = Date.now() - 60000;
            
            const status = { progress_percentage: 98 };
            appState.updateTimeEstimate(status);
            
            const timeEstimate = mockDOM.getElementById('timeEstimate');
            expect(timeEstimate.textContent).toBe('Finalizando...');
        });
    });
    
    describe('Analysis Control', () => {
        test('should pause analysis correctly', async () => {
            appState.analysisInProgress = true;
            appState.currentJobId = 'test-job';
            
            await appState.pauseAnalysis();
            
            expect(appState.analysisPaused).toBe(true);
            expect(appState.logs.some(log => log.message.includes('pausado'))).toBe(true);
        });
        
        test('should cancel analysis correctly', async () => {
            appState.analysisInProgress = true;
            appState.currentJobId = 'test-job';
            
            await appState.cancelAnalysis();
            
            expect(appState.analysisInProgress).toBe(false);
            expect(appState.logs.some(log => log.message.includes('cancelado'))).toBe(true);
        });
    });
    
    describe('Processing Statistics', () => {
        test('should format statistics correctly', () => {
            appState.analysisStartTime = Date.now() - 120000; // 2 minutes ago
            
            const status = {
                progress_percentage: 60,
                current_stage: 'prueba',
                status: 'processing'
            };
            
            appState.updateProcessingStats(status);
            
            const statsElement = mockDOM.getElementById('processingStats');
            expect(statsElement.innerHTML).toContain('Progreso: 60%');
            expect(statsElement.innerHTML).toContain('Analizando etapa probatoria');
        });
    });
});

// Export for use in other tests
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { MockAppState, mockBackendAPI, mockDOM };
}