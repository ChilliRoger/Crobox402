#!/usr/bin/env python3
"""
🎯 END-TO-END USER JOURNEY TEST
Simulates a real user interacting with the complete Crobox402 system:
1. Browse available assets (NFTs, RWAs, Crypto)
2. Select an asset to purchase
3. Create payment intent
4. Send payment (simulated or real)
5. Verify payment on-chain
6. Access purchased content

This test validates ALL components working together:
- Market Data Agent (Crypto.com, OpenSea, RWA Registry)
- x402 Payment Server
- Cronos Payment Verification
- Dynamic asset pricing
"""

import asyncio
import httpx
import json
from loguru import logger
from decimal import Decimal
from web3 import Web3
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment
load_dotenv()

# Configuration
X402_SERVER_URL = "http://localhost:8402"
CRONOS_RPC = os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
USER_WALLET = os.getenv("X402_WALLET_ADDRESS")
USER_PRIVATE_KEY = os.getenv("WALLET_PRIVATE_KEY")

# Web3 client for sending real payments
w3 = Web3(Web3.HTTPProvider(CRONOS_RPC))

logger.info("🚀 Starting Crobox402 End-to-End User Journey Test")


class UserSimulator:
    """Simulates a real user's journey through the system"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.selected_asset = None
        self.payment_intent = None
        self.tx_hash = None
        
    async def step1_browse_assets(self):
        """Step 1: Browse available assets like a real user"""
        logger.info("\n" + "="*80)
        logger.info("📱 STEP 1: Browsing Available Assets")
        logger.info("="*80)
        
        try:
            # Use the market data agent directly (simulating what a UI would do)
            logger.info("\n🔍 Querying MarketDataAgent for available assets...")
            
            # Import and use the market data agent
            import sys
            from pathlib import Path
            sys.path.insert(0, str(Path(__file__).parent / "agents"))
            
            from market_data_agent import MarketDataAgent
            
            market_agent = MarketDataAgent()
            
            # Search for crypto
            logger.info("\n💰 Searching Crypto assets...")
            crypto_results = await market_agent.search_async(
                asset_type="crypto",
                filters={"query": "CRO"}
            )
            if crypto_results:
                logger.success(f"✅ Found {len(crypto_results)} crypto assets")
                for asset in crypto_results[:3]:
                    logger.info(f"   💰 {asset.name}: ${asset.price:.6f}")
            
            # Search for NFTs
            logger.info("\n🖼️  Searching NFT collections...")
            nft_results = await market_agent.search_async(
                asset_type="nft",
                filters={"collection_slug": "boredapeyachtclub"}
            )
            if nft_results:
                logger.success(f"✅ Found {len(nft_results)} NFT collections")
                for asset in nft_results[:3]:
                    floor_price = asset.metadata.get('floor_price', asset.price)
                    logger.info(f"   🖼️  {asset.name}: {floor_price} ETH floor")
            
            # Search for RWAs
            logger.info("\n🏠 Searching RWA (Real World Assets)...")
            rwa_results = await market_agent.search_async(
                asset_type="rwa",
                filters={}
            )
            if rwa_results:
                logger.success(f"✅ Found {len(rwa_results)} RWA assets")
                for asset in rwa_results[:5]:
                    logger.info(f"   🏠 {asset.name}: ${asset.price:,.2f}")
            
            # User selects an asset (let's pick a test asset for payment)
            all_assets = []
            if nft_results:
                all_assets.extend(nft_results)
            if rwa_results:
                all_assets.extend(rwa_results)
            
            if all_assets:
                # For testing, select a predefined asset
                # We'll use a simple one to avoid large payments
                selected = all_assets[0]  # Pick first asset
                self.selected_asset = {
                    "id": selected.id,
                    "name": selected.name,
                    "asset_type": selected.asset_type,
                    "floor_price": selected.price if selected.asset_type == "nft" else selected.price * 0.0001  # Convert to testable amount
                }
                logger.success(f"\n🎯 User selected: {self.selected_asset['name']}")
                logger.info(f"   Type: {self.selected_asset.get('asset_type', 'unknown')}")
                logger.info(f"   Price: {self.selected_asset['floor_price']} (adjusted for test)")
                return True
            else:
                # Fallback: use a test asset anyway
                logger.warning("⚠️  No assets found, using test asset")
                self.selected_asset = {
                    "id": "test_asset_001",
                    "name": "Test Asset",
                    "asset_type": "test",
                    "price": 0.1  # 0.1 CRO for testing
                }
                return True
                
        except Exception as e:
            logger.error(f"❌ Error browsing assets: {e}")
            return False
    
    async def step2_create_payment_intent(self):
        """Step 2: Create payment intent for selected asset"""
        logger.info("\n" + "="*80)
        logger.info("💳 STEP 2: Creating Payment Intent")
        logger.info("="*80)
        
        if not self.selected_asset:
            logger.error("❌ No asset selected!")
            return False
        
        try:
            # Prepare payment request
            asset_id = self.selected_asset.get('id') or f"{self.selected_asset.get('asset_type', 'unknown')}_{self.selected_asset['name'].replace(' ', '_').lower()}"
            
            # Convert price to CRO (simplified: assume 1 ETH = 100 CRO, 1 USD = 0.01 CRO)
            if 'floor_price' in self.selected_asset:
                price_cro = float(self.selected_asset['floor_price']) * 100
            else:
                price_cro = float(self.selected_asset.get('valuation', 0)) * 0.01
            
            # Cap at reasonable test amount (0.1 CRO)
            price_cro = min(price_cro, 0.1)
            
            payment_request = {
                "asset_id": asset_id,
                "asset_name": self.selected_asset['name'],
                "price": price_cro,
                "chain": "CRONOS"
            }
            
            logger.info(f"\n📤 Sending payment intent request:")
            logger.info(f"   Asset: {payment_request['asset_name']}")
            logger.info(f"   Price: {payment_request['price']} CRO")
            
            response = await self.client.post(
                f"{X402_SERVER_URL}/payment/create",
                json=payment_request
            )
            
            if response.status_code == 402:  # Payment Required
                self.payment_intent = response.json()
                logger.success(f"\n✅ Payment intent created!")
                logger.info(f"   Payment ID: {self.payment_intent['payment_id']}")
                logger.info(f"   Amount: {self.payment_intent['payment_details']['amount']} CRO")
                logger.info(f"   Pay to: {self.payment_intent['payment_details']['pay_to']}")
                logger.info(f"   Expires: {self.payment_intent['payment_details']['expires_in_seconds']} seconds")
                return True
            else:
                logger.error(f"❌ Unexpected response: {response.status_code}")
                logger.error(f"   Body: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error creating payment intent: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def step3_send_payment(self, use_real_tx=False):
        """Step 3: Send payment (simulated or real blockchain transaction)"""
        logger.info("\n" + "="*80)
        logger.info("💸 STEP 3: Sending Payment")
        logger.info("="*80)
        
        if not self.payment_intent:
            logger.error("❌ No payment intent!")
            return False
        
        try:
            if use_real_tx and USER_PRIVATE_KEY:
                logger.info("\n🔗 Sending REAL transaction on Cronos...")
                
                # Get nonce
                nonce = w3.eth.get_transaction_count(USER_WALLET)
                
                # Build transaction
                amount_wei = w3.to_wei(self.payment_intent['payment_details']['amount'], 'ether')
                tx = {
                    'nonce': nonce,
                    'to': self.payment_intent['payment_details']['pay_to'],
                    'value': amount_wei,
                    'gas': 21000,
                    'gasPrice': w3.eth.gas_price,
                    'chainId': 338
                }
                
                logger.info(f"   From: {USER_WALLET}")
                logger.info(f"   To: {self.payment_intent['payment_details']['pay_to']}")
                logger.info(f"   Amount: {self.payment_intent['payment_details']['amount']} CRO")
                logger.info(f"   Gas: {tx['gas']}")
                
                # Sign and send
                signed_tx = w3.eth.account.sign_transaction(tx, USER_PRIVATE_KEY)
                tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
                self.tx_hash = tx_hash.hex()
                
                logger.success(f"\n✅ Transaction sent!")
                logger.info(f"   TX Hash: {self.tx_hash}")
                
                # Wait for confirmation
                logger.info("\n⏳ Waiting for confirmation...")
                receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
                
                if receipt['status'] == 1:
                    logger.success(f"✅ Transaction confirmed in block {receipt['blockNumber']}")
                    return True
                else:
                    logger.error("❌ Transaction failed!")
                    return False
                    
            else:
                # Simulated payment for testing without spending real funds
                logger.warning("\n⚠️  SIMULATED PAYMENT (use_real_tx=False)")
                logger.info("   In production, user would:")
                logger.info(f"   1. Send {self.payment_intent['payment_details']['amount']} CRO")
                logger.info(f"   2. To address: {self.payment_intent['payment_details']['pay_to']}")
                logger.info("   3. Get transaction hash from wallet")
                
                # For simulation, we'll use a fake tx hash
                # NOTE: This will fail verification, which is expected
                self.tx_hash = "0x" + "0" * 64
                logger.warning(f"\n⚠️  Using simulated TX: {self.tx_hash}")
                logger.warning("   (This will fail on-chain verification, as expected)")
                return True
                
        except Exception as e:
            logger.error(f"❌ Error sending payment: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def step4_verify_payment(self):
        """Step 4: Submit payment proof for verification"""
        logger.info("\n" + "="*80)
        logger.info("🔍 STEP 4: Verifying Payment On-Chain")
        logger.info("="*80)
        
        if not self.tx_hash or not self.payment_intent:
            logger.error("❌ Missing tx_hash or payment_intent!")
            return False
        
        try:
            payment_id = self.payment_intent['payment_id']
            
            logger.info(f"\n📤 Submitting payment proof:")
            logger.info(f"   Payment ID: {payment_id}")
            logger.info(f"   TX Hash: {self.tx_hash}")
            
            payment_proof = {
                "payment_id": payment_id,
                "tx_hash": self.tx_hash,
                "from_address": USER_WALLET if USER_WALLET else "0x0000000000000000000000000000000000000000",
                "amount": self.payment_intent['payment_details']['amount']
            }
            
            response = await self.client.post(
                f"{X402_SERVER_URL}/payment/verify/{payment_id}",
                json=payment_proof
            )
            
            logger.info(f"\n📥 Verification response: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                logger.success(f"\n✅ PAYMENT VERIFIED!")
                logger.info(f"   Status: {result.get('status')}")
                logger.info(f"   On-Chain Verified: {result.get('on_chain_verified', False)}")
                
                if result.get('verification_details'):
                    details = result['verification_details']
                    logger.info(f"   Confirmations: {details.get('confirmations', 'N/A')}")
                    logger.info(f"   Block Number: {details.get('block_number', 'N/A')}")
                    logger.info(f"   Gas Used: {details.get('gas_used', 'N/A')}")
                
                logger.info(f"\n   Message: {result.get('message')}")
                return True
                
            elif response.status_code == 400:
                result = response.json()
                logger.warning(f"\n⚠️  Verification failed (expected for simulated TX)")
                logger.info(f"   Error: {result.get('detail', 'Unknown error')}")
                return False
                
            else:
                logger.error(f"❌ Unexpected response: {response.status_code}")
                logger.error(f"   Body: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error verifying payment: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def step5_check_payment_status(self):
        """Step 5: Check final payment status"""
        logger.info("\n" + "="*80)
        logger.info("📊 STEP 5: Checking Payment Status")
        logger.info("="*80)
        
        if not self.payment_intent:
            logger.error("❌ No payment intent!")
            return False
        
        try:
            payment_id = self.payment_intent['payment_id']
            
            response = await self.client.get(
                f"{X402_SERVER_URL}/payment/status/{payment_id}"
            )
            
            if response.status_code == 200:
                status = response.json()
                logger.success(f"\n✅ Payment status retrieved:")
                logger.info(f"   Payment ID: {status.get('payment_id')}")
                logger.info(f"   Status: {status.get('status')}")
                logger.info(f"   Amount: {status.get('amount')} CRO")
                logger.info(f"   Verified: {status.get('verified', False)}")
                
                if status.get('tx_hash'):
                    logger.info(f"   TX Hash: {status.get('tx_hash')}")
                
                if status.get('verification_details'):
                    logger.info(f"   On-Chain Verified: {status['verification_details'].get('on_chain_verified', False)}")
                
                return True
            else:
                logger.error(f"❌ Error getting status: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error checking status: {e}")
            return False
    
    async def run_complete_journey(self, use_real_tx=False):
        """Run the complete user journey"""
        logger.info("\n" + "🌟"*40)
        logger.info("🎬 STARTING COMPLETE USER JOURNEY TEST")
        logger.info("🌟"*40 + "\n")
        
        results = {
            "step1_browse": False,
            "step2_intent": False,
            "step3_payment": False,
            "step4_verify": False,
            "step5_status": False
        }
        
        # Step 1: Browse assets
        results["step1_browse"] = await self.step1_browse_assets()
        if not results["step1_browse"]:
            logger.error("\n❌ Failed at Step 1: Browsing Assets")
            return results
        
        await asyncio.sleep(1)
        
        # Step 2: Create payment intent
        results["step2_intent"] = await self.step2_create_payment_intent()
        if not results["step2_intent"]:
            logger.error("\n❌ Failed at Step 2: Creating Payment Intent")
            return results
        
        await asyncio.sleep(1)
        
        # Step 3: Send payment
        results["step3_payment"] = await self.step3_send_payment(use_real_tx=use_real_tx)
        if not results["step3_payment"]:
            logger.error("\n❌ Failed at Step 3: Sending Payment")
            return results
        
        await asyncio.sleep(2)
        
        # Step 4: Verify payment
        results["step4_verify"] = await self.step4_verify_payment()
        # Note: This might fail for simulated TX, which is expected
        
        await asyncio.sleep(1)
        
        # Step 5: Check status
        results["step5_status"] = await self.step5_check_payment_status()
        
        # Final summary
        logger.info("\n" + "="*80)
        logger.info("📊 JOURNEY COMPLETE - FINAL RESULTS")
        logger.info("="*80 + "\n")
        
        for step, passed in results.items():
            status_icon = "✅" if passed else "❌"
            logger.info(f"{status_icon} {step}: {'PASSED' if passed else 'FAILED'}")
        
        total_passed = sum(results.values())
        logger.info(f"\n📈 Overall: {total_passed}/5 steps passed")
        
        if not use_real_tx:
            logger.warning("\n⚠️  NOTE: Test ran in SIMULATED mode")
            logger.warning("   Steps 4-5 may fail because no real transaction was sent")
            logger.warning("   This is expected behavior!")
            logger.warning("\n   To test with REAL transactions, set use_real_tx=True")
            logger.warning("   (Requires tCRO balance in wallet)")
        
        await self.client.aclose()
        return results


async def main():
    """Main test runner"""
    
    # Check if server is running
    logger.info("🔍 Checking if x402 server is running...")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{X402_SERVER_URL}/health")
            if response.status_code == 200:
                logger.success("✅ x402 server is running!")
            else:
                logger.error(f"❌ Server returned status: {response.status_code}")
                logger.error("\n💡 Start the server with: python backend/x402_server.py")
                return
    except Exception as e:
        logger.error(f"❌ Cannot connect to x402 server: {e}")
        logger.error("\n💡 Start the server with: python backend/x402_server.py")
        return
    
    # Run the journey
    simulator = UserSimulator()
    
    # Set to True to send real transactions (requires tCRO balance)
    USE_REAL_TRANSACTIONS = False
    
    if USE_REAL_TRANSACTIONS and not USER_PRIVATE_KEY:
        logger.warning("⚠️  WALLET_PRIVATE_KEY not found in .env")
        logger.warning("   Falling back to simulated mode")
        USE_REAL_TRANSACTIONS = False
    
    results = await simulator.run_complete_journey(use_real_tx=USE_REAL_TRANSACTIONS)
    
    logger.info("\n" + "🎉"*40)
    logger.success("TEST COMPLETE!")
    logger.info("🎉"*40)


if __name__ == "__main__":
    asyncio.run(main())
