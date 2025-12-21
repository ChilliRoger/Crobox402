/**
 * Dashboard Component for Crobox402
 * Displays wallet balance, active services, payment history
 */

class Dashboard {
    constructor() {
        this.isOpen = false;
        this.refreshInterval = null;
        this.initialize();
    }

    initialize() {
        // Create dashboard HTML
        this.createDashboardHTML();
        
        // Attach event listeners
        this.attachEventListeners();
    }

    createDashboardHTML() {
        const dashboardHTML = `
            <!-- Dashboard Overlay -->
            <div id="dashboard-overlay" class="dashboard-overlay" style="display: none;">
                <div class="dashboard-panel">
                    <div class="dashboard-header">
                        <h2>💼 Your Dashboard</h2>
                        <button class="dashboard-close" onclick="dashboard.close()">✕</button>
                    </div>

                    <div class="dashboard-content">
                        <!-- Wallet Balance Section -->
                        <div class="dashboard-section">
                            <h3>💰 Wallet Balance</h3>
                            <div class="balance-card">
                                <div class="balance-main">
                                    <span class="balance-amount" id="balance-cro">0.00</span>
                                    <span class="balance-currency">CRO</span>
                                </div>
                                <div class="balance-usd" id="balance-usd">≈ $0.00 USD</div>
                                <div class="balance-actions">
                                    <a href="#" id="explorer-link" target="_blank" class="balance-link">
                                        View on Explorer →
                                    </a>
                                </div>
                            </div>
                        </div>

                        <!-- Active Services Section -->
                        <div class="dashboard-section">
                            <h3>🎯 Active Services</h3>
                            
                            <!-- Monitoring Tasks -->
                            <div class="service-group">
                                <h4>📊 Price Monitoring (<span id="monitor-count">0</span>)</h4>
                                <div id="active-monitors" class="service-list">
                                    <p class="empty-state">No active monitoring tasks</p>
                                </div>
                                <div class="service-cost">
                                    Monthly cost: <span id="monitor-cost">0.00</span> CRO
                                </div>
                            </div>

                            <!-- Conditional Purchases -->
                            <div class="service-group">
                                <h4>🎯 Conditional Purchases (<span id="purchase-count">0</span>)</h4>
                                <div id="active-purchases" class="service-list">
                                    <p class="empty-state">No active conditional purchases</p>
                                </div>
                                <div class="service-cost">
                                    Service cost: <span id="purchase-cost">0.00</span> CRO<br>
                                    Escrowed: <span id="purchase-escrow">0.00</span> CRO
                                </div>
                            </div>
                        </div>

                        <!-- Payment History Section -->
                        <div class="dashboard-section">
                            <h3>📜 Payment History</h3>
                            <div id="payment-history" class="payment-history">
                                <p class="empty-state">No payment history</p>
                            </div>
                        </div>

                        <!-- Summary Section -->
                        <div class="dashboard-section dashboard-summary">
                            <h3>💳 Summary</h3>
                            <div class="summary-grid">
                                <div class="summary-item">
                                    <span class="summary-label">Monthly Cost</span>
                                    <span class="summary-value">
                                        <span id="total-cost-cro">0.00</span> CRO
                                        <small>($<span id="total-cost-usd">0.00</span>)</small>
                                    </span>
                                </div>
                                <div class="summary-item">
                                    <span class="summary-label">Escrowed Funds</span>
                                    <span class="summary-value">
                                        <span id="total-escrow">0.00</span> CRO
                                    </span>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="dashboard-footer">
                        <button class="btn btn-secondary" onclick="dashboard.refresh()">
                            🔄 Refresh
                        </button>
                        <button class="btn btn-primary" onclick="dashboard.close()">
                            Close
                        </button>
                    </div>
                </div>
            </div>
        `;

        // Inject into body
        document.body.insertAdjacentHTML('beforeend', dashboardHTML);
    }

    attachEventListeners() {
        // Close on overlay click
        const overlay = document.getElementById('dashboard-overlay');
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) {
                this.close();
            }
        });
    }

    async open() {
        this.isOpen = true;
        document.getElementById('dashboard-overlay').style.display = 'flex';
        document.body.style.overflow = 'hidden';
        
        // Load data
        await this.loadData();
        
        // Start auto-refresh every 30 seconds
        this.refreshInterval = setInterval(() => this.loadData(), 30000);
    }

    close() {
        this.isOpen = false;
        document.getElementById('dashboard-overlay').style.display = 'none';
        document.body.style.overflow = 'auto';
        
        // Stop auto-refresh
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }

    async refresh() {
        await this.loadData();
        this.showNotification('✅ Dashboard refreshed', 'success');
    }

    async loadData() {
        try {
            const token = window.getSessionToken ? window.getSessionToken() : localStorage.getItem('authToken');
            if (!token) {
                throw new Error('Not authenticated');
            }

            // Load dashboard summary
            const response = await fetch('http://localhost:8403/api/dashboard/summary', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            if (!response.ok) {
                throw new Error('Failed to load dashboard data');
            }

            const data = await response.json();
            this.updateUI(data);

        } catch (error) {
            console.error('Dashboard load error:', error);
            this.showError('Failed to load dashboard data');
        }
    }

    updateUI(data) {
        // Update wallet balance
        document.getElementById('balance-cro').textContent = data.wallet.balance_cro.toFixed(4);
        document.getElementById('balance-usd').textContent = `≈ $${data.wallet.balance_usd.toFixed(2)} USD`;
        document.getElementById('explorer-link').href = `https://explorer.cronos.org/testnet/address/${data.wallet.address}`;

        // Update monitoring tasks
        const monitorCount = data.active_services.monitoring.count;
        document.getElementById('monitor-count').textContent = monitorCount;
        document.getElementById('monitor-cost').textContent = data.active_services.monitoring.cost_cro.toFixed(3);
        
        const monitorsContainer = document.getElementById('active-monitors');
        if (monitorCount > 0) {
            monitorsContainer.innerHTML = data.active_services.monitoring.tasks.map(task => `
                <div class="service-item">
                    <div class="service-icon">📊</div>
                    <div class="service-details">
                        <div class="service-name">${task.asset_id}</div>
                        <div class="service-meta">
                            ${task.condition || 'Price monitoring'} • 
                            ${task.checks_performed || 0} checks
                        </div>
                    </div>
                    <div class="service-status status-${task.status}">${task.status}</div>
                </div>
            `).join('');
        } else {
            monitorsContainer.innerHTML = '<p class="empty-state">No active monitoring tasks</p>';
        }

        // Update conditional purchases
        const purchaseCount = data.active_services.conditional_purchases.count;
        document.getElementById('purchase-count').textContent = purchaseCount;
        document.getElementById('purchase-cost').textContent = data.active_services.conditional_purchases.cost_cro.toFixed(3);
        document.getElementById('purchase-escrow').textContent = data.active_services.conditional_purchases.escrowed_cro.toFixed(2);
        
        const purchasesContainer = document.getElementById('active-purchases');
        if (purchaseCount > 0) {
            purchasesContainer.innerHTML = data.active_services.conditional_purchases.purchases.map(purchase => `
                <div class="service-item">
                    <div class="service-icon">🎯</div>
                    <div class="service-details">
                        <div class="service-name">${purchase.asset_id}</div>
                        <div class="service-meta">
                            ${purchase.condition_type} $${purchase.target_price.toLocaleString()} • 
                            ${purchase.checks_performed || 0} checks
                        </div>
                    </div>
                    <div class="service-status status-${purchase.status}">${purchase.status}</div>
                </div>
            `).join('');
        } else {
            purchasesContainer.innerHTML = '<p class="empty-state">No active conditional purchases</p>';
        }

        // Update summary
        document.getElementById('total-cost-cro').textContent = data.totals.monthly_cost_cro.toFixed(3);
        document.getElementById('total-cost-usd').textContent = data.totals.monthly_cost_usd.toFixed(2);
        document.getElementById('total-escrow').textContent = data.totals.escrowed_cro.toFixed(2);

        // Load payment history
        this.loadPaymentHistory();
    }

    async loadPaymentHistory() {
        try {
            const token = localStorage.getItem('authToken');
            const response = await fetch('http://localhost:8403/api/payment/history', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            if (!response.ok) return;

            const data = await response.json();
            const historyContainer = document.getElementById('payment-history');
            
            if (data.count > 0) {
                historyContainer.innerHTML = data.history.slice(0, 10).map(payment => `
                    <div class="payment-item">
                        <div class="payment-icon">${payment.type === 'monitoring' ? '📊' : '🎯'}</div>
                        <div class="payment-details">
                            <div class="payment-desc">${payment.description}</div>
                            <div class="payment-meta">
                                ${new Date(payment.created_at).toLocaleDateString()} • 
                                ${payment.amount_cro.toFixed(3)} CRO
                            </div>
                        </div>
                        <div class="payment-status status-${payment.status}">${payment.status}</div>
                    </div>
                `).join('');
            } else {
                historyContainer.innerHTML = '<p class="empty-state">No payment history</p>';
            }

        } catch (error) {
            console.error('Payment history error:', error);
        }
    }

    showNotification(message, type = 'info') {
        // Reuse existing notification system
        if (window.showToast) {
            window.showToast(message, type);
        } else {
            console.log(message);
        }
    }

    showError(message) {
        this.showNotification(message, 'error');
    }
}

// Initialize dashboard
const dashboard = new Dashboard();
