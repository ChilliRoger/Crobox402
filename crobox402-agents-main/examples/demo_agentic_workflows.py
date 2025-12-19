"""
Demo: Agentic Finance Workflows for Hackathon
Showcases multi-step automated trading with risk management
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.agentic_workflow_manager import AgenticWorkflowManager, WorkflowStatus
from agents.cryptocom_wallet_sdk import CryptoComWalletSDK
from backend.logger import logger, performance_tracker


async def demo_batch_purchase_workflow():
    """
    Demo 1: Batch Purchase with Risk Management
    Shows: Multi-step workflow, conditional logic, risk assessment
    """
    logger.info("\n" + "🎯"*30)
    logger.info("DEMO 1: AGENTIC BATCH PURCHASE WITH RISK MANAGEMENT")
    logger.info("🎯"*30 + "\n")
    
    manager = AgenticWorkflowManager(agent_type="batch_purchase_agent")
    
    # Define assets to purchase
    assets = [
        {
            "asset_id": "nft_bayc_001",
            "asset_name": "Bored Ape #1234",
            "price": 4.85,  # ETH
            "asset_type": "nft"
        },
        {
            "asset_id": "nft_mayc_002",
            "asset_name": "Mutant Ape #5678",
            "price": 0.698,  # ETH
            "asset_type": "nft"
        },
        {
            "asset_id": "rwa_gold_003",
            "asset_name": "Gold Bullion 10g",
            "price": 650,  # USD
            "asset_type": "rwa"
        }
    ]
    
    logger.info(f"📦 Attempting to purchase {len(assets)} assets:")
    for asset in assets:
        logger.info(f"   • {asset['asset_name']}: {asset['price']} ({asset['asset_type'].upper()})")
    
    # Create workflow with risk management
    workflow = await manager.create_batch_purchase_workflow(
        assets=assets,
        buyer_address="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
        max_total_amount=10000,  # $10k max
        risk_threshold=0.7  # Only execute if risk score < 0.7
    )
    
    # Execute workflow
    result = await manager.execute_workflow(workflow)
    
    # Show results
    logger.info("\n" + "="*60)
    logger.info("📊 BATCH PURCHASE RESULTS:")
    logger.info("="*60)
    logger.info(f"Status: {result['status']}")
    
    if result['status'] == 'completed':
        logger.success("✅ Batch purchase completed successfully!")
        
        # Show risk assessment
        risk_result = result['results'].get('assess_risk', {})
        logger.info(f"\n🎲 Risk Assessment:")
        logger.info(f"   Risk Score: {risk_result.get('risk_score', 0):.2%}")
        logger.info(f"   Risk Level: {risk_result.get('risk_level', 'unknown').upper()}")
        logger.info(f"   Recommendation: {risk_result.get('recommendation', 'N/A')}")
        
        # Show totals
        totals = result['results'].get('calculate_totals', {})
        logger.info(f"\n💰 Totals:")
        logger.info(f"   Total Amount: ${totals.get('total_amount', 0):.2f}")
        logger.info(f"   Asset Count: {totals.get('asset_count', 0)}")
        logger.info(f"   Average Price: ${totals.get('average_price', 0):.2f}")
        
    else:
        logger.error(f"❌ Batch purchase failed: {result.get('error', 'Unknown error')}")
    
    return result


async def demo_rwa_settlement_workflow():
    """
    Demo 2: RWA Settlement Workflow
    Shows: Escrow, token transfer, payment release (atomic settlement)
    """
    logger.info("\n" + "🏠"*30)
    logger.info("DEMO 2: RWA SETTLEMENT WORKFLOW")
    logger.info("🏠"*30 + "\n")
    
    manager = AgenticWorkflowManager(agent_type="rwa_settlement_agent")
    
    # RWA details
    rwa_token_id = 3  # Gold Bullion Token from RWA Registry
    amount = 650.0  # $650
    
    logger.info(f"🔄 Settling RWA Token #{rwa_token_id}")
    logger.info(f"   Amount: ${amount:.2f}")
    logger.info(f"   Buyer: 0x742d35...0bEb")
    logger.info(f"   Seller: 0x8c2bc4...A0be")
    
    # Create RWA settlement workflow
    workflow = await manager.create_rwa_settlement_workflow(
        rwa_token_id=rwa_token_id,
        buyer_address="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
        seller_address="0x8c2bc407Eb20D9F81BFfa633551FdbfdE2B0A0be",
        amount=amount,
        settlement_type="instant"
    )
    
    # Execute workflow
    result = await manager.execute_workflow(workflow)
    
    # Show results
    logger.info("\n" + "="*60)
    logger.info("📊 RWA SETTLEMENT RESULTS:")
    logger.info("="*60)
    logger.info(f"Status: {result['status']}")
    
    if result['status'] == 'completed':
        logger.success("✅ RWA settlement completed successfully!")
        
        # Show workflow steps
        logger.info(f"\n📝 Settlement Steps Completed:")
        for step_name, step_result in result['results'].items():
            logger.info(f"   ✓ {step_name}: {step_result}")
            
    else:
        logger.error(f"❌ RWA settlement failed: {result.get('error', 'Unknown error')}")
    
    return result


async def demo_wallet_sdk_integration():
    """
    Demo 3: Crypto.com Wallet SDK Integration
    Shows: Direct settlements, batch payments, cost estimation
    """
    logger.info("\n" + "🔷"*30)
    logger.info("DEMO 3: CRYPTO.COM WALLET SDK INTEGRATION")
    logger.info("🔷"*30 + "\n")
    
    wallet = CryptoComWalletSDK()
    
    # Check if wallet is configured
    if wallet.account:
        logger.info("✅ Wallet initialized with private key")
        
        # Get balance
        balance = await wallet.get_wallet_balance()
        logger.info(f"\n💰 Current Balance:")
        logger.info(f"   Address: {balance['address'][:10]}...")
        logger.info(f"   CRO: {balance['balance_cro']:.4f}")
        logger.info(f"   USD: ${balance['balance_usd']:.2f}")
        
        # Estimate settlement cost
        logger.info(f"\n📊 Settlement Cost Estimate:")
        estimate = await wallet.estimate_settlement_cost(
            to_address="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
            amount=0.1
        )
        logger.info(f"   Gas Price: {estimate['gas_price_gwei']:.2f} Gwei")
        logger.info(f"   Gas Limit: {estimate['gas_limit']}")
        logger.info(f"   Estimated Gas: {estimate['estimated_gas_cro']:.6f} CRO")
        logger.info(f"   Total Cost: {estimate['total_cost_cro']:.6f} CRO")
        
        # Note: Actual sending requires tCRO balance
        logger.info("\n💡 To execute real transactions:")
        logger.info("   1. Get test CRO from: https://cronos.org/faucet")
        logger.info("   2. Use wallet.send_payment() or wallet.batch_settlement()")
        
    else:
        logger.warning("⚠️  Wallet private key not configured")
        logger.info("\n💡 To enable Wallet SDK:")
        logger.info("   1. Set WALLET_PRIVATE_KEY in .env")
        logger.info("   2. Wallet SDK will enable:")
        logger.info("      • Direct CRO transfers")
        logger.info("      • Batch settlements")
        logger.info("      • Escrow management")
        logger.info("      • Settlement verification")


async def demo_conditional_logic():
    """
    Demo 4: Conditional Logic in Agentic Trading
    Shows: Risk-based decision making, automatic rejection of high-risk trades
    """
    logger.info("\n" + "⚖️ "*30)
    logger.info("DEMO 4: CONDITIONAL LOGIC & RISK MANAGEMENT")
    logger.info("⚖️ "*30 + "\n")
    
    manager = AgenticWorkflowManager(agent_type="risk_manager_agent")
    
    # Scenario 1: Low-risk trade (should succeed)
    logger.info("📊 Scenario 1: Low-Risk Trade")
    low_risk_assets = [
        {"asset_id": "rwa_bond_001", "asset_name": "US Treasury Bond", "price": 1000}
    ]
    
    workflow1 = await manager.create_batch_purchase_workflow(
        assets=low_risk_assets,
        buyer_address="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
        max_total_amount=5000,
        risk_threshold=0.7  # 70% threshold
    )
    
    result1 = await manager.execute_workflow(workflow1)
    logger.info(f"   Result: {result1['status']} ✅")
    
    # Scenario 2: High-risk trade (should be rejected)
    logger.info("\n📊 Scenario 2: High-Risk Trade")
    high_risk_assets = [
        {"asset_id": "nft_001", "asset_name": "Rare NFT #1", "price": 50000}  # Very expensive
    ]
    
    workflow2 = await manager.create_batch_purchase_workflow(
        assets=high_risk_assets,
        buyer_address="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
        max_total_amount=100000,
        risk_threshold=0.5  # Stricter 50% threshold
    )
    
    result2 = await manager.execute_workflow(workflow2)
    if result2['status'] == 'failed':
        logger.warning(f"   Result: {result2['status']} ⚠️  (Expected - risk too high)")
        logger.info(f"   Reason: {result2.get('error', 'Unknown')}")
    else:
        logger.info(f"   Result: {result2['status']}")


async def main():
    """Run all agentic finance demos"""
    logger.info("\n" + "🌟"*40)
    logger.info("CROBOX402 - AGENTIC FINANCE WORKFLOW DEMONSTRATIONS")
    logger.info("Hackathon Track: Agentic Finance & Payments")
    logger.info("🌟"*40 + "\n")
    
    try:
        # Demo 1: Batch Purchase
        await demo_batch_purchase_workflow()
        await asyncio.sleep(2)
        
        # Demo 2: RWA Settlement
        await demo_rwa_settlement_workflow()
        await asyncio.sleep(2)
        
        # Demo 3: Wallet SDK
        await demo_wallet_sdk_integration()
        await asyncio.sleep(2)
        
        # Demo 4: Conditional Logic
        await demo_conditional_logic()
        
        # Show performance metrics
        logger.info("\n" + "="*60)
        logger.info("📈 OVERALL PERFORMANCE METRICS")
        logger.info("="*60)
        performance_tracker.log_metrics()
        
        logger.info("\n" + "🎉"*40)
        logger.success("ALL AGENTIC WORKFLOW DEMOS COMPLETED SUCCESSFULLY!")
        logger.info("🎉"*40 + "\n")
        
        logger.info("💡 Key Takeaways:")
        logger.info("   ✅ Multi-step workflows with error handling")
        logger.info("   ✅ Risk-based conditional logic")
        logger.info("   ✅ Atomic RWA settlements (escrow → transfer → payment)")
        logger.info("   ✅ Transaction batching for gas optimization")
        logger.info("   ✅ Crypto.com Wallet SDK integration")
        logger.info("   ✅ Complete observability and logging")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
