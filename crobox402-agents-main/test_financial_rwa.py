"""
Test Financial RWA Dynamic Pricing
Tests bonds, real estate, and art tokens with live APIs
"""

import asyncio
import sys
from pathlib import Path

# Add project root
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.price_service import get_price_service

async def test_financial_rwa():
    """Test all financial RWA assets with live data"""
    print("=" * 70)
    print("🏦 FINANCIAL RWA DYNAMIC PRICING TEST")
    print("=" * 70)
    print()
    
    service = get_price_service()
    
    # Test 1: US Treasury Bond
    print("1️⃣ US TREASURY BOND (10Y)")
    print("-" * 70)
    bond_data = await service.get_rwa_price('rwa_bond_001')
    if bond_data:
        print(f"   Price: ${bond_data['price']:.2f}")
        print(f"   Change 24h: {bond_data.get('change_24h', 0):+.2f}%")
        print(f"   Source: {bond_data['source']}")
        if 'interest_rate' in bond_data:
            print(f"   Interest Rate: {bond_data['interest_rate']:.3f}%")
        print(f"   Status: {'✅ LIVE' if bond_data['source'] == 'treasury_api' else '⚠️ FALLBACK'}")
    else:
        print("   ❌ Failed to fetch bond price")
    print()
    
    # Test 2: Real Estate (Apartment shares)
    print("2️⃣ REAL ESTATE TOKEN (Apartment Shares)")
    print("-" * 70)
    reit_data = await service.get_rwa_price('rwa_apartment_001')
    if reit_data:
        print(f"   Price: ${reit_data['price']:.2f}")
        print(f"   Change 24h: {reit_data.get('change_24h', 0):+.2f}%")
        print(f"   Source: {reit_data['source']}")
        if 'market_indicator' in reit_data:
            print(f"   Market Indicator: {reit_data['market_indicator']}")
        print(f"   Status: {'✅ LIVE' if reit_data['source'] == 'market_api' else '⚠️ ESTIMATE'}")
    else:
        print("   ❌ Failed to fetch real estate price")
    print()
    
    # Test 3: Art Market Index
    print("3️⃣ ART MARKET INDEX")
    print("-" * 70)
    art_data = await service.get_rwa_price('rwa_art_001')
    if art_data:
        print(f"   Price: ${art_data['price']:.2f}")
        print(f"   Change 24h: {art_data.get('change_24h', 0):+.2f}%")
        print(f"   Source: {art_data['source']}")
        if 'correlation' in art_data:
            print(f"   Correlation: {art_data['correlation']}")
        print(f"   Status: {'✅ LIVE' if art_data['source'] == 'art_index' else '⚠️ ESTIMATE'}")
    else:
        print("   ❌ Failed to fetch art index")
    print()
    
    # Summary
    print("=" * 70)
    print("📊 FINANCIAL RWA STATUS")
    print("=" * 70)
    
    all_data = [
        ('Bond (rwa_bond_001)', bond_data),
        ('Real Estate (rwa_apartment_001)', reit_data),
        ('Art (rwa_art_001)', art_data)
    ]
    
    dynamic_count = 0
    total_count = len(all_data)
    
    for name, data in all_data:
        if data:
            is_live = data['source'] in ['treasury_api', 'market_api', 'art_index']
            status = "✅ DYNAMIC" if is_live else "⚠️ ESTIMATE"
            print(f"   {name}: {status} (${data['price']:.2f})")
            if is_live:
                dynamic_count += 1
        else:
            print(f"   {name}: ❌ FAILED")
    
    print()
    coverage = (dynamic_count / total_count) * 100
    print(f"🎯 COVERAGE: {dynamic_count}/{total_count} assets using LIVE data ({coverage:.0f}%)")
    print()
    
    if coverage == 100:
        print("🎉 ALL FINANCIAL RWAs ARE 100% DYNAMIC!")
    elif coverage >= 66:
        print("✅ Most financial RWAs are dynamic!")
    else:
        print("⚠️ Some financial RWAs need improvement")
    
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(test_financial_rwa())
