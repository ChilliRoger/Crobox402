"""
Test Smart Contract Interaction
Tests the Cronos verifier's contract interaction methods

This script demonstrates:
1. Connecting to Cronos testnet
2. Checking payment intent status
3. Querying contract statistics
4. Checking batch payment details
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from backend.cronos_verifier import get_verifier
from loguru import logger

def main():
    """Test contract interaction methods"""
    
    logger.info("=== Testing Cronos Contract Interaction ===\n")
    
    # Get verifier instance
    verifier = get_verifier()
    
    # Check connection
    logger.info("1. Testing Cronos Connection")
    logger.info(f"   Connected: {verifier.connected}")
    logger.info(f"   Chain ID: {verifier.chain_id}")
    network_name = "Cronos Testnet" if verifier.chain_id == 338 else "Cronos Mainnet" if verifier.chain_id == 25 else "Unknown"
    logger.info(f"   Network: {network_name}")
    logger.info(f"   RPC: https://evm-t3.cronos.org")
    
    if verifier.connected:
        try:
            block = verifier.w3.eth.block_number
            logger.info(f"   Current Block: {block:,}")
        except Exception as e:
            logger.error(f"   Error getting block: {e}")
    
    logger.info("")
    
    # Test payment intent checking
    logger.info("2. Testing Payment Intent Query")
    
    # Example intent ID (bytes32 hex)
    test_intent_id = "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
    
    intent_result = verifier.check_payment_intent(test_intent_id)
    
    if "error" in intent_result:
        if "mock" in intent_result:
            logger.warning(f"   Mock Mode: {intent_result['error']}")
            logger.info("   (This is expected if contracts aren't deployed yet)")
        else:
            logger.info(f"   Intent not found (expected): {intent_result['error']}")
    else:
        logger.info(f"   Intent ID: {intent_result.get('intent_id')}")
        logger.info(f"   Buyer: {intent_result.get('buyer')}")
        logger.info(f"   Seller: {intent_result.get('seller')}")
        logger.info(f"   Amount: {intent_result.get('amount')} CRO")
        logger.info(f"   Status: {intent_result.get('status')}")
        logger.info(f"   Asset ID: {intent_result.get('asset_id')}")
    
    logger.info("")
    
    # Test payment status check
    logger.info("3. Testing Payment Status Check")
    
    is_paid = verifier.is_payment_intent_paid(test_intent_id)
    logger.info(f"   Intent Paid: {is_paid}")
    
    logger.info("")
    
    # Test contract stats
    logger.info("4. Testing Contract Statistics")
    
    stats = verifier.get_contract_stats()
    
    if "error" in stats:
        if "mock" in stats:
            logger.warning(f"   Mock Mode: {stats['error']}")
        else:
            logger.info(f"   Stats Error: {stats['error']}")
    else:
        logger.info(f"   Total Volume: {stats.get('total_volume')} CRO")
        logger.info(f"   Total Fees: {stats.get('total_fees')} CRO")
        logger.info(f"   Platform Fee: {stats.get('platform_fee_percent')}%")
    
    logger.info("")
    
    # Test batch payment check
    logger.info("5. Testing Batch Payment Query")
    
    test_batch_id = "0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
    
    batch_result = verifier.check_batch_payment(test_batch_id)
    
    if "error" in batch_result:
        if "mock" in batch_result:
            logger.warning(f"   Mock Mode: {batch_result['error']}")
        else:
            logger.info(f"   Batch not found (expected): {batch_result['error']}")
    else:
        logger.info(f"   Buyer: {batch_result.get('buyer')}")
        logger.info(f"   Seller: {batch_result.get('seller')}")
        logger.info(f"   Total Amount: {batch_result.get('total_amount')} CRO")
        logger.info(f"   Item Count: {batch_result.get('item_count')}")
        logger.info(f"   Executed: {batch_result.get('executed')}")
    
    logger.info("")
    
    # Summary
    logger.info("=== Test Summary ===")
    
    if verifier.connected:
        logger.success("✓ Successfully connected to Cronos testnet")
        logger.info("✓ Contract interaction methods available")
        logger.info("")
        logger.info("Next Steps:")
        logger.info("1. Deploy contracts: cd contracts && npm install && npx hardhat run scripts/deploy.js --network cronosTestnet")
        logger.info("2. Update .env with deployed contract addresses")
        logger.info("3. Re-run this test to query actual deployed contracts")
    else:
        logger.warning("⚠ Not connected to Cronos - using mock mode")
        logger.info("")
        logger.info("To enable real blockchain interaction:")
        logger.info("1. Ensure web3.py is installed: pip install web3")
        logger.info("2. Set CRONOS_PRIVATE_KEY in .env")
        logger.info("3. Deploy contracts to Cronos testnet")
        logger.info("4. Set PAYMENT_GATEWAY_ADDRESS and BATCH_PROCESSOR_ADDRESS in .env")
    
    logger.info("")


if __name__ == "__main__":
    main()
