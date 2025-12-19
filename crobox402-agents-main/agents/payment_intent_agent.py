"""
Payment Intent Agent - Generates x402 payment intents for asset purchases
Handles payment preparation, validation, and intent generation
"""

import hashlib
import time
from typing import Dict, Optional, List
from dataclasses import dataclass, asdict
from loguru import logger


@dataclass
class PaymentIntent:
    """Represents a payment intent for purchasing an asset"""
    payment_id: str  # Unique payment identifier
    asset_id: str
    asset_name: str
    amount: float
    currency: str
    chain: str
    status: str  # pending, ready, executed, failed
    payment_method: str  # x402, direct
    created_time: int  # Unix timestamp
    expiration_time: int  # Unix timestamp
    recipient_address: Optional[str] = None
    transaction_hash: Optional[str] = None
    metadata: Dict = None


class PaymentIntentAgent:
    """
    Generates and manages payment intents for x402 protocol
    Prepares payment requests for "buy on the go" commerce
    """
    
    def __init__(self, payment_address: str = None):
        self.payment_address = payment_address or "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"
        self.network = "cronos-testnet"
        self.intents = {}  # Store active intents
        logger.info(f"PaymentIntentAgent initialized for network: {self.network}")
    
    def create_intent(
        self, 
        asset_id: str, 
        asset_name: str, 
        amount: float, 
        currency: str = "USD",
        chain: str = "cronos",
        payment_method: str = "x402"
    ) -> PaymentIntent:
        """
        Create a new payment intent for an asset purchase
        
        Args:
            asset_id: Unique identifier for the asset
            asset_name: Name of the asset being purchased
            amount: Purchase amount
            currency: Currency (USD, CRO, etc.)
            chain: Blockchain network
            payment_method: Payment method (x402, direct)
            
        Returns:
            PaymentIntent object
        """
        logger.info(f"Creating payment intent for {asset_name} (${amount})")
        
        # Generate unique intent ID
        payment_id = self._generate_intent_id(asset_id, amount)
        
        # Calculate expiration (15 minutes from now)
        created_time = int(time.time())
        expiration_time = created_time + (15 * 60)
        
        intent = PaymentIntent(
            payment_id=payment_id,
            asset_id=asset_id,
            asset_name=asset_name,
            amount=amount,
            currency=currency,
            chain=chain,
            status="pending",
            payment_method=payment_method,
            created_time=created_time,
            expiration_time=expiration_time,
            recipient_address=self.payment_address,
            metadata={
                "network": self.network,
                "estimated_gas": "0.001 CRO",
                "protocol": "x402"
            }
        )
        
        # Store intent
        self.intents[payment_id] = intent
        
        logger.info(f"Payment intent created: {payment_id}")
        return intent
    
    def create_batch_intent(
        self, 
        assets: List[Dict],
        payment_method: str = "x402"
    ) -> PaymentIntent:
        """
        Create a batched payment intent for multiple assets
        Optimizes gas costs by batching transactions
        
        Args:
            assets: List of dicts with asset_id, name, amount
            payment_method: Payment method
            
        Returns:
            PaymentIntent for the batch
        """
        logger.info(f"Creating batch payment intent for {len(assets)} assets")
        
        # Calculate total amount
        total_amount = sum(asset['amount'] for asset in assets)
        
        # Generate batch ID
        batch_data = "".join([a['asset_id'] for a in assets])
        payment_id = self._generate_intent_id(batch_data, total_amount)
        
        created_time = int(time.time())
        expiration_time = created_time + (15 * 60)
        
        intent = PaymentIntent(
            payment_id=payment_id,
            asset_id="BATCH",
            asset_name=f"Batch Purchase ({len(assets)} items)",
            amount=total_amount,
            currency="USD",
            chain="cronos",
            status="pending",
            payment_method=payment_method,
            created_time=created_time,
            expiration_time=expiration_time,
            recipient_address=self.payment_address,
            metadata={
                "network": self.network,
                "batch_size": len(assets),
                "items": assets,
                "estimated_gas": "0.002 CRO",
                "gas_savings": "~70%",
                "protocol": "x402"
            }
        )
        
        self.intents[payment_id] = intent
        
        logger.info(f"Batch payment intent created: {payment_id}")
        return intent
    
    def validate_intent(self, intent: PaymentIntent) -> bool:
        """
        Validate a payment intent before execution
        
        Args:
            intent: PaymentIntent to validate
            
        Returns:
            True if valid, False otherwise
        """
        logger.info(f"Validating payment intent: {intent.intent_id}")
        
        # Check if expired
        if time.time() > float(intent.expires_at):
            logger.warning(f"Intent {intent.intent_id} has expired")
            return False
        
        # Check if amount is valid
        if intent.amount <= 0:
            logger.warning(f"Invalid amount: {intent.amount}")
            return False
        
        # Check if payment address is set
        if not intent.payment_address:
            logger.warning("No payment address set")
            return False
        
        logger.info(f"Intent {intent.payment_id} is valid")
        return True
    
    def prepare_x402_payload(self, intent: PaymentIntent) -> Dict:
        """
        Prepare x402 payment payload for HTTP 402 request
        
        Args:
            intent: PaymentIntent to prepare
            
        Returns:
            Dict with x402 payment payload
        """
        logger.info(f"Preparing x402 payload for intent: {intent.payment_id}")
        
        payload = {
            "protocol": "x402",
            "version": "1.0",
            "payment_id": intent.payment_id,
            "amount": intent.amount,
            "currency": intent.currency,
            "payee": intent.recipient_address,
            "network": self.network,
            "chain_id": 338,  # Cronos testnet
            "expires_at": intent.expiration_time,
            "metadata": intent.metadata or {},
            "payment_proof_required": True,
            "settlement_type": "instant"
        }
        
        logger.info("x402 payload prepared")
        return payload
    
    def mark_executed(self, payment_id: str, tx_hash: str) -> bool:
        """Mark intent as executed with transaction hash"""
        if payment_id in self.intents:
            self.intents[payment_id].status = "executed"
            self.intents[payment_id].transaction_hash = tx_hash
            logger.info(f"Intent {payment_id} marked as executed: {tx_hash}")
            return True
        return False
    
    def get_intent(self, payment_id: str) -> Optional[PaymentIntent]:
        """Retrieve a payment intent by ID"""
        return self.intents.get(payment_id)
    
    def _generate_intent_id(self, asset_id: str, amount: float) -> str:
        """Generate unique intent ID"""
        data = f"{asset_id}{amount}{time.time()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def format_intent(self, intent: PaymentIntent) -> str:
        """Format payment intent as human-readable string"""
        output = f"\n{'='*60}\n"
        output += f"PAYMENT INTENT: {intent.payment_id}\n"
        output += f"{'='*60}\n\n"
        
        output += f"Asset: {intent.asset_name}\n"
        output += f"Amount: ${intent.amount} {intent.currency}\n"
        output += f"Chain: {intent.chain.upper()}\n"
        output += f"Status: {intent.status.upper()}\n"
        output += f"Method: {intent.payment_method.upper()}\n"
        
        if intent.recipient_address:
            output += f"Pay to: {intent.recipient_address}\n"
        
        if intent.transaction_hash:
            output += f"Tx Hash: {intent.transaction_hash}\n"
        
        output += f"\nCreated: {intent.created_time}\n"
        output += f"Expires: {intent.expiration_time}\n"
        
        if intent.metadata:
            output += f"\nMetadata:\n"
            for key, value in intent.metadata.items():
                output += f"  {key}: {value}\n"
        
        output += f"\n{'='*60}\n"
        
        return output


# Test function
def test_payment_intent_agent():
    """Test the payment intent agent"""
    agent = PaymentIntentAgent()
    
    print("\n" + "="*80)
    print("PAYMENT INTENT AGENT - TEST RESULTS")
    print("="*80 + "\n")
    
    # Test 1: Single asset purchase
    print("Test 1: Create single asset payment intent")
    print("-" * 80)
    intent1 = agent.create_intent(
        asset_id="nft_1234",
        asset_name="Bored Ape #5678",
        amount=150.00,
        currency="USD",
        chain="cronos"
    )
    print(agent.format_intent(intent1))
    
    # Test 2: Validate intent
    print("\nTest 2: Validate payment intent")
    print("-" * 80)
    is_valid = agent.validate_intent(intent1)
    print(f"Intent valid: {is_valid}\n")
    
    # Test 3: Prepare x402 payload
    print("\nTest 3: Prepare x402 payment payload")
    print("-" * 80)
    payload = agent.prepare_x402_payload(intent1)
    print("x402 Payload:")
    for key, value in payload.items():
        print(f"  {key}: {value}")
    
    # Test 4: Batch payment
    print("\n\nTest 4: Create batch payment intent")
    print("-" * 80)
    batch_assets = [
        {"asset_id": "nft_1", "name": "NFT #1", "amount": 50},
        {"asset_id": "nft_2", "name": "NFT #2", "amount": 75},
        {"asset_id": "rwa_1", "name": "RWA Token #1", "amount": 100}
    ]
    batch_intent = agent.create_batch_intent(batch_assets)
    print(agent.format_intent(batch_intent))


if __name__ == "__main__":
    test_payment_intent_agent()
