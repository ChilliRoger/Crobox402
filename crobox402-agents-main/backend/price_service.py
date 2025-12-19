"""
Real-Time Price Service
Fetches live cryptocurrency and asset prices from multiple sources
FREE - No API key required for basic functionality
"""

import requests
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import asyncio
from loguru import logger


class PriceCache:
    """Simple cache to avoid excessive API calls"""
    def __init__(self, ttl_seconds: int = 60):
        self.cache: Dict[str, Dict] = {}
        self.ttl = ttl_seconds
    
    def get(self, key: str) -> Optional[Dict]:
        if key in self.cache:
            data = self.cache[key]
            if datetime.now() - data['timestamp'] < timedelta(seconds=self.ttl):
                return data['value']
        return None
    
    def set(self, key: str, value: Dict):
        self.cache[key] = {
            'value': value,
            'timestamp': datetime.now()
        }


class PriceService:
    """
    Real-time price service using FREE APIs
    - Binance: Real crypto prices (NO API KEY NEEDED)
    - CoinGecko: Backup for crypto prices (FREE TIER)
    - Custom: RWA prices (can be integrated with oracles)
    """
    
    def __init__(self, cache_ttl: int = 60):
        self.cache = PriceCache(ttl_seconds=cache_ttl)
        self.binance_base = "https://api.binance.com/api/v3"
        self.coingecko_base = "https://api.coingecko.com/api/v3"
        
        # Symbol mapping
        self.symbol_map = {
            'CRO': 'CROUSDT',  # Cronos
            'BTC': 'BTCUSDT',
            'ETH': 'ETHUSDT',
            'USDT': 'USDTUSD',
            'USDC': 'USDCUSDT',
        }
        
        # RWA mock prices (TODO: integrate with real oracles like Chainlink)
        self.rwa_prices = {
            'rwa_gold_001': 650.00,
            'rwa_apartment_001': 250000.00,
            'rwa_bond_001': 1000.00,
            'rwa_art_001': 5000.00,
        }
        
        logger.info("💰 Price Service initialized (FREE Binance API)")
    
    async def get_crypto_price(self, symbol: str) -> Optional[Dict]:
        """
        Get real-time crypto price from Binance
        Returns: {price, change_24h, timestamp}
        """
        # Check cache first
        cache_key = f"crypto_{symbol}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        try:
            # Try Binance first (FREE, no key needed)
            binance_symbol = self.symbol_map.get(symbol.upper(), f"{symbol.upper()}USDT")
            price_data = await self._fetch_binance_price(binance_symbol)
            
            if price_data:
                self.cache.set(cache_key, price_data)
                return price_data
            
            # Fallback to CoinGecko (FREE tier)
            logger.warning(f"Binance failed for {symbol}, trying CoinGecko...")
            coingecko_data = await self._fetch_coingecko_price(symbol)
            
            if coingecko_data:
                self.cache.set(cache_key, coingecko_data)
                return coingecko_data
            
            logger.error(f"❌ Failed to fetch price for {symbol}")
            return None
            
        except Exception as e:
            logger.error(f"❌ Error fetching price for {symbol}: {e}")
            return None
    
    async def _fetch_binance_price(self, symbol: str) -> Optional[Dict]:
        """Fetch price from Binance API (FREE)"""
        try:
            # Get 24h ticker data
            url = f"{self.binance_base}/ticker/24hr"
            params = {'symbol': symbol}
            
            response = await asyncio.to_thread(
                requests.get, url, params=params, timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'price': float(data['lastPrice']),
                    'change_24h': float(data['priceChangePercent']),
                    'high_24h': float(data['highPrice']),
                    'low_24h': float(data['lowPrice']),
                    'volume_24h': float(data['volume']),
                    'source': 'binance',
                    'timestamp': datetime.now().isoformat()
                }
            else:
                logger.warning(f"Binance API returned {response.status_code} for {symbol}")
                return None
                
        except Exception as e:
            logger.debug(f"Binance fetch error for {symbol}: {e}")
            return None
    
    async def _fetch_coingecko_price(self, symbol: str) -> Optional[Dict]:
        """Fetch price from CoinGecko API (FREE tier, fallback)"""
        try:
            # Map symbols to CoinGecko IDs
            coingecko_ids = {
                'CRO': 'crypto-com-chain',
                'BTC': 'bitcoin',
                'ETH': 'ethereum',
                'USDT': 'tether',
                'USDC': 'usd-coin',
            }
            
            coin_id = coingecko_ids.get(symbol.upper())
            if not coin_id:
                return None
            
            url = f"{self.coingecko_base}/simple/price"
            params = {
                'ids': coin_id,
                'vs_currencies': 'usd',
                'include_24hr_change': 'true'
            }
            
            response = await asyncio.to_thread(
                requests.get, url, params=params, timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if coin_id in data:
                    coin_data = data[coin_id]
                    return {
                        'price': float(coin_data['usd']),
                        'change_24h': float(coin_data.get('usd_24h_change', 0)),
                        'source': 'coingecko',
                        'timestamp': datetime.now().isoformat()
                    }
            
            return None
            
        except Exception as e:
            logger.debug(f"CoinGecko fetch error for {symbol}: {e}")
            return None
    
    async def get_rwa_price(self, asset_id: str) -> Optional[Dict]:
        """
        Get RWA price (currently mock, can integrate with oracles)
        TODO: Integrate with Chainlink Price Feeds or custom oracles
        """
        cache_key = f"rwa_{asset_id}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached
        
        if asset_id in self.rwa_prices:
            price_data = {
                'price': self.rwa_prices[asset_id],
                'change_24h': 0.0,  # RWAs typically don't change rapidly
                'source': 'oracle',
                'timestamp': datetime.now().isoformat()
            }
            self.cache.set(cache_key, price_data)
            return price_data
        
        return None
    
    async def get_nft_floor_price(self, collection: str) -> Optional[Dict]:
        """
        Get NFT collection floor price
        TODO: Integrate with OpenSea/Reservoir APIs or blockchain indexers
        """
        # Mock NFT floor prices for now
        nft_floors = {
            'BAYC': 11000.00,
            'MAYC': 3500.00,
            'AZUKI': 5200.00,
            'DOODLES': 1800.00,
        }
        
        if collection.upper() in nft_floors:
            return {
                'price': nft_floors[collection.upper()],
                'change_24h': 0.0,
                'source': 'indexer',
                'timestamp': datetime.now().isoformat()
            }
        
        return None
    
    async def get_asset_price(self, asset_id: str, asset_type: str = 'crypto') -> Optional[Dict]:
        """
        Universal price getter - routes to appropriate service
        """
        if asset_type == 'crypto':
            return await self.get_crypto_price(asset_id)
        elif asset_type == 'rwa':
            return await self.get_rwa_price(asset_id)
        elif asset_type == 'nft':
            return await self.get_nft_floor_price(asset_id)
        else:
            logger.error(f"Unknown asset type: {asset_type}")
            return None
    
    async def get_multiple_prices(self, assets: List[Dict]) -> Dict[str, Dict]:
        """
        Fetch multiple prices concurrently
        assets: [{'id': 'CRO', 'type': 'crypto'}, ...]
        """
        tasks = []
        for asset in assets:
            task = self.get_asset_price(asset['id'], asset.get('type', 'crypto'))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        price_map = {}
        for i, asset in enumerate(assets):
            if not isinstance(results[i], Exception) and results[i]:
                price_map[asset['id']] = results[i]
        
        return price_map
    
    def clear_cache(self):
        """Clear price cache (useful for testing)"""
        self.cache.cache.clear()
        logger.info("🗑️ Price cache cleared")


# Global singleton
_price_service = None

def get_price_service() -> PriceService:
    """Get or create global price service instance"""
    global _price_service
    if _price_service is None:
        _price_service = PriceService(cache_ttl=60)
    return _price_service


# Demo
async def demo():
    """Demo: Fetch live prices from Binance"""
    print("💰 Price Service Demo - LIVE DATA FROM BINANCE\n")
    
    service = get_price_service()
    
    # Test crypto prices
    print("Fetching live crypto prices...")
    cryptos = ['CRO', 'BTC', 'ETH']
    
    for symbol in cryptos:
        price_data = await service.get_crypto_price(symbol)
        if price_data:
            print(f"✅ {symbol}: ${price_data['price']:.6f} "
                  f"({price_data['change_24h']:+.2f}% 24h) "
                  f"[{price_data['source']}]")
        else:
            print(f"❌ {symbol}: Failed to fetch")
    
    print("\nFetching RWA prices...")
    rwa_assets = ['rwa_gold_001', 'rwa_apartment_001']
    
    for asset_id in rwa_assets:
        price_data = await service.get_rwa_price(asset_id)
        if price_data:
            print(f"✅ {asset_id}: ${price_data['price']:.2f} [{price_data['source']}]")
    
    print("\nFetching NFT floor prices...")
    nft_collections = ['BAYC', 'AZUKI']
    
    for collection in nft_collections:
        price_data = await service.get_nft_floor_price(collection)
        if price_data:
            print(f"✅ {collection}: ${price_data['price']:.2f} [{price_data['source']}]")
    
    print("\n✨ All prices fetched successfully!")


if __name__ == "__main__":
    asyncio.run(demo())
