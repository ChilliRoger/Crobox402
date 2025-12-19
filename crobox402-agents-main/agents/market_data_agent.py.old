"""
Market Data Agent - Fetches NFT/RWA market data
NOW INTEGRATED with Crypto.com MCP Server for real-time data (Step 6)
Uses Data Virtualization Layer for unified access to multiple data sources
"""

import random
import asyncio
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from loguru import logger

# Import data virtualization layer
from data_layer import DataVirtualizationLayer, UnifiedAsset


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
    NOW USES: Crypto.com MCP Server via Data Virtualization Layer
    """
    
    def __init__(self, use_real_data: bool = True):
        """
        Initialize Market Data Agent
        
        Args:
            use_real_data: If True, uses Crypto.com MCP; if False, uses mock data
        """
        self.use_real_data = use_real_data
        self.data_layer = DataVirtualizationLayer() if use_real_data else None
        
        # Mock collections for fallback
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
        
        mode = "LIVE DATA (Crypto.com MCP)" if use_real_data else "MOCK DATA"
        logger.info(f"MarketDataAgent initialized with {mode}")
    
    async def search_async(self, asset_type: str, filters: Dict = None) -> List[MarketAsset]:
        """
        Search for assets based on type and filters (ASYNC - Real MCP Data)
        
        Args:
            asset_type: Type of asset (nft, rwa, token, crypto)
            filters: Dict with max_price, min_price, chain, collection, etc.
            
        Returns:
            List of MarketAsset objects matching criteria
        """
        filters = filters or {}
        logger.info(f"Searching for {asset_type} with filters: {filters}")
        
        if not self.use_real_data or not self.data_layer:
            # Fallback to mock data
            return self._search_mock(asset_type, filters)
        
        # Use Data Virtualization Layer for real data
        try:
            # For crypto assets, search Crypto.com MCP
            if asset_type in ["crypto", "token"]:
                query = filters.get("query", "CRO")  # Default to CRO
                unified_assets = await self.data_layer.search_assets(
                    query=query,
                    asset_type="crypto",
                    filters=filters
                )
                
                # Convert UnifiedAsset to MarketAsset
                market_assets = []
                for ua in unified_assets:
                    market_asset = self._unified_to_market_asset(ua)
                    market_assets.append(market_asset)
                
                logger.info(f"✅ Found {len(market_assets)} real crypto assets from MCP")
                return market_assets[:10]
            else:
                # For NFT/RWA, fallback to mock for now (can extend later)
                logger.info(f"NFT/RWA search not yet implemented, using mock data")
                return self._search_mock(asset_type, filters)
                
        except Exception as e:
            logger.error(f"Error searching with MCP: {e}, falling back to mock data")
            return self._search_mock(asset_type, filters)
    
    async def get_trending_async(self, asset_type: str = "crypto", chain: str = "cronos") -> List[MarketAsset]:
        """Get trending assets (ASYNC - Real MCP Data)"""
        logger.info(f"Fetching trending {asset_type} on {chain}")
        
        if not self.use_real_data or not self.data_layer:
            assets = self.search(asset_type, {'chain': chain, 'trending': True})
            return assets[:5]
        
        try:
            # Get market snapshot with popular symbols
            snapshot = await self.data_layer.get_market_snapshot(
                symbols=["CRO_USD", "BTC_USD", "ETH_USD", "MATIC_USD", "BNB_USD"]
            )
            
            # Convert to MarketAsset and sort by volume
            market_assets = []
            for ua in snapshot.assets:
                market_asset = self._unified_to_market_asset(ua)
                market_assets.append(market_asset)
            
            # Sort by 24h change (trending = biggest movers)
            market_assets.sort(
                key=lambda x: abs(float(x.metadata.get('change_24h_percent', 0))),
                reverse=True
            )
            
            logger.info(f"✅ Found {len(market_assets)} trending assets from MCP")
            return market_assets[:5]
            
        except Exception as e:
            logger.error(f"Error getting trending from MCP: {e}")
            assets = self.search(asset_type, {'chain': chain, 'trending': True})
            return assets[:5]
    
    def get_trending(self, asset_type: str = "crypto", chain: str = "cronos") -> List[MarketAsset]:
        """Get trending assets (SYNC wrapper)"""
        if self.use_real_data:
            try:
                loop = asyncio.get_event_loop()
                return loop.run_until_complete(self.get_trending_async(asset_type, chain))
            except Exception as e:
                logger.error(f"Error in async trending: {e}")
        
        assets = self.search(asset_type, {'chain': chain, 'trending': True})
        return assets[:5]
    
    def _unified_to_market_asset(self, unified: UnifiedAsset) -> MarketAsset:
        """Convert UnifiedAsset from data layer to MarketAsset"""
        return MarketAsset(
            id=unified.id,
            name=unified.name,
            asset_type=unified.asset_type,
            collection=unified.collection,
            price=unified.price,
            currency=unified.currency,
            chain=unified.chain,
            available=unified.available,
            metadata={
                "source": unified.source,
                "volume_24h": unified.volume_24h,
                "high_24h": unified.high_24h,
                "low_24h": unified.low_24h,
                "change_24h_percent": unified.change_24h_percent,
                "symbol": unified.symbol,
                **unified.metadata
            },
            last_updated=unified.last_updated
        )
    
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
