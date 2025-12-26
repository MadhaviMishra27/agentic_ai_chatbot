// static/script.js
class ChatInterface {
    constructor() {
        this.ws = null;
        this.isConnected = false;
        this.currentModel = 'llama3-8b';
        this.init();
    }

    init() {
        this.connectWebSocket();
        this.setupEventListeners();
        this.loadModels();
        this.updateStatus('Connecting...', 'connecting');
    }

    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/chat`;
        
        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
            console.log('Connected to server');
            this.isConnected = true;
            this.updateStatus('Connected', 'connected');
        };

        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.updateStatus('Connection error', 'error');
        };

        this.ws.onclose = () => {
            console.log('Disconnected from server');
            this.isConnected = false;
            this.updateStatus('Disconnected', 'disconnected');
            
            // Try to reconnect after 3 seconds
            setTimeout(() => {
                if (!this.isConnected) {
                    this.connectWebSocket();
                }
            }, 3000);
        };
    }

    setupEventListeners() {
        // Send message on button click
        document.getElementById('sendBtn').addEventListener('click', () => {
            this.sendMessage();
        });

        // Send message on Enter key
        document.getElementById('messageInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Model switching
        document.getElementById('modelSelect').addEventListener('change', (e) => {
            this.switchModel(e.target.value);
        });

        // Clear memory
        document.getElementById('clearMemoryBtn').addEventListener('click', () => {
            this.clearMemory();
        });

        // Example messages
        document.querySelectorAll('.example-msg').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const msg = e.target.dataset.msg;
                document.getElementById('messageInput').value = msg;
                this.sendMessage();
            });
        });
    }

    async loadModels() {
        try {
            const response = await fetch('/api/models');
            const data = await response.json();
            
            const select = document.getElementById('modelSelect');
            select.innerHTML = '';
            
            Object.entries(data.models).forEach(([key, model]) => {
                const option = document.createElement('option');
                option.value = key;
                option.textContent = `${model.name} - ${model.description}`;
                if (key === data.current_model) {
                    option.selected = true;
                    this.currentModel = key;
                }
                select.appendChild(option);
            });
            
            this.updateModelInfo();
        } catch (error) {
            console.error('Error loading models:', error);
        }
    }

    async switchModel(modelName) {
        if (modelName === this.currentModel) return;
        
        try {
            const response = await fetch(`/api/switch-model/${modelName}`, {
                method: 'POST'
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.currentModel = modelName;
                this.addMessage('system', `Switched to ${modelName} model`);
                this.updateModelInfo();
            } else {
                alert('Failed to switch model');
            }
        } catch (error) {
            console.error('Error switching model:', error);
        }
    }

    updateModelInfo() {
        const modelInfo = {
            'llama3-8b': 'Best for reasoning tasks',
            'llama3-70b': 'Most powerful for complex tasks',
            'mixtral': 'Fastest responses, good for general tasks'
        };
        
        document.getElementById('currentModel').textContent = 
            `${this.currentModel} - ${modelInfo[this.currentModel]}`;
    }

    sendMessage() {
        const input = document.getElementById('messageInput');
        const message = input.value.trim();
        
        if (!message) return;
        if (!this.isConnected) {
            alert('Not connected to server. Please wait...');
            return;
        }
        
        // Add user message to UI
        this.addMessage('user', message);
        
        // Clear input
        input.value = '';
        
        // Send via WebSocket
        this.ws.send(JSON.stringify({
            message: message,
            stream: true
        }));
        
        // Add typing indicator
        this.addTypingIndicator();
    }

    handleMessage(data) {
        const messagesDiv = document.getElementById('messages');
        
        switch (data.type) {
            case 'chunk':
                // Remove typing indicator
                const typingIndicator = document.querySelector('.typing-indicator');
                if (typingIndicator) {
                    typingIndicator.remove();
                }
                
                // Add or update assistant message
                let assistantMsg = document.querySelector('.assistant-message:last-child');
                if (!assistantMsg || !assistantMsg.classList.contains('streaming')) {
                    assistantMsg = this.addMessage('assistant', '', true);
                }
                
                // Append chunk
                const bubble = assistantMsg.querySelector('.bubble');
                bubble.textContent += data.content;
                
                // Scroll to bottom
                messagesDiv.scrollTop = messagesDiv.scrollHeight;
                break;
                
            case 'complete':
                // Remove typing indicator
                const typingInd = document.querySelector('.typing-indicator');
                if (typingInd) typingInd.remove();
                
                // Update final message
                const lastMsg = document.querySelector('.assistant-message:last-child');
                if (lastMsg) {
                    lastMsg.classList.remove('streaming');
                    
                    // Add tools used if any
                    if (data.tools_used && data.tools_used.length > 0) {
                        const toolsDiv = document.createElement('div');
                        toolsDiv.className = 'tools-used';
                        toolsDiv.innerHTML = `<strong>Tools used:</strong> ` +
                            data.tools_used.map(tool => `<span>${tool}</span>`).join(' ');
                        lastMsg.appendChild(toolsDiv);
                    }
                    
                    // Update memory display
                    this.updateMemoryDisplay();
                }
                break;
                
            case 'error':
                this.addMessage('error', data.content);
                break;
        }
    }

    addMessage(role, content, isStreaming = false) {
        const messagesDiv = document.getElementById('messages');
        const messageDiv = document.createElement('div');
        
        messageDiv.className = `message ${role}-message`;
        if (isStreaming) {
            messageDiv.classList.add('streaming');
        }
        
        const bubble = document.createElement('div');
        bubble.className = 'bubble';
        bubble.textContent = content;
        
        messageDiv.appendChild(bubble);
        messagesDiv.appendChild(messageDiv);
        
        // Scroll to bottom
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
        
        return messageDiv;
    }

    addTypingIndicator() {
        const messagesDiv = document.getElementById('messages');
        
        // Remove existing typing indicator
        const existingIndicator = document.querySelector('.typing-indicator');
        if (existingIndicator) existingIndicator.remove();
        
        const indicator = document.createElement('div');
        indicator.className = 'message assistant-message typing-indicator';
        
        const bubble = document.createElement('div');
        bubble.className = 'bubble';
        bubble.innerHTML = `
            <div class="typing">
                <span></span>
                <span></span>
                <span></span>
            </div>
        `;
        
        indicator.appendChild(bubble);
        messagesDiv.appendChild(indicator);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }

    async updateMemoryDisplay() {
        try {
            const response = await fetch('/api/memory');
            const data = await response.json();
            
            const memoryDiv = document.getElementById('memoryContent');
            memoryDiv.innerHTML = '';
            
            if (data.memory_size === 0) {
                memoryDiv.innerHTML = '<div class="memory-item">No conversation history</div>';
                return;
            }
            
            // Show last 5 messages
            const recent = data.memory.slice(-5).reverse();
            recent.forEach(msg => {
                const item = document.createElement('div');
                item.className = 'memory-item';
                
                const role = msg.role === 'user' ? 'You' : 'Assistant';
                const time = new Date(msg.timestamp).toLocaleTimeString();
                const content = msg.content.length > 50 
                    ? msg.content.substring(0, 50) + '...' 
                    : msg.content;
                
                item.innerHTML = `
                    <strong>${role}</strong> (${time})<br>
                    ${content}
                    ${msg.tools_used && msg.tools_used.length > 0 
                        ? `<br><small>Used: ${msg.tools_used.join(', ')}</small>` 
                        : ''}
                `;
                
                memoryDiv.appendChild(item);
            });
            
            document.getElementById('memoryCount').textContent = data.memory_size;
        } catch (error) {
            console.error('Error updating memory:', error);
        }
    }

    async clearMemory() {
        if (!confirm('Clear all conversation memory?')) return;
        
        try {
            await fetch('/api/clear-memory', { method: 'POST' });
            this.updateMemoryDisplay();
            this.addMessage('system', 'Memory cleared');
        } catch (error) {
            console.error('Error clearing memory:', error);
        }
    }

    updateStatus(text, status) {
        const statusDiv = document.getElementById('connectionStatus');
        const dot = document.querySelector('.status-dot');
        
        statusDiv.innerHTML = `<strong>Status:</strong> ${text}`;
        
        // Update dot color
        const colors = {
            'connecting': '#FFA500',
            'connected': '#4CAF50',
            'error': '#F44336',
            'disconnected': '#9E9E9E'
        };
        
        if (dot && colors[status]) {
            dot.style.background = colors[status];
        }
    }
}

// Initialize chat when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.chat = new ChatInterface();
});