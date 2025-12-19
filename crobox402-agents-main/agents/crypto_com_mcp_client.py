"""
Crypto.com MCP Client - Real-time Market Data Integration
Provides access to Crypto.com Exchange API for crypto prices, market data, and trading info

This client integrates with Crypto.com's public API to fetch:
- Real-time cryptocurrency prices
- Market depth and order book data
- 24h trading statistics
- Historical OHLC (candlestick) data
- Ticker information for all trading pairs

API Documentation: https://exchange-docs.crypto.com/exchange/v1/rest-ws/index.html
"""

import os
import httpx
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from loguru import logger
from dataclasses import dataclass, asdict
import asyncio


@dataclass
class CryptoPrice:
    """Real-time cryptocurrency price data"""
    symbol: str  # e.g., "CRO_USD"
    base_currency: str  # e.g., "CRO"
    quote_currency: str  # e.g., "USD"
    price: float
    volume_24h: float
    high_24h: float
    low_24h: float
    change_24h: float
    change_24h_percent: float
    last_updated: str
    source: str = "crypto.com"


@dataclass
class MarketDepth:
    """Order book market depth"""
    symbol: str
    bids: List[Dict[str, float]]  # [{price, quantity, count}]
    asks: List[Dict[str, float]]
    timestamp: str


@dataclass
class OHLCData:
    """OHLC candlestick data"""
    symbol: str
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class CryptoComMCPClient:
    """
    MCP Client for Crypto.com Exchange API
    Provides real-time market data for cryptocurrency trading pairs
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Crypto.com MCP Client
        
        Args:
            api_key: Optional API key for authenticated endpoints (not needed for public data)
        """
        self.api_key = api_key or os.getenv("CRYPTO_COM_API_KEY", "")
        self.base_url = "https://api.crypto.com/exchange/v1"
        self.public_url = "https://api.crypto.com/v2"
        self._cache = {}
        self._cache_ttl = 10  # Cache data for 10 seconds
        
        logger.info("✅ Crypto.com MCP Client initialized")
    
    async def get_ticker(self, symbol: str) -> Optional[dict]:
        """
        Get raw ticker data from Crypto.com API
        
        Args:
            symbol: Trading pair (e.g., "CRO_USD", "BTC_USD")
        
        Returns:
            Raw ticker data dictionary or None
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.public_url}/public/get-ticker",
                    params={"instrument_name": symbol}
                )
                
                if response.status_code != 200:
                    logger.error(f"API request failed: {response.status_code}")
                    return None
                
                data = response.json()
                
                if data.get("code") != 0:
                    logger.error(f"API error: {data.get('message')}")
                    return None
                
                result = data.get("result", {}).get("data", [])
                if not result:
                    logger.error(f"No data for {symbol}")
                    return None
                
                ticker = result[0]
                
                # Add calculated change
                last_price = float(ticker.get("a", 0))
                low_24h = float(ticker.get("l", 0))
                high_24h = float(ticker.get("h", 0))
                
                change = last_price - low_24h if low_24h > 0 else 0
                change_percent = (change / low_24h * 100) if low_24h > 0 else 0
                
                ticker["change"] = f"{change_percent:+.2f}%"
                
                return ticker
                
        except Exception as e:
            logger.error(f"Error fetching ticker: {e}")
            return None
        
    async def get_price(self, symbol: str) -> Optional[CryptoPrice]:
        """
        Get real-time price for a trading pair
        
        Args:
            symbol: Trading pair symbol (e.g., "CRO_USD", "BTC_USD", "ETH_USD")
            
        Returns:
            CryptoPrice object with current market data
        """
        cache_key = f"price_{symbol}"
        if self._is_cache_valid(cache_key):
            logger.debug(f"Returning cached price for {symbol}")
            return self._cache[cache_key]["data"]
        
        try:
            # Use Crypto.com public API v2 for ticker data
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Get ticker for specific instrument
                response = await client.get(f"{self.public_url}/public/get-ticker?instrument_name={symbol}")
                
                if response.status_code != 200:
                    logger.error(f"Failed to get price for {symbol}: {response.status_code}")
                    return None
                
                data = response.json()
                
                if data.get("code") != 0:
                    logger.error(f"API error for {symbol}: {data.get('message')}")
                    return None
                
                result = data.get("result", {}).get("data", [])
                if not result:
                    logger.error(f"No data returned for {symbol}")
                    return None
                
                ticker = result[0]
                
                # Parse trading pair (e.g., "CRO_USD" -> base="CRO", quote="USD")
                base, quote = symbol.split("_") if "_" in symbol else (symbol, "USD")
                
                # Calculate price change
                last_price = float(ticker.get("a", 0))
                high_24h = float(ticker.get("h", 0))
                low_24h = float(ticker.get("l", 0))
                volume_24h = float(ticker.get("v", 0))
                
                # Calculate 24h change (high to current)
                change_24h = last_price - low_24h
                change_24h_percent = (change_24h / low_24h * 100) if low_24h > 0 else 0
                
                price_data = CryptoPrice(
                    symbol=symbol,
                    base_currency=base,
                    quote_currency=quote,
                    price=last_price,
                    volume_24h=volume_24h,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    change_24h=change_24h,
                    change_24h_percent=change_24h_percent,
                    last_updated=datetime.utcnow().isoformat(),
                    source="crypto.com"
                )
                
                # Cache the result
                self._cache[cache_key] = {
                    "data": price_data,
                    "timestamp": time.time()
                }
                
                logger.info(f"✅ Fetched price for {symbol}: ${last_price:.4f}")
                return price_data
                
        except Exception as e:
            logger.error(f"Error fetching price for {symbol}: {e}")
            return None
    
    async def get_multiple_prices(self, symbols: List[str]) -> Dict[str, CryptoPrice]:
        """
        Get prices for multiple trading pairs concurrently
        
        Args:
            symbols: List of trading pair symbols
            
        Returns:
            Dictionary mapping symbol to CryptoPrice
        """
        logger.info(f"Fetching prices for {len(symbols)} symbols")
        
        # Fetch all prices concurrently
        tasks = [self.get_price(symbol) for symbol in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Build result dictionary
        price_map = {}
        for symbol, result in zip(symbols, results):
            if isinstance(result, Exception):
                logger.error(f"Failed to fetch {symbol}: {result}")
                continue
            if result:
                price_map[symbol] = result
        
        logger.info(f"✅ Retrieved {len(price_map)} prices successfully")
        return price_map
    
    async def get_market_depth(self, symbol: str, depth: int = 10) -> Optional[MarketDepth]:
        """
        Get order book market depth
        
        Args:
            symbol: Trading pair symbol
            depth: Number of bid/ask levels to return (max 150)
            
        Returns:
            MarketDepth object with bids and asks
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.public_url}/public/get-book",
                    params={"instrument_name": symbol, "depth": min(depth, 150)}
                )
                
                if response.status_code != 200:
                    logger.error(f"Failed to get market depth for {symbol}: {response.status_code}")
                    return None
                
                data = response.json()
                
                if data.get("code") != 0:
                    logger.error(f"API error for {symbol}: {data.get('message')}")
                    return None
                
                result = data.get("result", {}).get("data", [])
                if not result:
                    return None
                
                book = result[0]
                
                # Parse bids and asks
                bids = [{"price": float(b[0]), "quantity": float(b[1]), "count": int(b[2])} 
                        for b in book.get("bids", [])]
                asks = [{"price": float(a[0]), "quantity": float(a[1]), "count": int(a[2])} 
                        for a in book.get("asks", [])]
                
                market_depth = MarketDepth(
                    symbol=symbol,
                    bids=bids,
                    asks=asks,
                    timestamp=datetime.utcnow().isoformat()
                )
                
                logger.info(f"✅ Fetched market depth for {symbol}: {len(bids)} bids, {len(asks)} asks")
                return market_depth
                
        except Exception as e:
            logger.error(f"Error fetching market depth for {symbol}: {e}")
            return None
    
    async def get_ohlc(
        self, 
        symbol: str, 
        timeframe: str = "1h", 
        count: int = 100
    ) -> List[OHLCData]:
        """
        Get historical OHLC (candlestick) data
        
        Args:
            symbol: Trading pair symbol
            timeframe: Candlestick period (1m, 5m, 15m, 30m, 1h, 4h, 6h, 12h, 1D, 7D, 14D, 1M)
            count: Number of candles to return (max 300)
            
        Returns:
            List of OHLCData objects
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.public_url}/public/get-candlestick",
                    params={
                        "instrument_name": symbol,
                        "timeframe": timeframe,
                        "count": min(count, 300)
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"Failed to get OHLC for {symbol}: {response.status_code}")
                    return []
                
                data = response.json()
                
                if data.get("code") != 0:
                    logger.error(f"API error for {symbol}: {data.get('message')}")
                    return []
                
                result = data.get("result", {}).get("data", [])
                if not result:
                    return []
                
                # Parse candlestick data
                candles = []
                for candle in result:
                    ohlc = OHLCData(
                        symbol=symbol,
                        timestamp=datetime.fromtimestamp(candle["t"] / 1000).isoformat(),
                        open=float(candle["o"]),
                        high=float(candle["h"]),
                        low=float(candle["l"]),
                        close=float(candle["c"]),
                        volume=float(candle["v"])
                    )
                    candles.append(ohlc)
                
                logger.info(f"✅ Fetched {len(candles)} OHLC candles for {symbol}")
                return candles
                
        except Exception as e:
            logger.error(f"Error fetching OHLC for {symbol}: {e}")
            return []
    
    async def get_all_tickers(self) -> Dict[str, Dict[str, Any]]:
        """
        Get ticker data for all available trading pairs
        
        Returns:
            Dictionary mapping symbol to ticker data
        """
        cache_key = "all_tickers"
        if self._is_cache_valid(cache_key):
            logger.debug("Returning cached tickers")
            return self._cache[cache_key]["data"]
        
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(f"{self.public_url}/public/get-ticker")
                
                if response.status_code != 200:
                    logger.error(f"Failed to get all tickers: {response.status_code}")
                    return {}
                
                data = response.json()
                
                if data.get("code") != 0:
                    logger.error(f"API error getting tickers: {data.get('message')}")
                    return {}
                
                result = data.get("result", {}).get("data", [])
                
                # Build ticker dictionary
                tickers = {}
                for ticker in result:
                    symbol = ticker.get("i", "")
                    if symbol:
                        tickers[symbol] = {
                            "price": float(ticker.get("a", 0)),
                            "high_24h": float(ticker.get("h", 0)),
                            "low_24h": float(ticker.get("l", 0)),
                            "volume_24h": float(ticker.get("v", 0)),
                            "change_24h": float(ticker.get("c", 0)),
                            "bid": float(ticker.get("b", 0)),
                            "ask": float(ticker.get("k", 0)),
                            "timestamp": ticker.get("t", 0)
                        }
                
                # Cache the result
                self._cache[cache_key] = {
                    "data": tickers,
                    "timestamp": time.time()
                }
                
                logger.info(f"✅ Fetched {len(tickers)} ticker symbols")
                return tickers
                
        except Exception as e:
            logger.error(f"Error fetching all tickers: {e}")
            return {}
    
    async def search_symbols(self, query: str) -> List[str]:
        """
        Search for trading pair symbols matching a query
        
        Args:
            query: Search query (e.g., "CRO", "BTC", "ETH")
            
        Returns:
            List of matching symbol names
        """
        tickers = await self.get_all_tickers()
        
        # Filter symbols containing the query
        query_upper = query.upper()
        matching = [symbol for symbol in tickers.keys() if query_upper in symbol]
        
        logger.info(f"Found {len(matching)} symbols matching '{query}'")
        return sorted(matching)
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached data is still valid"""
        if cache_key not in self._cache:
            return False
        
        cached_time = self._cache[cache_key]["timestamp"]
        return (time.time() - cached_time) < self._cache_ttl
    
    async def get_price_threshold_alert(
        self, 
        symbol: str, 
        threshold: float, 
        condition: str = "below"
    ) -> Dict[str, Any]:
        """
        Check if price meets threshold condition (for autonomous decision-making)
        
        Args:
            symbol: Trading pair symbol
            threshold: Price threshold value
            condition: "below", "above", "equals"
            
        Returns:
            Alert dictionary with status and details
        """
        price_data = await self.get_price(symbol)
        
        if not price_data:
            return {
                "alert": False,
                "error": f"Could not fetch price for {symbol}"
            }
        
        current_price = price_data.price
        alert_triggered = False
        
        if condition == "below" and current_price < threshold:
            alert_triggered = True
        elif condition == "above" and current_price > threshold:
            alert_triggered = True
        elif condition == "equals" and abs(current_price - threshold) < (threshold * 0.01):
            alert_triggered = True
        
        result = {
            "alert": alert_triggered,
            "symbol": symbol,
            "current_price": current_price,
            "threshold": threshold,
            "condition": condition,
            "message": f"{symbol} is ${current_price:.4f} ({condition} ${threshold:.4f})",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if alert_triggered:
            logger.warning(f"🚨 PRICE ALERT: {result['message']}")
        else:
            logger.info(f"✅ No alert: {result['message']}")
        
        return result


# Test function
async def test_crypto_com_mcp():
    """Test Crypto.com MCP client functionality"""
    print("\n" + "="*80)
    print("CRYPTO.COM MCP CLIENT - TEST")
    print("="*80 + "\n")
    
    client = CryptoComMCPClient()
    
    # Test 1: Get single price
    print("Test 1: Get CRO_USD price")
    print("-" * 80)
    price = await client.get_price("CRO_USD")
    if price:
        print(f"Symbol: {price.symbol}")
        print(f"Price: ${price.price:.6f}")
        print(f"24h Volume: ${price.volume_24h:,.2f}")
        print(f"24h High: ${price.high_24h:.6f}")
        print(f"24h Low: ${price.low_24h:.6f}")
        print(f"24h Change: {price.change_24h_percent:+.2f}%")
    
    # Test 2: Get multiple prices
    print("\nTest 2: Get multiple cryptocurrency prices")
    print("-" * 80)
    symbols = ["CRO_USD", "BTC_USD", "ETH_USD"]
    prices = await client.get_multiple_prices(symbols)
    for symbol, price_data in prices.items():
        print(f"{symbol}: ${price_data.price:.4f} ({price_data.change_24h_percent:+.2f}%)")
    
    # Test 3: Search symbols
    print("\nTest 3: Search for CRO trading pairs")
    print("-" * 80)
    matching = await client.search_symbols("CRO")
    print(f"Found {len(matching)} CRO pairs: {', '.join(matching[:10])}")
    
    # Test 4: Price threshold alert
    print("\nTest 4: Price threshold alert (buy if CRO < $10)")
    print("-" * 80)
    alert = await client.get_price_threshold_alert("CRO_USD", 10.0, "below")
    print(f"Alert triggered: {alert['alert']}")
    print(f"Message: {alert['message']}")
    
    print("\n" + "="*80)
    print("✅ TEST COMPLETE")
    print("="*80 + "\n")


if __name__ == "__main__":
    asyncio.run(test_crypto_com_mcp())
