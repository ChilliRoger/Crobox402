import { useState } from 'react';
import { useWalletClient, usePublicClient } from 'wagmi';
import { parseEther, formatEther } from 'viem';

export default function MetaMaskPaymentModal({ purchaseData, onClose, onSuccess }) {
  const [status, setStatus] = useState('pending'); // pending, signing, confirming, success, error
  const [txHash, setTxHash] = useState(null);
  const [error, setError] = useState(null);
  const { data: walletClient } = useWalletClient();
  const publicClient = usePublicClient();

  const handlePayment = async () => {
    try {
      setStatus('signing');
      setError(null);

      if (!walletClient) {
        throw new Error('Wallet not connected');
      }

      // Sign EIP-712 typed data
      const signature = await walletClient.signTypedData({
        domain: purchaseData.eip712_data.domain,
        types: purchaseData.eip712_data.types,
        primaryType: 'PurchaseIntent',
        message: purchaseData.eip712_data.message,
      });

      console.log('✅ EIP-712 signature:', signature);

      // Send transaction to contract
      setStatus('confirming');
      
      // In production, you'd call the contract methods:
      // 1. createPurchaseIntent(intentId, nftAddress, tokenId, priceInWei)
      // 2. payMicroFee(intentId) with value = microFeeInWei
      // 3. executePurchase(intentId) with value = priceInWei
      
      // For now, simulate transaction
      const hash = await walletClient.sendTransaction({
        to: purchaseData.payment_gateway_address,
        value: parseEther(purchaseData.total_cost_tCRO.toString()),
        data: '0x', // In production, encode contract call
      });

      setTxHash(hash);
      console.log('✅ Transaction sent:', hash);

      // Wait for confirmation
      const receipt = await publicClient.waitForTransactionReceipt({ hash });
      
      if (receipt.status === 'success') {
        setStatus('success');
        setTimeout(() => {
          onSuccess(hash);
        }, 2000);
      } else {
        throw new Error('Transaction failed');
      }

    } catch (err) {
      console.error('❌ Payment error:', err);
      setError(err.message || 'Transaction failed');
      setStatus('error');
    }
  };

  const explorerUrl = txHash 
    ? `https://cronos.org/explorer/testnet3/tx/${txHash}`
    : null;

  return (
    <div style={styles.overlay} onClick={onClose}>
      <div style={styles.modal} onClick={(e) => e.stopPropagation()}>
        <div style={styles.header}>
          <h3 style={styles.title}>💳 Confirm Purchase</h3>
          <button style={styles.closeButton} onClick={onClose}>✕</button>
        </div>

        <div style={styles.content}>
          <div style={styles.nftInfo}>
            <h4>{purchaseData.collection_name} #{purchaseData.token_id}</h4>
            <div style={styles.priceBreakdown}>
              <div style={styles.priceRow}>
                <span>NFT Price:</span>
                <span>{purchaseData.price_tCRO} tCRO</span>
              </div>
              <div style={styles.priceRow}>
                <span>Processing Fee:</span>
                <span>{purchaseData.micro_fee_tCRO} tCRO</span>
              </div>
              <div style={styles.priceRow}>
                <strong>Total:</strong>
                <strong>{purchaseData.total_cost_tCRO} tCRO</strong>
              </div>
            </div>
          </div>

          {status === 'pending' && (
            <div style={styles.statusSection}>
              <p style={styles.instruction}>
                🔐 Click below to sign the transaction with MetaMask
              </p>
              <button style={styles.primaryButton} onClick={handlePayment}>
                Sign with MetaMask
              </button>
            </div>
          )}

          {status === 'signing' && (
            <div style={styles.statusSection}>
              <div style={styles.spinner}></div>
              <p>⏳ Please sign the message in MetaMask...</p>
            </div>
          )}

          {status === 'confirming' && (
            <div style={styles.statusSection}>
              <div style={styles.spinner}></div>
              <p>⏳ Confirming transaction on blockchain...</p>
              {txHash && (
                <a 
                  href={explorerUrl} 
                  target="_blank" 
                  rel="noopener noreferrer"
                  style={styles.link}
                >
                  View on Explorer →
                </a>
              )}
            </div>
          )}

          {status === 'success' && (
            <div style={styles.statusSection}>
              <div style={styles.successIcon}>✅</div>
              <h4 style={styles.successTitle}>Purchase Successful!</h4>
              <p>NFT will be transferred to your wallet shortly</p>
              <a 
                href={explorerUrl} 
                target="_blank" 
                rel="noopener noreferrer"
                style={styles.link}
              >
                View Transaction →
              </a>
            </div>
          )}

          {status === 'error' && (
            <div style={styles.statusSection}>
              <div style={styles.errorIcon}>❌</div>
              <h4 style={styles.errorTitle}>Transaction Failed</h4>
              <p style={styles.errorMessage}>{error}</p>
              
              {error?.includes('insufficient funds') && (
                <a 
                  href="https://cronos.org/faucet" 
                  target="_blank" 
                  rel="noopener noreferrer"
                  style={styles.faucetButton}
                >
                  🚰 Get Test CRO from Faucet
                </a>
              )}
              
              <button style={styles.secondaryButton} onClick={handlePayment}>
                Try Again
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    background: 'rgba(0, 0, 0, 0.8)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
  },
  modal: {
    background: 'linear-gradient(135deg, rgba(20, 20, 30, 0.98) 0%, rgba(30, 30, 50, 0.98) 100%)',
    borderRadius: '20px',
    border: '1px solid rgba(0, 212, 170, 0.3)',
    maxWidth: '500px',
    width: '90%',
    maxHeight: '90vh',
    overflow: 'auto',
    boxShadow: '0 20px 60px rgba(0, 212, 170, 0.2)',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '20px 24px',
    borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
  },
  title: {
    margin: 0,
    color: '#00D4AA',
    fontSize: '20px',
  },
  closeButton: {
    background: 'none',
    border: 'none',
    color: '#fff',
    fontSize: '24px',
    cursor: 'pointer',
    padding: '0',
    width: '30px',
    height: '30px',
  },
  content: {
    padding: '24px',
  },
  nftInfo: {
    marginBottom: '24px',
  },
  priceBreakdown: {
    background: 'rgba(0, 0, 0, 0.3)',
    padding: '16px',
    borderRadius: '12px',
    marginTop: '12px',
  },
  priceRow: {
    display: 'flex',
    justifyContent: 'space-between',
    padding: '8px 0',
    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
  },
  statusSection: {
    textAlign: 'center',
    padding: '20px 0',
  },
  instruction: {
    marginBottom: '20px',
    color: '#ccc',
  },
  primaryButton: {
    width: '100%',
    padding: '14px',
    background: 'linear-gradient(135deg, #00D4AA 0%, #00A8E8 100%)',
    border: 'none',
    borderRadius: '12px',
    color: '#fff',
    fontSize: '16px',
    fontWeight: '600',
    cursor: 'pointer',
  },
  secondaryButton: {
    width: '100%',
    padding: '14px',
    background: 'rgba(255, 255, 255, 0.1)',
    border: '1px solid rgba(255, 255, 255, 0.2)',
    borderRadius: '12px',
    color: '#fff',
    fontSize: '16px',
    fontWeight: '600',
    cursor: 'pointer',
    marginTop: '12px',
  },
  spinner: {
    width: '40px',
    height: '40px',
    border: '4px solid rgba(0, 212, 170, 0.2)',
    borderTop: '4px solid #00D4AA',
    borderRadius: '50%',
    margin: '0 auto 16px',
    animation: 'spin 1s linear infinite',
  },
  successIcon: {
    fontSize: '64px',
    marginBottom: '16px',
  },
  successTitle: {
    color: '#00D4AA',
    marginBottom: '12px',
  },
  errorIcon: {
    fontSize: '64px',
    marginBottom: '16px',
  },
  errorTitle: {
    color: '#ff6b6b',
    marginBottom: '12px',
  },
  errorMessage: {
    color: '#ff6b6b',
    fontSize: '14px',
    marginBottom: '20px',
  },
  link: {
    color: '#00D4AA',
    textDecoration: 'none',
    display: 'inline-block',
    marginTop: '12px',
  },
  faucetButton: {
    display: 'inline-block',
    padding: '12px 24px',
    background: 'rgba(0, 168, 232, 0.2)',
    border: '1px solid #00A8E8',
    borderRadius: '8px',
    color: '#00A8E8',
    textDecoration: 'none',
    marginBottom: '12px',
  },
};
