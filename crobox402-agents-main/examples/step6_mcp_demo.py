"""
Step 6 Demo: Crypto.com MCP Integration
Demonstrates real-time market data integration with autonomous agents

This demo shows:
1. Crypto.com MCP client fetching real-time cryptocurrency prices
2. Data Virtualization Layer providing unified access to market data
3. Market Data Agent using MCP for crypto queries
4. Autonomous Payment Agent making buy decisions based on MCP data
5. Dynamic price threshold triggers for autonomous purchases
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.crypto_com_mcp_client import CryptoComMCPClient
from agents.data_layer import DataVirtualizationLayer
from agents.market_data_agent import MarketDataAgent
from loguru import logger


async def demo_mcp_integration():
    """Demonstrate Step 6 MCP integration"""
    print("\n" + "="*80)
    print("  STEP 6 DEMO: CRYPTO.COM MCP INTEGRATION")
    print("="*80 + "\n")
    
    # =========================================================================
    # Part 1: Test Crypto.com MCP Client directly
    # =========================================================================
    print("\n" + "="*80)
    print("PART 1: CRYPTO.COM MCP CLIENT - REAL-TIME PRICE DATA")
    print("="*80 + "\n")
    
    mcp_client = CryptoComMCPClient()
    
    # Get single price
    print("📊 Fetching CRO_USD price from Crypto.com...")
    cro_price = await mcp_client.get_price("CRO_USD")
    if cro_price:
        print(f"✅ CRO Price: ${cro_price.price:.6f}")
        print(f"   24h Volume: ${cro_price.volume_24h:,.2f}")
        print(f"   24h High: ${cro_price.high_24h:.6f}")
        print(f"   24h Low: ${cro_price.low_24h:.6f}")
        print(f"   24h Change: {cro_price.change_24h_percent:+.2f}%")
        print(f"   Source: {cro_price.source}")
    
    # Get multiple prices
    print("\n📊 Fetching multiple cryptocurrency prices...")
    symbols = ["CRO_USD", "BTC_USD", "ETH_USD"]
    prices = await mcp_client.get_multiple_prices(symbols)
    print(f"✅ Retrieved {len(prices)} prices:")
    for symbol, price_data in prices.items():
        print(f"   {symbol}: ${price_data.price:.4f} ({price_data.change_24h_percent:+.2f}%)")
    
    # Search for symbols
    print("\n🔍 Searching for CRO trading pairs...")
    matching = await mcp_client.search_symbols("CRO")
    print(f"✅ Found {len(matching)} CRO pairs:")
    print(f"   {', '.join(matching[:10])}")
    
    # Price threshold alert (autonomous decision-making)
    print("\n🚨 Testing price threshold alert...")
    alert = await mcp_client.get_price_threshold_alert("CRO_USD", 10.0, "below")
    print(f"   Alert triggered: {alert['alert']}")
    print(f"   Message: {alert['message']}")
    if alert['alert']:
        print("   🔔 BUY CONDITION MET - Price is below threshold!")
    else:
        print("   ⏸️  No action - Price is above threshold")
    
    # =========================================================================
    # Part 2: Test Data Virtualization Layer
    # =========================================================================
    print("\n" + "="*80)
    print("PART 2: DATA VIRTUALIZATION LAYER - UNIFIED DATA ACCESS")
    print("="*80 + "\n")
    
    data_layer = DataVirtualizationLayer()
    
    # Get single asset through data layer
    print("📦 Fetching CRO through Data Virtualization Layer...")
    asset = await data_layer.get_crypto_price("CRO_USD")
    if asset:
        print(f"✅ Unified Asset:")
        print(f"   ID: {asset.id}")
        print(f"   Name: {asset.name}")
        print(f"   Type: {asset.asset_type}")
        print(f"   Price: ${asset.price:.6f} {asset.currency}")
        print(f"   Chain: {asset.chain}")
        print(f"   Source: {asset.source}")
        print(f"   24h Change: {asset.change_24h_percent:+.2f}%")
    
    # Get market snapshot
    print("\n📸 Creating market snapshot...")
    snapshot = await data_layer.get_market_snapshot()
    print(f"✅ Market Snapshot:")
    print(f"   Timestamp: {snapshot.timestamp}")
    print(f"   Total assets: {snapshot.total_count}")
    print(f"   Sources: {', '.join(snapshot.sources_used)}")
    print(f"   Cache hit rate: {snapshot.cache_hit_rate:.1f}%")
    print(f"\n   Top 5 Assets:")
    for i, asset in enumerate(snapshot.assets[:5], 1):
        print(f"   {i}. {asset.symbol}: ${asset.price:.6f} ({asset.change_24h_percent:+.2f}%)")
    
    # Check buy condition (for autonomous agents)
    print("\n🤖 Checking buy condition (CRO < $10)...")
    decision = await data_layer.check_buy_condition("CRO_USD", max_price=10.0)
    print(f"✅ Buy Decision:")
    print(f"   Should buy: {decision['should_buy']}")
    print(f"   Reason: {decision['reason']}")
    print(f"   Current price: ${decision['current_price']:.6f}")
    print(f"   Price difference: ${decision['price_difference']:.6f} ({decision['price_difference_percent']:+.2f}%)")
    print(f"   24h Trend: {decision['trend_24h']}")
    
    # Performance statistics
    print("\n📊 Data Layer Performance:")
    stats = data_layer.get_statistics()
    print(f"   Total queries: {stats['total_queries']}")
    print(f"   Cache hits: {stats['cache_hits']}")
    print(f"   Cache misses: {stats['cache_misses']}")
    print(f"   Cache hit rate: {stats['cache_hit_rate_percent']:.1f}%")
    print(f"   Avg latency: {stats['avg_latency_ms']:.0f}ms")
    
    # =========================================================================
    # Part 3: Test Market Data Agent with MCP
    # =========================================================================
    print("\n" + "="*80)
    print("PART 3: MARKET DATA AGENT - MCP INTEGRATION")
    print("="*80 + "\n")
    
    # Create agent with real data enabled
    market_agent = MarketDataAgent(use_real_data=True)
    
    print("🔍 Searching for crypto assets via Market Data Agent...")
    results = await market_agent.search_async("crypto", {"query": "CRO", "max_price": 100.0})
    print(f"✅ Found {len(results)} crypto assets:")
    for i, asset in enumerate(results[:5], 1):
        symbol = asset.metadata.get('symbol', 'N/A')
        change = asset.metadata.get('change_24h_percent', 0)
        print(f"   {i}. {symbol}: ${asset.price:.6f} ({change:+.2f}%) - {asset.chain}")
    
    print("\n📈 Getting trending cryptocurrencies...")
    trending = await market_agent.get_trending_async("crypto", "cronos")
    print(f"✅ Top {len(trending)} trending assets:")
    for i, asset in enumerate(trending, 1):
        symbol = asset.metadata.get('symbol', 'N/A')
        change = asset.metadata.get('change_24h_percent', 0)
        volume = asset.metadata.get('volume_24h', 0)
        print(f"   {i}. {symbol}: ${asset.price:.6f} ({change:+.2f}%) - Volume: ${volume:,.0f}")
    
    # =========================================================================
    # Part 4: Demonstrate Autonomous Decision Making
    # =========================================================================
    print("\n" + "="*80)
    print("PART 4: AUTONOMOUS DECISION-MAKING DEMONSTRATION")
    print("="*80 + "\n")
    
    print("🤖 Simulating autonomous agent behavior...")
    print("\nScenario: Agent monitors CRO price and auto-buys if < $10\n")
    
    # Test different price thresholds
    thresholds = [1.0, 5.0, 10.0, 100.0]
    for threshold in thresholds:
        decision = await data_layer.check_buy_condition("CRO_USD", max_price=threshold)
        
        print(f"Threshold: ${threshold:.2f}")
        if decision['should_buy']:
            print(f"  ✅ BUY TRIGGERED - Price ${decision['current_price']:.6f} < ${threshold:.2f}")
            print(f"     Savings: ${decision['price_difference']:.6f} ({decision['price_difference_percent']:.1f}%)")
        else:
            print(f"  ⏸️  WAIT - Price ${decision['current_price']:.6f} > ${threshold:.2f}")
            print(f"     Need: ${-decision['price_difference']:.6f} drop ({-decision['price_difference_percent']:.1f}%)")
        print()
    
    # =========================================================================
    # Summary
    # =========================================================================
    print("\n" + "="*80)
    print("✅ STEP 6 DEMO COMPLETE - MCP INTEGRATION SUCCESSFUL")
    print("="*80 + "\n")
    
    print("Summary:")
    print(f"  ✅ Crypto.com MCP Client: Fetching real-time prices")
    print(f"  ✅ Data Virtualization Layer: Unified data access with caching")
    print(f"  ✅ Market Data Agent: Integrated with MCP for live crypto data")
    print(f"  ✅ Autonomous Decision-Making: Buy conditions based on real prices")
    print(f"  ✅ Performance: {stats['avg_latency_ms']:.0f}ms avg latency, {stats['cache_hit_rate_percent']:.1f}% cache hit rate")
    print("\nKey Features:")
    print("  🔹 Real-time cryptocurrency price data from Crypto.com")
    print("  🔹 Intelligent caching for performance optimization")
    print("  🔹 Unified API for multiple data sources")
    print("  🔹 Dynamic price threshold alerts")
    print("  🔹 Autonomous buy/sell decision logic")
    print("  🔹 Market snapshot and trending analysis")
    print("\nNext Steps:")
    print("  → Set AUTO_PURCHASE_ENABLED=true to enable autonomous buying")
    print("  → Set AUTO_BUY_THRESHOLD_USD=10.0 to configure price threshold")
    print("  → Run autonomous_payment_agent.py for live autonomous payments")
    print()


if __name__ == "__main__":
    asyncio.run(demo_mcp_integration())
