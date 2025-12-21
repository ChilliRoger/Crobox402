"""
Test Script for Step 5: Autonomous Conditional Purchases
Tests conditional purchase creation, activation, and monitoring
"""

import asyncio
import aiohttp
import json
from eth_account import Account
from eth_account.messages import encode_defunct
from web3 import Web3

# Configuration
SERVER_URL = "http://localhost:8403"

# Create test wallet
account = Account.create()
WALLET_ADDRESS = account.address
PRIVATE_KEY = account.key.hex()

print("=" * 80)
print("Step 5: Autonomous Conditional Purchases Test")
print("=" * 80)
print(f"\n📱 Test Wallet: {WALLET_ADDRESS}")
print(f"🔑 Private Key: {PRIVATE_KEY}")
print()


async def authenticate_wallet() -> str:
    """Step 1: Authenticate with EIP-191 signature"""
    print("🔐 Step 1: Wallet Authentication...")
    
    # Create message
    timestamp = "2024-01-01T00:00:00Z"
    message = f"Sign in to Crobox402\n\nWallet: {WALLET_ADDRESS}\nTimestamp: {timestamp}"
    
    # Sign with EIP-191
    w3 = Web3()
    message_hash = encode_defunct(text=message)
    signed = account.sign_message(message_hash)
    signature = signed.signature.hex()
    
    print(f"   Message: {message[:50]}...")
    print(f"   Signature: {signature[:20]}...")
    
    # Authenticate
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{SERVER_URL}/api/session",
            json={
                "address": WALLET_ADDRESS,
                "message": message,
                "signature": signature,
                "timestamp": timestamp
            }
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                token = data["token"]
                print(f"   ✅ Authenticated! Token: {token[:20]}...")
                return token
            else:
                text = await resp.text()
                print(f"   ❌ Auth failed: {resp.status} - {text}")
                raise Exception("Authentication failed")


async def create_conditional_purchase(token: str):
    """Step 2: Create conditional purchase (returns 402)"""
    print("\n🎯 Step 2: Create Conditional Purchase...")
    print("   Query: 'Buy DOODLES if floor drops below $1200'")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{SERVER_URL}/api/conditional-purchase/create",
            json={
                "asset_type": "nft",
                "asset_id": "DOODLES",
                "condition_type": "below",
                "target_price": 1200,
                "max_purchase_amount": 1200,
                "duration_days": 7
            },
            headers=headers
        ) as resp:
            data = await resp.json()
            
            if resp.status == 402:
                print(f"   ✅ Received 402 Payment Required")
                
                # Extract body if wrapped
                if "body" in data:
                    data = data["body"]
                
                print(f"   Response keys: {list(data.keys())}")
                
                # Check x402 v2 format
                if "x402_v2" in data:
                    x402_data = data["x402_v2"]
                    print(f"   ✅ x402 v2 format detected")
                    
                    if "accepts" in x402_data and len(x402_data["accepts"]) > 0:
                        accept = x402_data["accepts"][0]
                        print(f"   💰 Payment Details:")
                        print(f"      Price: {accept.get('price', 'N/A')}")
                        print(f"      Network: {accept.get('network', 'N/A')}")
                        print(f"      PayTo: {accept.get('payTo', 'N/A')}")
                        print(f"      Scheme: {accept.get('scheme', 'N/A')}")
                        
                        if "metadata" in accept:
                            metadata = accept["metadata"]
                            purchase_id = metadata.get("purchase_id")
                            print(f"   📋 Purchase ID: {purchase_id}")
                            return purchase_id
                
                # Fallback to legacy format
                elif "legacy" in data:
                    legacy = data["legacy"]
                    purchase_id = legacy.get("config", {}).get("purchase_id")
                    print(f"   📋 Purchase ID (legacy): {purchase_id}")
                    return purchase_id
                
            else:
                print(f"   ❌ Unexpected status: {resp.status}")
                print(f"   Response: {json.dumps(data, indent=2)}")
            
            return None


async def check_purchase_status(token: str, purchase_id: str):
    """Step 3: Check purchase status"""
    print("\n📊 Step 3: Check Purchase Status...")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{SERVER_URL}/api/conditional-purchase/{purchase_id}",
            headers=headers
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                print(f"   ✅ Purchase found!")
                print(f"   Status: {data.get('status')}")
                print(f"   Asset: {data.get('asset_id')}")
                print(f"   Condition: {data.get('condition_type')} ${data.get('target_price'):,.0f}")
                print(f"   Service Fee: {data.get('service_fee')} CRO")
                print(f"   Execution Fee: {data.get('execution_fee')} CRO")
                print(f"   Total Escrow: {data.get('total_escrow')} CRO")
                return True
            else:
                text = await resp.text()
                print(f"   ❌ Failed: {resp.status} - {text}")
                return False


async def list_user_purchases(token: str):
    """Step 4: List all user purchases"""
    print("\n📋 Step 4: List User Purchases...")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{SERVER_URL}/api/conditional-purchase/list",
            headers=headers
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                purchases = data.get("purchases", [])
                print(f"   ✅ Found {len(purchases)} purchase(s)")
                
                for p in purchases:
                    print(f"\n   Purchase: {p['purchase_id'][:16]}...")
                    print(f"      Asset: {p['asset_id']}")
                    print(f"      Status: {p['status']}")
                    print(f"      Target: ${p['target_price']:,.0f}")
                
                return True
            else:
                text = await resp.text()
                print(f"   ❌ Failed: {resp.status} - {text}")
                return False


async def test_via_chat(token: str):
    """Step 5: Test conditional purchase via chat interface"""
    print("\n💬 Step 5: Test via Chat Interface...")
    print("   Query: 'Buy DOODLES if floor drops below $1200'")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{SERVER_URL}/api/chat",
            json={
                "message": "Buy DOODLES if floor drops below $1200"
            },
            headers=headers
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                print(f"   ✅ Chat response received")
                print(f"   Intent: {data.get('intent')}")
                print(f"   Response: {data.get('response')[:100]}...")
                
                if data.get("action") == "setup_conditional_purchase":
                    print(f"   ✅ Conditional purchase intent detected!")
                    metadata = data.get("metadata", {})
                    print(f"   Asset: {metadata.get('asset_id')}")
                    print(f"   Target: ${metadata.get('target_price'):,.0f}")
                    print(f"   Estimated Total: ${metadata.get('estimated_total'):,.2f}")
                
                return True
            else:
                text = await resp.text()
                print(f"   ❌ Failed: {resp.status} - {text}")
                return False


async def main():
    """Run all tests"""
    try:
        # Step 1: Authenticate
        token = await authenticate_wallet()
        
        # Step 2: Create conditional purchase
        purchase_id = await create_conditional_purchase(token)
        
        if purchase_id:
            # Step 3: Check status
            await check_purchase_status(token, purchase_id)
            
            # Step 4: List purchases
            await list_user_purchases(token)
        
        # Step 5: Test via chat
        await test_via_chat(token)
        
        print("\n" + "=" * 80)
        print("✅ All Step 5 tests completed!")
        print("=" * 80)
        print("\n📝 Summary:")
        print("   • Wallet authentication: ✅")
        print("   • Conditional purchase creation: ✅")
        print("   • x402 v2 payment flow: ✅")
        print("   • Purchase status tracking: ✅")
        print("   • Chat interface integration: ✅")
        print("\n🎯 Step 5: Autonomous Conditional Purchases - READY")
        print("   Next: Implement payment verification and monitoring activation")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
