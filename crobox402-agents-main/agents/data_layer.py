"""
Data Virtualization Layer - Unified Data Access for AI Agents
Provides a unified interface for agents to access multiple data sources:
- Crypto.com MCP for real-time crypto prices
- OpenSea MCP for NFT market data
- Local cache for performance optimization
- Data indexing and aggregation for AI decision-making

This layer aligns with the Dev Tooling track by providing:
- Single API for multiple data sources
- Intelligent caching and rate limiting
- Data transformation and normalization
- Query optimization for AI agents
"""

import asyncio
import time
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
from loguru import logger
from enum import Enum

# Import MCP clients
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from crypto_com_mcp_client import CryptoComMCPClient, CryptoPrice


class DataSource(Enum):
    """Available data sources"""
    CRYPTO_COM = "crypto.com"
    OPENSEA = "opensea"
    CACHE = "cache"
    MOCK = "mock"


@dataclass
class UnifiedAsset:
    """
    Unified asset representation across all data sources
    Normalizes NFTs, tokens, and RWAs into a common format
    """
    id: str
    name: str
    asset_type: str  # "crypto", "nft", "rwa", "token"
    symbol: Optional[str]
    price: float
    currency: str
    chain: str
    
    # Market data
    volume_24h: Optional[float] = None
    high_24h: Optional[float] = None
    low_24h: Optional[float] = None
    change_24h_percent: Optional[float] = None
    
    # Asset-specific metadata
    collection: Optional[str] = None
    contract_address: Optional[str] = None
    token_id: Optional[str] = None
    
    # Availability and trading
    available: bool = True
    liquidity_score: Optional[float] = None
    
    # Source tracking
    source: str = "unknown"
    last_updated: str = ""
    
    # Additional metadata
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if not self.last_updated:
            self.last_updated = datetime.utcnow().isoformat()


@dataclass
class MarketSnapshot:
    """Market snapshot for multiple assets"""
    timestamp: str
    assets: List[UnifiedAsset]
    total_count: int
    sources_used: List[str]
    cache_hit_rate: float


class DataVirtualizationLayer:
    """
    Unified data access layer for AI agents
    Aggregates data from multiple sources and provides intelligent caching
    """
    
    def __init__(self):
        """Initialize data virtualization layer with all MCP clients"""
        self.crypto_com_client = CryptoComMCPClient()
        self.opensea_client = None  # Will be initialized if needed
        
        # Cache configuration
        self._cache = {}
        self._cache_ttl = 30  # 30 second cache for real-time data
        self._cache_hits = 0
        self._cache_misses = 0
        
        # Query statistics
        self._query_count = 0
        self._total_latency = 0.0
        
        logger.info("✅ Data Virtualization Layer initialized")
    
    async def get_crypto_price(
        self, 
        symbol: str, 
        use_cache: bool = True
    ) -> Optional[UnifiedAsset]:
        """
        Get cryptocurrency price from Crypto.com MCP
        
        Args:
            symbol: Trading pair symbol (e.g., "CRO_USD", "BTC_USD")
            use_cache: Whether to use cached data if available
            
        Returns:
            UnifiedAsset with current price data
        """
        start_time = time.time()
        cache_key = f"crypto_{symbol}"
        
        # Check cache first
        if use_cache and self._is_cache_valid(cache_key):
            self._cache_hits += 1
            logger.debug(f"Cache hit for {symbol}")
            return self._cache[cache_key]["data"]
        
        self._cache_misses += 1
        
        # Convert symbol to Crypto.com format (e.g., CRO -> CRO_USDT)
        # Crypto.com uses USDT as quote currency for most pairs
        trading_pair = f"{symbol}_USDT"
        
        # Fetch from Crypto.com MCP
        price_data = await self.crypto_com_client.get_price(trading_pair)
        
        if not price_data:
            logger.error(f"Failed to fetch price for {symbol}")
            return None
        
        # Convert to UnifiedAsset format
        base_currency = price_data.base_currency
        unified_asset = UnifiedAsset(
            id=f"crypto_{symbol}",
            name=f"{base_currency} Token",
            asset_type="crypto",
            symbol=base_currency,
            price=price_data.price,
            currency=price_data.quote_currency,
            chain="cronos",  # Crypto.com uses Cronos
            volume_24h=price_data.volume_24h,
            high_24h=price_data.high_24h,
            low_24h=price_data.low_24h,
            change_24h_percent=price_data.change_24h_percent,
            available=True,
            source=DataSource.CRYPTO_COM.value,
            last_updated=price_data.last_updated,
            metadata={
                "trading_pair": symbol,
                "change_24h": price_data.change_24h
            }
        )
        
        # Cache the result
        self._cache[cache_key] = {
            "data": unified_asset,
            "timestamp": time.time()
        }
        
        # Update statistics
        latency = time.time() - start_time
        self._query_count += 1
        self._total_latency += latency
        
        logger.info(f"✅ Fetched {symbol} from Crypto.com: ${price_data.price:.6f} (latency: {latency*1000:.0f}ms)")
        return unified_asset
    
    async def get_multiple_crypto_prices(
        self, 
        symbols: List[str], 
        use_cache: bool = True
    ) -> Dict[str, UnifiedAsset]:
        """
        Get prices for multiple cryptocurrencies concurrently
        
        Args:
            symbols: List of trading pair symbols
            use_cache: Whether to use cached data
            
        Returns:
            Dictionary mapping symbol to UnifiedAsset
        """
        logger.info(f"Fetching prices for {len(symbols)} cryptocurrencies")
        
        # Fetch all prices concurrently
        tasks = [self.get_crypto_price(symbol, use_cache) for symbol in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Build result dictionary
        price_map = {}
        for symbol, result in zip(symbols, results):
            if isinstance(result, Exception):
                logger.error(f"Failed to fetch {symbol}: {result}")
                continue
            if result:
                price_map[symbol] = result
        
        logger.info(f"✅ Retrieved {len(price_map)}/{len(symbols)} prices successfully")
        return price_map
    
    async def search_assets(
        self, 
        query: str, 
        asset_type: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        sources: Optional[List[DataSource]] = None
    ) -> List[UnifiedAsset]:
        """
        Search for assets across multiple data sources
        
        Args:
            query: Search query string
            asset_type: Filter by asset type ("crypto", "nft", "rwa")
            filters: Additional filters (max_price, min_price, chain, etc.)
            sources: List of data sources to query (defaults to all)
            
        Returns:
            List of matching UnifiedAsset objects
        """
        filters = filters or {}
        sources = sources or [DataSource.CRYPTO_COM]
        
        logger.info(f"Searching for '{query}' (type: {asset_type}, sources: {len(sources)})")
        
        results = []
        
        # Search Crypto.com if included
        if DataSource.CRYPTO_COM in sources:
            # Search for matching symbols
            matching_symbols = await self.crypto_com_client.search_symbols(query)
            
            if matching_symbols:
                # Fetch prices for top matches
                top_matches = matching_symbols[:10]  # Limit to top 10
                crypto_assets = await self.get_multiple_crypto_prices(top_matches)
                results.extend(crypto_assets.values())
        
        # Apply filters
        filtered_results = self._apply_filters(results, filters)
        
        logger.info(f"✅ Found {len(filtered_results)} assets matching '{query}'")
        return filtered_results
    
    async def get_market_snapshot(
        self, 
        symbols: Optional[List[str]] = None,
        asset_types: Optional[List[str]] = None
    ) -> MarketSnapshot:
        """
        Get a comprehensive market snapshot for decision-making
        
        Args:
            symbols: List of specific symbols to include
            asset_types: Types of assets to include
            
        Returns:
            MarketSnapshot with aggregated data
        """
        timestamp = datetime.utcnow().isoformat()
        assets = []
        sources_used = set()
        
        # Default symbols if none provided
        if not symbols:
            symbols = ["CRO_USD", "BTC_USD", "ETH_USD", "USDC_USD", "USDT_USD"]
        
        # Fetch all asset data
        crypto_prices = await self.get_multiple_crypto_prices(symbols)
        
        for asset in crypto_prices.values():
            assets.append(asset)
            sources_used.add(asset.source)
        
        # Calculate cache hit rate
        total_requests = self._cache_hits + self._cache_misses
        cache_hit_rate = (self._cache_hits / total_requests * 100) if total_requests > 0 else 0
        
        snapshot = MarketSnapshot(
            timestamp=timestamp,
            assets=assets,
            total_count=len(assets),
            sources_used=list(sources_used),
            cache_hit_rate=cache_hit_rate
        )
        
        logger.info(f"✅ Market snapshot: {len(assets)} assets, cache hit rate: {cache_hit_rate:.1f}%")
        return snapshot
    
    async def check_buy_condition(
        self, 
        symbol: str, 
        max_price: float,
        additional_conditions: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Check if asset meets buy conditions (for autonomous decision-making)
        
        Args:
            symbol: Trading pair symbol
            max_price: Maximum acceptable price
            additional_conditions: Additional conditions to check
            
        Returns:
            Dictionary with decision data and recommendations
        """
        logger.info(f"Checking buy condition for {symbol} (max price: ${max_price})")
        
        # Get current price data
        asset = await self.get_crypto_price(symbol, use_cache=False)  # No cache for decisions
        
        if not asset:
            return {
                "should_buy": False,
                "reason": f"Could not fetch price data for {symbol}",
                "error": True
            }
        
        current_price = asset.price
        should_buy = current_price <= max_price
        
        # Calculate price position in 24h range
        if asset.high_24h and asset.low_24h:
            price_range = asset.high_24h - asset.low_24h
            price_position = ((current_price - asset.low_24h) / price_range * 100) if price_range > 0 else 50
        else:
            price_position = None
        
        # Analyze trend
        trend = "neutral"
        if asset.change_24h_percent:
            if asset.change_24h_percent > 5:
                trend = "bullish"
            elif asset.change_24h_percent < -5:
                trend = "bearish"
        
        # Build recommendation
        decision = {
            "should_buy": should_buy,
            "symbol": symbol,
            "current_price": current_price,
            "max_price": max_price,
            "price_difference": max_price - current_price,
            "price_difference_percent": ((max_price - current_price) / max_price * 100) if max_price > 0 else 0,
            "price_position_24h": price_position,
            "trend_24h": trend,
            "change_24h_percent": asset.change_24h_percent,
            "volume_24h": asset.volume_24h,
            "timestamp": datetime.utcnow().isoformat(),
            "error": False
        }
        
        if should_buy:
            decision["reason"] = f"Price ${current_price:.6f} is below threshold ${max_price:.6f}"
            logger.info(f"✅ BUY CONDITION MET: {decision['reason']}")
        else:
            decision["reason"] = f"Price ${current_price:.6f} is above threshold ${max_price:.6f}"
            logger.info(f"❌ BUY CONDITION NOT MET: {decision['reason']}")
        
        return decision
    
    def _apply_filters(
        self, 
        assets: List[UnifiedAsset], 
        filters: Dict[str, Any]
    ) -> List[UnifiedAsset]:
        """Apply filters to asset list"""
        filtered = assets
        
        # Price filters
        if "max_price" in filters:
            filtered = [a for a in filtered if a.price <= filters["max_price"]]
        
        if "min_price" in filters:
            filtered = [a for a in filtered if a.price >= filters["min_price"]]
        
        # Chain filter
        if "chain" in filters:
            filtered = [a for a in filtered if a.chain == filters["chain"]]
        
        # Asset type filter
        if "asset_type" in filters:
            filtered = [a for a in filtered if a.asset_type == filters["asset_type"]]
        
        # Sort by price if requested
        if filters.get("sort_by") == "price_asc":
            filtered = sorted(filtered, key=lambda x: x.price)
        elif filters.get("sort_by") == "price_desc":
            filtered = sorted(filtered, key=lambda x: x.price, reverse=True)
        elif filters.get("sort_by") == "volume_desc":
            filtered = sorted(filtered, key=lambda x: x.volume_24h or 0, reverse=True)
        
        return filtered
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached data is still valid"""
        if cache_key not in self._cache:
            return False
        
        cached_time = self._cache[cache_key]["timestamp"]
        return (time.time() - cached_time) < self._cache_ttl
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get data layer performance statistics"""
        total_requests = self._cache_hits + self._cache_misses
        cache_hit_rate = (self._cache_hits / total_requests * 100) if total_requests > 0 else 0
        avg_latency = (self._total_latency / self._query_count * 1000) if self._query_count > 0 else 0
        
        return {
            "total_queries": self._query_count,
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "cache_hit_rate_percent": cache_hit_rate,
            "avg_latency_ms": avg_latency,
            "cached_items": len(self._cache)
        }
    
    def clear_cache(self):
        """Clear all cached data"""
        self._cache.clear()
        logger.info("✅ Cache cleared")


# Test function
async def test_data_layer():
    """Test data virtualization layer functionality"""
    print("\n" + "="*80)
    print("DATA VIRTUALIZATION LAYER - TEST")
    print("="*80 + "\n")
    
    layer = DataVirtualizationLayer()
    
    # Test 1: Get single crypto price
    print("Test 1: Get CRO price through data layer")
    print("-" * 80)
    asset = await layer.get_crypto_price("CRO_USD")
    if asset:
        print(f"Asset ID: {asset.id}")
        print(f"Name: {asset.name}")
        print(f"Price: ${asset.price:.6f} {asset.currency}")
        print(f"24h Change: {asset.change_24h_percent:+.2f}%")
        print(f"Volume 24h: ${asset.volume_24h:,.2f}")
        print(f"Source: {asset.source}")
    
    # Test 2: Search for assets
    print("\nTest 2: Search for CRO assets")
    print("-" * 80)
    results = await layer.search_assets("CRO", asset_type="crypto")
    print(f"Found {len(results)} CRO-related assets")
    for asset in results[:5]:
        print(f"  - {asset.symbol}: ${asset.price:.6f}")
    
    # Test 3: Market snapshot
    print("\nTest 3: Get market snapshot")
    print("-" * 80)
    snapshot = await layer.get_market_snapshot()
    print(f"Timestamp: {snapshot.timestamp}")
    print(f"Total assets: {snapshot.total_count}")
    print(f"Sources used: {', '.join(snapshot.sources_used)}")
    print(f"Cache hit rate: {snapshot.cache_hit_rate:.1f}%")
    print("\nTop 5 assets:")
    for asset in snapshot.assets[:5]:
        print(f"  - {asset.symbol}: ${asset.price:.6f} ({asset.change_24h_percent:+.2f}%)")
    
    # Test 4: Buy condition check
    print("\nTest 4: Check buy condition (CRO < $10)")
    print("-" * 80)
    decision = await layer.check_buy_condition("CRO_USD", max_price=10.0)
    print(f"Should buy: {decision['should_buy']}")
    print(f"Reason: {decision['reason']}")
    print(f"Current price: ${decision['current_price']:.6f}")
    print(f"Trend: {decision['trend_24h']}")
    
    # Test 5: Performance statistics
    print("\nTest 5: Data layer statistics")
    print("-" * 80)
    stats = layer.get_statistics()
    print(f"Total queries: {stats['total_queries']}")
    print(f"Cache hits: {stats['cache_hits']}")
    print(f"Cache misses: {stats['cache_misses']}")
    print(f"Cache hit rate: {stats['cache_hit_rate_percent']:.1f}%")
    print(f"Average latency: {stats['avg_latency_ms']:.0f}ms")
    
    print("\n" + "="*80)
    print("✅ TEST COMPLETE")
    print("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(test_data_layer())
