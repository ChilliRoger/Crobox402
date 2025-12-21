/**
 * x402 Micro-Payment Handler for Frontend
 * Handles HTTP 402 responses and creates on-chain payment intents
 */

import { sendTransaction, waitForTransactionReceipt } from '@wagmi/core';
import { config } from './wallet-connect.js';
import { parseEther } from 'viem';

/**
 * Parse x402 payment response and show payment modal
 * @param {Object} x402Response - HTTP 402 response data
 * @returns {Promise<string>} Intent ID after successful payment
 */
export async function handleX402Payment(x402Response) {
    const { payment, feature, instructions, contract_methods } = x402Response;
    
    console.log('📋 x402 Payment Required:',{
        feature: feature.name,
        amount: `${payment.total_amount} ${payment.token_name}`,
        duration: payment.duration,
        cycles: payment.max_cycles
    });
    
    // Show payment modal
    const confirmed = await showPaymentModal(x402Response);
    
    if (!confirmed) {
        throw new Error('Payment cancelled by user');
    }
    
    // Create on-chain payment intent
    const intentId = await createMicroPaymentIntent(x402Response);
    
    return intentId;
}

/**
 * Show payment confirmation modal
 * @param {Object} x402Response - Payment details
 * @returns {Promise<boolean>} True if user confirms
 */
async function showPaymentModal(x402Response) {
    const { payment, feature, instructions } = x402Response;
    
    return new Promise((resolve) => {
        // Create modal HTML
        const modal = document.createElement('div');
        modal.id = 'x402-payment-modal';
        modal.className = 'x402-modal-overlay';
        modal.innerHTML = `
            <div class="x402-modal-content">
                <div class="x402-modal-header">
                    <h2>💳 Payment Required</h2>
                    <button class="x402-close-btn" onclick="this.closest('.x402-modal-overlay').remove()">&times;</button>
                </div>
                
                <div class="x402-modal-body">
                    <div class="feature-info">
                        <h3>${feature.name.replace(/_/g, ' ').toUpperCase()}</h3>
                        <p>${feature.description}</p>
                    </div>
                    
                    <div class="payment-details">
                        <div class="payment-row">
                            <span>Amount per hour:</span>
                            <strong>${payment.amount_per_cycle} ${payment.token_name}</strong>
                        </div>
                        <div class="payment-row">
                            <span>Duration:</span>
                            <strong>${payment.duration}</strong>
                        </div>
                        <div class="payment-row total">
                            <span>Total payment:</span>
                            <strong>${payment.total_amount} ${payment.token_name}</strong>
                        </div>
                        <div class="payment-row">
                            <span>Check frequency:</span>
                            <strong>Every 5 minutes</strong>
                        </div>
                    </div>
                    
                    <div class="payment-instructions">
                        <h4>How it works:</h4>
                        <ol>
                            <li>${instructions.step1}</li>
                            <li>${instructions.step2}</li>
                            <li>${instructions.step3}</li>
                            <li>${instructions.step4}</li>
                        </ol>
                    </div>
                    
                    <div class="contract-info">
                        <p><strong>Contract:</strong> <a href="${payment.explorer}" target="_blank" rel="noopener">${payment.payment_address.slice(0, 10)}...${payment.payment_address.slice(-8)}</a></p>
                        <p><strong>Network:</strong> ${payment.network}</p>
                    </div>
                </div>
                
                <div class="x402-modal-footer">
                    <button class="btn-secondary x402-cancel-btn">Cancel</button>
                    <button class="btn-primary x402-confirm-btn">
                        Deposit ${payment.total_amount} CRO
                    </button>
                </div>
            </div>
        `;
        
        // Add styles
        const style = document.createElement('style');
        style.textContent = `
            .x402-modal-overlay {
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                background: rgba(11, 20, 38, 0.95);
                backdrop-filter: blur(8px);
                z-index: 10000;
                display: flex;
                align-items: center;
                justify-content: center;
                animation: fadeIn 0.3s ease-out;
            }
            
            .x402-modal-content {
                background: linear-gradient(135deg, #1a2332 0%, #0f1824 100%);
                border: 1px solid #00D4AA;
                border-radius: 16px;
                max-width: 550px;
                width: 90%;
                max-height: 90vh;
                overflow-y: auto;
                box-shadow: 0 20px 60px rgba(0, 212, 170, 0.3);
                animation: slideUp 0.3s ease-out;
            }
            
            .x402-modal-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 24px 28px;
                border-bottom: 1px solid rgba(0, 212, 170, 0.2);
            }
            
            .x402-modal-header h2 {
                margin: 0;
                font-size: 24px;
                color: #00D4AA;
            }
            
            .x402-close-btn {
                background: none;
                border: none;
                color: #8B949E;
                font-size: 32px;
                cursor: pointer;
                padding: 0;
                width: 32px;
                height: 32px;
                display: flex;
                align-items: center;
                justify-content: center;
                transition: color 0.2s;
            }
            
            .x402-close-btn:hover {
                color: #00D4AA;
            }
            
            .x402-modal-body {
                padding: 28px;
            }
            
            .feature-info {
                margin-bottom: 24px;
                padding: 20px;
                background: rgba(0, 212, 170, 0.05);
                border-radius: 12px;
                border: 1px solid rgba(0, 212, 170, 0.2);
            }
            
            .feature-info h3 {
                margin: 0 0 12px 0;
                color: #00D4AA;
                font-size: 18px;
            }
            
            .feature-info p {
                margin: 0;
                color: #C9D1D9;
                line-height: 1.6;
            }
            
            .payment-details {
                margin-bottom: 24px;
                padding: 20px;
                background: rgba(255, 255, 255, 0.03);
                border-radius: 12px;
            }
            
            .payment-row {
                display: flex;
                justify-content: space-between;
                padding: 12px 0;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }
            
            .payment-row:last-child {
                border-bottom: none;
            }
            
            .payment-row.total {
                padding-top: 16px;
                margin-top: 8px;
                border-top: 2px solid rgba(0, 212, 170, 0.3);
                font-size: 18px;
            }
            
            .payment-row span {
                color: #8B949E;
            }
            
            .payment-row strong {
                color: #00D4AA;
            }
            
            .payment-instructions {
                margin-bottom: 24px;
            }
            
            .payment-instructions h4 {
                color: #C9D1D9;
                margin: 0 0 12px 0;
            }
            
            .payment-instructions ol {
                margin: 0;
                padding-left: 20px;
                color: #8B949E;
                line-height: 1.8;
            }
            
            .payment-instructions li {
                margin-bottom: 8px;
            }
            
            .contract-info {
                padding: 16px;
                background: rgba(0, 0, 0, 0.2);
                border-radius: 8px;
                font-size: 13px;
            }
            
            .contract-info p {
                margin: 8px 0;
                color: #8B949E;
            }
            
            .contract-info a {
                color: #00D4AA;
                text-decoration: none;
            }
            
            .contract-info a:hover {
                text-decoration: underline;
            }
            
            .x402-modal-footer {
                display: flex;
                gap: 12px;
                padding: 24px 28px;
                border-top: 1px solid rgba(0, 212, 170, 0.2);
            }
            
            .x402-modal-footer button {
                flex: 1;
                padding: 14px 24px;
                border-radius: 8px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s;
            }
            
            .btn-secondary {
                background: rgba(255, 255, 255, 0.05);
                border: 1px solid rgba(255, 255, 255, 0.1);
                color: #C9D1D9;
            }
            
            .btn-secondary:hover {
                background: rgba(255, 255, 255, 0.1);
            }
            
            .btn-primary {
                background: linear-gradient(135deg, #00D4AA 0%, #00B894 100%);
                border: none;
                color: #0B1426;
            }
            
            .btn-primary:hover {
                transform: translateY(-2px);
                box-shadow: 0 8px 24px rgba(0, 212, 170, 0.4);
            }
            
            @keyframes fadeIn {
                from { opacity: 0; }
                to { opacity: 1; }
            }
            
            @keyframes slideUp {
                from {
                    opacity: 0;
                    transform: translateY(40px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
        `;
        
        document.head.appendChild(style);
        document.body.appendChild(modal);
        
        // Handle buttons
        const confirmBtn = modal.querySelector('.x402-confirm-btn');
        const cancelBtn = modal.querySelector('.x402-cancel-btn');
        const closeBtn = modal.querySelector('.x402-close-btn');
        
        const cleanup = () => {
            modal.remove();
            style.remove();
        };
        
        confirmBtn.addEventListener('click', () => {
            cleanup();
            resolve(true);
        });
        
        cancelBtn.addEventListener('click', () => {
            cleanup();
            resolve(false);
        });
        
        closeBtn.addEventListener('click', () => {
            cleanup();
            resolve(false);
        });
    });
}

/**
 * Create on-chain micro-payment intent
 * @param {Object} x402Response - Payment details
 * @returns {Promise<string>} Intent ID (transaction hash)
 */
async function createMicroPaymentIntent(x402Response) {
    const { payment, intent_data } = x402Response;
    
    try {
        console.log('💸 Creating micro-payment intent...');
        console.log('   Amount:', payment.total_amount, payment.token_name);
        console.log('   Contract:', payment.payment_address);
        
        // Prepare transaction data
        const tx = {
            to: payment.payment_address,
            data: intent_data.call_data,
            value: parseEther(payment.total_amount.toString()),
            chainId: payment.chain_id
        };
        
        // Send transaction
        const hash = await sendTransaction(config, tx);
        console.log('✅ Transaction sent:', hash);
        
        // Wait for confirmation
        showTransactionPending(hash);
        const receipt = await waitForTransactionReceipt(config, {
            hash,
            confirmations: 2
        });
        
        hideTransactionPending();
        
        if (receipt.status === 'success') {
            console.log('✅ Payment intent created successfully');
            showTransactionSuccess(hash);
            return payment.intent_id;
        } else {
            throw new Error('Transaction failed');
        }
        
    } catch (error) {
        console.error('❌ Payment intent creation failed:', error);
        hideTransactionPending();
        showTransactionError(error.message);
        throw error;
    }
}

/**
 * Show transaction pending notification
 */
function showTransactionPending(hash) {
    const notification = document.createElement('div');
    notification.id = 'tx-pending-notification';
    notification.className = 'tx-notification pending';
    notification.innerHTML = `
        <div class="spinner"></div>
        <div>
            <strong>Transaction Pending</strong>
            <p>Waiting for confirmation...</p>
            <a href="https://explorer.cronos.org/testnet/tx/${hash}" target="_blank">View on Explorer →</a>
        </div>
    `;
    document.body.appendChild(notification);
}

/**
 * Hide transaction notification
 */
function hideTransactionPending() {
    const notification = document.getElementById('tx-pending-notification');
    if (notification) {
        notification.remove();
    }
}

/**
 * Show transaction success notification
 */
function showTransactionSuccess(hash) {
    const notification = document.createElement('div');
    notification.className = 'tx-notification success';
    notification.innerHTML = `
        <div class="check-icon">✓</div>
        <div>
            <strong>Payment Successful!</strong>
            <p>Monitoring will start shortly</p>
            <a href="https://explorer.cronos.org/testnet/tx/${hash}" target="_blank">View on Explorer →</a>
        </div>
    `;
    document.body.appendChild(notification);
    
    setTimeout(() => notification.remove(), 5000);
}

/**
 * Show transaction error notification
 */
function showTransactionError(message) {
    const notification = document.createElement('div');
    notification.className = 'tx-notification error';
    notification.innerHTML = `
        <div class="error-icon">✗</div>
        <div>
            <strong>Transaction Failed</strong>
            <p>${message}</p>
        </div>
    `;
    document.body.appendChild(notification);
    
    setTimeout(() => notification.remove(), 5000);
}

// Add notification styles
const notificationStyles = document.createElement('style');
notificationStyles.textContent = `
    .tx-notification {
        position: fixed;
        top: 24px;
        right: 24px;
        background: #1a2332;
        border: 1px solid;
        border-radius: 12px;
        padding: 20px;
        display: flex;
        gap: 16px;
        align-items: center;
        min-width: 320px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.5);
        z-index: 10001;
        animation: slideInRight 0.3s ease-out;
    }
    
    .tx-notification.pending {
        border-color: #00D4AA;
    }
    
    .tx-notification.success {
        border-color: #00D4AA;
    }
    
    .tx-notification.error {
        border-color: #FF4444;
    }
    
    .spinner {
        width: 24px;
        height: 24px;
        border: 3px solid rgba(0, 212, 170, 0.2);
        border-top-color: #00D4AA;
        border-radius: 50%;
        animation: spin 1s linear infinite;
    }
    
    .check-icon, .error-icon {
        width: 24px;
        height: 24px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: bold;
        font-size: 18px;
    }
    
    .check-icon {
        background: #00D4AA;
        color: #0B1426;
    }
    
    .error-icon {
        background: #FF4444;
        color: white;
    }
    
    .tx-notification strong {
        color: #C9D1D9;
        display: block;
        margin-bottom: 4px;
    }
    
    .tx-notification p {
        color: #8B949E;
        margin: 0 0 8px 0;
        font-size: 14px;
    }
    
    .tx-notification a {
        color: #00D4AA;
        font-size: 13px;
        text-decoration: none;
    }
    
    .tx-notification a:hover {
        text-decoration: underline;
    }
    
    @keyframes spin {
        to { transform: rotate(360deg); }
    }
    
    @keyframes slideInRight {
        from {
            opacity: 0;
            transform: translateX(100px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
`;
document.head.appendChild(notificationStyles);

export { showPaymentModal, createMicroPaymentIntent };
