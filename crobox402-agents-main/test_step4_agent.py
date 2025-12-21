"""
Test Step 4 - Enhanced AI Agent with OpenSea & CoinGecko Integration
Tests dynamic NFT/RWA viewing with wallet balance personalization
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "agents"))

from agents.conversational_agent import conversational_agent


async def test_step4():
    """Test enhanced conversational agent"""
    
    print("=" * 70)
    print("STEP 4: ENHANCED AI AGENT TEST")
    print("Dynamic NFT/RWA Viewing with OpenSea & CoinGecko Integration")
    print("=" * 70)
    print()
    
    # Test wallet address (for balance personalization)
    test_wallet = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"  # Hardhat test account
    
    test_cases = [
        {
            "query": "show me lazy ape nfts",
            "context": {"wallet_address": test_wallet},
            "description": "NFT search with OpenSea API"
        },
        {
            "query": "find tokenized gold under $5000",
            "context": {"wallet_address": test_wallet},
            "description": "RWA search with CoinGecko API"
        },
        {
            "query": "what's the CRO price?",
            "context": None,
            "description": "Price check with CoinGecko"
        },
        {
            "query": "show me affordable NFTs under $100",
            "context": {"wallet_address": test_wallet},
            "description": "NFT search with budget + personalization"
        },
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n{'='*70}")
        print(f"TEST {i}: {test['description']}")
        print(f"{'='*70}")
        print(f"👤 Query: {test['query']}")
        
        if test['context']:
            print(f"💼 Wallet: {test['context']['wallet_address']}")
        
        print()
        
        try:
            # Process message
            response = await conversational_agent.process_message(
                test['query'],
                context=test['context']
            )
            
            print(f"✅ Intent: {response.intent.type} (confidence: {response.intent.confidence:.0%})")
            print(f"\n🤖 Response:\n{response.response}")
            
            if response.assets:
                print(f"\n📦 Found {len(response.assets)} asset(s):")
                for asset in response.assets[:3]:  # Show first 3
                    print(f"   • {asset.get('name', 'Unknown')}")
                    if 'price' in asset:
                        print(f"     Price: ${asset['price']:,.2f}")
                    if 'floor_price' in asset:
                        print(f"     Floor: ${asset['floor_price']:,.2f}")
                    if 'source' in asset:
                        print(f"     Source: {asset['source']}")
            
            if response.metadata:
                print(f"\n📊 Metadata:")
                for key, value in response.metadata.items():
                    if key != "wallet_balance" or value is not None:
                        print(f"   • {key}: {value}")
            
            print(f"\n✅ Test {i} PASSED")
            
        except Exception as e:
            print(f"\n❌ Test {i} FAILED: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"\n{'='*70}")
    print("STEP 4 TESTING COMPLETE")
    print("="*70)
    print()
    print("✅ Key Features Implemented:")
    print("   1. OpenSea v2 API integration for NFT data")
    print("   2. CoinGecko API for RWA/commodity prices")
    print("   3. Wallet balance personalization")
    print("   4. Groq AI intent classification")
    print("   5. Dynamic asset viewing with live prices")
    print()
    print("📝 Next: Start backend server and test via /api/chat endpoint")
    print("   Command: python backend/x402_server.py")
    print()


if __name__ == "__main__":
    asyncio.run(test_step4())
