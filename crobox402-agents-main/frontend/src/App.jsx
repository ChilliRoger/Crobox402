import '@rainbow-me/rainbowkit/styles.css';
import {
  getDefaultConfig,
  RainbowKitProvider,
  ConnectButton,
} from '@rainbow-me/rainbowkit';
import { WagmiProvider } from 'wagmi';
import {
  cronosTestnet,
} from 'wagmi/chains';
import {
  QueryClientProvider,
  QueryClient,
} from "@tanstack/react-query";
import { useAccount, useSignMessage, useDisconnect, useSwitchChain } from 'wagmi';
import { useState, useEffect } from 'react';
import Dashboard from './components/Dashboard';
import ChatInterface from './components/ChatInterface';
import { API_BASE_URL, WALLETCONNECT_PROJECT_ID, logConfig } from './config';

// Log configuration in development
logConfig();

// Configure RainbowKit - https://rainbowkit.com/docs/installation
const config = getDefaultConfig({
  appName: 'Crobox402',
  projectId: WALLETCONNECT_PROJECT_ID || 'a01e311878c1b2c9b9f0f6f3e6b5c4d3',
  chains: [cronosTestnet],
  ssr: false, // If your dApp uses server side rendering (SSR)
});

const queryClient = new QueryClient();

function AppContent() {
  const { address, isConnected, chain } = useAccount();
  const { signMessageAsync } = useSignMessage();
  const { disconnect } = useDisconnect();
  const { switchChain } = useSwitchChain();
  const [authToken, setAuthToken] = useState(() => localStorage.getItem('authToken'));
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

      // Generate authentication message
      const timestamp = Date.now();
      const message = `Login to Crobox402\n\nAddress: ${address}\nTimestamp: ${timestamp}\n\nThis signature proves you own this wallet.\nNo gas fees will be charged.`;
      
      // Sign message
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
      console.log('✅ Authentication response:', authData);
      
      setAuthToken(authData.session_token);
      localStorage.setItem('authToken', authData.session_token);
      
      console.log('✅ Authentication successful! Token:', authData.session_token.substring(0, 20) + '...');

    } catch (error) {
      console.error('❌ Authentication error:', error);
      setAuthToken(null);
      localStorage.removeItem('authToken');
      alert('Authentication failed: ' + error.message);
    } finally {
      setIsAuthenticating(false);
    }
  };

  const handleDisconnect = () => {
    disconnect();
    setAuthToken(null);
    localStorage.removeItem('authToken');
    setShowDashboard(false);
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
          <ConnectButton />
        </div>
      </header>

      {/* Main Content */}
      <main style={styles.mainContent}>
        {!isConnected && (
          <div style={styles.welcomeCard}>
            <h2>Welcome to Crobox402</h2>
            <p>Connect your wallet to start using agentic finance features</p>
          </div>
        )}

        {isConnected && !authToken && (
          <div style={styles.welcomeCard}>
            <h2>Authenticating...</h2>
            <p>Please sign the message to complete authentication</p>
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
