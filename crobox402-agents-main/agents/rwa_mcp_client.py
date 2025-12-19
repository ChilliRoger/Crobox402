"""
RWA (Real-World Asset) MCP Client
Query RWA Registry contract for tokenized real-world assets
"""

from web3 import Web3
from typing import List, Dict, Optional
from pathlib import Path
import json
import os
from dotenv import load_dotenv
from loguru import logger
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.chainlink_price_feed_client import ChainlinkPriceFeedClient

load_dotenv()


class RWAMCPClient:
    """
    Client for querying RWA Registry contract
    Provides access to tokenized real-world assets (real estate, commodities, bonds)
    """
    
    def __init__(self):
        """Initialize RWA client with deployed contract"""
        self.rpc_url = os.getenv('CRONOS_RPC_URL', 'https://evm-t3.cronos.org')
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        
        # Load contract address and ABI
        self.contract_address = os.getenv('RWA_REGISTRY_ADDRESS')
        if not self.contract_address:
            # Try to load from deployment file
            deployment_path = Path(__file__).parent.parent / "contracts" / "RWARegistry_deployment.json"
            if deployment_path.exists():
                with open(deployment_path, 'r') as f:
                    deployment_data = json.load(f)
                    self.contract_address = deployment_data['contractAddress']
                    self.abi = deployment_data['abi']
                    logger.info(f"📄 Loaded RWA contract from deployment file")
            else:
                logger.warning("⚠️ RWA_REGISTRY_ADDRESS not found in .env or deployment file")
                self.contract = None
                return
        else:
            # Load ABI from deployment file if contract address is in .env
            deployment_path = Path(__file__).parent.parent / "contracts" / "RWARegistry_deployment.json"
            with open(deployment_path, 'r') as f:
                deployment_data = json.load(f)
                self.abi = deployment_data['abi']
        
        # Create contract instance
        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(self.contract_address),
            abi=self.abi
        )
        
        # Initialize price feed client for commodities
        self.price_client = ChainlinkPriceFeedClient(use_mainnet=False)
        
        # Asset type mapping
        self.asset_types = {
            0: "REAL_ESTATE",
            1: "GOLD",
            2: "OIL",
            3: "BOND",
            4: "COMMODITY",
            5: "OTHER"
        }
        
        logger.success(f"✅ RWA Client connected to {self.contract_address[:10]}...")
    
    async def get_rwa(self, token_id: int) -> Optional[Dict]:
        """
        Get RWA details by token ID
        
        Args:
            token_id: RWA token ID
        
        Returns:
            Dict with RWA details
        """
        if not self.contract:
            logger.error("❌ RWA contract not initialized")
            return None
        
        try:
            # Get RWA metadata from contract
            rwa_data = self.contract.functions.rwas(token_id).call()
            
            # Get owner
            owner = self.contract.functions.ownerOf(token_id).call()
            
            # Parse RWA data
            rwa = {
                "tokenId": token_id,
                "assetType": self.asset_types.get(rwa_data[0], "UNKNOWN"),
                "name": rwa_data[1],
                "location": rwa_data[2],
                "valuation": rwa_data[3] / 1_000_000,  # Convert from 6 decimals to USD
                "tokenizedAmount": rwa_data[4],
                "documentHash": rwa_data[5],
                "priceOracle": rwa_data[6],
                "isActive": rwa_data[7],
                "createdAt": rwa_data[8],
                "updatedAt": rwa_data[9],
                "owner": owner
            }
            
            # If commodity with price oracle, get live price
            if rwa["assetType"] in ["GOLD", "OIL", "COMMODITY"]:
                live_valuation = await self._get_live_commodity_valuation(rwa)
                if live_valuation:
                    rwa["liveValuation"] = live_valuation
                    rwa["valuationSource"] = "chainlink"
            
            return rwa
        
        except Exception as e:
            logger.error(f"❌ Error fetching RWA {token_id}: {e}")
            return None
    
    async def search_rwas(
        self,
        asset_type: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        location: Optional[str] = None
    ) -> List[Dict]:
        """
        Search RWAs by criteria
        
        Args:
            asset_type: Filter by type (REAL_ESTATE, GOLD, OIL, etc.)
            min_price: Minimum price in USD
            max_price: Maximum price in USD
            location: Filter by location (partial match)
        
        Returns:
            List of matching RWAs
        """
        if not self.contract:
            return []
        
        try:
            # Get total RWAs
            total = self.contract.functions.totalRWAs().call()
            
            results = []
            
            # If filtering by type, get only those tokens
            if asset_type and asset_type.upper() in self.asset_types.values():
                # Get asset type enum value
                type_enum = [k for k, v in self.asset_types.items() if v == asset_type.upper()][0]
                token_ids = self.contract.functions.getRWAsByType(type_enum).call()
            else:
                # Get all token IDs
                token_ids = list(range(1, total + 1))
            
            # Fetch and filter each RWA
            for token_id in token_ids:
                rwa = await self.get_rwa(token_id)
                if not rwa or not rwa["isActive"]:
                    continue
                
                # Apply filters
                if min_price and rwa["valuation"] < min_price:
                    continue
                if max_price and rwa["valuation"] > max_price:
                    continue
                if location and location.lower() not in rwa["location"].lower():
                    continue
                
                results.append(rwa)
            
            logger.info(f"🔍 Found {len(results)} RWAs matching criteria")
            return results
        
        except Exception as e:
            logger.error(f"❌ Error searching RWAs: {e}")
            return []
    
    async def get_rwas_by_type(self, asset_type: str) -> List[Dict]:
        """Get all RWAs of a specific type"""
        return await self.search_rwas(asset_type=asset_type)
    
    async def _get_live_commodity_valuation(self, rwa: Dict) -> Optional[float]:
        """Get live valuation for commodity RWAs using Chainlink/CoinGecko"""
        try:
            commodity_type = rwa["assetType"]
            amount = rwa["tokenizedAmount"]
            
            # Get current price from Chainlink/CoinGecko
            valuation = await self.price_client.get_commodity_valuation(
                commodity_type,
                amount
            )
            
            return valuation
        
        except Exception as e:
            logger.warning(f"⚠️ Could not get live valuation: {e}")
            return None
    
    async def get_all_rwas(self) -> List[Dict]:
        """Get all active RWAs"""
        return await self.search_rwas()
    
    async def get_rwa_summary(self) -> Dict:
        """Get summary statistics of RWA registry"""
        if not self.contract:
            return {}
        
        try:
            total = self.contract.functions.totalRWAs().call()
            
            # Get all RWAs
            all_rwas = await self.get_all_rwas()
            
            # Calculate statistics
            by_type = {}
            total_value = 0
            
            for rwa in all_rwas:
                asset_type = rwa["assetType"]
                by_type[asset_type] = by_type.get(asset_type, 0) + 1
                
                # Use live valuation if available
                value = rwa.get("liveValuation", rwa["valuation"])
                total_value += value
            
            return {
                "totalAssets": total,
                "activeAssets": len(all_rwas),
                "assetsByType": by_type,
                "totalValue": total_value,
                "contractAddress": self.contract_address
            }
        
        except Exception as e:
            logger.error(f"❌ Error getting summary: {e}")
            return {}


# Example usage
async def main():
    """Test RWA MCP client"""
    logger.info("🧪 Testing RWA MCP Client")
    logger.info("=" * 60)
    
    client = RWAMCPClient()
    
    # Get summary
    summary = await client.get_rwa_summary()
    logger.info(f"📊 RWA Registry Summary:")
    logger.info(f"   Total Assets: {summary.get('totalAssets', 0)}")
    logger.info(f"   Active Assets: {summary.get('activeAssets', 0)}")
    logger.info(f"   Total Value: ${summary.get('totalValue', 0):,.2f}")
    logger.info(f"   By Type: {summary.get('assetsByType', {})}")
    
    # Get real estate
    logger.info("\n🏠 Real Estate Assets:")
    real_estate = await client.get_rwas_by_type("REAL_ESTATE")
    for rwa in real_estate:
        logger.info(f"   • {rwa['name']}: ${rwa['valuation']:,.2f}")
    
    # Get commodities
    logger.info("\n💰 Commodity Assets:")
    gold = await client.get_rwas_by_type("GOLD")
    for rwa in gold:
        live_val = rwa.get("liveValuation", rwa["valuation"])
        logger.info(f"   • {rwa['name']}: ${live_val:,.2f} (live)")
    
    oil = await client.get_rwas_by_type("OIL")
    for rwa in oil:
        live_val = rwa.get("liveValuation", rwa["valuation"])
        logger.info(f"   • {rwa['name']}: ${live_val:,.2f} (live)")
    
    logger.success("=" * 60)
    logger.success("✅ RWA MCP Client test complete!")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
