import sys
sys.path.insert(0, '.')
from agents.chainlink_price_feed_client import ChainlinkPriceFeedClient
import asyncio

async def test():
    client = ChainlinkPriceFeedClient()
    
    # Test gold
    gold_data = await client.get_price('GOLD')
    if gold_data:
        print(f'Gold Price: ${gold_data["price"]:.2f}/oz from {gold_data["source"]}')
        gold_val = await client.get_commodity_valuation('GOLD', 10)
        if gold_val:
            print(f'10g Gold: ${gold_val:.2f}')
    else:
        print('Gold: Not found')
    
    # Test silver
    silver_data = await client.get_price('SILVER')
    if silver_data:
        print(f'Silver Price: ${silver_data["price"]:.2f}/oz from {silver_data["source"]}')
    else:
        print('Silver: Not found')
    
    # Test oil
    oil_data = await client.get_price('OIL')
    if oil_data:
        print(f'Oil Price: ${oil_data["price"]:.2f}/barrel from {oil_data["source"]}')
    else:
        print('Oil: Not found')

asyncio.run(test())
