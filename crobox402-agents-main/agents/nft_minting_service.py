"""
NFT Minting Service for Testnet
Mints ERC-721 tokens in RWARegistry for purchased NFTs
Displays in MetaMask on Cronos Testnet
"""

import os
import json
from typing import Optional, Dict, Any
from pathlib import Path
from web3 import Web3
from eth_account import Account
from dotenv import load_dotenv

load_dotenv()


class NFTMintingService:
    """Service for minting testnet NFTs to user wallets"""
    
    def __init__(self):
        # Web3 setup
        self.cronos_rpc = os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
        self.w3 = Web3(Web3.HTTPProvider(self.cronos_rpc))
        self.chain_id = int(os.getenv("CRONOS_CHAIN_ID", "338"))
        
        # Load contract addresses and ABI
        deployment_path = Path(__file__).parent.parent / "contracts" / "deployments" / "cronos-testnet-deployment.json"
        if deployment_path.exists():
            with open(deployment_path) as f:
                deployment = json.load(f)
                self.rwa_registry_address = deployment.get("rwaRegistry", {}).get("address")
        else:
            self.rwa_registry_address = os.getenv("RWA_REGISTRY_ADDRESS")
        
        # Load RWARegistry ABI
        abi_path = Path(__file__).parent.parent / "contracts" / "artifacts" / "contracts" / "RWARegistry.sol" / "RWARegistry.json"
        if abi_path.exists():
            with open(abi_path) as f:
                contract_json = json.load(f)
                self.rwa_registry_abi = contract_json["abi"]
        else:
            self.rwa_registry_abi = []
        
        # Backend wallet for minting (contract owner)
        self.backend_private_key = os.getenv("CRONOS_PRIVATE_KEY", "")
        if self.backend_private_key:
            self.backend_account = Account.from_key(self.backend_private_key)
        else:
            self.backend_account = None
    
    def get_rwa_registry_contract(self):
        """Get RWARegistry contract instance"""
        if not self.rwa_registry_address or not self.rwa_registry_abi:
            raise ValueError("RWARegistry contract not configured")
        
        return self.w3.eth.contract(
            address=Web3.to_checksum_address(self.rwa_registry_address),
            abi=self.rwa_registry_abi
        )
    
    async def mint_nft(
        self,
        to_address: str,
        collection_name: str,
        token_id_suffix: Optional[int] = None,
        price_cro: float = 1.0
    ) -> Dict[str, Any]:
        """
        Mint an NFT to user's wallet address
        
        Args:
            to_address: User's wallet address
            collection_name: NFT collection name
            token_id_suffix: Optional specific token ID number
            price_cro: Price in CRO (for metadata)
            
        Returns:
            Dictionary with minting result
        """
        try:
            if not self.backend_account:
                return {
                    "success": False,
                    "error": "Backend wallet not configured"
                }
            
            contract = self.get_rwa_registry_contract()
            
            # Prepare NFT name
            nft_name = f"{collection_name} #{token_id_suffix or 'New'}"
            
            # Prepare transaction
            tx = contract.functions.mintMockNFT(
                Web3.to_checksum_address(to_address),
                6,  # AssetType.NFT_COLLECTION
                nft_name,
                self.w3.to_wei(price_cro, 'ether')
            ).build_transaction({
                'from': self.backend_account.address,
                'nonce': self.w3.eth.get_transaction_count(self.backend_account.address),
                'gas': 300000,
                'gasPrice': self.w3.eth.gas_price,
                'chainId': self.chain_id
            })
            
            # Sign and send transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.backend_private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            # Wait for receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if receipt['status'] != 1:
                return {
                    "success": False,
                    "error": "Transaction failed on-chain"
                }
            
            # Get token ID from event logs
            # Look for Transfer event
            token_id = None
            for log in receipt['logs']:
                try:
                    # Transfer event signature: Transfer(address indexed from, address indexed to, uint256 indexed tokenId)
                    if len(log['topics']) >= 4 and log['topics'][0].hex() == self.w3.keccak(text="Transfer(address,address,uint256)").hex():
                        token_id = int(log['topics'][3].hex(), 16)
                        break
                except:
                    continue
            
            return {
                "success": True,
                "token_id": token_id,
                "nft_name": nft_name,
                "to_address": to_address,
                "tx_hash": tx_hash.hex(),
                "block_number": receipt['blockNumber'],
                "contract_address": self.rwa_registry_address,
                "message": f"NFT minted successfully: {nft_name}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to mint NFT: {str(e)}"
            }
    
    async def check_ownership(self, token_id: int) -> Dict[str, Any]:
        """Check who owns a specific token"""
        try:
            contract = self.get_rwa_registry_contract()
            owner = contract.functions.ownerOf(token_id).call()
            
            return {
                "success": True,
                "token_id": token_id,
                "owner": owner
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_nft_metadata(self, token_id: int) -> Dict[str, Any]:
        """Get metadata for a token"""
        try:
            contract = self.get_rwa_registry_contract()
            
            # Call getRWAMetadata
            metadata = contract.functions.getRWAMetadata(token_id).call()
            
            # Parse metadata struct
            # (assetType, name, location, valuation, tokenizedAmount, documentHash, priceOracle, isActive, createdAt, updatedAt)
            return {
                "success": True,
                "token_id": token_id,
                "asset_type": metadata[0],
                "name": metadata[1],
                "location": metadata[2],
                "valuation": metadata[3],
                "is_active": metadata[7],
                "created_at": metadata[8]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


# Singleton instance
_minting_service = None


def get_minting_service() -> NFTMintingService:
    """Get or create minting service singleton"""
    global _minting_service
    if _minting_service is None:
        _minting_service = NFTMintingService()
    return _minting_service


# Demo
async def demo_minting():
    """Demo NFT minting"""
    import asyncio
    
    service = get_minting_service()
    
    print("🎨 NFT Minting Service Demo\n")
    
    # Mint NFT
    print("1. Minting test NFT...")
    result = await service.mint_nft(
        to_address="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266",
        collection_name="Lazy Ape Yacht Club",
        token_id_suffix=123,
        price_cro=1.5
    )
    
    if result["success"]:
        print(f"✅ NFT minted!")
        print(f"   Name: {result['nft_name']}")
        print(f"   Token ID: {result['token_id']}")
        print(f"   TX: {result['tx_hash'][:16]}...")
        print(f"   Contract: {result['contract_address']}")
        
        # Check ownership
        print(f"\n2. Checking ownership...")
        owner_result = await service.check_ownership(result['token_id'])
        if owner_result["success"]:
            print(f"✅ Owner: {owner_result['owner']}")
        
        # Get metadata
        print(f"\n3. Getting metadata...")
        metadata_result = await service.get_nft_metadata(result['token_id'])
        if metadata_result["success"]:
            print(f"✅ Name: {metadata_result['name']}")
            print(f"   Valuation: {service.w3.from_wei(metadata_result['valuation'], 'ether')} CRO")
    else:
        print(f"❌ Minting failed: {result['error']}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(demo_minting())
