export default function NFTCard({ nft, onBuy }) {
  const { collection_name, token_id, price_tCRO, price_usd, image_url, available } = nft;

  return (
    <div style={styles.card}>
      {image_url && (
        <div style={styles.imageContainer}>
          <img 
            src={image_url} 
            alt={`${collection_name} #${token_id}`}
            style={styles.image}
            onError={(e) => {
              e.target.style.display = 'none';
            }}
          />
        </div>
      )}
      
      <div style={styles.content}>
        <h4 style={styles.title}>{collection_name}</h4>
        <p style={styles.tokenId}>#{token_id}</p>
        
        <div style={styles.priceSection}>
          <div>
            <div style={styles.price}>{price_tCRO} tCRO</div>
            {price_usd && (
              <div style={styles.priceUsd}>≈ ${price_usd.toLocaleString()}</div>
            )}
          </div>
          
          {available && onBuy && (
            <button 
              style={styles.buyButton}
              onClick={() => onBuy(nft)}
            >
              Buy this? 🛒
            </button>
          )}
          
          {!available && (
            <div style={styles.unavailable}>Not Available</div>
          )}
        </div>
      </div>
    </div>
  );
}

const styles = {
  card: {
    background: 'rgba(0, 0, 0, 0.3)',
    borderRadius: '12px',
    border: '1px solid rgba(0, 212, 170, 0.2)',
    overflow: 'hidden',
    marginBottom: '16px',
    transition: 'all 0.3s ease',
  },
  imageContainer: {
    width: '100%',
    height: '200px',
    overflow: 'hidden',
    background: 'rgba(0, 0, 0, 0.5)',
  },
  image: {
    width: '100%',
    height: '100%',
    objectFit: 'cover',
  },
  content: {
    padding: '16px',
  },
  title: {
    margin: '0 0 4px 0',
    fontSize: '16px',
    color: '#00D4AA',
  },
  tokenId: {
    margin: '0 0 12px 0',
    fontSize: '14px',
    color: '#888',
  },
  priceSection: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  price: {
    fontSize: '18px',
    fontWeight: '600',
    color: '#fff',
  },
  priceUsd: {
    fontSize: '12px',
    color: '#888',
    marginTop: '4px',
  },
  buyButton: {
    padding: '8px 16px',
    background: 'linear-gradient(135deg, #00D4AA 0%, #00A8E8 100%)',
    border: 'none',
    borderRadius: '8px',
    color: '#fff',
    fontSize: '14px',
    fontWeight: '600',
    cursor: 'pointer',
  },
  unavailable: {
    padding: '8px 16px',
    background: 'rgba(255, 107, 107, 0.2)',
    border: '1px solid rgba(255, 107, 107, 0.3)',
    borderRadius: '8px',
    color: '#ff6b6b',
    fontSize: '14px',
  },
};
