"""
OpenSea API v2 Client - Free Public API Integration
Fetches NFT collection data without API key (rate limited: 2 req/sec)
"""

import aiohttp
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import os


class OpenSeaClient:
    """OpenSea v2 API Client for fetching NFT data"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.base_url = "https://api.opensea.io/api/v2"
        self.api_key = api_key or os.getenv("OPENSEA_API_KEY", "")
        self.use_public_api = os.getenv("OPENSEA_USE_PUBLIC_API", "true").lower() == "true"
        
        # Rate limiting (2 req/sec for public API)
        self.rate_limit_delay = 0.5  # 500ms between requests
        self.last_request_time = 0
        
    async def _rate_limit(self):
        """Enforce rate limiting"""
        current_time = asyncio.get_event_loop().time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.rate_limit_delay:
            await asyncio.sleep(self.rate_limit_delay - time_since_last_request)
        
        self.last_request_time = asyncio.get_event_loop().time()
    
    async def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make HTTP request to OpenSea API"""
        await self._rate_limit()
        
        url = f"{self.base_url}{endpoint}"
        headers = {}
        
        if self.api_key and not self.use_public_api:
            headers["X-API-KEY"] = self.api_key
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params, timeout=10) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 429:
                        # Rate limited - wait and retry once
                        await asyncio.sleep(2)
                        async with session.get(url, headers=headers, params=params, timeout=10) as retry_response:
                            if retry_response.status == 200:
                                return await retry_response.json()
                    
                    print(f"OpenSea API error: {response.status} - {await response.text()}")
                    return None
                    
        except Exception as e:
            print(f"OpenSea request failed: {e}")
            return None
    
    async def get_collection_nfts(self, collection_slug: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Fetch NFTs from a collection
        
        Args:
            collection_slug: Collection identifier (e.g., "lazy-ape-yacht-club")
            limit: Maximum number of NFTs to return
            
        Returns:
            List of NFT data dictionaries
        """
        endpoint = f"/collection/{collection_slug}/nfts"
        params = {"limit": min(limit, 50)}  # OpenSea max is 50
        
        data = await self._make_request(endpoint, params)
        
        if not data or "nfts" not in data:
            return []
        
        nfts = []
        for nft in data["nfts"][:limit]:
            nft_data = {
                "name": nft.get("name", "Unnamed"),
                "token_id": nft.get("identifier"),
                "image": nft.get("image_url") or nft.get("display_image_url"),
                "collection": collection_slug,
                "permalink": f"https://opensea.io/assets/ethereum/{nft.get('contract')}/{nft.get('identifier')}",
            }
            
            # Add price if available
            if "current_price" in nft and nft["current_price"]:
                nft_data["price"] = float(nft["current_price"]) / 1e18  # Convert wei to ETH
                nft_data["price_eth"] = nft_data["price"]
                nft_data["price_usd"] = nft_data["price"] * 2000  # Rough ETH estimate
            
            nfts.append(nft_data)
        
        return nfts
    
    async def get_collection_stats(self, collection_slug: str) -> Optional[Dict[str, Any]]:
        """
        Get collection statistics (floor price, volume, etc.)
        
        Args:
            collection_slug: Collection identifier
            
        Returns:
            Dictionary with stats or None if not found
        """
        endpoint = f"/collections/{collection_slug}/stats"
        
        data = await self._make_request(endpoint)
        
        if not data or "total" not in data:
            return None
        
        stats = data["total"]
        return {
            "floor_price": float(stats.get("floor_price", 0)),
            "floor_price_symbol": stats.get("floor_price_symbol", "ETH"),
            "volume_24h": float(stats.get("one_day_volume", 0)),
            "volume_7d": float(stats.get("seven_day_volume", 0)),
            "volume_30d": float(stats.get("thirty_day_volume", 0)),
            "owners": stats.get("num_owners", 0),
            "total_supply": stats.get("total_supply", 0),
            "average_price": float(stats.get("average_price", 0)),
        }
    
    async def search_collections(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Search for NFT collections by name/keyword
        
        Note: OpenSea v2 public API doesn't have direct search endpoint.
        This uses a workaround with known popular collections.
        
        Args:
            query: Search query
            limit: Max results
            
        Returns:
            List of matching collections
        """
        # Hardcoded popular collections for testnet demo
        # In production, you'd query a database or use OpenSea's search API
        popular_collections = {
            "lazy ape": "lazy-ape-yacht-club",
            "bored ape": "boredapeyachtclub",
            "bayc": "boredapeyachtclub",
            "mutant": "mutant-ape-yacht-club",
            "mayc": "mutant-ape-yacht-club",
            "azuki": "azuki",
            "doodles": "doodles-official",
            "moonbirds": "proof-moonbirds",
            "cryptopunks": "cryptopunks",
            "cool cats": "cool-cats-nft",
        }
        
        query_lower = query.lower()
        results = []
        
        for keyword, slug in popular_collections.items():
            if keyword in query_lower:
                # Get collection stats
                stats = await self.get_collection_stats(slug)
                if stats:
                    results.append({
                        "slug": slug,
                        "name": keyword.title(),
                        "floor_price": stats["floor_price"],
                        "floor_price_symbol": stats["floor_price_symbol"],
                        "owners": stats["owners"],
                        "total_supply": stats["total_supply"],
                    })
                
                if len(results) >= limit:
                    break
        
        return results


# Singleton instance
_opensea_client = None


def get_opensea_client() -> OpenSeaClient:
    """Get or create OpenSea client singleton"""
    global _opensea_client
    if _opensea_client is None:
        _opensea_client = OpenSeaClient()
    return _opensea_client


# Demo/test function
async def demo_opensea():
    """Demo OpenSea API integration"""
    client = get_opensea_client()
    
    print("🌊 OpenSea API v2 Demo\n")
    
    # Search collections
    print("1️⃣ Searching for 'lazy ape' collections...")
    collections = await client.search_collections("lazy ape", limit=3)
    for col in collections:
        print(f"   • {col['name']}: Floor {col['floor_price']} {col['floor_price_symbol']}")
    
    # Get stats
    print("\n2️⃣ Getting Bored Ape stats...")
    stats = await client.get_collection_stats("boredapeyachtclub")
    if stats:
        print(f"   Floor: {stats['floor_price']} ETH")
        print(f"   Owners: {stats['owners']:,}")
        print(f"   Volume (24h): {stats['volume_24h']:.2f} ETH")
    
    # Get NFTs
    print("\n3️⃣ Fetching Lazy Ape NFTs...")
    nfts = await client.get_collection_nfts("lazy-ape-yacht-club", limit=5)
    for nft in nfts:
        price_str = f"{nft['price_eth']:.2f} ETH" if "price_eth" in nft else "Not listed"
        print(f"   • {nft['name']}: {price_str}")


if __name__ == "__main__":
    asyncio.run(demo_opensea())
