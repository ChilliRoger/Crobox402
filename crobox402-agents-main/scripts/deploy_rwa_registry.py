"""
Deploy RWA Registry Contract to Cronos Testnet
Includes sample RWA assets (real estate, gold, oil)
"""

from web3 import Web3
from eth_account import Account
from solcx import compile_source, install_solc, set_solc_version
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

# Load environment
load_dotenv()

# Chainlink Price Feed Addresses on Cronos Testnet (if available)
# Note: Cronos testnet might not have all feeds, these are examples
CHAINLINK_FEEDS_TESTNET = {
    "GOLD_USD": "0x0000000000000000000000000000000000000000",  # Placeholder - update if available
    "OIL_USD": "0x0000000000000000000000000000000000000000",   # Placeholder - update if available
}

# For production, use real Chainlink feeds:
# https://data.chain.link/feeds/cronos/mainnet

def compile_contract():
    """Compile the RWA Registry contract"""
    logger.info("🔨 Compiling RWA Registry contract...")
    
    # Install Solidity compiler
    try:
        install_solc('0.8.20')
        set_solc_version('0.8.20')
    except Exception as e:
        logger.warning(f"Solc installation warning: {e}")
    
    # Read contract source
    contract_path = Path(__file__).parent.parent / "contracts" / "RWARegistry.sol"
    with open(contract_path, 'r') as file:
        contract_source = file.read()
    
    # Compile (simplified - no external dependencies)
    compiled_sol = compile_source(
        contract_source,
        output_values=['abi', 'bin'],
        solc_version='0.8.20'
    )
    
    # Extract contract interface
    contract_id, contract_interface = compiled_sol.popitem()
    
    logger.success("✅ Contract compiled successfully")
    return contract_interface['abi'], contract_interface['bin']


def deploy_contract(w3: Web3, account: Account, abi, bytecode):
    """Deploy RWA Registry to Cronos Testnet"""
    logger.info("🚀 Deploying RWA Registry to Cronos Testnet...")
    
    # Create contract instance
    Contract = w3.eth.contract(abi=abi, bytecode=bytecode)
    
    # Build transaction
    nonce = w3.eth.get_transaction_count(account.address)
    
    transaction = Contract.constructor().build_transaction({
        'from': account.address,
        'nonce': nonce,
        'gas': 3000000,
        'gasPrice': w3.eth.gas_price,
        'chainId': int(os.getenv('CRONOS_CHAIN_ID', '338'))
    })
    
    # Sign transaction
    signed_txn = account.sign_transaction(transaction)
    
    # Send transaction
    tx_hash = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
    logger.info(f"📡 Transaction sent: {tx_hash.hex()}")
    
    # Wait for receipt
    logger.info("⏳ Waiting for confirmation...")
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    
    contract_address = tx_receipt['contractAddress']
    logger.success(f"✅ RWA Registry deployed at: {contract_address}")
    
    return contract_address, tx_receipt


def register_sample_rwas(w3: Web3, account: Account, contract_address: str, abi):
    """Register sample RWA assets for testing"""
    logger.info("📝 Registering sample RWA assets...")
    
    contract = w3.eth.contract(address=contract_address, abi=abi)
    
    # Sample RWAs to register
    sample_rwas = [
        {
            "assetType": 0,  # REAL_ESTATE
            "name": "Luxury Beachfront Villa - Cronos Bay",
            "location": "123 Ocean Drive, Cronos Bay, CB 12345",
            "valuation": 2_500_000_000_000,  # $2.5M (6 decimals)
            "tokenizedAmount": 1,  # 1 property
            "documentHash": "QmX7ZwR3fK8vN2pL4mQ9xY6bT5eW1cV8jH3nM4sA2dF9gB",  # Example IPFS hash
            "priceOracle": "0x0000000000000000000000000000000000000000",  # No oracle for real estate
        },
        {
            "assetType": 0,  # REAL_ESTATE
            "name": "Commercial Office Building - Downtown",
            "location": "456 Business Ave, Metro City, MC 67890",
            "valuation": 5_000_000_000_000,  # $5M
            "tokenizedAmount": 1,
            "documentHash": "QmY8AwS4gL9wO3qM5nP0zX7cU6fR2jK4mH5oN6tB3eG0aC",
            "priceOracle": "0x0000000000000000000000000000000000000000",
        },
        {
            "assetType": 1,  # GOLD
            "name": "Gold Bullion Token - 1000g",
            "location": "Secure Vault - Switzerland",
            "valuation": 65_000_000_000,  # $65,000 (current gold price ~$65/g)
            "tokenizedAmount": 1000,  # 1000 grams
            "documentHash": "QmZ9BxT5hM0xP4oN6rQ1yY8dV7gS3kL5nI6pO7uC4fH1bD",
            "priceOracle": CHAINLINK_FEEDS_TESTNET.get("GOLD_USD", "0x0000000000000000000000000000000000000000"),
        },
        {
            "assetType": 2,  # OIL
            "name": "WTI Crude Oil - 100 Barrels",
            "location": "Oil Reserve - Texas, USA",
            "valuation": 7_000_000_000,  # $7,000 (100 barrels * $70/barrel)
            "tokenizedAmount": 100,  # 100 barrels
            "documentHash": "QmA0CyU6iN1yQ5pO8sR2zY9eW3gT4lM6oJ7qP8vD5fI2cE",
            "priceOracle": CHAINLINK_FEEDS_TESTNET.get("OIL_USD", "0x0000000000000000000000000000000000000000"),
        },
        {
            "assetType": 3,  # BOND
            "name": "US Treasury Bond - 10 Year",
            "location": "Digital - US Treasury",
            "valuation": 100_000_000_000,  # $100,000 face value
            "tokenizedAmount": 100000,  # $100k
            "documentHash": "QmB1DzV7jO2zR6qP9tS3yY0fX4hU5mN7pK8rQ9wE6gJ3dF",
            "priceOracle": "0x0000000000000000000000000000000000000000",
        },
    ]
    
    registered_ids = []
    
    for idx, rwa in enumerate(sample_rwas):
        logger.info(f"📄 Registering RWA {idx+1}/{len(sample_rwas)}: {rwa['name']}")
        
        nonce = w3.eth.get_transaction_count(account.address)
        
        # Build transaction
        txn = contract.functions.registerRWA(
            rwa['assetType'],
            rwa['name'],
            rwa['location'],
            rwa['valuation'],
            rwa['tokenizedAmount'],
            rwa['documentHash'],
            rwa['priceOracle'],
            account.address  # Owner
        ).build_transaction({
            'from': account.address,
            'nonce': nonce,
            'gas': 500000,
            'gasPrice': w3.eth.gas_price,
            'chainId': int(os.getenv('CRONOS_CHAIN_ID', '338'))
        })
        
        # Sign and send
        signed_txn = account.sign_transaction(txn)
        tx_hash = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        
        # Wait for confirmation
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
        
        # Get token ID from event logs
        token_id = contract.events.RWARegistered().process_receipt(receipt)[0]['args']['tokenId']
        registered_ids.append(token_id)
        
        logger.success(f"✅ Registered Token ID: {token_id}")
    
    logger.success(f"🎉 Successfully registered {len(registered_ids)} RWA assets!")
    return registered_ids


def save_deployment_info(contract_address: str, abi, token_ids: list):
    """Save deployment information to .env and JSON"""
    logger.info("💾 Saving deployment information...")
    
    # Update .env
    env_path = Path(__file__).parent.parent / ".env"
    with open(env_path, 'r') as f:
        env_content = f.read()
    
    # Add or update RWA_REGISTRY_ADDRESS
    if "RWA_REGISTRY_ADDRESS=" in env_content:
        env_content = env_content.replace(
            "RWA_REGISTRY_ADDRESS=",
            f"RWA_REGISTRY_ADDRESS={contract_address}"
        )
    else:
        env_content += f"\nRWA_REGISTRY_ADDRESS={contract_address}\n"
    
    with open(env_path, 'w') as f:
        f.write(env_content)
    
    # Save ABI and deployment info
    deployment_info = {
        "contractAddress": contract_address,
        "abi": abi,
        "sampleTokenIds": token_ids,
        "network": "cronos-testnet",
        "chainId": 338,
        "deployedAt": str(Path(__file__).parent.parent)
    }
    
    output_path = Path(__file__).parent.parent / "contracts" / "RWARegistry_deployment.json"
    with open(output_path, 'w') as f:
        json.dump(deployment_info, f, indent=2)
    
    logger.success(f"✅ Deployment info saved to {output_path}")


def main():
    """Main deployment script"""
    logger.info("🚀 Starting RWA Registry Deployment")
    logger.info("=" * 60)
    
    # Connect to Cronos
    rpc_url = os.getenv('CRONOS_RPC_URL', 'https://evm-t3.cronos.org')
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    
    if not w3.is_connected():
        logger.error("❌ Failed to connect to Cronos Testnet")
        return
    
    logger.success(f"✅ Connected to Cronos Testnet (Chain ID: {w3.eth.chain_id})")
    
    # Load account
    private_key = os.getenv('CRONOS_PRIVATE_KEY')
    if not private_key:
        logger.error("❌ CRONOS_PRIVATE_KEY not found in .env")
        return
    
    if not private_key.startswith('0x'):
        private_key = '0x' + private_key
    
    account = Account.from_key(private_key)
    balance = w3.eth.get_balance(account.address)
    
    logger.info(f"💰 Deployer: {account.address}")
    logger.info(f"💰 Balance: {w3.from_wei(balance, 'ether')} tCRO")
    
    if balance == 0:
        logger.error("❌ Insufficient balance for deployment")
        return
    
    # Compile contract
    abi, bytecode = compile_contract()
    
    # Deploy contract
    contract_address, receipt = deploy_contract(w3, account, abi, bytecode)
    logger.info(f"⛽ Gas used: {receipt['gasUsed']:,}")
    
    # Register sample RWAs
    token_ids = register_sample_rwas(w3, account, contract_address, abi)
    
    # Save deployment info
    save_deployment_info(contract_address, abi, token_ids)
    
    logger.success("=" * 60)
    logger.success("🎉 RWA REGISTRY DEPLOYMENT COMPLETE!")
    logger.success("=" * 60)
    logger.info(f"📍 Contract Address: {contract_address}")
    logger.info(f"🔗 Explorer: https://explorer.cronos.org/testnet/address/{contract_address}")
    logger.info(f"📊 Registered Assets: {len(token_ids)}")
    logger.info(f"🏷️  Token IDs: {token_ids}")
    logger.success("=" * 60)


if __name__ == "__main__":
    main()
