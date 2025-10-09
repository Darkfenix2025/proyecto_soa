// frontend/src/config.js
// Configuration for the Electron frontend

const config = {
    // Backend API configuration
    api: {
        baseURL: 'http://localhost:8000',
        timeout: 30000, // 30 seconds
        retryAttempts: 3,
        retryDelay: 1000 // 1 second
    },
    
    // UI configuration
    ui: {
        theme: 'light', // 'light' or 'dark'
        language: 'es', // 'es' or 'en'
        animations: true,
        notifications: true
    },
    
    // File handling
    files: {
        maxSize: 100 * 1024 * 1024, // 100MB
        allowedTypes: ['.txt', '.doc', '.docx'],
        uploadChunkSize: 1024 * 1024 // 1MB chunks
    },
    
    // Chat configuration
    chat: {
        maxMessages: 100,
        maxMessageLength: 1000,
        typingDelay: 500,
        autoScroll: true
    },
    
    // Polling intervals
    polling: {
        statusUpdate: 2000, // 2 seconds
        healthCheck: 30000, // 30 seconds
        jobList: 10000 // 10 seconds
    },
    
    // Application metadata
    app: {
        name: 'La Máquina de Ganar Casos',
        version: '1.0.0',
        description: 'Análisis de expedientes judiciales laborales con IA',
        author: 'Legal AI Team'
    }
};

// Export for use in renderer process
if (typeof module !== 'undefined' && module.exports) {
    module.exports = config;
} else {
    window.appConfig = config;
}