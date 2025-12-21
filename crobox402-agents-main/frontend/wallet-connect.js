/**
 * Wallet Connection Module for Crobox402
 * Implements Web3 wallet-as-account authentication with message signing
 * 
 * Features:
 * - Multi-wallet support (Crypto.com DeFi Wallet, MetaMask, WalletConnect)
 * - Signature-based authentication (no gas fees)
 * - Session management with backend
 * - Local storage persistence
 */

import { createConfig, http, connect, disconnect, signMessage, getAccount, watchAccount } from '@wagmi/core';
import { cronos, cronosTestnet } from '@wagmi/core/chains';
import { injected, walletConnect } from '@wagmi/connectors';

// Configuration
const BACKEND_URL = 'http://localhost:8403';
const CRONOS_CHAIN = cronosTestnet; // Use testnet for hackathon

// Wagmi configuration
export const wagmiConfig = createConfig({
  chains: [CRONOS_CHAIN],
  transports: {
    [CRONOS_CHAIN.id]: http()
  },
  connectors: [
    injected({ 
      target: 'metaMask',
      shimDisconnect: true
    }),
    injected({ 
      target: {
        id: 'cryptoComWallet',
        name: 'Crypto.com DeFi Wallet',
        provider: (window) => window.deficonnectProvider || window.ethereum
      }
    }),
    walletConnect({ 
      projectId: 'YOUR_WALLETCONNECT_PROJECT_ID', // Replace with actual project ID
      metadata: {
        name: 'Crobox402',
        description: 'Agentic Finance Platform',
        url: 'https://crobox402.com',
        icons: ['https://crobox402.com/icon.png']
      }
    })
  ]
});

// Wallet connection state
let currentSession = null;
let connectionWatcher = null;

/**
 * Initialize wallet connection system
 */
export function initWalletConnection() {
  console.log('Initializing Crobox402 Wallet Connection...');
  
  // Restore previous session if exists
  const savedSession = localStorage.getItem('crobox402_session');
  if (savedSession) {
    try {
      currentSession = JSON.parse(savedSession);
      console.log('Restored session for:', currentSession.address);
      
      // Verify session is still valid
      verifySession(currentSession.address, currentSession.token);
    } catch (error) {
      console.error('Failed to restore session:', error);
      localStorage.removeItem('crobox402_session');
    }
  }
  
  // Watch for account changes
  connectionWatcher = watchAccount(wagmiConfig, {
    onChange(account) {
      console.log('Account changed:', account);
      
      if (!account.address && currentSession) {
        // Disconnected
        handleDisconnect();
      } else if (account.address && account.address !== currentSession?.address) {
        // Account switched
        console.log('Account switched, re-authenticating...');
        authenticateWallet(account.address);
      }
    }
  });
  
  // Update UI with current state
  updateConnectionUI();
}

/**
 * Connect wallet and authenticate
 */
export async function connectWallet(connectorId = 'injected') {
  try {
    console.log('Connecting wallet...');
    updateConnectionStatus('Connecting wallet...');
    
    // Determine connector
    let connector;
    if (connectorId === 'cryptoCom') {
      connector = wagmiConfig.connectors.find(c => c.id === 'cryptoComWallet');
    } else if (connectorId === 'walletConnect') {
      connector = wagmiConfig.connectors.find(c => c.id === 'walletConnect');
    } else {
      connector = wagmiConfig.connectors.find(c => c.id === 'injected');
    }
    
    // Connect
    const result = await connect(wagmiConfig, { connector });
    const account = getAccount(wagmiConfig);
    
    if (!account.address) {
      throw new Error('No address returned from wallet');
    }
    
    console.log('Wallet connected:', account.address);
    updateConnectionStatus('Authenticating...');
    
    // Authenticate with signature
    await authenticateWallet(account.address);
    
    return account.address;
    
  } catch (error) {
    console.error('Wallet connection failed:', error);
    updateConnectionStatus('Connection failed');
    
    // Show user-friendly error
    showError(getWalletErrorMessage(error));
    
    throw error;
  }
}

/**
 * Authenticate wallet by signing a message
 */
async function authenticateWallet(address) {
  try {
    console.log('Authenticating address:', address);
    
    // Generate authentication message
    const timestamp = Date.now();
    const message = `Login to Crobox402\n\nAddress: ${address}\nTimestamp: ${timestamp}\n\nThis signature proves you own this wallet.\nNo gas fees will be charged.`;
    
    updateConnectionStatus('Please sign the message...');
    
    // Sign message (no gas cost)
    const signature = await signMessage(wagmiConfig, { message });
    
    console.log('Message signed successfully');
    updateConnectionStatus('Verifying signature...');
    
    // Send to backend for verification
    const response = await fetch(`${BACKEND_URL}/api/session`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        address: address.toLowerCase(),
        message,
        signature,
        timestamp
      })
    });
    
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || 'Authentication failed');
    }
    
    const data = await response.json();
    
    // Store session
    currentSession = {
      address: address.toLowerCase(),
      token: data.session_token,
      timestamp: data.timestamp,
      expiresAt: data.expires_at
    };
    
    localStorage.setItem('crobox402_session', JSON.stringify(currentSession));
    
    console.log('Authentication successful!');
    updateConnectionStatus('Connected');
    updateConnectionUI();
    
    // Emit custom event for other components
    window.dispatchEvent(new CustomEvent('walletConnected', { 
      detail: { address: currentSession.address } 
    }));
    
    return currentSession;
    
  } catch (error) {
    console.error('Authentication failed:', error);
    updateConnectionStatus('Authentication failed');
    throw error;
  }
}

/**
 * Disconnect wallet
 */
export async function disconnectWallet() {
  try {
    console.log('Disconnecting wallet...');
    
    await disconnect(wagmiConfig);
    handleDisconnect();
    
  } catch (error) {
    console.error('Disconnect failed:', error);
  }
}

/**
 * Handle disconnect (cleanup)
 */
function handleDisconnect() {
  // Clear session
  currentSession = null;
  localStorage.removeItem('crobox402_session');
  
  // Update UI
  updateConnectionStatus('Disconnected');
  updateConnectionUI();
  
  // Emit custom event
  window.dispatchEvent(new CustomEvent('walletDisconnected'));
  
  console.log('Wallet disconnected');
}

/**
 * Get current session
 */
export function getCurrentSession() {
  return currentSession;
}

/**
 * Check if wallet is connected
 */
export function isWalletConnected() {
  return currentSession !== null;
}

/**
 * Get authenticated address
 */
export function getAuthenticatedAddress() {
  return currentSession?.address || null;
}

/**
 * Get session token for API requests
 */
export function getSessionToken() {
  return currentSession?.token || null;
}

/**
 * Verify session is still valid
 */
async function verifySession(address, token) {
  try {
    const response = await fetch(`${BACKEND_URL}/api/session/verify`, {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${token}`,
        'X-Wallet-Address': address
      }
    });
    
    if (!response.ok) {
      throw new Error('Session expired');
    }
    
    console.log('Session verified');
    return true;
    
  } catch (error) {
    console.error('Session verification failed:', error);
    localStorage.removeItem('crobox402_session');
    currentSession = null;
    return false;
  }
}

/**
 * Update connection status message
 */
function updateConnectionStatus(status) {
  const statusElement = document.getElementById('connection-status');
  if (statusElement) {
    statusElement.textContent = status;
  }
}

/**
 * Update connection UI elements
 */
function updateConnectionUI() {
  const connectBtn = document.getElementById('connect-wallet-btn');
  const disconnectBtn = document.getElementById('disconnect-wallet-btn');
  const dashboardBtn = document.getElementById('dashboard-btn');
  const addressDisplay = document.getElementById('wallet-address');
  const premiumFeatures = document.querySelectorAll('.premium-feature');
  
  if (isWalletConnected()) {
    // Show connected state
    if (connectBtn) connectBtn.style.display = 'none';
    if (disconnectBtn) disconnectBtn.style.display = 'block';
    if (dashboardBtn) dashboardBtn.style.display = 'block';
    
    if (addressDisplay) {
      const address = currentSession.address;
      addressDisplay.textContent = `${address.slice(0, 6)}...${address.slice(-4)}`;
      addressDisplay.title = address;
      addressDisplay.style.display = 'block';
    }
    
    // Enable premium features
    premiumFeatures.forEach(feature => {
      feature.classList.remove('disabled');
      feature.removeAttribute('disabled');
    });
    
  } else {
    // Show disconnected state
    if (connectBtn) connectBtn.style.display = 'block';
    if (disconnectBtn) disconnectBtn.style.display = 'none';
    if (dashboardBtn) dashboardBtn.style.display = 'none';
    
    if (addressDisplay) {
      addressDisplay.style.display = 'none';
    }
    
    // Disable premium features
    premiumFeatures.forEach(feature => {
      feature.classList.add('disabled');
      feature.setAttribute('disabled', 'true');
    });
  }
}

/**
 * Show error message to user
 */
function showError(message) {
  // Use existing notification system or create alert
  const errorDiv = document.getElementById('error-message');
  if (errorDiv) {
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
    setTimeout(() => {
      errorDiv.style.display = 'none';
    }, 5000);
  } else {
    alert(message);
  }
}

/**
 * Get user-friendly error message
 */
function getWalletErrorMessage(error) {
  if (error.message.includes('User rejected')) {
    return 'Connection cancelled. Please approve the connection in your wallet.';
  }
  if (error.message.includes('Already processing')) {
    return 'Connection already in progress. Please check your wallet.';
  }
  if (error.message.includes('No address')) {
    return 'Failed to get wallet address. Please try again.';
  }
  return `Connection failed: ${error.message}`;
}

/**
 * Format wallet address for display
 */
export function formatAddress(address) {
  if (!address) return '';
  return `${address.slice(0, 6)}...${address.slice(-4)}`;
}

/**
 * Get Cronos explorer URL
 */
export function getExplorerUrl(address) {
  return `${CRONOS_CHAIN.blockExplorers.default.url}/address/${address}`;
}

// Export configuration for external use
export { BACKEND_URL, CRONOS_CHAIN };
