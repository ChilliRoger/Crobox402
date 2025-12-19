"""
Market Data Agent - Fetches NFT/RWA market data
Currently uses mock data to simulate Crypto.com MCP Server integration
Will be replaced with real MCP API calls in Step 6
"""

import random
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from loguru import logger


@dataclass
class MarketAsset:
    """Represents a market asset (NFT, RWA, or token)"""
    id: str
    name: str
    asset_type: str  # nft, rwa, token
    collection: Optional[str]
    price: float
    currency: str
    chain: str
    available: bool
    metadata: Dict
    last_updated: str


class MarketDataAgent:
    """
    Fetches market data for NFTs, RWAs, and tokenized assets
    Currently returns mock data simulating Crypto.com MCP Server responses
    """
    
    def __init__(self):
        self.mock_collections = [
            "Bored Ape Yacht Club",
            "CryptoPunks", 
            "Azuki",
            "Tokenized Real Estate NYC",
            "Tokenized Gold Bars",
            "Carbon Credit Tokens",
            "Cronos Punks",
            "Digital Art Masters"
        ]
        logger.info("MarketDataAgent initialized with mock data")
    
    def search(self, asset_type: str, filters: Dict = None) -> List[MarketAsset]:
        """
        Search for assets based on type and filters
        
        Args:
            asset_type: Type of asset (nft, rwa, token)
            filters: Dict with max_price, min_price, chain, collection, etc.
            
        Returns:
            List of MarketAsset objects matching criteria
        """
        filters = filters or {}
        logger.info(f"Searching for {asset_type} with filters: {filters}")
        
        # Generate mock assets
        num_results = random.randint(5, 15)
        assets = []
        
        for i in range(num_results):
            asset = self._generate_mock_asset(asset_type, filters)
            
            # Apply filters
            if self._matches_filters(asset, filters):
                assets.append(asset)
        
        # Sort by price if requested
        if filters.get('sort_by') == 'price_asc':
            assets.sort(key=lambda x: x.price)
        elif filters.get('sort_by') == 'price_desc':
            assets.sort(key=lambda x: x.price, reverse=True)
        
        logger.info(f"Found {len(assets)} matching assets")
        return assets[:10]  # Limit to top 10
    
    def get_asset_details(self, asset_id: str) -> Optional[MarketAsset]:
        """Get detailed information about a specific asset"""
        logger.info(f"Fetching details for asset: {asset_id}")
        
        # Mock implementation
        return self._generate_mock_asset("nft", {})
    
    def get_trending(self, asset_type: str = "nft", chain: str = "cronos") -> List[MarketAsset]:
        """Get trending assets"""
        logger.info(f"Fetching trending {asset_type} on {chain}")
        
        assets = self.search(asset_type, {'chain': chain, 'trending': True})
        return assets[:5]
    
    def _generate_mock_asset(self, asset_type: str, filters: Dict) -> MarketAsset:
        """Generate a mock asset for testing"""
        asset_id = f"{asset_type}_{random.randint(1000, 9999)}"
        
        # Price ranges based on asset type
        price_ranges = {
            'nft': (10, 500),
            'rwa': (50, 10000),
            'token': (0.1, 100)
        }
        
        min_price, max_price = price_ranges.get(asset_type, (10, 500))
        
        # Adjust based on filters
        if filters.get('max_price'):
            max_price = min(max_price, filters['max_price'])
        if filters.get('min_price'):
            min_price = max(min_price, filters['min_price'])
        
        price = round(random.uniform(min_price, max_price), 2)
        
        # Select collection
        collection = filters.get('collection') or random.choice(self.mock_collections)
        
        # Select chain
        chain = filters.get('chain', random.choice(['cronos', 'ethereum', 'polygon']))
        
        # Generate metadata
        metadata = self._generate_metadata(asset_type)
        
        return MarketAsset(
            id=asset_id,
            name=f"{collection} #{random.randint(1, 10000)}",
            asset_type=asset_type,
            collection=collection,
            price=price,
            currency="USD",
            chain=chain,
            available=True,
            metadata=metadata,
            last_updated=datetime.now().isoformat()
        )
    
    def _generate_metadata(self, asset_type: str) -> Dict:
        """Generate mock metadata"""
        if asset_type == "nft":
            return {
                "rarity": random.choice(["common", "rare", "epic", "legendary"]),
                "traits": random.randint(3, 8),
                "creator": f"Artist{random.randint(1, 100)}"
            }
        elif asset_type == "rwa":
            return {
                "location": random.choice(["NYC", "London", "Tokyo", "Dubai"]),
                "asset_class": random.choice(["real_estate", "commodities", "bonds"]),
                "annual_yield": f"{random.uniform(3, 12):.2f}%"
            }
        else:
            return {
                "market_cap": f"${random.randint(1000000, 100000000):,}",
                "24h_volume": f"${random.randint(10000, 1000000):,}"
            }
    
    def _matches_filters(self, asset: MarketAsset, filters: Dict) -> bool:
        """Check if asset matches filter criteria"""
        if filters.get('max_price') and asset.price > filters['max_price']:
            return False
        
        if filters.get('min_price') and asset.price < filters['min_price']:
            return False
        
        if filters.get('chain') and asset.chain != filters['chain']:
            return False
        
        if filters.get('collection') and asset.collection != filters['collection']:
            return False
        
        return True
    
    def format_asset_list(self, assets: List[MarketAsset]) -> str:
        """Format asset list as human-readable string"""
        if not assets:
            return "No assets found."
        
        output = f"\nFound {len(assets)} assets:\n"
        output += "=" * 80 + "\n\n"
        
        for i, asset in enumerate(assets, 1):
            output += f"{i}. {asset.name}\n"
            output += f"   ID: {asset.id}\n"
            output += f"   Price: ${asset.price} {asset.currency}\n"
            output += f"   Chain: {asset.chain.upper()}\n"
            output += f"   Collection: {asset.collection}\n"
            
            if asset.metadata:
                output += f"   Metadata: "
                output += ", ".join([f"{k}={v}" for k, v in asset.metadata.items()])
                output += "\n"
            
            output += "\n"
        
        return output


# Test function
def test_market_data_agent():
    """Test the market data agent with sample queries"""
    agent = MarketDataAgent()
    
    print("\n" + "="*80)
    print("MARKET DATA AGENT - TEST RESULTS")
    print("="*80 + "\n")
    
    # Test 1: Search for cheap NFTs
    print("Test 1: Search for NFTs under $100")
    print("-" * 80)
    results = agent.search("nft", {"max_price": 100, "sort_by": "price_asc"})
    print(agent.format_asset_list(results))
    
    # Test 2: Search for RWAs on Cronos
    print("\nTest 2: Search for RWAs on Cronos")
    print("-" * 80)
    results = agent.search("rwa", {"chain": "cronos"})
    print(agent.format_asset_list(results[:3]))  # Show first 3
    
    # Test 3: Get trending
    print("\nTest 3: Get trending NFTs on Cronos")
    print("-" * 80)
    results = agent.get_trending("nft", "cronos")
    print(agent.format_asset_list(results))


if __name__ == "__main__":
    test_market_data_agent()
