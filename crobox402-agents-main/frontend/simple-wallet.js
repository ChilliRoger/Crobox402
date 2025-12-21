/**
 * Simple Wallet Connection (No Build Tools Required)
 * Uses browser injected Web3 providers
 */

const API_BASE_URL = 'http://localhost:8403';
let currentSession = null;

// Initialize
function initWalletConnection() {
    console.log('🚀 Initializing wallet connection...');
    
    // Restore previous session
    const savedSession = localStorage.getItem('crobox402_session');
    if (savedSession) {
        try {
            currentSession = JSON.parse(savedSession);
            updateConnectionUI();
            console.log('✅ Restored session:', currentSession.address);
        } catch (error) {
            console.error('Failed to restore session:', error);
            localStorage.removeItem('crobox402_session');
        }
    }
}

// Connect wallet
async function connectWallet(walletType = 'metamask') {
    try {
        console.log('Connecting to', walletType);
        
        // Check if Web3 provider exists
        if (!window.ethereum) {
            alert('Please install MetaMask or Crypto.com DeFi Wallet!');
            return;
        }
        
        // Request account access
        const accounts = await window.ethereum.request({ 
            method: 'eth_requestAccounts' 
        });
        
        if (!accounts || accounts.length === 0) {
            throw new Error('No accounts found');
        }
        
        const address = accounts[0];
        console.log('✅ Wallet connected:', address);
        
        // Get nonce from backend
        const nonceResponse = await fetch(`${API_BASE_URL}/api/auth/nonce`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ address })
        });
        
        if (!nonceResponse.ok) {
            throw new Error('Failed to get nonce');
        }
        
        const { nonce } = await nonceResponse.json();
        console.log('✅ Received nonce:', nonce);
        
        // Create signature message
        const message = `Sign this message to authenticate with Crobox402.\n\nNonce: ${nonce}`;
        
        // Request signature
        const signature = await window.ethereum.request({
            method: 'personal_sign',
            params: [message, address]
        });
        
        console.log('✅ Message signed');
        
        // Verify signature with backend
        const authResponse = await fetch(`${API_BASE_URL}/api/auth/verify`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ address, signature, nonce })
        });
        
        if (!authResponse.ok) {
            throw new Error('Authentication failed');
        }
        
        const authData = await authResponse.json();
        
        // Save session
        currentSession = {
            address: authData.address,
            token: authData.token
        };
        
        localStorage.setItem('crobox402_session', JSON.stringify(currentSession));
        localStorage.setItem('authToken', authData.token);
        
        console.log('✅ Authentication successful!');
        updateConnectionUI();
        
        // Dispatch event
        window.dispatchEvent(new CustomEvent('walletConnected', { 
            detail: { address: authData.address } 
        }));
        
        return true;
        
    } catch (error) {
        console.error('❌ Connection error:', error);
        alert(`Connection failed: ${error.message}`);
        return false;
    }
}

// Disconnect wallet
async function disconnectWallet() {
    currentSession = null;
    localStorage.removeItem('crobox402_session');
    localStorage.removeItem('authToken');
    updateConnectionUI();
    
    window.dispatchEvent(new Event('walletDisconnected'));
    
    console.log('✅ Wallet disconnected');
}

// Check if wallet is connected
function isWalletConnected() {
    return currentSession !== null && currentSession.token !== null;
}

// Get current address
function getAuthenticatedAddress() {
    return currentSession?.address || null;
}

// Get session token
function getSessionToken() {
    return currentSession?.token || localStorage.getItem('authToken') || null;
}

// Format address for display
function formatAddress(address) {
    if (!address) return '';
    return `${address.slice(0, 6)}...${address.slice(-4)}`;
}

// Update UI based on connection status
function updateConnectionUI() {
    const connectBtn = document.getElementById('connect-wallet-btn');
    const disconnectBtn = document.getElementById('disconnect-wallet-btn');
    const dashboardBtn = document.getElementById('dashboard-btn');
    const addressDisplay = document.getElementById('wallet-address');
    const statusDisplay = document.getElementById('connection-status');
    
    if (isWalletConnected()) {
        // Connected state
        if (connectBtn) connectBtn.style.display = 'none';
        if (disconnectBtn) disconnectBtn.style.display = 'block';
        if (dashboardBtn) dashboardBtn.style.display = 'block';
        
        if (addressDisplay) {
            addressDisplay.textContent = formatAddress(currentSession.address);
            addressDisplay.style.display = 'block';
        }
        
        if (statusDisplay) {
            statusDisplay.textContent = 'Connected';
            statusDisplay.style.color = '#00D4AA';
        }
        
    } else {
        // Disconnected state
        if (connectBtn) connectBtn.style.display = 'block';
        if (disconnectBtn) disconnectBtn.style.display = 'none';
        if (dashboardBtn) dashboardBtn.style.display = 'none';
        
        if (addressDisplay) {
            addressDisplay.style.display = 'none';
        }
        
        if (statusDisplay) {
            statusDisplay.textContent = 'Not connected';
            statusDisplay.style.color = 'rgba(255, 255, 255, 0.6)';
        }
    }
}

// Export functions to window
window.initWalletConnection = initWalletConnection;
window.connectWallet = connectWallet;
window.disconnectWallet = disconnectWallet;
window.isWalletConnected = isWalletConnected;
window.getAuthenticatedAddress = getAuthenticatedAddress;
window.getSessionToken = getSessionToken;
window.formatAddress = formatAddress;
