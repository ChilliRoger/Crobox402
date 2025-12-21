/**
 * Frontend Configuration
 * Centralizes all environment-based configuration
 */

// API Configuration
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8403';

// Blockchain Configuration
export const CHAIN_ID = parseInt(import.meta.env.VITE_CHAIN_ID || '338');
export const CHAIN_NAME = import.meta.env.VITE_CHAIN_NAME || 'Cronos Testnet';
export const RPC_URL = import.meta.env.VITE_RPC_URL || 'https://evm-t3.cronos.org';

// WalletConnect Configuration
export const WALLETCONNECT_PROJECT_ID = import.meta.env.VITE_WALLETCONNECT_PROJECT_ID || '';

// Feature Flags
export const IS_PRODUCTION = import.meta.env.PROD;
export const IS_DEVELOPMENT = import.meta.env.DEV;

// Logging
export const logConfig = () => {
  if (IS_DEVELOPMENT) {
    console.log('🔧 Frontend Configuration:', {
      API_BASE_URL,
      CHAIN_ID,
      CHAIN_NAME,
      RPC_URL,
      WALLETCONNECT_ENABLED: !!WALLETCONNECT_PROJECT_ID,
      WALLETCONNECT_ID: WALLETCONNECT_PROJECT_ID ? WALLETCONNECT_PROJECT_ID.substring(0, 8) + '...' : 'using fallback'
    });
  }
};
