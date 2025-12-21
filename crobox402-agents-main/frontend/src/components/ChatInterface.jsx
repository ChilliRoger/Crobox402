import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeSanitize from 'rehype-sanitize';
import { API_BASE_URL } from '../config';
import NFTCard from './NFTCard';
import MetaMaskPaymentModal from './MetaMaskPaymentModal';
import PurchaseSuccessCard from './PurchaseSuccessCard';

export default function ChatInterface({ address, authToken }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [currentPurchase, setCurrentPurchase] = useState(null);
  const [completedPurchases, setCompletedPurchases] = useState([]);

  const sendMessage = async () => {
    if (!input.trim()) return;

    const userMessage = input.trim();
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setInput('');
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({ message: userMessage })
      });

      if (response.ok) {
        const data = await response.json();
        
        // Add assistant message
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          content: data.response,
          metadata: data.metadata // Contains NFT info, purchase intents, etc.
        }]);
        
      } else if (response.status === 402) {
        // x402 Payment Required - handle purchase intent
        const data = await response.json();
        const paymentRequired = response.headers.get('WWW-Authenticate');
        const paymentId = response.headers.get('X-Payment-ID');
        const amount = response.headers.get('X-Payment-Amount');
        
        console.log('💳 x402 Payment Required:', { paymentRequired, paymentId, amount });
        
        // Show payment modal with purchase data
        setCurrentPurchase({
          ...data.purchase_intent,
          eip712_data: data.eip712_typed_data,
        });
        setShowPaymentModal(true);
        
        // Add assistant message about payment required
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          content: data.response || 'Payment required to complete this purchase.',
          metadata: data.metadata,
          requiresPayment: true,
        }]);
        
      } else {
        throw new Error('Chat request failed');
      }
    } catch (error) {
      console.error('Chat error:', error);
      
      const errorMessage = error.message?.includes('insufficient funds')
        ? '❌ **Insufficient tCRO**\n\nYou need more test CRO to complete this transaction.\n\n[🚰 Get test CRO from faucet](https://cronos.org/faucet)'
        : '❌ Sorry, I encountered an error. Please try again.';
      
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: errorMessage
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleBuyNFT = (nft) => {
    // Trigger purchase flow by sending a buy message
    setInput(`buy me ${nft.collection_name} #${nft.token_id}`);
    setTimeout(() => sendMessage(), 100);
  };

  const handlePaymentSuccess = (txHash) => {
    setShowPaymentModal(false);
    
    // Add success message
    setCompletedPurchases(prev => [...prev, {
      txHash,
      nftInfo: currentPurchase,
      timestamp: Date.now(),
    }]);
    
    setMessages(prev => [...prev, {
      role: 'system',
      content: 'purchase_success',
      txHash,
      nftInfo: currentPurchase,
    }]);
    
    setCurrentPurchase(null);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.card}>
        <h2 style={styles.title}>💬 Chat with AI Agent</h2>
        
        <div style={styles.messagesContainer}>
          {messages.length === 0 && (
            <div style={styles.emptyState}>
              <p>Ask me about NFT prices, set alerts, or create conditional purchases!</p>
              <div style={styles.exampleQueries}>
                <button 
                  style={styles.exampleButton}
                  onClick={() => setInput("What's the floor price of BAYC?")}
                >
                  💰 Check BAYC price
                </button>
                <button 
                  style={styles.exampleButton}
                  onClick={() => setInput("Alert me if DOODLES drops below $1200")}
                >
                  🔔 Set price alert
                </button>
                <button 
                  style={styles.exampleButton}
                  onClick={() => setInput("Buy me lazy ape #123")}
                >
                  🎨 Buy specific NFT
                </button>
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i}>
              {msg.role === 'user' && (
                <div style={styles.userMessage}>
                  <div style={styles.messageContent}>
                    {msg.content}
                  </div>
                </div>
              )}
              
              {msg.role === 'assistant' && (
                <div style={styles.assistantMessage}>
                  <div style={styles.messageContent}>
                    <ReactMarkdown 
                      remarkPlugins={[remarkGfm]}
                      rehypePlugins={[rehypeSanitize]}
                      components={{
                        a: ({node, ...props}) => (
                          <a {...props} style={styles.link} target="_blank" rel="noopener noreferrer" />
                        ),
                        code: ({node, inline, ...props}) => (
                          <code {...props} style={inline ? styles.inlineCode : styles.codeBlock} />
                        ),
                      }}
                    >
                      {msg.content}
                    </ReactMarkdown>
                    
                    {/* Render NFT cards if metadata contains NFTs */}
                    {msg.metadata?.nfts && msg.metadata.nfts.length > 0 && (
                      <div style={styles.nftGrid}>
                        {msg.metadata.nfts.map((nft, idx) => (
                          <NFTCard 
                            key={idx} 
                            nft={nft}
                            onBuy={handleBuyNFT}
                          />
                        ))}
                      </div>
                    )}
                    
                    {/* Show payment prompt if required */}
                    {msg.requiresPayment && msg.metadata?.intent_id && (
                      <div style={styles.paymentPrompt}>
                        <p>💳 <strong>Payment Required</strong></p>
                        <p style={styles.paymentDetails}>
                          Intent ID: {msg.metadata.intent_id.substring(0, 16)}...
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              )}
              
              {msg.role === 'system' && msg.content === 'purchase_success' && (
                <PurchaseSuccessCard 
                  txHash={msg.txHash}
                  nftInfo={msg.nftInfo}
                  userAddress={address}
                />
              )}
            </div>
          ))}

          {loading && (
            <div style={styles.assistantMessage}>
              <div style={styles.messageContent}>
                <div style={styles.loadingDots}>
                  <span>.</span><span>.</span><span>.</span>
                </div>
                Thinking...
              </div>
            </div>
          )}
        </div>

        <div style={styles.inputContainer}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask about NFT prices, set alerts, or create conditional purchases..."
            style={styles.input}
            rows="2"
          />
          <button 
            onClick={sendMessage} 
            disabled={loading || !input.trim()}
            style={styles.sendButton}
          >
            {loading ? '⏳' : '📤'} Send
          </button>
        </div>
      </div>
      
      {/* MetaMask Payment Modal */}
      {showPaymentModal && currentPurchase && (
        <MetaMaskPaymentModal
          purchaseData={currentPurchase}
          onClose={() => setShowPaymentModal(false)}
          onSuccess={handlePaymentSuccess}
        />
      )}
    </div>
  );
}

const styles = {
  container: {
    maxWidth: '1000px',
    margin: '0 auto',
  },
  card: {
    background: 'rgba(255, 255, 255, 0.03)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
    borderRadius: '16px',
    padding: '24px',
  },
  title: {
    fontSize: '20px',
    marginBottom: '20px',
    color: '#00D4AA',
  },
  messagesContainer: {
    minHeight: '400px',
    maxHeight: '600px',
    overflowY: 'auto',
    marginBottom: '20px',
    padding: '16px',
    background: 'rgba(0, 0, 0, 0.2)',
    borderRadius: '12px',
  },
  emptyState: {
    textAlign: 'center',
    padding: '60px 20px',
    color: '#888',
  },
  exampleQueries: {
    display: 'flex',
    flexDirection: 'column',
    gap: '10px',
    marginTop: '20px',
    maxWidth: '400px',
    margin: '20px auto 0',
  },
  exampleButton: {
    padding: '12px',
    background: 'rgba(0, 212, 170, 0.1)',
    border: '1px solid rgba(0, 212, 170, 0.3)',
    borderRadius: '8px',
    color: '#00D4AA',
    cursor: 'pointer',
    fontSize: '14px',
  },
  userMessage: {
    display: 'flex',
    justifyContent: 'flex-end',
    marginBottom: '12px',
  },
  assistantMessage: {
    display: 'flex',
    justifyContent: 'flex-start',
    marginBottom: '12px',
  },
  messageContent: {
    padding: '12px 16px',
    borderRadius: '12px',
    maxWidth: '85%',
    background: 'rgba(102, 126, 234, 0.2)',
    border: '1px solid rgba(102, 126, 234, 0.3)',
    lineHeight: '1.6',
  },
  nftGrid: {
    marginTop: '16px',
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))',
    gap: '12px',
  },
  paymentPrompt: {
    marginTop: '12px',
    padding: '12px',
    background: 'rgba(0, 212, 170, 0.1)',
    border: '1px solid rgba(0, 212, 170, 0.3)',
    borderRadius: '8px',
  },
  paymentDetails: {
    fontSize: '12px',
    color: '#888',
    fontFamily: 'monospace',
    marginTop: '4px',
  },
  link: {
    color: '#00A8E8',
    textDecoration: 'underline',
  },
  inlineCode: {
    background: 'rgba(0, 0, 0, 0.3)',
    padding: '2px 6px',
    borderRadius: '4px',
    fontFamily: 'monospace',
    fontSize: '13px',
  },
  codeBlock: {
    display: 'block',
    background: 'rgba(0, 0, 0, 0.3)',
    padding: '12px',
    borderRadius: '8px',
    fontFamily: 'monospace',
    fontSize: '13px',
    overflowX: 'auto',
  },
  loadingDots: {
    display: 'inline-block',
  },
  inputContainer: {
    display: 'flex',
    gap: '12px',
    alignItems: 'flex-end',
  },
  input: {
    flex: 1,
    padding: '12px',
    background: 'rgba(255, 255, 255, 0.05)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
    borderRadius: '12px',
    color: '#fff',
    fontSize: '14px',
    resize: 'none',
    fontFamily: 'inherit',
  },
  sendButton: {
    padding: '12px 24px',
    background: 'linear-gradient(135deg, #00D4AA 0%, #00A8E8 100%)',
    border: 'none',
    borderRadius: '12px',
    color: '#fff',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: '600',
  },
};
