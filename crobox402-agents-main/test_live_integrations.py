"""
Test Live Integrations: OpenSea + Chainlink
"""
import sys
sys.path.insert(0, 'E:/Crobox402/crobox402-agents-main')

from backend.price_service import get_price_service
import asyncio

async def test_live_services():
    print('='*70)
    print('🧪 TESTING LIVE INTEGRATIONS')
    print('='*70)
    
    price_service = get_price_service()
    
    # Test 1: NFT Prices via OpenSea
    print('\n1️⃣ TESTING NFT PRICES (OpenSea API)')
    print('-'*70)
    
    nft_collections = ['BAYC', 'AZUKI', 'MAYC', 'DOODLES']
    for collection in nft_collections:
        try:
            price_data = await price_service.get_nft_floor_price(collection)
            if price_data:
                print(f'✅ {collection}:')
                print(f'   Floor: ${price_data["price"]:,.2f} ({price_data.get("price_eth", 0):.4f} ETH)')
                print(f'   Owners: {price_data.get("num_owners", "N/A"):,}')
                print(f'   Source: {price_data["source"]} (LIVE)')
            else:
                print(f'❌ {collection}: Failed to fetch')
        except Exception as e:
            print(f'❌ {collection}: Error - {e}')
    
    # Test 2: RWA Prices via Chainlink
    print('\n\n2️⃣ TESTING RWA PRICES (Chainlink + CoinGecko)')
    print('-'*70)
    
    rwa_assets = [
        'rwa_gold_001',     # 10 grams gold
        'rwa_gold_100g',    # 100 grams gold
        'rwa_oil_001',      # 1 barrel oil
        'rwa_silver_001',   # 100 grams silver
    ]
    
    for asset_id in rwa_assets:
        try:
            price_data = await price_service.get_rwa_price(asset_id)
            if price_data:
                print(f'✅ {asset_id}:')
                print(f'   Price: ${price_data["price"]:,.2f}')
                print(f'   Commodity: {price_data.get("commodity", "N/A")}')
                print(f'   Amount: {price_data.get("amount", "N/A")} {price_data.get("unit", "")}')
                print(f'   Source: {price_data["source"]} (LIVE)')
            else:
                print(f'❌ {asset_id}: Not found')
        except Exception as e:
            print(f'❌ {asset_id}: Error - {e}')
    
    # Test 3: Crypto Prices (baseline)
    print('\n\n3️⃣ TESTING CRYPTO PRICES (Binance/CoinGecko)')
    print('-'*70)
    
    cryptos = ['CRO', 'BTC', 'ETH']
    for symbol in cryptos:
        price_data = await price_service.get_crypto_price(symbol)
        if price_data:
            print(f'✅ {symbol}: ${price_data["price"]:.2f} from {price_data["source"]} (LIVE)')
    
    print('\n' + '='*70)
    print('📊 INTEGRATION TEST COMPLETE')
    print('='*70)

if __name__ == "__main__":
    asyncio.run(test_live_services())
