/**
 * WebSocket Client for Real-Time Notifications
 * Connects to backend WebSocket endpoint for live alerts
 */

class WebSocketClient {
    constructor() {
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 3000; // 3 seconds
        this.walletAddress = null;
    }

    /**
     * Connect to WebSocket server
     * @param {string} walletAddress - User's wallet address
     */
    connect(walletAddress) {
        if (!walletAddress) {
            console.error('❌ Cannot connect WebSocket: No wallet address');
            return;
        }

        this.walletAddress = walletAddress;
        const wsUrl = `ws://localhost:8403/ws/${walletAddress}`;

        console.log(`🔌 Connecting to WebSocket: ${wsUrl}`);

        try {
            this.ws = new WebSocket(wsUrl);

            this.ws.onopen = () => {
                console.log('✅ WebSocket connected');
                this.reconnectAttempts = 0;
                
                // Start ping interval to keep connection alive
                this.startPing();
                
                // Show connection toast
                this.showNotification('🔔 Real-time notifications enabled', 'success');
            };

            this.ws.onmessage = (event) => {
                try {
                    const message = JSON.parse(event.data);
                    this.handleMessage(message);
                } catch (error) {
                    console.error('Failed to parse WebSocket message:', error);
                }
            };

            this.ws.onerror = (error) => {
                console.error('❌ WebSocket error:', error);
            };

            this.ws.onclose = () => {
                console.log('🔌 WebSocket disconnected');
                this.stopPing();
                this.attemptReconnect();
            };

        } catch (error) {
            console.error('Failed to create WebSocket:', error);
        }
    }

    /**
     * Disconnect WebSocket
     */
    disconnect() {
        if (this.ws) {
            this.stopPing();
            this.ws.close();
            this.ws = null;
            console.log('🔌 WebSocket disconnected manually');
        }
    }

    /**
     * Attempt to reconnect
     */
    attemptReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.log('Max reconnect attempts reached');
            this.showNotification('⚠️ Lost connection to notifications', 'warning');
            return;
        }

        this.reconnectAttempts++;
        console.log(`Reconnecting in ${this.reconnectDelay/1000}s... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);

        setTimeout(() => {
            if (this.walletAddress) {
                this.connect(this.walletAddress);
            }
        }, this.reconnectDelay);
    }

    /**
     * Start ping to keep connection alive
     */
    startPing() {
        this.pingInterval = setInterval(() => {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send('ping');
            }
        }, 30000); // Ping every 30 seconds
    }

    /**
     * Stop ping interval
     */
    stopPing() {
        if (this.pingInterval) {
            clearInterval(this.pingInterval);
            this.pingInterval = null;
        }
    }

    /**
     * Handle incoming WebSocket messages
     */
    handleMessage(message) {
        console.log('📨 WebSocket message:', message);

        switch (message.type) {
            case 'connection':
                console.log('✅ Connection confirmed:', message.data.message);
                break;

            case 'price_alert':
                this.handlePriceAlert(message.data);
                break;

            case 'task_status':
                this.handleTaskStatus(message.data);
                break;

            case 'payment_status':
                this.handlePaymentStatus(message.data);
                break;

            case 'pong':
                // Pong received
                break;

            default:
                console.log('Unknown message type:', message.type);
        }
    }

    /**
     * Handle price alert notification
     */
    handlePriceAlert(data) {
        const { symbol, current_price, condition, threshold, message } = data;
        
        console.log(`🚨 PRICE ALERT: ${message}`);
        
        // Show browser notification if granted
        this.showNotification(
            `Price Alert: ${symbol}`,
            `${symbol} is ${condition} $${threshold}! Current: $${current_price}`,
            'warning'
        );

        // Add to chat UI
        if (typeof addMessageToChat === 'function') {
            addMessageToChat(`🚨 ${message}`, 'assistant');
        }

        // Play sound (optional)
        this.playAlertSound();
    }

    /**
     * Handle task status notification
     */
    handleTaskStatus(data) {
        const { task_id, status, message } = data;
        
        console.log(`📋 Task ${task_id}: ${status} - ${message}`);
        
        const icons = {
            started: '▶️',
            completed: '✅',
            cancelled: '❌',
            error: '⚠️'
        };

        const icon = icons[status] || '📋';
        
        this.showNotification(
            `${icon} Task ${status}`,
            message,
            status === 'error' ? 'error' : 'info'
        );

        // Update UI if chat function exists
        if (typeof addMessageToChat === 'function') {
            addMessageToChat(`${icon} ${message}`, 'assistant');
        }
    }

    /**
     * Handle payment status notification
     */
    handlePaymentStatus(data) {
        const { intent_id, status, details } = data;
        
        console.log(`💳 Payment ${intent_id}: ${status}`, details);
        
        this.showNotification(
            `💳 Payment ${status}`,
            `Intent: ${intent_id.substring(0, 10)}...`,
            'info'
        );
    }

    /**
     * Show browser notification
     */
    showNotification(title, body = '', type = 'info') {
        // Try browser notification API
        if ('Notification' in window && Notification.permission === 'granted') {
            new Notification(title, {
                body: body || title,
                icon: '/favicon.ico',
                badge: '/favicon.ico'
            });
        }

        // Show toast in UI
        this.showToast(title, body, type);
    }

    /**
     * Show toast notification in UI
     */
    showToast(title, message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 16px 24px;
            background: rgba(0, 0, 0, 0.9);
            color: white;
            border-radius: 8px;
            border-left: 4px solid ${type === 'error' ? '#ef4444' : type === 'warning' ? '#f59e0b' : type === 'success' ? '#10b981' : '#3b82f6'};
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            z-index: 10000;
            animation: slideIn 0.3s ease-out;
            max-width: 400px;
        `;
        
        toast.innerHTML = `
            <div style="font-weight: 600; margin-bottom: 4px;">${title}</div>
            ${message ? `<div style="font-size: 14px; opacity: 0.8;">${message}</div>` : ''}
        `;

        document.body.appendChild(toast);

        // Auto remove after 5 seconds
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease-in';
            setTimeout(() => toast.remove(), 300);
        }, 5000);
    }

    /**
     * Play alert sound
     */
    playAlertSound() {
        try {
            const audio = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBz2V2fDMeCwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBz2V2fDMeCwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBz2V2fDMeCwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBz2V2fDMeCwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBz2V2fDMeCwFJHfH8N2QQAoUXrTp66hVFA==');
            audio.volume = 0.3;
            audio.play().catch(e => console.log('Could not play sound:', e));
        } catch (error) {
            console.log('Alert sound not supported');
        }
    }

    /**
     * Request notification permission
     */
    static async requestNotificationPermission() {
        if ('Notification' in window && Notification.permission === 'default') {
            const permission = await Notification.requestPermission();
            console.log('Notification permission:', permission);
            return permission === 'granted';
        }
        return Notification.permission === 'granted';
    }
}

// Add CSS for toast animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// Export for use in other scripts
window.WebSocketClient = WebSocketClient;

console.log('✅ WebSocket client loaded');
