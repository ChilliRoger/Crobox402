"""
Quick test to verify intent detection for conditional purchases
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.conversational_agent import conversational_agent


async def test_intents():
    """Test various query patterns"""
    
    test_queries = [
        # Conditional buy patterns (should be conditional_buy)
        "Buy DOODLES if floor drops below $1200",
        "Purchase AZUKI when price below 5000",
        "Buy BAYC if it goes below 10k",
        "Automatically purchase MAYC when floor drops",
        
        # Alert patterns (should be set_alert)
        "Alert me when BAYC drops below 10k",
        "Notify me if CRO goes below $0.10",
        "Tell me when DOODLES floor drops",
        
        # Other patterns
        "Show me NFTs under $100",
        "What's the BAYC floor price?",
    ]
    
    print("=" * 80)
    print("Intent Detection Test")
    print("=" * 80)
    
    for query in test_queries:
        response = await conversational_agent.process_message(query)
        intent = response.intent.type
        confidence = response.intent.confidence
        
        # Color code based on intent
        if intent == "conditional_buy":
            marker = "🎯"
        elif intent == "set_alert":
            marker = "🔔"
        elif intent == "search_nft":
            marker = "🔍"
        elif intent == "check_price":
            marker = "📊"
        else:
            marker = "❓"
        
        print(f"\n{marker} Query: {query}")
        print(f"   Intent: {intent} ({confidence:.0%})")
    
    print("\n" + "=" * 80)
    print("✅ Intent detection test complete!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_intents())
