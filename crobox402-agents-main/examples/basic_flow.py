"""
Basic Flow Example - "Buy on the Go" Workflow
Demonstrates the complete flow: Query → Market Data → Payment Intent

This example shows how Crobox402 agents work together to enable
natural language asset purchases with x402 programmatic payments.
"""

import sys
import os

# Add agents directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'agents'))

from query_parser_agent import QueryParserAgent, ParsedQuery
from market_data_agent import MarketDataAgent, MarketAsset
from payment_intent_agent import PaymentIntentAgent, PaymentIntent
from loguru import logger


class Crobox402BasicFlow:
    """
    Orchestrates the basic "buy on the go" workflow
    
    Flow:
    1. User enters natural language query
    2. Query Parser extracts intent and filters
    3. Market Data Agent finds matching assets
    4. Payment Intent Agent prepares x402 payment
    5. (In production) Execute payment on Cronos
    """
    
    def __init__(self):
        self.query_parser = QueryParserAgent()
        self.market_data = MarketDataAgent()
        self.payment_intent = PaymentIntentAgent()
        logger.info("Crobox402 Basic Flow initialized")
    
    def execute_query(self, user_query: str):
        """Execute a complete query-to-payment flow"""
        
        print("\n" + "="*80)
        print("CROBOX402 - BUY ON THE GO WORKFLOW")
        print("="*80)
        print(f"\nUser Query: '{user_query}'\n")
        
        # Step 1: Parse Query
        print("STEP 1: Parse Natural Language Query")
        print("-" * 80)
        parsed = self.query_parser.parse(user_query)
        print(self.query_parser.format_summary(parsed))
        
        # Step 2: Fetch Market Data
        print("\nSTEP 2: Fetch Market Data")
        print("-" * 80)
        assets = self.market_data.search(parsed.asset_type, parsed.filters)
        print(f"Found {len(assets)} matching assets\n")
        
        if not assets:
            print("❌ No assets found matching your criteria.")
            return
        
        # Show top 3 results
        print("Top Results:")
        for i, asset in enumerate(assets[:3], 1):
            print(f"\n{i}. {asset.name}")
            print(f"   Price: ${asset.price} {asset.currency}")
            print(f"   Chain: {asset.chain.upper()}")
            print(f"   ID: {asset.id}")
        
        # Step 3: Create Payment Intent
        print("\n\nSTEP 3: Create Payment Intent")
        print("-" * 80)
        
        # Check if this is a buy intent
        if parsed.intent == 'buy':
            # For buy intent, create payment for first asset
            selected_asset = assets[0]
            
            print(f"Creating payment intent for: {selected_asset.name}")
            intent = self.payment_intent.create_intent(
                asset_id=selected_asset.id,
                asset_name=selected_asset.name,
                amount=selected_asset.price,
                currency=selected_asset.currency,
                chain=selected_asset.chain
            )
            
            print(self.payment_intent.format_intent(intent))
            
            # Step 4: Prepare x402 Payload
            print("\nSTEP 4: Prepare x402 Payment Payload")
            print("-" * 80)
            payload = self.payment_intent.prepare_x402_payload(intent)
            
            print("x402 Payment Payload:")
            print(f"  Protocol: {payload['protocol']}")
            print(f"  Amount: ${payload['amount']} {payload['currency']}")
            print(f"  Network: {payload['network']}")
            print(f"  Chain ID: {payload['chain_id']}")
            print(f"  Payment Address: {payload['payee']}")
            print(f"  Intent ID: {payload['intent_id']}")
            
            print("\n" + "="*80)
            print("✅ PAYMENT READY FOR EXECUTION")
            print("="*80)
            print("\nNext Steps:")
            print("1. User sends payment to address above")
            print("2. x402 protocol verifies payment on-chain")
            print("3. Asset transferred to buyer upon confirmation")
            print("4. Transaction recorded on Cronos blockchain")
            
        else:
            print(f"ℹ️  Intent is '{parsed.intent}', not 'buy'")
            print("   No payment intent created (search/info query)")
    
    def execute_batch_buy(self, user_query: str, num_items: int = 3):
        """Execute a batch purchase for gas optimization"""
        
        print("\n" + "="*80)
        print("CROBOX402 - BATCH BUY WORKFLOW (Gas Optimized)")
        print("="*80)
        print(f"\nUser Query: '{user_query}'")
        print(f"Batch Size: {num_items} items\n")
        
        # Parse and fetch
        parsed = self.query_parser.parse(user_query)
        assets = self.market_data.search(parsed.asset_type, parsed.filters)
        
        if len(assets) < num_items:
            print(f"⚠️  Only {len(assets)} assets available (requested {num_items})")
            num_items = len(assets)
        
        # Prepare batch
        batch_items = []
        for asset in assets[:num_items]:
            batch_items.append({
                "asset_id": asset.id,
                "name": asset.name,
                "amount": asset.price
            })
        
        print(f"Selected {num_items} items for batch purchase:")
        for i, item in enumerate(batch_items, 1):
            print(f"  {i}. {item['name']} - ${item['amount']}")
        
        # Create batch intent
        batch_intent = self.payment_intent.create_batch_intent(batch_items)
        print(self.payment_intent.format_intent(batch_intent))
        
        print("\n✅ BATCH PAYMENT READY")
        print(f"Gas Savings: ~70% compared to individual transactions")


def demo_scenarios():
    """Run demonstration scenarios"""
    
    flow = Crobox402BasicFlow()
    
    # Scenario 1: Buy cheap tokenized real estate
    print("\n\n" + "#"*80)
    print("# SCENARIO 1: Buy Cheap Tokenized Real Estate")
    print("#"*80)
    flow.execute_query("Buy cheap tokenized real estate under $100")
    
    input("\n\nPress Enter to continue to Scenario 2...")
    
    # Scenario 2: Search for NFTs (no purchase)
    print("\n\n" + "#"*80)
    print("# SCENARIO 2: Search for NFTs (Info Only)")
    print("#"*80)
    flow.execute_query("Show me trending NFTs on Cronos")
    
    input("\n\nPress Enter to continue to Scenario 3...")
    
    # Scenario 3: Batch purchase
    print("\n\n" + "#"*80)
    print("# SCENARIO 3: Batch Purchase (Gas Optimized)")
    print("#"*80)
    flow.execute_batch_buy("Buy affordable digital art under $80", num_items=3)
    
    print("\n\n" + "="*80)
    print("DEMO COMPLETE")
    print("="*80)
    print("\nCrobox402 Basic Flow Features Demonstrated:")
    print("✅ Natural language query parsing")
    print("✅ Market data fetching (mock)")
    print("✅ Payment intent generation")
    print("✅ x402 payload preparation")
    print("✅ Batch transaction support")
    print("\nReady for Cronos testnet deployment in next steps!")


if __name__ == "__main__":
    # Configure logger
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    
    # Run demo
    demo_scenarios()
