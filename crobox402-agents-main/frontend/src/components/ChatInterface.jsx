import { useState } from 'react';
import { API_BASE_URL } from '../config';

export default function ChatInterface({ address, authToken }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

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
        setMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
      } else {
        throw new Error('Chat request failed');
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: 'Sorry, I encountered an error. Please try again.' 
      }]);
    } finally {
      setLoading(false);
    }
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
                <button onClick={() => setInput("What's the floor price of BAYC?")}>
                  💰 Check BAYC price
                </button>
                <button onClick={() => setInput("Alert me if DOODLES drops below $1200")}>
                  🔔 Set price alert
                </button>
                <button onClick={() => setInput("Buy AZUKI if floor drops below $5000")}>
                  🎯 Conditional buy
                </button>
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} style={msg.role === 'user' ? styles.userMessage : styles.assistantMessage}>
              <div style={styles.messageContent}>
                {msg.content}
              </div>
            </div>
          ))}

          {loading && (
            <div style={styles.assistantMessage}>
              <div style={styles.messageContent}>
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
    maxHeight: '500px',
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
    maxWidth: '80%',
    background: 'rgba(102, 126, 234, 0.2)',
    border: '1px solid rgba(102, 126, 234, 0.3)',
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
