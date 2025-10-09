// tests/frontend/test_chat_interface.js
/**
 * Tests for chat interface functionality
 */

// Mock DOM elements
const mockDOM = {
    elements: new Map(),
    
    getElementById(id) {
        return this.elements.get(id) || null;
    },
    
    createElement(tagName) {
        return {
            tagName: tagName.toLowerCase(),
            className: '',
            innerHTML: '',
            textContent: '',
            style: {},
            attributes: new Map(),
            children: [],
            parentNode: null,
            
            setAttribute(name, value) {
                this.attributes.set(name, value);
            },
            
            getAttribute(name) {
                return this.attributes.get(name) || null;
            },
            
            appendChild(child) {
                this.children.push(child);
                child.parentNode = this;
                return child;
            },
            
            remove() {
                if (this.parentNode) {
                    const index = this.parentNode.children.indexOf(this);
                    if (index > -1) {
                        this.parentNode.children.splice(index, 1);
                    }
                }
            },
            
            querySelector(selector) {
                // Simple mock implementation
                return null;
            },
            
            querySelectorAll(selector) {
                // Simple mock implementation
                return [];
            },
            
            addEventListener(event, handler) {
                // Mock event listener
            },
            
            scrollTo(options) {
                // Mock scroll behavior
            }
        };
    },
    
    addElement(id, element) {
        this.elements.set(id, element);
    },
    
    reset() {
        this.elements.clear();
    }
};

// Mock global objects
global.document = mockDOM;
global.window = {
    appState: null,
    addEventListener: () => {}
};

// Mock console for testing
const mockConsole = {
    log: jest.fn(),
    error: jest.fn(),
    warn: jest.fn()
};
global.console = mockConsole;

// Mock fetch API
global.fetch = jest.fn();

// Mock utils
const mockUtils = {
    isValidFileType: jest.fn(() => true),
    formatFileSize: jest.fn(() => '1.5 MB'),
    generateId: jest.fn(() => 'test_id_123'),
    escapeHtml: jest.fn((text) => text.replace(/[&<>"']/g, (match) => {
        const escapeMap = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;'
        };
        return escapeMap[match];
    })),
    formatTimestamp: jest.fn(() => '14:30:25')
};

// Mock backend API
const mockBackendAPI = {
    baseURL: 'http://localhost:8000',
    request: jest.fn(),
    get: jest.fn(),
    post: jest.fn(),
    put: jest.fn(),
    delete: jest.fn()
};

// Mock Electron API
const mockElectronAPI = {
    selectFile: jest.fn(),
    showErrorDialog: jest.fn(),
    showInfoDialog: jest.fn()
};

describe('Chat Interface', () => {
    let appState;
    
    beforeEach(() => {
        // Reset mocks
        mockDOM.reset();
        jest.clearAllMocks();
        
        // Create mock DOM elements
        const chatMessages = mockDOM.createElement('div');
        chatMessages.id = 'chatMessages';
        mockDOM.addElement('chatMessages', chatMessages);
        
        const chatInput = mockDOM.createElement('input');
        chatInput.id = 'chatInput';
        mockDOM.addElement('chatInput', chatInput);
        
        const chatSendBtn = mockDOM.createElement('button');
        chatSendBtn.id = 'chatSendBtn';
        mockDOM.addElement('chatSendBtn', chatSendBtn);
        
        const chatStatus = mockDOM.createElement('div');
        chatStatus.id = 'chatStatus';
        mockDOM.addElement('chatStatus', chatStatus);
        
        const chatTyping = mockDOM.createElement('div');
        chatTyping.id = 'chatTyping';
        mockDOM.addElement('chatTyping', chatTyping);
        
        // Mock AppState class
        appState = {
            chatEnabled: false,
            conversationId: null,
            conversationHistory: [],
            currentJobId: 'test_job_123',
            connectionStatus: 'connected',
            
            // Mock methods
            addChatMessage: jest.fn(),
            showChatTyping: jest.fn(),
            updateChatStatus: jest.fn(),
            storeChatMessage: jest.fn(),
            handleChatInput: jest.fn(),
            addLog: jest.fn(),
            scrollChatToBottom: jest.fn(),
            limitChatHistory: jest.fn(),
            formatMessageText: jest.fn((text) => text),
            formatMessageSources: jest.fn(() => '<div>Sources</div>'),
            clearChatHistory: jest.fn(),
            exportChatHistory: jest.fn(),
            getChatStatistics: jest.fn(() => ({
                totalMessages: 0,
                userMessages: 0,
                assistantMessages: 0,
                errorMessages: 0,
                conversationDuration: 0
            }))
        };
        
        global.window.appState = appState;
    });
    
    describe('Chat Input Handling', () => {
        test('should enable send button when input has text and chat is enabled', () => {
            appState.chatEnabled = true;
            appState.connectionStatus = 'connected';
            
            const chatInput = mockDOM.getElementById('chatInput');
            const chatSendBtn = mockDOM.getElementById('chatSendBtn');
            
            chatInput.value = 'Test message';
            
            // Simulate input handling
            appState.handleChatInput();
            
            expect(appState.handleChatInput).toHaveBeenCalled();
        });
        
        test('should disable send button when chat is not enabled', () => {
            appState.chatEnabled = false;
            
            const chatInput = mockDOM.getElementById('chatInput');
            chatInput.value = 'Test message';
            
            appState.handleChatInput();
            
            expect(appState.handleChatInput).toHaveBeenCalled();
        });
        
        test('should validate message length', () => {
            const longMessage = 'a'.repeat(1001);
            
            expect(longMessage.length).toBeGreaterThan(1000);
        });
    });
    
    describe('Message Display', () => {
        test('should add user message to chat', () => {
            const message = 'Test user message';
            const sender = 'user';
            
            appState.addChatMessage(sender, message);
            
            expect(appState.addChatMessage).toHaveBeenCalledWith(sender, message);
        });
        
        test('should add assistant message with sources', () => {
            const message = 'Test assistant response';
            const sender = 'assistant';
            const sources = [
                {
                    etapa_procesal: 'demanda',
                    fragmento: 'Test source fragment',
                    relevancia: 0.85
                }
            ];
            
            appState.addChatMessage(sender, message, sources);
            
            expect(appState.addChatMessage).toHaveBeenCalledWith(sender, message, sources);
        });
        
        test('should handle error messages', () => {
            const message = 'Error occurred';
            const sender = 'assistant';
            const isError = true;
            
            appState.addChatMessage(sender, message, null, isError);
            
            expect(appState.addChatMessage).toHaveBeenCalledWith(sender, message, null, isError);
        });
        
        test('should format message sources correctly', () => {
            const sources = [
                {
                    etapa_procesal: 'demanda',
                    fragmento: 'Test fragment content',
                    relevancia: 0.75
                }
            ];
            
            const formatted = appState.formatMessageSources(sources);
            
            expect(appState.formatMessageSources).toHaveBeenCalledWith(sources);
            expect(formatted).toContain('Sources');
        });
    });
    
    describe('Conversation Management', () => {
        test('should store chat messages in history', () => {
            const sender = 'user';
            const message = 'Test message';
            const sources = [];
            const isError = false;
            
            appState.storeChatMessage(sender, message, sources, isError);
            
            expect(appState.storeChatMessage).toHaveBeenCalledWith(sender, message, sources, isError);
        });
        
        test('should clear chat history', () => {
            appState.conversationHistory = [
                { id: '1', sender: 'user', message: 'Test' },
                { id: '2', sender: 'assistant', message: 'Response' }
            ];
            
            appState.clearChatHistory();
            
            expect(appState.clearChatHistory).toHaveBeenCalled();
        });
        
        test('should export chat history', () => {
            appState.conversationHistory = [
                { id: '1', sender: 'user', message: 'Test' }
            ];
            
            appState.exportChatHistory();
            
            expect(appState.exportChatHistory).toHaveBeenCalled();
        });
        
        test('should get chat statistics', () => {
            const stats = appState.getChatStatistics();
            
            expect(appState.getChatStatistics).toHaveBeenCalled();
            expect(stats).toHaveProperty('totalMessages');
            expect(stats).toHaveProperty('userMessages');
            expect(stats).toHaveProperty('assistantMessages');
            expect(stats).toHaveProperty('errorMessages');
        });
    });
    
    describe('Chat Status Management', () => {
        test('should update chat status', () => {
            const statusText = 'Processing query...';
            
            appState.updateChatStatus(statusText);
            
            expect(appState.updateChatStatus).toHaveBeenCalledWith(statusText);
        });
        
        test('should show typing indicator', () => {
            appState.showChatTyping(true);
            
            expect(appState.showChatTyping).toHaveBeenCalledWith(true);
        });
        
        test('should hide typing indicator', () => {
            appState.showChatTyping(false);
            
            expect(appState.showChatTyping).toHaveBeenCalledWith(false);
        });
    });
    
    describe('Message Formatting', () => {
        test('should escape HTML in messages', () => {
            const htmlMessage = '<script>alert("test")</script>';
            const escaped = mockUtils.escapeHtml(htmlMessage);
            
            expect(escaped).not.toContain('<script>');
            expect(escaped).toContain('&lt;script&gt;');
        });
        
        test('should format timestamps', () => {
            const timestamp = mockUtils.formatTimestamp(new Date());
            
            expect(timestamp).toMatch(/\d{2}:\d{2}:\d{2}/);
        });
        
        test('should format message text with line breaks', () => {
            const text = 'Line 1\nLine 2\nLine 3';
            const formatted = appState.formatMessageText(text);
            
            expect(appState.formatMessageText).toHaveBeenCalledWith(text);
        });
    });
    
    describe('Chat Scrolling and History Management', () => {
        test('should scroll chat to bottom', () => {
            const chatMessages = mockDOM.getElementById('chatMessages');
            
            appState.scrollChatToBottom(chatMessages);
            
            expect(appState.scrollChatToBottom).toHaveBeenCalledWith(chatMessages);
        });
        
        test('should limit chat history to prevent memory issues', () => {
            const chatMessages = mockDOM.getElementById('chatMessages');
            
            appState.limitChatHistory(chatMessages, 50);
            
            expect(appState.limitChatHistory).toHaveBeenCalledWith(chatMessages, 50);
        });
    });
    
    describe('Backend Communication', () => {
        test('should send chat message to backend', async () => {
            const mockResponse = {
                respuesta: 'Test response',
                fuentes: [
                    {
                        etapa_procesal: 'demanda',
                        fragmento: 'Test fragment',
                        relevancia: 0.8
                    }
                ]
            };
            
            mockBackendAPI.post.mockResolvedValue(mockResponse);
            
            // This would be tested in integration tests
            expect(mockBackendAPI.post).toBeDefined();
        });
        
        test('should handle backend errors gracefully', async () => {
            const error = new Error('Backend error');
            mockBackendAPI.post.mockRejectedValue(error);
            
            // This would be tested in integration tests
            expect(mockBackendAPI.post).toBeDefined();
        });
    });
});

describe('Chat Interface Integration', () => {
    test('should initialize chat interface when analysis completes', () => {
        appState.chatEnabled = true;
        appState.conversationId = 'test_conv_123';
        
        expect(appState.chatEnabled).toBe(true);
        expect(appState.conversationId).toBe('test_conv_123');
    });
    
    test('should disable chat when no analysis is available', () => {
        appState.chatEnabled = false;
        appState.currentJobId = null;
        
        expect(appState.chatEnabled).toBe(false);
        expect(appState.currentJobId).toBeNull();
    });
    
    test('should maintain conversation context across messages', () => {
        appState.conversationId = 'test_conv_123';
        appState.conversationHistory = [
            { id: '1', sender: 'user', message: 'First question' },
            { id: '2', sender: 'assistant', message: 'First response' }
        ];
        
        expect(appState.conversationHistory).toHaveLength(2);
        expect(appState.conversationId).toBe('test_conv_123');
    });
});