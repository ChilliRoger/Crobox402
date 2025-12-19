"""
Market Data Agent - Fetches NFT/RWA/Crypto market data
FULLY DYNAMIC - Uses Crypto.com MCP, OpenSea API, and RWA Registry Contract
NO MOCKS - 100% Real Data Only
"""

import asyncio
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from loguru import logger
import sys
from pathlib import Path

# Add parent directory for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import real data clients
from agents.data_layer import DataVirtualizationLayer, UnifiedAsset
from agents.opensea_mcp_client import OpenSeaMCPClient
from agents.rwa_mcp_client import RWAMCPClient


@dataclass
class MarketAsset:
    """Represents a market asset (NFT, RWA, or crypto token)"""
    id: str
    name: str
    asset_type: str  # nft, rwa, crypto
    collection: Optional[str]
    price: float
    currency: str
    chain: str
    available: bool
    metadata: Dict
    last_updated: str


class MarketDataAgent:
    """
    Fetches market data for NFTs, RWAs, and crypto assets
    
    Data Sources:
    - Crypto: Crypto.com MCP Server (via Data Virtualization Layer)
    - NFTs: OpenSea API v2
    - RWAs: RWA Registry Contract + Chainlink Price Feeds
    
    100% DYNAMIC - NO MOCKS
    """
    
    def __init__(self):
        """Initialize Market Data Agent with real data sources"""
        
        # Initialize data clients
        self.data_layer = DataVirtualizationLayer()  # Crypto.com MCP
        self.opensea_client = None  # Lazy init (async)
        self.rwa_client = None      # Lazy init (async)
        
        logger.success("✅ MarketDataAgent initialized - 100% DYNAMIC MODE")
        logger.info("   - Crypto: Crypto.com MCP")
        logger.info("   - NFTs: OpenSea API v2")
        logger.info("   - RWAs: RWA Registry Contract + Chainlink")
    
    async def _ensure_clients_initialized(self):
        """Ensure async clients are initialized"""
        if not self.opensea_client:
            self.opensea_client = OpenSeaMCPClient()
        if not self.rwa_client:
            self.rwa_client = RWAMCPClient()
    
    async def search_async(
        self,
        asset_type: str,
        filters: Dict = None
    ) -> List[MarketAsset]:
        """
        Search for assets based on type and filters (100% DYNAMIC)
        
        Args:
            asset_type: Type of asset ("nft", "rwa", "crypto", "token")
            filters: Dict with search criteria:
                - For crypto: query (symbol), max_price, min_price
                - For NFT: collection_slug, price_min, price_max
                - For RWA: min_price, max_price, location
            
        Returns:
            List of MarketAsset objects with real data
        """
        filters = filters or {}
        logger.info(f"🔍 Searching for {asset_type} with filters: {filters}")
        
        await self._ensure_clients_initialized()
        
        try:
            if asset_type in ["crypto", "token"]:
                return await self._search_crypto(filters)
            
            elif asset_type == "nft":
                return await self._search_nfts(filters)
            
            elif asset_type == "rwa":
                return await self._search_rwas(filters)
            
            else:
                logger.warning(f"⚠️ Unknown asset type: {asset_type}")
                return []
        
        except Exception as e:
            logger.error(f"❌ Error searching {asset_type}: {e}")
            raise  # No fallback to mocks - raise error instead
    
    async def _search_crypto(self, filters: Dict) -> List[MarketAsset]:
        """Search crypto assets via Crypto.com MCP"""
        query = filters.get("query", "CRO")
        
        # Get unified assets from data layer
        unified_assets = await self.data_layer.search_assets(
            query=query,
            asset_type="crypto",
            filters=filters
        )
        
        # Convert to MarketAsset
        market_assets = []
        for ua in unified_assets:
            market_asset = MarketAsset(
                id=f"crypto_{ua.symbol}",
                name=ua.name,
                asset_type="crypto",
                collection=None,
                price=ua.price,
                currency="USD",
                chain=ua.chain,
                available=True,
                metadata={
                    "symbol": ua.symbol,
                    "volume_24h": ua.metadata.get("volume_24h", 0),
                    "market_cap": ua.metadata.get("market_cap", 0),
                    "change_24h": ua.metadata.get("change_24h", 0),
                    "source": ua.source
                },
                last_updated=ua.last_updated
            )
            market_assets.append(market_asset)
        
        logger.success(f"✅ Found {len(market_assets)} crypto assets from Crypto.com MCP")
        return market_assets[:10]
    
    async def _search_nfts(self, filters: Dict) -> List[MarketAsset]:
        """Search NFTs via OpenSea API"""
        collection_slug = filters.get("collection_slug")
        limit = filters.get("limit", 10)
        
        if collection_slug:
            # Get specific collection
            nft_data = await self.opensea_client.search_nfts(filters)
        else:
            # Get popular collections
            nft_data = await self.opensea_client.get_popular_collections(limit=limit)
        
        # Convert to MarketAsset
        market_assets = []
        for nft in nft_data:
            stats = nft.get("stats", {})
            floor_price = stats.get("floor_price", 0)
            
            market_asset = MarketAsset(
                id=f"nft_{nft.get('slug', 'unknown')}",
                name=nft.get("name", "Unknown NFT"),
                asset_type="nft",
                collection=nft.get("slug"),
                price=float(floor_price) if floor_price else 0.0,
                currency=stats.get("floor_price_symbol", "ETH"),
                chain="ethereum",  # OpenSea default
                available=True,
                metadata={
                    "description": nft.get("description", ""),
                    "image_url": nft.get("image_url", ""),
                    "total_supply": stats.get("total_supply"),
                    "num_owners": stats.get("num_owners"),
                    "total_volume": stats.get("total_volume"),
                    "opensea_url": nft.get("opensea_url", ""),
                    "source": "opensea"
                },
                last_updated=datetime.utcnow().isoformat()
            )
            market_assets.append(market_asset)
        
        logger.success(f"✅ Found {len(market_assets)} NFTs from OpenSea API")
        return market_assets
    
    async def _search_rwas(self, filters: Dict) -> List[MarketAsset]:
        """Search RWAs via RWA Registry Contract"""
        asset_type = filters.get("asset_type")  # REAL_ESTATE, GOLD, OIL, etc.
        min_price = filters.get("min_price")
        max_price = filters.get("max_price")
        location = filters.get("location")
        
        # Search RWA registry
        rwas = await self.rwa_client.search_rwas(
            asset_type=asset_type,
            min_price=min_price,
            max_price=max_price,
            location=location
        )
        
        # Convert to MarketAsset
        market_assets = []
        for rwa in rwas:
            # Use live valuation if available
            price = rwa.get("liveValuation", rwa["valuation"])
            
            market_asset = MarketAsset(
                id=f"rwa_{rwa['tokenId']}",
                name=rwa["name"],
                asset_type="rwa",
                collection=rwa["assetType"],
                price=float(price),
                currency="USD",
                chain="cronos",
                available=rwa["isActive"],
                metadata={
                    "rwa_type": rwa["assetType"],
                    "location": rwa["location"],
                    "tokenized_amount": rwa["tokenizedAmount"],
                    "document_hash": rwa["documentHash"],
                    "owner": rwa["owner"],
                    "created_at": rwa["createdAt"],
                    "updated_at": rwa["updatedAt"],
                    "valuation_source": rwa.get("valuationSource", "stored"),
                    "source": "rwa_registry"
                },
                last_updated=datetime.utcnow().isoformat()
            )
            market_assets.append(market_asset)
        
        logger.success(f"✅ Found {len(market_assets)} RWAs from RWA Registry")
        return market_assets
    
    async def get_trending_async(
        self,
        asset_type: str = "crypto",
        chain: str = "cronos",
        limit: int = 5
    ) -> List[MarketAsset]:
        """
        Get trending assets (100% DYNAMIC)
        
        Args:
            asset_type: Type of asset ("crypto", "nft", "rwa")
            chain: Blockchain network
            limit: Max results
        
        Returns:
            List of trending assets with real data
        """
        logger.info(f"📈 Fetching trending {asset_type} on {chain}")
        
        await self._ensure_clients_initialized()
        
        try:
            if asset_type == "crypto":
                # Get market snapshot with popular symbols
                snapshot = await self.data_layer.get_market_snapshot(
                    symbols=["CRO", "BTC", "ETH", "USDC", "DOGE"]
                )
                
                # Convert UnifiedAssets to MarketAssets
                trending = []
                for unified_asset in snapshot.assets:
                    market_asset = MarketAsset(
                        id=f"crypto_{unified_asset.symbol}",
                        name=unified_asset.name,
                        asset_type="crypto",
                        collection=None,
                        price=unified_asset.price,
                        currency="USD",
                        chain=chain,
                        available=True,
                        metadata={
                            "symbol": unified_asset.symbol,
                            "volume_24h": unified_asset.volume_24h or 0,
                            "change_24h": unified_asset.change_24h_percent or 0,
                            "source": unified_asset.source
                        },
                        last_updated=unified_asset.last_updated
                    )
                    trending.append(market_asset)
                
                logger.success(f"✅ Got {len(trending)} trending crypto assets")
                return trending[:limit]
            
            elif asset_type == "nft":
                # Get popular NFT collections
                popular = await self.opensea_client.get_popular_collections(limit=limit)
                return await self._search_nfts({"limit": limit})
            
            elif asset_type == "rwa":
                # Get all RWAs sorted by value
                all_rwas = await self.rwa_client.get_all_rwas()
                # Sort by valuation (use live if available)
                sorted_rwas = sorted(
                    all_rwas,
                    key=lambda x: x.get("liveValuation", x["valuation"]),
                    reverse=True
                )
                
                # Convert top N to MarketAsset
                return await self._search_rwas({})
            
        except Exception as e:
            logger.error(f"❌ Error fetching trending {asset_type}: {e}")
            raise
    
    async def get_asset_details_async(self, asset_id: str, asset_type: str) -> Optional[MarketAsset]:
        """
        Get detailed information about a specific asset
        
        Args:
            asset_id: Asset identifier
            asset_type: Type of asset ("crypto", "nft", "rwa")
        
        Returns:
            MarketAsset with full details
        """
        logger.info(f"🔎 Getting details for {asset_type} asset: {asset_id}")
        
        await self._ensure_clients_initialized()
        
        try:
            if asset_type == "crypto":
                symbol = asset_id.replace("crypto_", "")
                result = await self.data_layer.get_asset_by_symbol(symbol)
                
                if result:
                    return MarketAsset(
                        id=asset_id,
                        name=result.name,
                        asset_type="crypto",
                        collection=None,
                        price=result.price,
                        currency="USD",
                        chain=result.chain,
                        available=True,
                        metadata=result.metadata,
                        last_updated=result.last_updated
                    )
            
            elif asset_type == "nft":
                collection_slug = asset_id.replace("nft_", "")
                collection = await self.opensea_client.get_collection(collection_slug)
                stats = await self.opensea_client.get_collection_stats(collection_slug)
                
                if collection and stats:
                    return MarketAsset(
                        id=asset_id,
                        name=collection["name"],
                        asset_type="nft",
                        collection=collection_slug,
                        price=float(stats["floor_price"]) if stats["floor_price"] else 0.0,
                        currency=stats["floor_price_symbol"],
                        chain="ethereum",
                        available=not collection["is_disabled"],
                        metadata={**collection, "stats": stats, "source": "opensea"},
                        last_updated=datetime.utcnow().isoformat()
                    )
            
            elif asset_type == "rwa":
                token_id = int(asset_id.replace("rwa_", ""))
                rwa = await self.rwa_client.get_rwa(token_id)
                
                if rwa:
                    price = rwa.get("liveValuation", rwa["valuation"])
                    return MarketAsset(
                        id=asset_id,
                        name=rwa["name"],
                        asset_type="rwa",
                        collection=rwa["assetType"],
                        price=float(price),
                        currency="USD",
                        chain="cronos",
                        available=rwa["isActive"],
                        metadata={**rwa, "source": "rwa_registry"},
                        last_updated=datetime.utcnow().isoformat()
                    )
        
        except Exception as e:
            logger.error(f"❌ Error getting asset details: {e}")
            return None
    
    # Legacy sync methods (for backward compatibility)
    def search(self, asset_type: str, filters: Dict = None) -> List[MarketAsset]:
        """Synchronous wrapper - NOT RECOMMENDED, use search_async instead"""
        logger.warning("⚠️ Using deprecated sync search() - use search_async() instead")
        return asyncio.run(self.search_async(asset_type, filters))
    
    def get_trending(self, asset_type: str = "crypto", chain: str = "cronos") -> List[MarketAsset]:
        """Synchronous wrapper - NOT RECOMMENDED, use get_trending_async() instead"""
        logger.warning("⚠️ Using deprecated sync get_trending() - use get_trending_async() instead")
        return asyncio.run(self.get_trending_async(asset_type, chain))


# Example usage / test
async def main():
    """Test Market Data Agent with all data sources"""
    logger.info("=" * 60)
    logger.info("🧪 Testing Market Data Agent (100% DYNAMIC)")
    logger.info("=" * 60)
    
    agent = MarketDataAgent()
    
    # Test 1: Search crypto
    logger.info("\n1️⃣ Searching crypto assets...")
    crypto_assets = await agent.search_async("crypto", {"query": "CRO"})
    for asset in crypto_assets[:3]:
        logger.info(f"   • {asset.name}: ${asset.price:.6f} ({asset.metadata['source']})")
    
    # Test 2: Search NFTs
    logger.info("\n2️⃣ Searching NFT collections...")
    nft_assets = await agent.search_async("nft", {"limit": 3})
    for asset in nft_assets:
        logger.info(
            f"   • {asset.name}: {asset.price} {asset.currency} "
            f"({asset.metadata.get('num_owners', 0)} owners)"
        )
    
    # Test 3: Search RWAs
    logger.info("\n3️⃣ Searching RWA assets...")
    rwa_assets = await agent.search_async("rwa", {})
    for asset in rwa_assets:
        logger.info(
            f"   • {asset.name}: ${asset.price:,.2f} "
            f"({asset.metadata['rwa_type']}) - {asset.metadata['location'][:50]}"
        )
    
    # Test 4: Get trending
    logger.info("\n4️⃣ Getting trending crypto...")
    trending = await agent.get_trending_async("crypto", limit=3)
    for asset in trending:
        change = asset.metadata.get('change_24h', 0)
        logger.info(f"   • {asset.name}: ${asset.price:.6f} ({change:+.2f}%)")
    
    logger.info("\n" + "=" * 60)
    logger.success("✅ Market Data Agent Test Complete - ALL DYNAMIC!")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
