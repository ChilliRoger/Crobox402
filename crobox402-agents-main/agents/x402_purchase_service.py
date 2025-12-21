"""
x402 Purchase Service
Handles NFT/RWA purchase intents with micro-payment protocol
Integrates with PaymentGateway smart contract
"""

import os
import json
import asyncio
from typing import Dict, Optional, Any
from datetime import datetime
from web3 import Web3
from eth_account import Account
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class X402PurchaseService:
    """Service for creating and executing x402 purchase intents"""
    
    def __init__(self):
        # Web3 setup
        self.cronos_rpc = os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
        self.w3 = Web3(Web3.HTTPProvider(self.cronos_rpc))
        self.chain_id = int(os.getenv("CRONOS_CHAIN_ID", "338"))
        
        # Load contract addresses
        deployment_path = Path(__file__).parent.parent / "contracts" / "deployments" / "cronos-testnet-deployment.json"
        if deployment_path.exists():
            with open(deployment_path) as f:
                deployment = json.load(f)
                self.payment_gateway_address = deployment.get("paymentGateway", {}).get("address")
                self.rwa_registry_address = deployment.get("rwaRegistry", {}).get("address")
        else:
            self.payment_gateway_address = os.getenv("PAYMENT_GATEWAY_ADDRESS")
            self.rwa_registry_address = os.getenv("RWA_REGISTRY_ADDRESS")
        
        # Load ABIs
        abi_path = Path(__file__).parent.parent / "contracts" / "artifacts" / "contracts" / "PaymentGateway.sol" / "PaymentGateway.json"
        if abi_path.exists():
            with open(abi_path) as f:
                contract_json = json.load(f)
                self.payment_gateway_abi = contract_json["abi"]
        else:
            self.payment_gateway_abi = []
        
        # Backend wallet for creating intents (not for signing user txs)
        self.backend_private_key = os.getenv("CRONOS_PRIVATE_KEY", "")
        if self.backend_private_key:
            self.backend_account = Account.from_key(self.backend_private_key)
        else:
            self.backend_account = None
        
        # Micro-fee constant
        self.MICRO_FEE = self.w3.to_wei(0.01, 'ether')  # 0.01 tCRO
        
    def get_payment_gateway_contract(self):
        """Get PaymentGateway contract instance"""
        if not self.payment_gateway_address or not self.payment_gateway_abi:
            raise ValueError("PaymentGateway contract not configured")
        
        return self.w3.eth.contract(
            address=Web3.to_checksum_address(self.payment_gateway_address),
            abi=self.payment_gateway_abi
        )
    
    async def create_purchase_intent(
        self,
        payer_address: str,
        asset_price: float,  # In tCRO
        asset_id: str,
        nft_contract: str,
        collection_name: str = "",
        token_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Create a purchase intent on-chain
        
        Args:
            payer_address: User's wallet address
            asset_price: NFT/RWA price in tCRO
            asset_id: Asset identifier
            nft_contract: NFT contract address (RWARegistry for testnet)
            collection_name: Human-readable collection name
            token_id: Optional token ID if already known
            
        Returns:
            Dictionary with intent details
        """
        try:
            contract = self.get_payment_gateway_contract()
            
            # Generate intent ID
            intent_id = self.w3.keccak(text=f"{payer_address}-{asset_id}-{datetime.now().timestamp()}")
            
            # Convert prices to wei
            micro_fee_wei = self.MICRO_FEE
            asset_price_wei = self.w3.to_wei(asset_price, 'ether')
            
            # Prepare transaction (user will sign this)
            tx_data = {
                "intent_id": intent_id.hex(),
                "payer": Web3.to_checksum_address(payer_address),
                "micro_fee": micro_fee_wei,
                "asset_price": asset_price_wei,
                "asset_id": self.w3.keccak(text=asset_id).hex(),
                "nft_contract": Web3.to_checksum_address(nft_contract),
                "collection": collection_name,
                "token_id": token_id,
                "total_cost": asset_price_wei + micro_fee_wei,
                "total_cost_cro": float(self.w3.from_wei(asset_price_wei + micro_fee_wei, 'ether')),
                "contract_address": self.payment_gateway_address,
                "chain_id": self.chain_id
            }
            
            # Generate EIP-712 typed data for MetaMask signing
            tx_data["eip712_data"] = self._generate_eip712_typed_data(
                intent_id.hex(),
                payer_address,
                micro_fee_wei,
                asset_price_wei,
                self.w3.keccak(text=asset_id).hex(),
                nft_contract
            )
            
            return {
                "success": True,
                "intent_id": intent_id.hex(),
                "tx_data": tx_data,
                "message": f"Purchase intent created for {collection_name or asset_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to create purchase intent: {str(e)}"
            }
    
    def _generate_eip712_typed_data(
        self,
        intent_id: str,
        payer: str,
        micro_fee: int,
        asset_price: int,
        asset_id: str,
        nft_contract: str
    ) -> Dict[str, Any]:
        """Generate EIP-712 typed data for MetaMask signature"""
        
        domain = {
            "name": "Crobox402PaymentGateway",
            "version": "1",
            "chainId": self.chain_id,
            "verifyingContract": self.payment_gateway_address
        }
        
        types = {
            "EIP712Domain": [
                {"name": "name", "type": "string"},
                {"name": "version", "type": "string"},
                {"name": "chainId", "type": "uint256"},
                {"name": "verifyingContract", "type": "address"}
            ],
            "PurchaseIntent": [
                {"name": "intentId", "type": "bytes32"},
                {"name": "payer", "type": "address"},
                {"name": "microFee", "type": "uint256"},
                {"name": "assetPrice", "type": "uint256"},
                {"name": "assetId", "type": "bytes32"},
                {"name": "nftContract", "type": "address"}
            ]
        }
        
        message = {
            "intentId": intent_id,
            "payer": payer,
            "microFee": str(micro_fee),
            "assetPrice": str(asset_price),
            "assetId": asset_id,
            "nftContract": nft_contract
        }
        
        return {
            "types": types,
            "primaryType": "PurchaseIntent",
            "domain": domain,
            "message": message
        }
    
    async def validate_nft_availability(
        self,
        collection_slug: str,
        token_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Validate NFT is available for purchase
        For testnet: Always return available with mock data
        For mainnet: Would query OpenSea API
        
        Args:
            collection_slug: OpenSea collection slug
            token_id: Optional specific token ID
            
        Returns:
            Dictionary with availability and price info
        """
        # For testnet demo, return mock data
        # In production, would query OpenSea /nfts/{contract}/{token_id} endpoint
        
        return {
            "available": True,
            "collection": collection_slug,
            "token_id": token_id or 1,
            "price_eth": 0.5,
            "price_usd": 1500,
            "price_cro": 7.5,  # Mock conversion
            "owner": self.rwa_registry_address,  # Mock: owned by RWARegistry
            "listed": True
        }
    
    async def get_purchase_intent_status(self, intent_id: str) -> Dict[str, Any]:
        """Get status of a purchase intent from contract"""
        try:
            contract = self.get_payment_gateway_contract()
            
            # Call getPurchaseIntent
            intent_data = contract.functions.getPurchaseIntent(
                bytes.fromhex(intent_id.replace("0x", ""))
            ).call()
            
            # Parse intent data
            # Assuming struct: (payer, microFee, assetPrice, assetId, nftContract, tokenId, status, createdAt)
            status_map = {0: "Pending", 1: "MicroFeePaid", 2: "Completed", 3: "Cancelled"}
            
            return {
                "success": True,
                "intent_id": intent_id,
                "payer": intent_data[0],
                "micro_fee": intent_data[1],
                "asset_price": intent_data[2],
                "status": status_map.get(intent_data[6], "Unknown"),
                "created_at": intent_data[7]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


# Singleton instance
_purchase_service = None


def get_purchase_service() -> X402PurchaseService:
    """Get or create purchase service singleton"""
    global _purchase_service
    if _purchase_service is None:
        _purchase_service = X402PurchaseService()
    return _purchase_service


# Demo/test
async def demo_purchase_service():
    """Demo purchase service"""
    service = get_purchase_service()
    
    print("🛒 x402 Purchase Service Demo\n")
    
    # Test purchase intent creation
    print("1. Creating purchase intent...")
    intent = await service.create_purchase_intent(
        payer_address="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266",
        asset_price=1.5,  # 1.5 tCRO
        asset_id="lazy-ape-123",
        nft_contract=service.rwa_registry_address or "0x0000000000000000000000000000000000000000",
        collection_name="Lazy Ape Yacht Club",
        token_id=123
    )
    
    if intent["success"]:
        print(f"✅ Intent created: {intent['intent_id'][:16]}...")
        print(f"   Total cost: {intent['tx_data']['total_cost_cro']:.4f} tCRO")
        print(f"   EIP-712 data prepared for MetaMask")
    else:
        print(f"❌ Failed: {intent['error']}")
    
    # Test availability check
    print("\n2. Checking NFT availability...")
    availability = await service.validate_nft_availability("lazy-ape-yacht-club", 123)
    print(f"✅ Available: {availability['available']}")
    print(f"   Price: {availability['price_cro']} tCRO")


if __name__ == "__main__":
    asyncio.run(demo_purchase_service())
