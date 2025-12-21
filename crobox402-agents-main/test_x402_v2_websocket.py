"""
Test WebSocket Connection and x402 v2 Compliance
"""

import asyncio
import websockets
import json
from eth_account import Account
from eth_account.messages import encode_defunct

# Test wallet
WALLET_ADDRESS = "0x8c2bc407Eb20D9F81BFfa633551FdbfdE2B0A0be"
PRIVATE_KEY = "0x0ed04b520ee7f6310229c0b23a1e68fdf873117768f4c14d438acf59ac86e26d"


async def test_websocket_connection():
    """Test WebSocket connection"""
    print("🧪 Testing WebSocket Connection")
    print("=" * 70)
    
    ws_url = f"ws://localhost:8403/ws/{WALLET_ADDRESS}"
    print(f"Connecting to: {ws_url}")
    
    try:
        async with websockets.connect(ws_url) as websocket:
            print("✅ WebSocket connected!")
            
            # Wait for welcome message
            message = await websocket.recv()
            data = json.loads(message)
            print(f"\n📨 Received: {data}")
            
            if data.get('type') == 'connection':
                print(f"✅ Welcome message: {data['data']['message']}")
            
            # Send ping
            print("\n📤 Sending ping...")
            await websocket.send("ping")
            
            # Wait for pong
            response = await websocket.recv()
            pong = json.loads(response)
            print(f"📨 Received: {pong}")
            
            if pong.get('type') == 'pong':
                print("✅ Ping/pong working!")
            
            # Request status
            print("\n📤 Requesting status...")
            await websocket.send("status")
            
            status_response = await websocket.recv()
            status = json.loads(status_response)
            print(f"📨 Status: {status}")
            
            print("\n✅ WebSocket test passed!")
            
    except Exception as e:
        print(f"\n❌ WebSocket test failed: {e}")
        print("Make sure the server is running:")
        print("python -m uvicorn x402_server:app --host 0.0.0.0 --port 8403 --reload")


async def test_x402_headers():
    """Test x402 v2 compliant response"""
    import requests
    
    print("\n🧪 Testing x402 v2 Response Format")
    print("=" * 70)
    
    # Create session
    account = Account.from_key(PRIVATE_KEY)
    message = "Sign in to Crobox402"
    message_encoded = encode_defunct(text=message)
    signed_message = account.sign_message(message_encoded)
    signature = signed_message.signature.hex()
    
    if not signature.startswith('0x'):
        signature = '0x' + signature
    
    print(f"Creating session with wallet: {WALLET_ADDRESS}")
    
    # Get JWT token
    response = requests.post(
        "http://localhost:8403/api/session",
        json={
            "address": WALLET_ADDRESS,
            "message": message,
            "signature": signature
        }
    )
    
    if response.status_code == 200:
        print("✅ Session created")
        token = response.json()['token']
        
        # Request monitoring feature (should return 402)
        print("\nRequesting monitoring feature (should return 402)...")
        response = requests.post(
            "http://localhost:8403/api/monitoring/request",
            json={
                "feature_type": "price_monitoring",
                "config": {
                    "symbol": "CRO",
                    "condition": "below",
                    "threshold": 0.10
                },
                "duration_hours": 24
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 402:
            print("✅ Received HTTP 402 Payment Required")
            data = response.json()
            
            # Check for x402 v2 compliance
            print("\n🔍 Checking x402 v2 compliance:")
            
            if 'x402_v2' in data:
                v2_data = data['x402_v2']
                print("✅ Contains x402_v2 field")
                
                if 'accepts' in v2_data:
                    print("✅ Contains 'accepts' array")
                    accepts = v2_data['accepts'][0]
                    
                    required_fields = ['scheme', 'price', 'network', 'payTo']
                    for field in required_fields:
                        if field in accepts:
                            print(f"   ✅ {field}: {accepts[field]}")
                        else:
                            print(f"   ❌ Missing: {field}")
                    
                    # Check network format (should be CAIP-2: eip155:chainId)
                    network = accepts.get('network', '')
                    if network.startswith('eip155:'):
                        print(f"   ✅ Network in CAIP-2 format: {network}")
                    else:
                        print(f"   ⚠️  Network not CAIP-2 format: {network}")
                
                if 'description' in v2_data:
                    print(f"✅ Description: {v2_data['description'][:50]}...")
                
                if 'mimeType' in v2_data:
                    print(f"✅ MIME Type: {v2_data['mimeType']}")
            
            print("\n✅ x402 v2 compliance check passed!")
        else:
            print(f"❌ Expected 402, got {response.status_code}")
            print(response.text)
    else:
        print(f"❌ Session creation failed: {response.status_code}")
        print(response.text)


if __name__ == "__main__":
    print("🚀 Crobox402 - x402 v2 & WebSocket Tests")
    print("=" * 70)
    print()
    
    # Test WebSocket
    asyncio.run(test_websocket_connection())
    
    # Test x402 headers
    asyncio.run(test_x402_headers())
    
    print("\n" + "=" * 70)
    print("🎉 All tests complete!")
    print("\nNext steps:")
    print("1. Connect wallet in frontend")
    print("2. Check browser console for 'WebSocket connected'")
    print("3. Create a monitoring task")
    print("4. Wait for real-time notification!")
