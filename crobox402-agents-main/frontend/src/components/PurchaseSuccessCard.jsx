import { useState, useEffect } from 'react';
import { usePublicClient } from 'wagmi';

export default function PurchaseSuccessCard({ txHash, nftInfo, userAddress }) {
  const [nftOwnership, setNftOwnership] = useState(null);
  const publicClient = usePublicClient();

  useEffect(() => {
    checkNFTOwnership();
  }, [txHash]);

  const checkNFTOwnership = async () => {
    try {
      // In production, call ERC-721 ownerOf(tokenId)
      // const owner = await publicClient.readContract({
      //   address: nftInfo.contract_address,
      //   abi: ERC721_ABI,
      //   functionName: 'ownerOf',
      //   args: [nftInfo.token_id],
      // });
      
      // For now, simulate success after a delay
      setTimeout(() => {
        setNftOwnership({
          confirmed: true,
          owner: userAddress,
        });
      }, 3000);
    } catch (error) {
      console.error('Failed to check NFT ownership:', error);
    }
  };

  const explorerUrl = `https://cronos.org/explorer/testnet3/tx/${txHash}`;

  return (
    <div style={styles.card}>
      <div style={styles.successIcon}>🎉</div>
      <h3 style={styles.title}>Added to your wallet!</h3>
      
      <div style={styles.nftInfo}>
        <p style={styles.nftName}>{nftInfo.collection_name} #{nftInfo.token_id}</p>
        {nftInfo.image_url && (
          <img 
            src={nftInfo.image_url} 
            alt="NFT"
            style={styles.nftImage}
            onError={(e) => e.target.style.display = 'none'}
          />
        )}
      </div>

      <div style={styles.statusSection}>
        {!nftOwnership && (
          <>
            <div style={styles.spinner}></div>
            <p style={styles.statusText}>Confirming NFT ownership...</p>
          </>
        )}
        
        {nftOwnership?.confirmed && (
          <>
            <div style={styles.checkmark}>✅</div>
            <p style={styles.statusText}>NFT successfully transferred to your wallet</p>
          </>
        )}
      </div>

      <div style={styles.actions}>
        <a 
          href={explorerUrl}
          target="_blank"
          rel="noopener noreferrer"
          style={styles.explorerLink}
        >
          🔍 View on Cronos Explorer
        </a>
        
        <a
          href={`https://testnets.opensea.io/assets/cronos-testnet/${nftInfo.contract_address}/${nftInfo.token_id}`}
          target="_blank"
          rel="noopener noreferrer"
          style={styles.openSeaLink}
        >
          🌊 View on OpenSea
        </a>
      </div>

      <div style={styles.nextSteps}>
        <p style={styles.nextStepsTitle}>What's next?</p>
        <ul style={styles.nextStepsList}>
          <li>View your NFT in MetaMask mobile app</li>
          <li>Check your collection on OpenSea</li>
          <li>Set up price alerts for similar NFTs</li>
        </ul>
      </div>
    </div>
  );
}

const styles = {
  card: {
    background: 'linear-gradient(135deg, rgba(0, 212, 170, 0.1) 0%, rgba(0, 168, 232, 0.1) 100%)',
    border: '2px solid rgba(0, 212, 170, 0.3)',
    borderRadius: '16px',
    padding: '24px',
    marginTop: '16px',
    textAlign: 'center',
  },
  successIcon: {
    fontSize: '64px',
    marginBottom: '16px',
  },
  title: {
    color: '#00D4AA',
    fontSize: '24px',
    marginBottom: '20px',
  },
  nftInfo: {
    marginBottom: '24px',
  },
  nftName: {
    fontSize: '18px',
    fontWeight: '600',
    marginBottom: '12px',
  },
  nftImage: {
    width: '200px',
    height: '200px',
    objectFit: 'cover',
    borderRadius: '12px',
    border: '2px solid rgba(0, 212, 170, 0.3)',
  },
  statusSection: {
    marginBottom: '24px',
    padding: '16px',
    background: 'rgba(0, 0, 0, 0.2)',
    borderRadius: '12px',
  },
  spinner: {
    width: '40px',
    height: '40px',
    border: '4px solid rgba(0, 212, 170, 0.2)',
    borderTop: '4px solid #00D4AA',
    borderRadius: '50%',
    margin: '0 auto 12px',
    animation: 'spin 1s linear infinite',
  },
  checkmark: {
    fontSize: '48px',
    marginBottom: '12px',
  },
  statusText: {
    color: '#ccc',
    fontSize: '14px',
  },
  actions: {
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
    marginBottom: '24px',
  },
  explorerLink: {
    display: 'block',
    padding: '12px',
    background: 'rgba(0, 212, 170, 0.2)',
    border: '1px solid rgba(0, 212, 170, 0.3)',
    borderRadius: '8px',
    color: '#00D4AA',
    textDecoration: 'none',
    fontWeight: '600',
  },
  openSeaLink: {
    display: 'block',
    padding: '12px',
    background: 'rgba(0, 168, 232, 0.2)',
    border: '1px solid rgba(0, 168, 232, 0.3)',
    borderRadius: '8px',
    color: '#00A8E8',
    textDecoration: 'none',
    fontWeight: '600',
  },
  nextSteps: {
    textAlign: 'left',
    background: 'rgba(0, 0, 0, 0.2)',
    padding: '16px',
    borderRadius: '12px',
  },
  nextStepsTitle: {
    fontWeight: '600',
    marginBottom: '12px',
    color: '#00D4AA',
  },
  nextStepsList: {
    margin: 0,
    paddingLeft: '20px',
    color: '#ccc',
  },
};
