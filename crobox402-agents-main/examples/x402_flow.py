"""
x402 Payment Flow Example
Demonstrates end-to-end HTTP 402 Payment Required flow on Cronos

This example shows:
1. Client queries for an asset
2. Server returns 402 Payment Required
3. Client submits payment on Cronos blockchain
4. Server verifies payment and grants access
"""

import sys
import asyncio
import json
from pathlib import Path

# Add project paths
sys.path.append(str(Path(__file__).parent.parent / "agents"))
sys.path.append(str(Path(__file__).parent.parent / "backend"))

from loguru import logger
import httpx

# Configure logger
logger.add("logs/x402_example.log", rotation="100 MB")


class X402Client:
    """Client for interacting with x402 payment server"""
    
    def __init__(self, base_url: str = "http://localhost:8402"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()
    
    async def health_check(self):
        """Check server health"""
        logger.info("Checking server health...")
        response = await self.client.get(f"{self.base_url}/health")
        return response.json()
    
    async def get_config(self):
        """Get Cronos configuration"""
        logger.info("Getting Cronos configuration...")
        response = await self.client.get(f"{self.base_url}/config")
        return response.json()
    
    async def request_payment(self, asset_id: str, asset_name: str, price: float, chain: str = "CRONOS"):
        """
        Request payment for an asset
        This will return 402 Payment Required with payment instructions
        """
        logger.info(f"Requesting payment for {asset_name} (${price})...")
        
        response = await self.client.post(
            f"{self.base_url}/payment/create",
            json={
                "asset_id": asset_id,
                "asset_name": asset_name,
                "price": price,
                "chain": chain,
                "buyer_address": "0x1234567890123456789012345678901234567890"
            }
        )
        
        # Should receive 402 Payment Required
        if response.status_code == 402:
            logger.info("✅ Received 402 Payment Required")
            return response.json()
        else:
            logger.error(f"Unexpected status code: {response.status_code}")
            return None
    
    async def submit_payment_proof(self, payment_id: str, tx_hash: str, from_address: str, amount: float):
        """
        Submit payment proof after paying on-chain
        """
        logger.info(f"Submitting payment proof for payment ID: {payment_id}")
        logger.info(f"Transaction hash: {tx_hash}")
        
        response = await self.client.post(
            f"{self.base_url}/payment/verify/{payment_id}",
            json={
                "payment_id": payment_id,
                "tx_hash": tx_hash,
                "from_address": from_address,
                "amount": amount,
                "timestamp": None
            }
        )
        
        if response.status_code == 200:
            logger.info("✅ Payment verified successfully!")
            return response.json()
        else:
            logger.error(f"Payment verification failed: {response.status_code}")
            logger.error(response.text)
            return None
    
    async def check_payment_status(self, payment_id: str):
        """Check payment status"""
        response = await self.client.get(f"{self.base_url}/payment/status/{payment_id}")
        return response.json()
    
    async def request_batch_payment(self, assets: list):
        """
        Request batch payment for multiple assets
        Gas-optimized for Cronos
        """
        logger.info(f"Requesting batch payment for {len(assets)} assets...")
        
        response = await self.client.post(
            f"{self.base_url}/payment/batch",
            json={
                "assets": assets,
                "buyer_address": "0x1234567890123456789012345678901234567890"
            }
        )
        
        if response.status_code == 402:
            logger.info("✅ Received 402 Payment Required for batch")
            return response.json()
        else:
            logger.error(f"Unexpected status code: {response.status_code}")
            return None


async def scenario_single_purchase():
    """
    Scenario 1: Single asset purchase with x402 payment
    """
    print("\n" + "="*80)
    print("SCENARIO 1: Single Asset Purchase with x402 Payment")
    print("="*80 + "\n")
    
    client = X402Client()
    
    try:
        # Step 1: Check server health
        print("Step 1: Check Server Health")
        print("-" * 80)
        health = await client.health_check()
        print(json.dumps(health, indent=2))
        print()
        
        # Step 2: Get Cronos configuration
        print("Step 2: Get Cronos Configuration")
        print("-" * 80)
        config = await client.get_config()
        print(f"Network: {config['network']['network']}")
        print(f"Chain ID: {config['network']['chain_id']}")
        print(f"RPC: {config['network']['rpc_url']}")
        print(f"Payment Wallet: {config['payment_wallet']}")
        print()
        
        # Step 3: Request payment (will return 402)
        print("Step 3: Request Payment for Asset")
        print("-" * 80)
        payment_request = await client.request_payment(
            asset_id="rwa_12345",
            asset_name="Tokenized Real Estate NYC #42",
            price=50.0,
            chain="CRONOS"
        )
        
        if payment_request:
            print("\n📄 Payment Request Details:")
            print(f"Payment ID: {payment_request['payment_id']}")
            print(f"Asset: {payment_request['asset']['name']}")
            print(f"Price: ${payment_request['payment_details']['amount']}")
            print(f"Pay to: {payment_request['payment_details']['pay_to']}")
            print(f"Network: {payment_request['payment_details']['network']}")
            print(f"Chain ID: {payment_request['payment_details']['chain_id']}")
            print(f"Expires in: {payment_request['payment_details']['expires_in_seconds']} seconds")
            print()
            
            print("📋 Payment Instructions:")
            for instruction in payment_request['instructions']:
                print(f"   {instruction}")
            print()
            
            # Step 4: Simulate on-chain payment
            print("Step 4: Pay on Cronos Blockchain")
            print("-" * 80)
            print("⏳ User sends TCRO to payment address...")
            print(f"   Amount: {payment_request['payment_details']['amount']} TCRO")
            print(f"   To: {payment_request['payment_details']['pay_to']}")
            print(f"   Network: Cronos Testnet (338)")
            print()
            
            # Simulate transaction (in real scenario, user would use wallet)
            simulated_tx_hash = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
            print(f"✅ Transaction sent!")
            print(f"   TX Hash: {simulated_tx_hash}")
            print(f"   Explorer: {config['network']['explorer']}/tx/{simulated_tx_hash}")
            print()
            
            # Step 5: Submit payment proof to server
            print("Step 5: Submit Payment Proof for Verification")
            print("-" * 80)
            verification = await client.submit_payment_proof(
                payment_id=payment_request['payment_id'],
                tx_hash=simulated_tx_hash,
                from_address="0x1234567890123456789012345678901234567890",
                amount=payment_request['payment_details']['amount']
            )
            
            if verification:
                print("\n✅ PAYMENT VERIFIED!")
                print(f"Status: {verification['status']}")
                print(f"Asset: {verification['asset']}")
                print(f"Amount: ${verification['amount']}")
                print(f"TX Hash: {verification['tx_hash']}")
                print(f"Verified: {verification['verified']}")
                print()
                
                if verification.get('mock'):
                    print("⚠️  Note: Running in MOCK mode (web3.py not installed)")
                    print("   In production, payment is verified on-chain via Cronos RPC")
                print()
            
            # Step 6: Check final payment status
            print("Step 6: Check Payment Status")
            print("-" * 80)
            status = await client.check_payment_status(payment_request['payment_id'])
            print(json.dumps(status, indent=2))
            print()
            
        print("="*80)
        print("✅ SCENARIO 1 COMPLETE")
        print("="*80 + "\n")
        
    finally:
        await client.close()


async def scenario_batch_purchase():
    """
    Scenario 2: Batch purchase with gas optimization
    """
    print("\n" + "="*80)
    print("SCENARIO 2: Batch Purchase (Gas Optimized)")
    print("="*80 + "\n")
    
    client = X402Client()
    
    try:
        # Define multiple assets for batch purchase
        assets = [
            {"asset_id": "nft_001", "asset_name": "CryptoPunk #1234", "price": 25.0},
            {"asset_id": "rwa_002", "asset_name": "Tokenized Gold 1oz", "price": 30.5},
            {"asset_id": "nft_003", "asset_name": "Bored Ape #5678", "price": 15.0}
        ]
        
        print("Batch Purchase Details:")
        print("-" * 80)
        total = sum(a['price'] for a in assets)
        for i, asset in enumerate(assets, 1):
            print(f"{i}. {asset['asset_name']} - ${asset['price']}")
        print(f"\nTotal: ${total}")
        print()
        
        # Request batch payment
        print("Requesting Batch Payment...")
        print("-" * 80)
        payment_request = await client.request_batch_payment(assets)
        
        if payment_request:
            print(f"\n📄 Batch Payment ID: {payment_request['payment_id']}")
            print(f"Batch Size: {payment_request['batch_size']}")
            print(f"Total Amount: ${payment_request['total_amount']}")
            print(f"Gas Savings: {payment_request['payment_details']['gas_savings']}")
            print(f"Pay to: {payment_request['payment_details']['pay_to']}")
            print()
            
            # Simulate batch payment
            print("Simulating Batch Payment on Cronos...")
            print("-" * 80)
            simulated_tx = "0x9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba"
            print(f"✅ Batch transaction sent: {simulated_tx}")
            print()
            
            # Submit proof
            verification = await client.submit_payment_proof(
                payment_id=payment_request['payment_id'],
                tx_hash=simulated_tx,
                from_address="0x1234567890123456789012345678901234567890",
                amount=payment_request['total_amount']
            )
            
            if verification:
                print("✅ BATCH PAYMENT VERIFIED!")
                print(f"All {payment_request['batch_size']} assets purchased successfully")
                print(f"Total: ${verification['amount']}")
                print()
        
        print("="*80)
        print("✅ SCENARIO 2 COMPLETE")
        print("="*80 + "\n")
        
    finally:
        await client.close()


async def main():
    """Run all x402 payment flow scenarios"""
    
    print("\n" + "🚀"*40)
    print("CROBOX402 - x402 PAYMENT FLOW DEMONSTRATION")
    print("HTTP 402 Payment Required on Cronos EVM")
    print("🚀"*40 + "\n")
    
    print("⚠️  IMPORTANT: Make sure the x402 server is running!")
    print("   Start with: python backend/x402_server.py")
    print()
    
    input("Press Enter to continue...")
    
    try:
        # Scenario 1: Single purchase
        await scenario_single_purchase()
        
        input("\nPress Enter to continue to Scenario 2...")
        
        # Scenario 2: Batch purchase
        await scenario_batch_purchase()
        
        print("\n" + "🎉"*40)
        print("ALL SCENARIOS COMPLETE!")
        print("🎉"*40 + "\n")
        
        print("\nNext Steps:")
        print("1. Install web3.py: pip install web3")
        print("2. Deploy smart contracts to Cronos testnet (Step 4)")
        print("3. Get test TCRO from faucet: https://cronos.org/faucet")
        print("4. Test with real on-chain transactions")
        print()
        
    except httpx.ConnectError:
        logger.error("❌ Could not connect to x402 server!")
        logger.error("   Make sure it's running: python backend/x402_server.py")
        print("\n❌ ERROR: x402 server not running")
        print("   Start it with: python backend/x402_server.py")
    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"\n❌ ERROR: {e}")


if __name__ == "__main__":
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    
    # Run async main
    asyncio.run(main())
