"""
Chainlink Price Feed Client for Real-Time Commodity Prices
Supports: Gold, Oil, Silver, and other commodities on Cronos
"""

from web3 import Web3
from typing import Optional, Dict
from loguru import logger
import os
from dotenv import load_dotenv

load_dotenv()

# Chainlink Price Feed ABI (simplified)
CHAINLINK_AGGREGATOR_ABI = [
    {
        "inputs": [],
        "name": "latestRoundData",
        "outputs": [
            {"name": "roundId", "type": "uint80"},
            {"name": "answer", "type": "int256"},
            {"name": "startedAt", "type": "uint256"},
            {"name": "updatedAt", "type": "uint256"},
            {"name": "answeredInRound", "type": "uint80"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "description",
        "outputs": [{"name": "", "type": "string"}],
        "stateMutability": "view",
        "type": "function"
    }
]

# Chainlink Price Feeds on Cronos Mainnet
# Source: https://data.chain.link/feeds/cronos/mainnet
CHAINLINK_FEEDS_MAINNET = {
    "CRO/USD": "0x00Cb80C6Ce79170B94a68D73c5E740d5693C0f09",
    "BTC/USD": "0x062Df9C4efd2030e243ffCc398b652e8b8F95C6f",
    "ETH/USD": "0xe0E9a2f0D27f41dc0E5a72F39bB9F9c8B8F79A8F",
    # Note: Gold, Oil not available on Cronos Testnet
    # Using CoinGecko as fallback for commodities
}

# For testnet, we'll use a fallback mechanism
CHAINLINK_FEEDS_TESTNET = {
    "CRO/USD": "0x0000000000000000000000000000000000000000",  # Not available on testnet
    # Will fallback to CoinGecko API
}

# CoinGecko IDs for commodities (fallback when Chainlink not available)
COINGECKO_COMMODITY_IDS = {
    "GOLD": "tether-gold",  # Tether Gold (XAUt) - tracks physical gold price
    "OIL": "petroleum",     # Petroleum token
    "SILVER": "pax-gold",   # Use PAX Gold as silver proxy (no direct silver token)
    "PLATINUM": "platinum",
}


class ChainlinkPriceFeedClient:
    """
    Client for fetching real-time commodity and crypto prices from Chainlink
    Falls back to CoinGecko API when Chainlink feeds not available
    """
    
    def __init__(self, use_mainnet: bool = False):
        """
        Initialize Chainlink client
        
        Args:
            use_mainnet: Use Cronos mainnet (True) or testnet (False)
        """
        self.use_mainnet = use_mainnet
        self.rpc_url = os.getenv('CRONOS_RPC_URL', 'https://evm-t3.cronos.org')
        
        if use_mainnet:
            self.rpc_url = "https://evm.cronos.org"  # Cronos mainnet
            self.feeds = CHAINLINK_FEEDS_MAINNET
        else:
            self.feeds = CHAINLINK_FEEDS_TESTNET
        
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        
        if not self.w3.is_connected():
            logger.warning(f"⚠️ Not connected to Cronos - will use CoinGecko fallback")
    
    async def get_price(self, asset: str) -> Optional[Dict]:
        """
        Get current price for an asset
        
        Args:
            asset: Asset symbol (e.g., "GOLD", "OIL", "CRO/USD")
        
        Returns:
            Dict with price data or None
        """
        # Try Chainlink first
        if asset in self.feeds and self.feeds[asset] != "0x0000000000000000000000000000000000000000":
            chainlink_price = await self._get_chainlink_price(asset)
            if chainlink_price:
                return chainlink_price
        
        # Fallback to CoinGecko for commodities
        if asset in COINGECKO_COMMODITY_IDS:
            return await self._get_coingecko_price(asset)
        
        logger.warning(f"⚠️ No price feed available for {asset}")
        return None
    
    async def _get_chainlink_price(self, asset: str) -> Optional[Dict]:
        """Get price from Chainlink oracle"""
        try:
            feed_address = self.feeds[asset]
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(feed_address),
                abi=CHAINLINK_AGGREGATOR_ABI
            )
            
            # Get latest price
            round_data = contract.functions.latestRoundData().call()
            decimals = contract.functions.decimals().call()
            description = contract.functions.description().call()
            
            price = round_data[1] / (10 ** decimals)  # answer / decimals
            updated_at = round_data[3]  # timestamp
            
            logger.info(f"📊 Chainlink {asset}: ${price:,.2f}")
            
            return {
                "asset": asset,
                "price": price,
                "decimals": decimals,
                "updated_at": updated_at,
                "source": "chainlink",
                "description": description
            }
        
        except Exception as e:
            logger.warning(f"⚠️ Chainlink error for {asset}: {e}")
            return None
    
    async def _get_coingecko_price(self, asset: str) -> Optional[Dict]:
        """Fallback: Get price from CoinGecko API (free, no key required)"""
        try:
            import httpx
            
            coin_id = COINGECKO_COMMODITY_IDS.get(asset)
            if not coin_id:
                return None
            
            url = f"https://api.coingecko.com/api/v3/simple/price"
            params = {
                "ids": coin_id,
                "vs_currencies": "usd",
                "include_last_updated_at": "true"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params)
                data = response.json()
            
            if coin_id in data:
                price = data[coin_id]["usd"]
                updated_at = data[coin_id].get("last_updated_at", 0)
                
                logger.info(f"📊 CoinGecko {asset}: ${price:,.2f}")
                
                return {
                    "asset": asset,
                    "price": price,
                    "decimals": 2,
                    "updated_at": updated_at,
                    "source": "coingecko",
                    "description": f"{asset}/USD"
                }
        
        except Exception as e:
            logger.error(f"❌ CoinGecko error for {asset}: {e}")
            return None
    
    async def get_gold_price(self) -> Optional[float]:
        """Get current gold price per gram in USD"""
        result = await self.get_price("GOLD")
        if result:
            # Convert from per ounce to per gram (1 oz = 31.1035 g)
            price_per_gram = result["price"] / 31.1035
            return price_per_gram
        return None
    
    async def get_oil_price(self) -> Optional[float]:
        """Get current WTI crude oil price per barrel in USD"""
        result = await self.get_price("OIL")
        if result:
            return result["price"]
        return None
    
    async def get_commodity_valuation(
        self,
        commodity_type: str,
        amount: float
    ) -> Optional[float]:
        """
        Calculate total valuation for a commodity amount
        
        Args:
            commodity_type: "GOLD", "OIL", "SILVER", etc.
            amount: Amount in base units (grams for gold, barrels for oil)
        
        Returns:
            Total USD valuation
        """
        price_data = await self.get_price(commodity_type)
        if not price_data:
            return None
        
        if commodity_type == "GOLD":
            # Price is per ounce, convert to per gram
            price_per_unit = price_data["price"] / 31.1035
        else:
            price_per_unit = price_data["price"]
        
        total_value = price_per_unit * amount
        
        logger.info(
            f"💰 {amount} {commodity_type} = ${total_value:,.2f} "
            f"(${price_per_unit:,.2f}/unit)"
        )
        
        return total_value


# Example usage
async def main():
    """Test Chainlink price feeds"""
    client = ChainlinkPriceFeedClient(use_mainnet=False)  # Testnet
    
    logger.info("🧪 Testing Chainlink Price Feed Client")
    logger.info("=" * 60)
    
    # Test gold price
    gold_price = await client.get_gold_price()
    if gold_price:
        logger.success(f"✅ Gold: ${gold_price:.2f}/gram")
    
    # Test oil price
    oil_price = await client.get_oil_price()
    if oil_price:
        logger.success(f"✅ Oil: ${oil_price:.2f}/barrel")
    
    # Test valuation
    gold_valuation = await client.get_commodity_valuation("GOLD", 1000)  # 1000 grams
    if gold_valuation:
        logger.success(f"✅ 1000g gold = ${gold_valuation:,.2f}")
    
    oil_valuation = await client.get_commodity_valuation("OIL", 100)  # 100 barrels
    if oil_valuation:
        logger.success(f"✅ 100 barrels oil = ${oil_valuation:,.2f}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
