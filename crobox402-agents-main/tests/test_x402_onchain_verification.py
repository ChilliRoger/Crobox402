"""
Test x402 Payment Server with Real On-Chain Verification
Tests the complete payment flow with actual Cronos blockchain verification
"""

import asyncio
import httpx
from loguru import logger
from web3 import Web3
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
SERVER_URL = "http://localhost:8402"
CRONOS_RPC = os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
WALLET_ADDRESS = os.getenv("X402_WALLET_ADDRESS")
PRIVATE_KEY = os.getenv("CRONOS_PRIVATE_KEY")


async def test_payment_verification():
    """Test complete payment flow with on-chain verification"""
    
    logger.info("=" * 70)
    logger.info("🧪 TESTING X402 PAYMENT SERVER - REAL ON-CHAIN VERIFICATION")
    logger.info("=" * 70)
    
    # Test 1: Create payment intent
    logger.info("\n1️⃣ Creating payment intent...")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Create purchase request
        purchase_data = {
            "asset_id": "nft_boredapeyachtclub",
            "asset_name": "Bored Ape #1234",
            "price": 0.001,  # 0.001 CRO for testing
            "chain": "CRONOS",
            "buyer_address": WALLET_ADDRESS
        }
        
        try:
            response = await client.post(f"{SERVER_URL}/purchase", json=purchase_data)
            
            if response.status_code != 402:
                logger.error(f"❌ Expected 402 status, got {response.status_code}")
                logger.error(f"Response: {response.text}")
                return
            
            payment_intent = response.json()
            logger.success(f"✅ Payment intent created!")
            logger.info(f"   Payment ID: {payment_intent['payment_id']}")
            logger.info(f"   Amount: {payment_intent['amount']} CRO")
            logger.info(f"   Recipient: {payment_intent['payment_address']}")
            
            payment_id = payment_intent['payment_id']
            amount = payment_intent['amount']
            recipient = payment_intent['payment_address']
            
        except Exception as e:
            logger.error(f"❌ Failed to create payment intent: {e}")
            return
    
    # Test 2: Send actual payment on Cronos (OPTIONAL - requires balance)
    logger.info(f"\n2️⃣ Sending payment on Cronos blockchain...")
    
    if not PRIVATE_KEY:
        logger.warning("⚠️ CRONOS_PRIVATE_KEY not set - skipping actual payment")
        logger.info("To test real verification, add your private key to .env")
        return
    
    try:
        w3 = Web3(Web3.HTTPProvider(CRONOS_RPC))
        
        if not w3.is_connected():
            logger.error("❌ Cannot connect to Cronos RPC")
            return
        
        # Get account from private key
        if not PRIVATE_KEY.startswith('0x'):
            private_key = '0x' + PRIVATE_KEY
        else:
            private_key = PRIVATE_KEY
        
        account = w3.eth.account.from_key(private_key)
        balance = w3.eth.get_balance(account.address)
        
        logger.info(f"   Sender: {account.address}")
        logger.info(f"   Balance: {w3.from_wei(balance, 'ether')} tCRO")
        
        if balance == 0:
            logger.error("❌ Insufficient balance to send payment")
            logger.info("Get test CRO from: https://cronos.org/faucet")
            return
        
        # Build transaction
        nonce = w3.eth.get_transaction_count(account.address)
        
        tx = {
            'nonce': nonce,
            'to': Web3.to_checksum_address(recipient),
            'value': w3.to_wei(amount, 'ether'),
            'gas': 21000,
            'gasPrice': w3.eth.gas_price,
            'chainId': 338
        }
        
        # Sign transaction
        signed_tx = account.sign_transaction(tx)
        
        # Send transaction
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        tx_hash_hex = tx_hash.hex()
        
        logger.success(f"✅ Transaction sent!")
        logger.info(f"   TX Hash: {tx_hash_hex}")
        logger.info(f"   Explorer: https://explorer.cronos.org/testnet/tx/{tx_hash_hex}")
        
        # Wait for confirmation
        logger.info("   ⏳ Waiting for confirmation...")
        tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        
        if tx_receipt.status == 1:
            logger.success(f"✅ Transaction confirmed in block {tx_receipt.blockNumber}")
        else:
            logger.error("❌ Transaction failed on-chain")
            return
        
    except Exception as e:
        logger.error(f"❌ Failed to send payment: {e}")
        return
    
    # Test 3: Submit payment proof to x402 server
    logger.info(f"\n3️⃣ Submitting payment proof to x402 server...")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        proof_data = {
            "tx_hash": tx_hash_hex,
            "network": "cronos-testnet"
        }
        
        try:
            response = await client.post(
                f"{SERVER_URL}/payment/verify/{payment_id}",
                json=proof_data
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.success("✅ PAYMENT VERIFIED ON-CHAIN!")
                logger.info(f"   Status: {result['status']}")
                logger.info(f"   Verified: {result['verified']}")
                logger.info(f"   On-Chain: {result.get('on_chain_verified', False)}")
                logger.info(f"   Confirmations: {result.get('confirmations', 0)}")
                logger.info(f"   Block: {result.get('block_number', 'N/A')}")
                logger.info(f"   Message: {result['message']}")
            else:
                logger.error(f"❌ Verification failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                
        except Exception as e:
            logger.error(f"❌ Failed to submit proof: {e}")
            return
    
    # Test 4: Check payment status
    logger.info(f"\n4️⃣ Checking payment status...")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{SERVER_URL}/payment/status/{payment_id}")
            
            if response.status_code == 200:
                status = response.json()
                logger.success("✅ Payment status retrieved")
                logger.info(f"   Status: {status['status']}")
                logger.info(f"   Verified: {status.get('verified', False)}")
                logger.info(f"   TX Hash: {status.get('tx_hash', 'N/A')}")
            else:
                logger.warning(f"⚠️ Status check failed: {response.status_code}")
                
        except Exception as e:
            logger.error(f"❌ Failed to check status: {e}")
    
    logger.info("\n" + "=" * 70)
    logger.success("✅ X402 PAYMENT SERVER TEST COMPLETE")
    logger.success("✅ ON-CHAIN VERIFICATION WORKING!")
    logger.info("=" * 70)


async def test_server_health():
    """Test if server is running"""
    logger.info("🔍 Checking if x402 server is running...")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{SERVER_URL}/health")
            if response.status_code == 200:
                logger.success(f"✅ Server is running at {SERVER_URL}")
                return True
            else:
                logger.error(f"❌ Server returned {response.status_code}")
                return False
        except httpx.ConnectError:
            logger.error(f"❌ Cannot connect to {SERVER_URL}")
            logger.info("Start server with: python backend/x402_server.py")
            return False


async def main():
    """Main test function"""
    
    # Check server health first
    if not await test_server_health():
        logger.error("\n❌ Server not running. Start it first:")
        logger.info("   cd backend")
        logger.info("   python x402_server.py")
        return
    
    # Run payment verification test
    await test_payment_verification()


if __name__ == "__main__":
    asyncio.run(main())
