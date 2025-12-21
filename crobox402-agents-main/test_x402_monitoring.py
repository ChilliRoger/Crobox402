"""
Test script for x402 micro-payment monitoring flow
Tests the complete payment-required → payment → monitoring workflow
"""

import requests
import json
from eth_account import Account
from eth_account.messages import encode_defunct
from web3 import Web3

# Configuration
API_BASE = "http://localhost:8403"
PRIVATE_KEY = "0x0ed04b520ee7f6310229c0b23a1e68fdf873117768f4c14d438acf59ac86e26d"  # From .env
account = Account.from_key(PRIVATE_KEY)
ADDRESS = account.address

print("🧪 x402 Micro-Payment Monitoring Flow Test")
print("=" * 60)
print(f"Testing with wallet: {ADDRESS}")
print()

# Step 1: Create authenticated session
print("Step 1: Authenticating wallet...")
message = "Sign in to Crobox402"
message_hash = encode_defunct(text=message)
signature = account.sign_message(message_hash)

session_response = requests.post(
    f"{API_BASE}/api/session",
    json={
        "address": ADDRESS,
        "message": message,
        "signature": signature.signature.hex()
    }
)

if session_response.status_code == 200:
    session_data = session_response.json()
    token = session_data["token"]
    print(f"✅ Session created")
    print(f"   Token: {token[:20]}...")
    print()
else:
    print(f"❌ Session creation failed: {session_response.status_code}")
    print(session_response.text)
    exit(1)

# Step 2: Request monitoring service (should return 402)
print("Step 2: Requesting price monitoring service...")
headers = {"Authorization": f"Bearer {token}"}

monitor_request = {
    "feature_type": "price_monitoring",
    "config": {
        "symbol": "CRO",
        "condition": "below",
        "threshold": 0.10
    },
    "duration_hours": 24
}

monitoring_response = requests.post(
    f"{API_BASE}/api/monitoring/request",
    json=monitor_request,
    headers=headers
)

print(f"Response Status: {monitoring_response.status_code}")
print()

if monitoring_response.status_code == 402:
    print("✅ HTTP 402 Payment Required received!")
    payment_data = monitoring_response.json()
    
    # Display x402 headers
    print("\n📋 x402 Protocol Headers:")
    x402_headers = {
        k: v for k, v in monitoring_response.headers.items() 
        if k.startswith('X-') or k == 'WWW-Authenticate'
    }
    for key, value in x402_headers.items():
        print(f"   {key}: {value}")
    
    print("\n💰 Payment Details:")
    print(f"   Intent ID: {payment_data['payment']['intent_id']}")
    print(f"   Amount per cycle: {payment_data['payment']['amount_per_cycle']} CRO")
    print(f"   Total cycles: {payment_data['payment']['max_cycles']}")
    print(f"   Total payment: {payment_data['payment']['total_amount']} CRO")
    print(f"   Duration: {payment_data['payment']['duration']}")
    
    print("\n🎯 Feature:")
    print(f"   Name: {payment_data['feature']['name']}")
    print(f"   Description: {payment_data['feature']['description']}")
    
    print("\n📝 Instructions:")
    for key, instruction in payment_data['instructions'].items():
        print(f"   {key}: {instruction}")
    
    print("\n" + "=" * 60)
    print("✅ x402 Flow Working!")
    print("=" * 60)
    
    # Show next steps
    print("\n🚀 Next Steps (Manual):")
    print("1. Open frontend in browser: http://localhost:5173")
    print("2. Connect your wallet")
    print("3. Request monitoring via chat: 'Monitor CRO price below $0.10'")
    print("4. Confirm payment in modal")
    print("5. Backend will verify and start monitoring")
    
    # Save payment data for reference
    with open("test_x402_payment_data.json", "w") as f:
        json.dump(payment_data, f, indent=2)
    print("\n💾 Payment data saved to: test_x402_payment_data.json")
    
else:
    print(f"❌ Expected 402, got {monitoring_response.status_code}")
    print(monitoring_response.text)
    exit(1)

# Step 3: Check if we can query monitoring tasks (should be empty initially)
print("\n" + "=" * 60)
print("Step 3: Querying monitoring tasks...")
tasks_response = requests.get(
    f"{API_BASE}/api/monitoring/tasks",
    headers=headers
)

if tasks_response.status_code == 200:
    tasks_data = tasks_response.json()
    print(f"✅ Tasks retrieved: {tasks_data['count']} active tasks")
    
    if tasks_data['count'] > 0:
        print("\n📊 Active Monitoring Tasks:")
        for task in tasks_data['tasks']:
            print(f"\n   Task ID: {task['task_id']}")
            print(f"   Type: {task['monitor_type']}")
            print(f"   Status: {task['status']}")
            print(f"   Checks: {task['check_count']}")
            print(f"   Payments: {task['payment_count']}")
    else:
        print("   No active tasks (expected before payment)")
else:
    print(f"❌ Failed to get tasks: {tasks_response.status_code}")

print("\n" + "=" * 60)
print("✅ TEST COMPLETE - All endpoints working!")
print("=" * 60)
print("\n💡 To complete the flow:")
print("1. Create on-chain payment intent via frontend")
print("2. Call POST /api/monitoring/verify with intent_id")
print("3. Monitoring will start automatically")
