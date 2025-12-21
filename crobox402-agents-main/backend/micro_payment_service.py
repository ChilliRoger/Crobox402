"""
Micro-Payment Service for Crobox402
Handles recurring payments for monitoring, alerts, and premium features
"""

import os
import hashlib
from typing import Dict, Any, Optional
from web3 import Web3
from eth_account import Account
from loguru import logger
import json


class MicroPaymentService:
    """Manages micro-payment intents and execution on PaymentGateway contract"""
    
    def __init__(
        self,
        rpc_url: str,
        contract_address: str,
        private_key: Optional[str] = None
    ):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        self.contract_address = Web3.to_checksum_address(contract_address)
        
        # Load contract ABI
        self.contract = self._load_contract()
        
        # Setup executor account
        if private_key:
            self.account = Account.from_key(private_key)
            logger.info(f"✅ Executor account: {self.account.address}")
        else:
            self.account = None
            logger.warning("⚠️  No private key provided - read-only mode")
        
        # Feature types and their hashes
        self.features = {
            "price_monitoring": self.w3.keccak(text="price_monitoring"),
            "nft_alert": self.w3.keccak(text="nft_alert"),
            "conditional_purchase": self.w3.keccak(text="conditional_purchase")
        }
        
        logger.info(f"✅ MicroPaymentService initialized")
        logger.info(f"   Contract: {self.contract_address}")
        logger.info(f"   Network: {self.w3.eth.chain_id}")
    
    def _load_contract(self):
        """Load contract ABI from artifacts"""
        try:
            artifact_path = os.path.join(
                os.path.dirname(__file__),
                "..", "contracts", "artifacts", "contracts",
                "PaymentGateway.sol", "PaymentGateway.json"
            )
            
            with open(artifact_path, 'r') as f:
                artifact = json.load(f)
                abi = artifact['abi']
            
            return self.w3.eth.contract(
                address=self.contract_address,
                abi=abi
            )
        except Exception as e:
            logger.error(f"Failed to load contract ABI: {e}")
            # Minimal ABI for basic operations
            minimal_abi = [
                {
                    "inputs": [{"internalType": "bytes32", "name": "intentId", "type": "bytes32"}],
                    "name": "executeMicroPayment",
                    "outputs": [],
                    "stateMutability": "nonpayable",
                    "type": "function"
                },
                {
                    "inputs": [{"internalType": "bytes32", "name": "intentId", "type": "bytes32"}],
                    "name": "getMicroIntent",
                    "outputs": [{
                        "components": [
                            {"internalType": "bytes32", "name": "intentId", "type": "bytes32"},
                            {"internalType": "address", "name": "payer", "type": "address"},
                            {"internalType": "address", "name": "payee", "type": "address"},
                            {"internalType": "address", "name": "token", "type": "address"},
                            {"internalType": "uint256", "name": "amountPerCycle", "type": "uint256"},
                            {"internalType": "uint256", "name": "maxCycles", "type": "uint256"},
                            {"internalType": "uint256", "name": "executedCycles", "type": "uint256"},
                            {"internalType": "uint256", "name": "depositedAmount", "type": "uint256"},
                            {"internalType": "uint256", "name": "createdAt", "type": "uint256"},
                            {"internalType": "uint8", "name": "status", "type": "uint8"},
                            {"internalType": "bytes32", "name": "purposeHash", "type": "bytes32"}
                        ],
                        "internalType": "struct PaymentGateway.MicroIntent",
                        "name": "",
                        "type": "tuple"
                    }],
                    "stateMutability": "view",
                    "type": "function"
                }
            ]
            return self.w3.eth.contract(
                address=self.contract_address,
                abi=minimal_abi
            )
    
    def generate_intent_id(self, payer_address: str, feature_type: str) -> bytes:
        """Generate unique intent ID"""
        data = f"{payer_address}:{feature_type}:{os.urandom(8).hex()}"
        return self.w3.keccak(text=data)
    
    def get_feature_hash(self, feature_type: str) -> bytes:
        """Get purpose hash for feature type"""
        if feature_type in self.features:
            return self.features[feature_type]
        return self.w3.keccak(text=feature_type)
    
    async def get_feature_price(self, feature_type: str) -> Dict[str, Any]:
        """Get current pricing for a feature"""
        try:
            purpose_hash = self.get_feature_hash(feature_type)
            price_data = self.contract.functions.getFeaturePrice(purpose_hash).call()
            
            return {
                "feature": feature_type,
                "price_in_cro": self.w3.from_wei(price_data[0], 'ether'),
                "price_in_usdc": price_data[1] / 1e6,  # USDC has 6 decimals
                "enabled": price_data[2]
            }
        except Exception as e:
            logger.error(f"Failed to get feature price: {e}")
            return None
    
    async def create_micro_intent_data(
        self,
        payer_address: str,
        feature_type: str,
        cycles: int,
        use_cro: bool = True
    ) -> Dict[str, Any]:
        """Generate data for creating a micro-payment intent"""
        try:
            # Get feature pricing
            pricing = await self.get_feature_price(feature_type)
            if not pricing or not pricing['enabled']:
                raise ValueError(f"Feature {feature_type} not available")
            
            # Generate intent ID
            intent_id = self.generate_intent_id(payer_address, feature_type)
            purpose_hash = self.get_feature_hash(feature_type)
            
            # Calculate amounts
            if use_cro:
                amount_per_cycle = self.w3.to_wei(pricing['price_in_cro'], 'ether')
                token_address = "0x0000000000000000000000000000000000000000"
            else:
                # USDC (6 decimals)
                amount_per_cycle = int(pricing['price_in_usdc'] * 1e6)
                token_address = self.contract.functions.usdcToken().call()
            
            total_deposit = amount_per_cycle * cycles
            
            # Get backend payee address (platform wallet)
            payee_address = self.contract.functions.platformWallet().call()
            
            return {
                "intent_id": "0x" + intent_id.hex(),
                "payee": payee_address,
                "token": token_address,
                "amount_per_cycle": amount_per_cycle,
                "max_cycles": cycles,
                "purpose_hash": "0x" + purpose_hash.hex(),
                "total_deposit": total_deposit,
                "feature_type": feature_type,
                "use_cro": use_cro
            }
        except Exception as e:
            logger.error(f"Failed to create micro-intent data: {e}")
            raise
    
    async def get_micro_intent(self, intent_id: str) -> Optional[Dict[str, Any]]:
        """Get micro-intent details from contract"""
        try:
            intent_id_bytes = bytes.fromhex(intent_id.replace("0x", ""))
            intent_data = self.contract.functions.getMicroIntent(intent_id_bytes).call()
            
            return {
                "intent_id": "0x" + intent_data[0].hex(),
                "payer": intent_data[1],
                "payee": intent_data[2],
                "token": intent_data[3],
                "amount_per_cycle": intent_data[4],
                "max_cycles": intent_data[5],
                "executed_cycles": intent_data[6],
                "deposited_amount": intent_data[7],
                "created_at": intent_data[8],
                "status": intent_data[9],  # 0=Active, 1=Paused, 2=Completed, 3=Cancelled
                "purpose_hash": "0x" + intent_data[10].hex()
            }
        except Exception as e:
            logger.error(f"Failed to get micro-intent: {e}")
            return None
    
    async def execute_micro_payment(self, intent_id: str) -> Optional[str]:
        """Execute a micro-payment cycle (requires executor role)"""
        if not self.account:
            raise ValueError("No private key configured - cannot execute transactions")
        
        try:
            # Get intent data first
            intent = await self.get_micro_intent(intent_id)
            if not intent:
                raise ValueError(f"Intent {intent_id} not found")
            
            # Check if execution is possible
            if intent['status'] != 0:  # Not active
                raise ValueError(f"Intent not active (status: {intent['status']})")
            
            if intent['executed_cycles'] >= intent['max_cycles']:
                raise ValueError("All cycles completed")
            
            if intent['deposited_amount'] < intent['amount_per_cycle']:
                raise ValueError("Insufficient deposit")
            
            logger.info(f"Executing micro-payment for intent {intent_id}")
            logger.info(f"  Cycle: {intent['executed_cycles'] + 1}/{intent['max_cycles']}")
            logger.info(f"  Amount: {self.w3.from_wei(intent['amount_per_cycle'], 'ether')} CRO")
            
            # Build transaction
            intent_id_bytes = bytes.fromhex(intent_id.replace("0x", ""))
            
            tx = self.contract.functions.executeMicroPayment(intent_id_bytes).build_transaction({
                'from': self.account.address,
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'gas': 200000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            
            logger.info(f"✅ Transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            if receipt['status'] == 1:
                logger.info(f"✅ Micro-payment executed successfully")
                logger.info(f"   Gas used: {receipt['gasUsed']}")
                return tx_hash.hex()
            else:
                logger.error(f"❌ Transaction failed")
                return None
                
        except Exception as e:
            logger.error(f"Failed to execute micro-payment: {e}")
            raise
    
    def is_executor(self, address: str) -> bool:
        """Check if address has executor role"""
        try:
            return self.contract.functions.isExecutor(
                Web3.to_checksum_address(address)
            ).call()
        except Exception as e:
            logger.error(f"Failed to check executor role: {e}")
            return False
    
    async def cancel_micro_intent(self, intent_id: str) -> Optional[str]:
        """Cancel a micro-payment intent and refund remaining deposit"""
        if not self.account:
            raise ValueError("No private key configured - cannot execute transactions")
        
        try:
            intent_id_bytes = bytes.fromhex(intent_id.replace("0x", ""))
            
            logger.info(f"Cancelling micro-payment intent {intent_id}")
            
            # Build transaction
            tx = self.contract.functions.cancelMicroIntent(intent_id_bytes).build_transaction({
                'from': self.account.address,
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'gas': 150000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            # Sign and send
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            
            logger.info(f"✅ Cancellation transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            if receipt['status'] == 1:
                logger.info(f"✅ Intent cancelled successfully")
                return tx_hash.hex()
            else:
                logger.error(f"❌ Cancellation failed")
                return None
                
        except Exception as e:
            logger.error(f"Failed to cancel intent: {e}")
            raise


# Global instance
micro_payment_service: Optional[MicroPaymentService] = None


def initialize_micro_payments(
    rpc_url: str,
    contract_address: str,
    private_key: Optional[str] = None
) -> MicroPaymentService:
    """Initialize the global micro-payment service"""
    global micro_payment_service
    
    micro_payment_service = MicroPaymentService(
        rpc_url=rpc_url,
        contract_address=contract_address,
        private_key=private_key
    )
    
    return micro_payment_service


def get_micro_payment_service() -> MicroPaymentService:
    """Get the global micro-payment service instance"""
    if micro_payment_service is None:
        raise RuntimeError("MicroPaymentService not initialized")
    return micro_payment_service
