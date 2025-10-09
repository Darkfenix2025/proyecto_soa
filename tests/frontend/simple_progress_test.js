// tests/frontend/simple_progress_test.js
/**
 * Simple test for enhanced progress monitoring functionality
 */

// Simple mock functions
const mockFn = () => {
    const fn = function() {};
    fn.calls = [];
    const originalFn = fn;
    return new Proxy(fn, {
        apply(target, thisArg, args) {
            fn.calls.push(args);
            return originalFn.apply(thisArg, args);
        }
    });
};

// Mock DOM elements
const mockDOM = {
    getElementById: (id) => {
        const mockElements = {
            'progressSection': { style: { display: 'none' } },
            'progressText': { textContent: '' },
            'progressPercentage': { 
                textContent: '', 
                classList: { add: mockFn(), remove: mockFn() }
            },
            'progressFill': { 
                style: { width: '0%', transition: '' },
                classList: { add: mockFn(), remove: mockFn() }
            },
            'stageText': { 
                textContent: '',
                classList: { add: mockFn(), remove: mockFn() }
            },
            'timeEstimate': { 
                textContent: '',
                setAttribute: mockFn()
            },
            'processingStats': { innerHTML: '' },
            'stageProgressIndicator': { 
                innerHTML: '',
                appendChild: mockFn(),
                querySelectorAll: () => []
            }
        };
        return mockElements[id] || null;
    },
    createElement: () => ({
        className: '',
        innerHTML: '',
        classList: { add: mockFn(), remove: mockFn() },
        appendChild: mockFn(),
        remove: mockFn()
    })
};

// Mock global objects
global.document = mockDOM;
global.setTimeout = (fn) => fn();
global.Date.now = () => 1640995200000;

// Test class with enhanced progress monitoring
class TestAppState {
    constructor() {
        this.currentJobId = null;
        this.analysisInProgress = false;
        this.analysisStartTime = null;
        this.lastProgress = 0;
        this.lastStage = null;
        this.lastProgressUpdate = Date.now();
        this.progressStalled = false;
        this.monitoringRetryCount = 0;
        this.logs = [];
    }
    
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
            this.addLog('warning', 'Progreso detenido');
        }
    }
    
    updateProgressDisplay(status) {
        const progressPercentage = mockDOM.getElementById('progressPercentage');
        const progressFill = mockDOM.getElementById('progressFill');
        const stageText = mockDOM.getElementById('stageText');
        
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
                    progressFill.classList.add('progress-active');
                }
            }
            
            this.lastProgress = progress;
            this.lastProgressUpdate = Date.now();
            
            if (progress > previousProgress) {
                this.progressStalled = false;
                this.monitoringRetryCount = 0;
            }
        }
        
        if (stageText && status.current_stage) {
            const stageDisplayName = this.getStageDisplayName(status.current_stage);
            stageText.textContent = stageDisplayName;
            
            if (status.current_stage !== this.lastStage) {
                stageText.classList.add('stage-changed');
                this.lastStage = status.current_stage;
            }
        }
    }
    
    getStageDisplayName(stage) {
        const stageNames = {
            'pending': 'Preparando análisis...',
            'mapping': 'Mapeando estructura del documento...',
            'processing': 'Procesando con agentes de IA...',
            'demanda': 'Analizando demanda inicial',
            'contestacion': 'Analizando contestación',
            'prueba': 'Analizando etapa probatoria'
        };
        
        return stageNames[stage] || stage || 'Procesando...';
    }
    
    addLog(level, message) {
        this.logs.push({ level, message, timestamp: '2022-01-01T00:00:00.000Z' });
    }
}

// Simple test runner
function runTests() {
    console.log('Running Enhanced Progress Monitoring Tests...\n');
    
    let passed = 0;
    let failed = 0;
    
    function test(name, testFn) {
        try {
            testFn();
            console.log(`✓ ${name}`);
            passed++;
        } catch (error) {
            console.log(`✗ ${name}: ${error.message}`);
            failed++;
        }
    }
    
    function expect(actual) {
        return {
            toBe: (expected) => {
                if (actual !== expected) {
                    throw new Error(`Expected ${expected}, got ${actual}`);
                }
            },
            toBeGreaterThan: (expected) => {
                if (actual <= expected) {
                    throw new Error(`Expected ${actual} to be greater than ${expected}`);
                }
            },
            toContain: (expected) => {
                if (!actual.includes(expected)) {
                    throw new Error(`Expected "${actual}" to contain "${expected}"`);
                }
            }
        };
    }
    
    // Test adaptive polling interval
    test('Adaptive polling returns base interval when no errors', () => {
        const appState = new TestAppState();
        const interval = appState.getAdaptivePollingInterval();
        expect(interval).toBe(2000);
    });
    
    test('Adaptive polling increases interval after errors', () => {
        const appState = new TestAppState();
        appState.monitoringRetryCount = 2;
        const interval = appState.getAdaptivePollingInterval();
        expect(interval).toBeGreaterThan(2000);
    });
    
    test('Adaptive polling uses longer interval when stalled', () => {
        const appState = new TestAppState();
        appState.progressStalled = true;
        const interval = appState.getAdaptivePollingInterval();
        expect(interval).toBe(5000);
    });
    
    // Test progress health monitoring
    test('Progress health detects stalled progress', () => {
        const appState = new TestAppState();
        appState.lastProgressUpdate = Date.now() - 70000; // 70 seconds ago
        appState.checkProgressHealth();
        expect(appState.progressStalled).toBe(true);
    });
    
    test('Progress health does not mark as stalled if recently updated', () => {
        const appState = new TestAppState();
        appState.lastProgressUpdate = Date.now() - 30000; // 30 seconds ago
        appState.checkProgressHealth();
        expect(appState.progressStalled).toBe(false);
    });
    
    // Test progress display updates
    test('Progress display updates correctly', () => {
        const appState = new TestAppState();
        const status = {
            progress_percentage: 45,
            current_stage: 'prueba',
            status: 'processing'
        };
        
        appState.analysisInProgress = true;
        appState.updateProgressDisplay(status);
        
        const progressPercentage = mockDOM.getElementById('progressPercentage');
        expect(appState.lastProgress).toBe(45);
        // Note: textContent update happens in the actual DOM, not in our mock
    });
    
    test('Stage changes are handled correctly', () => {
        const appState = new TestAppState();
        const status = {
            progress_percentage: 30,
            current_stage: 'contestacion',
            status: 'processing'
        };
        
        appState.lastStage = 'demanda';
        appState.updateProgressDisplay(status);
        
        expect(appState.lastStage).toBe('contestacion');
    });
    
    test('Stall detection resets on progress', () => {
        const appState = new TestAppState();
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
    
    // Test stage display names
    test('Stage display names are correct', () => {
        const appState = new TestAppState();
        expect(appState.getStageDisplayName('demanda')).toBe('Analizando demanda inicial');
        expect(appState.getStageDisplayName('mapping')).toBe('Mapeando estructura del documento...');
        expect(appState.getStageDisplayName('unknown')).toBe('unknown');
    });
    
    console.log(`\nTest Results: ${passed} passed, ${failed} failed`);
    
    if (failed === 0) {
        console.log('🎉 All tests passed!');
        return true;
    } else {
        console.log('❌ Some tests failed.');
        return false;
    }
}

// Run the tests
if (require.main === module) {
    const success = runTests();
    process.exit(success ? 0 : 1);
}

module.exports = { TestAppState, runTests };