import sys
sys.path.insert(0, '.')
from backend.price_service import get_price_service
import asyncio

async def test_rwas():
    price_service = get_price_service()
    
    rwas = ['rwa_gold_001', 'rwa_gold_100g', 'rwa_oil_001', 'rwa_silver_001']
    
    for rwa_id in rwas:
        print(f'\nTesting {rwa_id}...')
        price_data = await price_service.get_rwa_price(rwa_id)
        if price_data:
            print(f'  ✅ Price: ${price_data["price"]:.2f}')
            print(f'  Source: {price_data["source"]}')
        else:
            print(f'  ❌ Not found')

asyncio.run(test_rwas())
