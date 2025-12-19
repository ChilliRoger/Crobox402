"""
OpenSea MCP Client for NFT Data
Uses OpenSea API v2 for real-time NFT collection and asset data
"""

import httpx
from typing import List, Dict, Optional
from loguru import logger
import os
from dotenv import load_dotenv

load_dotenv()


class OpenSeaMCPClient:
    """
    Client for OpenSea API v2
    Provides access to NFT collections, floor prices, and asset metadata
    """
    
    def __init__(self):
        """Initialize OpenSea client with API key"""
        self.api_key = os.getenv('OPENSEA_API_KEY')
        self.use_public_api = os.getenv('OPENSEA_USE_PUBLIC_API', 'false').lower() == 'true'
        
        # OpenSea API v2 base URL
        self.base_url = "https://api.opensea.io/api/v2"
        
        # Setup headers
        self.headers = {
            "Accept": "application/json",
        }
        
        # Add API key if available
        if self.api_key:
            self.headers["X-API-KEY"] = self.api_key
            logger.success(f"✅ OpenSea client initialized with API key")
        else:
            logger.warning("⚠️ OpenSea API key not found - using public API (rate limited)")
        
        self.client = httpx.AsyncClient(headers=self.headers, timeout=30.0)
    
    async def search_collections(
        self,
        query: Optional[str] = None,
        chain: str = "ethereum",
        limit: int = 10
    ) -> List[Dict]:
        """
        Search NFT collections
        
        Args:
            query: Search term (collection name)
            chain: Blockchain (ethereum, polygon, cronos, etc.)
            limit: Max results
        
        Returns:
            List of collection data
        """
        try:
            url = f"{self.base_url}/collections"
            
            params = {
                "limit": limit,
                "chain": chain
            }
            
            if query:
                params["q"] = query
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            collections = data.get("collections", [])
            
            logger.info(f"🔍 Found {len(collections)} collections for '{query}'")
            return collections
        
        except Exception as e:
            logger.error(f"❌ OpenSea collection search error: {e}")
            return []
    
    async def get_collection(self, collection_slug: str) -> Optional[Dict]:
        """
        Get detailed collection information
        
        Args:
            collection_slug: Collection identifier (e.g., "boredapeyachtclub")
        
        Returns:
            Collection details with floor price, volume, etc.
        """
        try:
            url = f"{self.base_url}/collections/{collection_slug}"
            
            response = await self.client.get(url)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract key information
            collection = {
                "slug": collection_slug,
                "name": data.get("name"),
                "description": data.get("description"),
                "image_url": data.get("image_url"),
                "banner_image_url": data.get("banner_image_url"),
                "owner": data.get("owner"),
                "safelist_status": data.get("safelist_status"),
                "category": data.get("category"),
                "is_disabled": data.get("is_disabled", False),
                "is_nsfw": data.get("is_nsfw", False),
                "trait_offers_enabled": data.get("trait_offers_enabled", False),
                "collection_offers_enabled": data.get("collection_offers_enabled", False),
                "opensea_url": data.get("opensea_url"),
                "project_url": data.get("project_url"),
                "wiki_url": data.get("wiki_url"),
                "discord_url": data.get("discord_url"),
                "telegram_url": data.get("telegram_url"),
                "twitter_username": data.get("twitter_username"),
                "instagram_username": data.get("instagram_username"),
                "contracts": data.get("contracts", []),
                "total_supply": data.get("total_supply"),
                "created_date": data.get("created_date"),
            }
            
            logger.success(f"✅ Retrieved collection: {collection['name']}")
            return collection
        
        except Exception as e:
            logger.error(f"❌ OpenSea get collection error for '{collection_slug}': {e}")
            return None
    
    async def get_collection_stats(self, collection_slug: str) -> Optional[Dict]:
        """
        Get collection statistics (floor price, volume, etc.)
        
        Args:
            collection_slug: Collection identifier
        
        Returns:
            Stats including floor price, total volume, etc.
        """
        try:
            url = f"{self.base_url}/collections/{collection_slug}/stats"
            
            response = await self.client.get(url)
            response.raise_for_status()
            
            data = response.json()
            stats = data.get("total", {})
            
            # Format stats
            formatted_stats = {
                "collection": collection_slug,
                "floor_price": stats.get("floor_price"),
                "floor_price_symbol": stats.get("floor_price_symbol", "ETH"),
                "total_volume": stats.get("volume"),
                "total_sales": stats.get("sales"),
                "total_supply": stats.get("total_supply"),
                "num_owners": stats.get("num_owners"),
                "average_price": stats.get("average_price"),
                "market_cap": stats.get("market_cap"),
                "volume_change": stats.get("volume_change"),
            }
            
            logger.info(
                f"📊 {collection_slug}: "
                f"Floor {formatted_stats['floor_price']} {formatted_stats['floor_price_symbol']}, "
                f"{formatted_stats['num_owners']} owners"
            )
            
            return formatted_stats
        
        except Exception as e:
            logger.error(f"❌ OpenSea get stats error for '{collection_slug}': {e}")
            return None
    
    async def get_nft(
        self,
        chain: str,
        contract_address: str,
        token_id: str
    ) -> Optional[Dict]:
        """
        Get individual NFT details
        
        Args:
            chain: Blockchain (ethereum, polygon, etc.)
            contract_address: NFT contract address
            token_id: Token ID
        
        Returns:
            NFT metadata and current listing
        """
        try:
            url = f"{self.base_url}/chain/{chain}/contract/{contract_address}/nfts/{token_id}"
            
            response = await self.client.get(url)
            response.raise_for_status()
            
            data = response.json()
            nft = data.get("nft", {})
            
            # Extract key information
            formatted_nft = {
                "identifier": nft.get("identifier"),
                "collection": nft.get("collection"),
                "contract": nft.get("contract"),
                "token_standard": nft.get("token_standard"),
                "name": nft.get("name"),
                "description": nft.get("description"),
                "image_url": nft.get("image_url"),
                "metadata_url": nft.get("metadata_url"),
                "opensea_url": nft.get("opensea_url"),
                "updated_at": nft.get("updated_at"),
                "is_disabled": nft.get("is_disabled", False),
                "is_nsfw": nft.get("is_nsfw", False),
                "traits": nft.get("traits", []),
                "owners": nft.get("owners", []),
                "rarity": nft.get("rarity"),
            }
            
            logger.success(f"✅ Retrieved NFT: {formatted_nft['name']}")
            return formatted_nft
        
        except Exception as e:
            logger.error(f"❌ OpenSea get NFT error: {e}")
            return None
    
    async def search_nfts(
        self,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search NFTs with filters
        
        Args:
            filters: Dict with search criteria
                - collection_slug: Filter by collection
                - price_min: Min price in ETH
                - price_max: Max price in ETH
                - traits: Trait filters
                - limit: Max results (default 10)
        
        Returns:
            List of matching NFTs
        """
        if not filters:
            filters = {}
        
        collection_slug = filters.get("collection_slug")
        limit = filters.get("limit", 10)
        
        if not collection_slug:
            # If no collection specified, search popular collections
            logger.warning("⚠️ No collection specified, searching popular collections")
            collections = await self.search_collections(limit=5)
            return collections
        
        # Get collection info with stats
        collection = await self.get_collection(collection_slug)
        stats = await self.get_collection_stats(collection_slug)
        
        if not collection or not stats:
            return []
        
        # Combine collection and stats
        result = {
            **collection,
            "stats": stats
        }
        
        return [result]
    
    async def get_popular_collections(self, limit: int = 10) -> List[Dict]:
        """Get popular NFT collections with stats"""
        try:
            # Popular collection slugs (updated list)
            popular_slugs = [
                "boredapeyachtclub",
                "mutant-ape-yacht-club",
                "azuki",
                "doodles-official",
                "clonex",
                "proof-moonbirds",
                "pudgypenguins",
                "cryptopunks",
                "artblocks",
                "chromie-squiggle-by-snowfro",
            ]
            
            results = []
            
            for slug in popular_slugs[:limit]:
                collection = await self.get_collection(slug)
                stats = await self.get_collection_stats(slug)
                
                if collection and stats:
                    results.append({
                        **collection,
                        "stats": stats
                    })
            
            logger.info(f"📊 Retrieved {len(results)} popular collections")
            return results
        
        except Exception as e:
            logger.error(f"❌ Error getting popular collections: {e}")
            return []
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


# Example usage
async def main():
    """Test OpenSea MCP client"""
    logger.info("🧪 Testing OpenSea MCP Client")
    logger.info("=" * 60)
    
    client = OpenSeaMCPClient()
    
    # Test 1: Get popular collections
    logger.info("\n📊 Getting popular NFT collections...")
    popular = await client.get_popular_collections(limit=3)
    for collection in popular:
        stats = collection.get("stats", {})
        logger.info(
            f"   • {collection['name']}: "
            f"Floor {stats.get('floor_price', 'N/A')} ETH, "
            f"{stats.get('num_owners', 'N/A')} owners"
        )
    
    # Test 2: Search collections
    logger.info("\n🔍 Searching collections...")
    collections = await client.search_collections(query="bored ape", limit=2)
    for collection in collections:
        logger.info(f"   • {collection.get('name', 'Unknown')}")
    
    # Test 3: Get specific collection
    logger.info("\n📖 Getting collection details...")
    bayc = await client.get_collection("boredapeyachtclub")
    if bayc:
        logger.success(f"✅ {bayc['name']}: {bayc.get('description', '')[:100]}...")
    
    # Test 4: Get collection stats
    logger.info("\n📊 Getting collection stats...")
    bayc_stats = await client.get_collection_stats("boredapeyachtclub")
    if bayc_stats:
        logger.success(
            f"✅ Floor: {bayc_stats['floor_price']} {bayc_stats['floor_price_symbol']}, "
            f"Volume: {bayc_stats['total_volume']}"
        )
    
    await client.close()
    
    logger.success("=" * 60)
    logger.success("✅ OpenSea MCP Client test complete!")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
