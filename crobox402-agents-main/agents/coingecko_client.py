"""
CoinGecko API Client - Free Public API for RWA/Commodity Prices
Fetches crypto, gold, oil, and other tokenized asset prices
"""

import aiohttp
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import os


class CoinGeckoClient:
    """CoinGecko API Client for crypto and commodity prices"""
    
    def __init__(self):
        self.base_url = "https://api.coingecko.com/api/v3"
        
        # Rate limiting (10-30 req/min for free tier)
        self.rate_limit_delay = 2.0  # 2 seconds between requests
        self.last_request_time = 0
        
        # Common asset mappings
        self.asset_mappings = {
            "gold": "paxos-gold",  # PAXG - Tokenized gold
            "silver": "pax-gold",
            "btc": "bitcoin",
            "eth": "ethereum",
            "cro": "crypto-com-chain",
            "usdc": "usd-coin",
            "usdt": "tether",
            "dai": "dai",
            "link": "chainlink",
            "matic": "matic-network",
        }
    
    async def _rate_limit(self):
        """Enforce rate limiting"""
        current_time = asyncio.get_event_loop().time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.rate_limit_delay:
            await asyncio.sleep(self.rate_limit_delay - time_since_last_request)
        
        self.last_request_time = asyncio.get_event_loop().time()
    
    async def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make HTTP request to CoinGecko API"""
        await self._rate_limit()
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=10) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 429:
                        # Rate limited - wait longer and retry
                        await asyncio.sleep(60)  # Wait 1 minute
                        async with session.get(url, params=params, timeout=10) as retry_response:
                            if retry_response.status == 200:
                                return await retry_response.json()
                    
                    print(f"CoinGecko API error: {response.status} - {await response.text()}")
                    return None
                    
        except Exception as e:
            print(f"CoinGecko request failed: {e}")
            return None
    
    async def get_simple_price(
        self,
        ids: List[str],
        vs_currencies: List[str] = ["usd"],
        include_24h_change: bool = True,
        include_market_cap: bool = False
    ) -> Dict[str, Dict[str, float]]:
        """
        Get simple price data for multiple assets
        
        Args:
            ids: List of CoinGecko coin IDs
            vs_currencies: List of currencies to get prices in
            include_24h_change: Include 24h price change percentage
            include_market_cap: Include market cap data
            
        Returns:
            Dictionary mapping coin ID to price data
        """
        endpoint = "/simple/price"
        params = {
            "ids": ",".join(ids),
            "vs_currencies": ",".join(vs_currencies),
            "include_24hr_change": str(include_24h_change).lower(),
            "include_market_cap": str(include_market_cap).lower(),
        }
        
        data = await self._make_request(endpoint, params)
        return data or {}
    
    async def get_asset_price(self, asset_symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get price for a single asset (crypto or commodity)
        
        Args:
            asset_symbol: Symbol like "cro", "gold", "btc"
            
        Returns:
            Dictionary with price data or None
        """
        # Map symbol to CoinGecko ID
        asset_id = self.asset_mappings.get(asset_symbol.lower())
        
        if not asset_id:
            # Try direct search
            asset_id = asset_symbol.lower()
        
        price_data = await self.get_simple_price(
            ids=[asset_id],
            vs_currencies=["usd"],
            include_24h_change=True,
            include_market_cap=True
        )
        
        if not price_data or asset_id not in price_data:
            return None
        
        data = price_data[asset_id]
        return {
            "asset": asset_symbol.upper(),
            "price": data.get("usd", 0),
            "currency": "USD",
            "change_24h": data.get("usd_24h_change", 0),
            "market_cap": data.get("usd_market_cap"),
            "source": "coingecko",
            "timestamp": datetime.now().isoformat()
        }
    
    async def get_tokenized_gold_price(self) -> Optional[Dict[str, Any]]:
        """Get tokenized gold (PAXG) price"""
        return await self.get_asset_price("gold")
    
    async def get_crypto_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get cryptocurrency price"""
        return await self.get_asset_price(symbol)
    
    async def search_coins(self, query: str) -> List[Dict[str, Any]]:
        """
        Search for coins by name or symbol
        
        Args:
            query: Search query
            
        Returns:
            List of matching coins
        """
        endpoint = "/search"
        params = {"query": query}
        
        data = await self._make_request(endpoint, params)
        
        if not data or "coins" not in data:
            return []
        
        results = []
        for coin in data["coins"][:10]:  # Limit to top 10
            results.append({
                "id": coin.get("id"),
                "name": coin.get("name"),
                "symbol": coin.get("symbol", "").upper(),
                "thumb": coin.get("thumb"),
                "market_cap_rank": coin.get("market_cap_rank"),
            })
        
        return results
    
    async def get_rwa_prices(self) -> Dict[str, Dict[str, Any]]:
        """
        Get prices for common RWA-related assets
        (tokenized commodities, stablecoins backed by real assets, etc.)
        
        Returns:
            Dictionary mapping asset type to price data
        """
        # RWA asset IDs
        rwa_ids = [
            "paxos-gold",      # PAXG - Tokenized gold
            "tether-gold",     # XAUT - Gold-backed
            "digix-gold",      # DGX - Gold tokens
            "usd-coin",        # USDC - USD-backed stablecoin
            "dai",             # DAI - Collateralized stablecoin
        ]
        
        price_data = await self.get_simple_price(
            ids=rwa_ids,
            vs_currencies=["usd"],
            include_24h_change=True
        )
        
        # Format results
        results = {}
        for asset_id, data in price_data.items():
            asset_name = asset_id.replace("-", " ").title()
            results[asset_name] = {
                "id": asset_id,
                "price": data.get("usd", 0),
                "currency": "USD",
                "change_24h": data.get("usd_24h_change", 0),
                "type": "RWA",
                "source": "coingecko"
            }
        
        return results


# Singleton instance
_coingecko_client = None


def get_coingecko_client() -> CoinGeckoClient:
    """Get or create CoinGecko client singleton"""
    global _coingecko_client
    if _coingecko_client is None:
        _coingecko_client = CoinGeckoClient()
    return _coingecko_client


# Demo/test function
async def demo_coingecko():
    """Demo CoinGecko API integration"""
    client = get_coingecko_client()
    
    print("🦎 CoinGecko API Demo\n")
    
    # Get crypto prices
    print("1️⃣ Crypto Prices:")
    for symbol in ["cro", "btc", "eth"]:
        price_data = await client.get_crypto_price(symbol)
        if price_data:
            print(f"   • {price_data['asset']}: ${price_data['price']:.6f} ({price_data['change_24h']:+.2f}%)")
    
    # Get tokenized gold
    print("\n2️⃣ Tokenized Gold (PAXG):")
    gold_data = await client.get_tokenized_gold_price()
    if gold_data:
        print(f"   • Price: ${gold_data['price']:,.2f}")
        print(f"   • 24h Change: {gold_data['change_24h']:+.2f}%")
    
    # Get RWA prices
    print("\n3️⃣ Real World Assets:")
    rwa_prices = await client.get_rwa_prices()
    for name, data in list(rwa_prices.items())[:3]:
        print(f"   • {name}: ${data['price']:.4f} ({data['change_24h']:+.2f}%)")
    
    # Search coins
    print("\n4️⃣ Searching for 'cronos'...")
    results = await client.search_coins("cronos")
    for coin in results[:3]:
        print(f"   • {coin['name']} ({coin['symbol']})")


if __name__ == "__main__":
    asyncio.run(demo_coingecko())
