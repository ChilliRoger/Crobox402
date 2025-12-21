import '@rainbow-me/rainbowkit/styles.css';
import {
  getDefaultConfig,
  RainbowKitProvider,
  ConnectButton,
} from '@rainbow-me/rainbowkit';
import { WagmiProvider } from 'wagmi';
import { cronosTestnet } from 'wagmi/chains';
import { QueryClientProvider, QueryClient } from '@tanstack/react-query';
import { useAccount, useSignMessage, useDisconnect, useSwitchChain } from 'wagmi';
import { useState, useEffect } from 'react';
import Dashboard from './components/Dashboard';
import ChatInterface from './components/ChatInterface';
import { API_BASE_URL, WALLETCONNECT_PROJECT_ID, logConfig } from './config';

// Log configuration in development
logConfig();

// Configure RainbowKit
const config = getDefaultConfig({
  appName: 'Crobox402',
  projectId: WALLETCONNECT_PROJECT_ID || 'a01e311878c1b2c9b9f0f6f3e6b5c4d3',
  chains: [cronosTestnet],
  ssr: false,
});

const queryClient = new QueryClient();

function AppContent() {
  const { address, isConnected, chain } = useAccount();
  const { signMessageAsync } = useSignMessage();
  const { disconnect } = useDisconnect();
  const { switchChain } = useSwitchChain();
  
  // NO localStorage persistence - reconnect each visit for security
  const [authToken, setAuthToken] = useState(null);
  const [showDashboard, setShowDashboard] = useState(false);
  const [isAuthenticating, setIsAuthenticating] = useState(false);

  // Switch to Cronos Testnet if on wrong chain
  useEffect(() => {
    if (isConnected && chain && chain.id !== 338) {
      console.log(`⚠️ Wrong chain detected: ${chain.id}, switching to Cronos Testnet (338)...`);
      switchChain({ chainId: 338 });
    }
  }, [isConnected, chain, switchChain]);

  // Authenticate when wallet connects and on correct chain
  useEffect(() => {
    if (isConnected && address && !authToken && !isAuthenticating && chain?.id === 338) {
      authenticateWallet();
    }
  }, [isConnected, address, chain, authToken, isAuthenticating]);

  const authenticateWallet = async () => {
    if (isAuthenticating) return;
    
    try {
      setIsAuthenticating(true);
      console.log('🔐 Authenticating wallet:', address);

      // Generate authentication message with timestamp
      const timestamp = Date.now();
      const message = `Crobox402 Login - ${timestamp}\n\nAddress: ${address}\nChain: Cronos Testnet (338)\n\nSign this message to authenticate.\nNo gas fees will be charged.`;
      
      // Sign message with MetaMask
      const signature = await signMessageAsync({ message });
      console.log('✅ Message signed');

      // Send to backend for verification
      const response = await fetch(`${API_BASE_URL}/api/session`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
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

      const authData = await response.json();
      console.log('✅ Authentication successful:', authData);
      
      // Store ONLY in state, NOT in localStorage (reconnect each visit)
      setAuthToken(authData.session_token);
      
      console.log('✅ Wallet authenticated:', address);

    } catch (error) {
      console.error('❌ Authentication error:', error);
      setAuthToken(null);
      alert('Authentication failed: ' + error.message);
    } finally {
      setIsAuthenticating(false);
    }
  };

  const handleDisconnect = () => {
    disconnect();
    setAuthToken(null);
    setShowDashboard(false);
  };

  const shortenAddress = (addr) => {
    if (!addr) return '';
    return `${addr.slice(0, 6)}...${addr.slice(-4)}`;
  };

  return (
    <div style={styles.container}>
      {/* Header */}
      <header style={styles.header}>
        <div style={styles.logo}>
          <h1 style={styles.logoText}>Crobox402</h1>
          <span style={styles.logoBadge}>x402 Powered</span>
        </div>
        
        <div style={styles.walletSection}>
          {isConnected && authToken && (
            <button 
              onClick={() => setShowDashboard(true)}
              style={styles.dashboardBtn}
            >
              💼 Dashboard
            </button>
          )}
          <ConnectButton label="Connect Wallet" />
        </div>
      </header>

      {/* Main Content */}
      <main style={styles.mainContent}>
        {!isConnected && (
          <div style={styles.welcomeCard}>
            <h2>🔐 Connect Your Wallet</h2>
            <p>Welcome to Crobox402 - Agentic Finance Platform</p>
            <p style={{ marginTop: '10px', color: '#666' }}>
              Connect your wallet to start trading NFTs and RWAs on Cronos Testnet
            </p>
            <p style={{ marginTop: '20px', fontSize: '0.9em', color: '#888' }}>
              Need test CRO? Get free testnet tokens from the{' '}
              <a href="https://docs.cronos.org/for-users/testnet-faucet" target="_blank" rel="noopener noreferrer">
                Cronos Faucet
              </a>
            </p>
          </div>
        )}

        {isConnected && !authToken && (
          <div style={styles.welcomeCard}>
            <h2>🔐 Authenticating...</h2>
            <p>Please sign the message in your wallet to verify ownership</p>
            <p style={{ marginTop: '10px', color: '#666', fontSize: '0.9em' }}>
              This signature proves you own the wallet. No gas fees will be charged.
            </p>
          </div>
        )}

        {isConnected && authToken && (
          <ChatInterface address={address} authToken={authToken} />
        )}
      </main>

      {/* Dashboard Modal */}
      {showDashboard && (
        <Dashboard 
          address={address} 
          authToken={authToken}
          onClose={() => setShowDashboard(false)}
        />
      )}
    </div>
  );
}

function App() {
  return (
    <WagmiProvider config={config}>
      <QueryClientProvider client={queryClient}>
        <RainbowKitProvider>
          <AppContent />
        </RainbowKitProvider>
      </QueryClientProvider>
    </WagmiProvider>
  );
}

const styles = {
  container: {
    minHeight: '100vh',
    padding: '20px',
    maxWidth: '1400px',
    margin: '0 auto',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '20px 0',
    borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
    marginBottom: '30px',
  },
  logo: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
  },
  logoText: {
    fontSize: '28px',
    fontWeight: '700',
    background: 'linear-gradient(135deg, #00D4AA 0%, #00A8E8 100%)',
    WebkitBackgroundClip: 'text',
    WebkitTextFillColor: 'transparent',
  },
  logoBadge: {
    background: 'rgba(0, 212, 170, 0.1)',
    color: '#00D4AA',
    padding: '4px 12px',
    borderRadius: '12px',
    fontSize: '11px',
    fontWeight: '600',
    textTransform: 'uppercase',
  },
  walletSection: {
    display: 'flex',
    alignItems: 'center',
    gap: '15px',
  },
  walletInfo: {
    display: 'flex',
    alignItems: 'center',
    gap: '10px',
    background: 'rgba(255, 255, 255, 0.05)',
    padding: '8px 16px',
    borderRadius: '12px',
    border: '1px solid rgba(255, 255, 255, 0.1)',
  },
  address: {
    color: '#00D4AA',
    fontSize: '14px',
    fontWeight: '600',
    fontFamily: 'monospace',
  },
  connectBtn: {
    padding: '12px 24px',
    background: 'linear-gradient(135deg, #00D4AA 0%, #00A8E8 100%)',
    border: 'none',
    borderRadius: '12px',
    color: '#fff',
    cursor: 'pointer',
    fontSize: '16px',
    fontWeight: '600',
    transition: 'transform 0.2s',
  },
  connectBtnLarge: {
    padding: '16px 48px',
    background: 'linear-gradient(135deg, #00D4AA 0%, #00A8E8 100%)',
    border: 'none',
    borderRadius: '16px',
    color: '#fff',
    cursor: 'pointer',
    fontSize: '18px',
    fontWeight: '700',
    marginTop: '30px',
    transition: 'transform 0.2s',
  },
  disconnectBtn: {
    padding: '6px 16px',
    background: 'rgba(255, 77, 77, 0.1)',
    border: '1px solid rgba(255, 77, 77, 0.3)',
    borderRadius: '8px',
    color: '#ff4d4d',
    cursor: 'pointer',
    fontSize: '12px',
    fontWeight: '600',
  },
  dashboardBtn: {
    padding: '10px 20px',
    background: 'rgba(255, 255, 255, 0.1)',
    border: '1px solid rgba(255, 255, 255, 0.2)',
    borderRadius: '12px',
    color: '#fff',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: '600',
  },
  mainContent: {
    marginTop: '40px',
  },
  welcomeCard: {
    background: 'rgba(255, 255, 255, 0.03)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
    borderRadius: '16px',
    padding: '60px',
    textAlign: 'center',
  },
};

export default App;
