"""
Test Step 6: Payment Status UI Dashboard

This script tests the new dashboard endpoints:
1. GET /api/wallet/balance - Fetch wallet CRO balance
2. GET /api/payment/history - Get payment history (monitoring + purchases)
3. GET /api/dashboard/summary - Get complete dashboard data

Usage:
    python test_step6_dashboard.py
"""

import requests
import json
from eth_account import Account
from eth_account.messages import encode_defunct
from web3 import Web3

# Test configuration
API_BASE_URL = "http://localhost:8403"
WALLET_PRIVATE_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"  # Test key

# Initialize Web3 and account
w3 = Web3()
account = Account.from_key(WALLET_PRIVATE_KEY)
WALLET_ADDRESS = account.address

print("=" * 70)
print("CROBOX402 - STEP 6: PAYMENT STATUS DASHBOARD TEST")
print("=" * 70)
print(f"\n📱 Testing with wallet: {WALLET_ADDRESS}\n")

# Store auth token globally
auth_token = None


def sign_message(message: str) -> str:
    """Sign a message with the wallet private key"""
    message_hash = encode_defunct(text=message)
    signed = w3.eth.account.sign_message(message_hash, private_key=WALLET_PRIVATE_KEY)
    return signed.signature.hex()


def authenticate():
    """Step 1: Authenticate with wallet signature"""
    global auth_token
    
    print("Step 1: Authenticating with wallet signature...")
    print("-" * 70)
    
    # Get nonce
    nonce_response = requests.post(
        f"{API_BASE_URL}/api/auth/nonce",
        json={"address": WALLET_ADDRESS}
    )
    
    if nonce_response.status_code != 200:
        print(f"❌ Failed to get nonce: {nonce_response.text}")
        return False
    
    nonce = nonce_response.json()["nonce"]
    print(f"✅ Received nonce: {nonce}")
    
    # Sign authentication message
    message = f"Sign this message to authenticate with Crobox402.\n\nNonce: {nonce}"
    signature = sign_message(message)
    print(f"✅ Signed message")
    
    # Authenticate
    auth_response = requests.post(
        f"{API_BASE_URL}/api/auth/verify",
        json={
            "address": WALLET_ADDRESS,
            "signature": signature,
            "nonce": nonce
        }
    )
    
    if auth_response.status_code != 200:
        print(f"❌ Authentication failed: {auth_response.text}")
        return False
    
    auth_data = auth_response.json()
    auth_token = auth_data["token"]
    print(f"✅ Authenticated successfully")
    print(f"   Token: {auth_token[:20]}...")
    print()
    return True


def test_wallet_balance():
    """Step 2: Test GET /api/wallet/balance"""
    print("Step 2: Testing wallet balance endpoint...")
    print("-" * 70)
    
    response = requests.get(
        f"{API_BASE_URL}/api/wallet/balance",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    if response.status_code != 200:
        print(f"❌ Failed to get wallet balance: {response.text}")
        return False
    
    data = response.json()
    print(f"✅ Wallet Balance Retrieved")
    print(f"   Address: {data['address']}")
    print(f"   Balance: {data['cro']['balance_cro']} CRO")
    print(f"   Balance (Wei): {data['cro']['balance_wei']}")
    print(f"   USD Value: ${data['cro']['usd_value']}")
    print(f"   Network: {data['network']}")
    print(f"   Explorer: {data['explorer_url']}")
    print()
    return True


def test_payment_history():
    """Step 3: Test GET /api/payment/history"""
    print("Step 3: Testing payment history endpoint...")
    print("-" * 70)
    
    response = requests.get(
        f"{API_BASE_URL}/api/payment/history",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    if response.status_code != 200:
        print(f"❌ Failed to get payment history: {response.text}")
        return False
    
    data = response.json()
    print(f"✅ Payment History Retrieved")
    print(f"   Total Records: {data['count']}")
    print(f"   Total Spent: {data['total_spent_cro']} CRO")
    print(f"   Total Escrowed: {data['total_escrowed_cro']} CRO")
    
    if data['count'] > 0:
        print(f"\n   Recent Payments:")
        for i, payment in enumerate(data['history'][:5], 1):
            status_icon = {
                'active': '✅',
                'monitoring': '📊',
                'pending': '⏳',
                'completed': '✓',
                'cancelled': '❌'
            }.get(payment['status'], '•')
            
            print(f"   {i}. {status_icon} {payment['type'].upper()}")
            print(f"      {payment['description']}")
            print(f"      {payment['amount_cro']} CRO • {payment['status']}")
            print(f"      Created: {payment['created_at']}")
    else:
        print(f"   No payment history found")
    
    print()
    return True


def test_dashboard_summary():
    """Step 4: Test GET /api/dashboard/summary"""
    print("Step 4: Testing dashboard summary endpoint...")
    print("-" * 70)
    
    response = requests.get(
        f"{API_BASE_URL}/api/dashboard/summary",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    if response.status_code != 200:
        print(f"❌ Failed to get dashboard summary: {response.text}")
        return False
    
    data = response.json()
    print(f"✅ Dashboard Summary Retrieved")
    
    # Wallet info
    print(f"\n   💰 Wallet:")
    print(f"      Address: {data['wallet']['address']}")
    print(f"      Balance: {data['wallet']['balance_cro']} CRO")
    print(f"      USD Value: ${data['wallet']['balance_usd']}")
    
    # Active monitoring
    print(f"\n   📊 Active Monitoring:")
    print(f"      Count: {data['active_services']['monitoring']['count']}")
    print(f"      Cost: {data['active_services']['monitoring']['cost_cro']} CRO/month")
    if data['active_services']['monitoring']['tasks']:
        for task in data['active_services']['monitoring']['tasks'][:3]:
            print(f"      • {task['asset_id']} ({task['status']})")
    
    # Active conditional purchases
    print(f"\n   🎯 Conditional Purchases:")
    print(f"      Count: {data['active_services']['conditional_purchases']['count']}")
    print(f"      Service Cost: {data['active_services']['conditional_purchases']['cost_cro']} CRO")
    print(f"      Escrowed: {data['active_services']['conditional_purchases']['escrowed_cro']} CRO")
    if data['active_services']['conditional_purchases']['purchases']:
        for purchase in data['active_services']['conditional_purchases']['purchases'][:3]:
            print(f"      • {purchase['asset_id']} - ${purchase['target_price']} ({purchase['status']})")
    
    # Totals
    print(f"\n   💳 Summary:")
    print(f"      Monthly Cost: {data['totals']['monthly_cost_cro']} CRO")
    print(f"      Monthly Cost (USD): ${data['totals']['monthly_cost_usd']}")
    print(f"      Total Escrowed: {data['totals']['escrowed_cro']} CRO")
    
    print()
    return True


def run_all_tests():
    """Run all dashboard tests"""
    print("\n🚀 Starting Dashboard Tests...\n")
    
    # Step 1: Authenticate
    if not authenticate():
        print("❌ Authentication failed. Aborting tests.")
        return False
    
    # Step 2: Test wallet balance
    if not test_wallet_balance():
        print("❌ Wallet balance test failed.")
        return False
    
    # Step 3: Test payment history
    if not test_payment_history():
        print("❌ Payment history test failed.")
        return False
    
    # Step 4: Test dashboard summary
    if not test_dashboard_summary():
        print("❌ Dashboard summary test failed.")
        return False
    
    print("=" * 70)
    print("✅ ALL DASHBOARD TESTS PASSED!")
    print("=" * 70)
    print("\n📝 Next Steps:")
    print("   1. Open frontend/index.html in your browser")
    print("   2. Connect your wallet")
    print("   3. Click the '💼 Dashboard' button")
    print("   4. Verify all data displays correctly")
    print("   5. Test auto-refresh (every 30 seconds)")
    print()
    return True


if __name__ == "__main__":
    try:
        run_all_tests()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
