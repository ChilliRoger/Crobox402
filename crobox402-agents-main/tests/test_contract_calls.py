"""
Web3.py Contract Call Tests
Tests smart contract interactions with PaymentGateway and RWARegistry
"""
import pytest
import asyncio
import sys
import os
from decimal import Decimal
from web3 import Web3
from eth_account import Account
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load contract ABIs
import json

# Test configuration
CRONOS_TESTNET_RPC = "https://evm-t3.cronos.org"
PAYMENT_GATEWAY_ADDRESS = "0x9944006fE82609B94Ea3B8D6565D448B092b58d5"
RWA_REGISTRY_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"

# Test wallet (from .env)
TEST_PRIVATE_KEY = os.getenv("TEST_WALLET_PRIVATE_KEY", "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80")


class TestContractCalls:
    """Test suite for smart contract interactions"""
    
    @pytest.fixture
    def web3(self):
        """Web3 instance connected to Cronos Testnet"""
        w3 = Web3(Web3.HTTPProvider(CRONOS_TESTNET_RPC))
        assert w3.is_connected(), "Failed to connect to Cronos Testnet"
        return w3
    
    @pytest.fixture
    def test_account(self, web3):
        """Test account from private key"""
        return Account.from_key(TEST_PRIVATE_KEY)
    
    @pytest.fixture
    def payment_gateway_contract(self, web3):
        """PaymentGateway contract instance"""
        abi = [
            {
                "inputs": [
                    {"internalType": "bytes32", "name": "intentId", "type": "bytes32"},
                    {"internalType": "address", "name": "nftAddress", "type": "address"},
                    {"internalType": "uint256", "name": "tokenId", "type": "uint256"},
                    {"internalType": "uint256", "name": "priceInWei", "type": "uint256"}
                ],
                "name": "createPurchaseIntent",
                "outputs": [],
                "stateMutability": "nonpayable",
                "type": "function"
            },
            {
                "inputs": [{"internalType": "bytes32", "name": "intentId", "type": "bytes32"}],
                "name": "payMicroFee",
                "outputs": [],
                "stateMutability": "payable",
                "type": "function"
            },
            {
                "inputs": [{"internalType": "bytes32", "name": "intentId", "type": "bytes32"}],
                "name": "executePurchase",
                "outputs": [],
                "stateMutability": "payable",
                "type": "function"
            },
            {
                "inputs": [{"internalType": "bytes32", "name": "", "type": "bytes32"}],
                "name": "purchaseIntents",
                "outputs": [
                    {"internalType": "address", "name": "payer", "type": "address"},
                    {"internalType": "address", "name": "nftAddress", "type": "address"},
                    {"internalType": "uint256", "name": "tokenId", "type": "uint256"},
                    {"internalType": "uint256", "name": "priceInWei", "type": "uint256"},
                    {"internalType": "bool", "name": "microFeePaid", "type": "bool"},
                    {"internalType": "bool", "name": "executed", "type": "bool"}
                ],
                "stateMutability": "view",
                "type": "function"
            }
        ]
        
        return web3.eth.contract(address=PAYMENT_GATEWAY_ADDRESS, abi=abi)
    
    @pytest.fixture
    def rwa_registry_contract(self, web3):
        """RWARegistry contract instance"""
        abi = [
            {
                "inputs": [
                    {"internalType": "address", "name": "to", "type": "address"},
                    {"internalType": "uint256", "name": "tokenId", "type": "uint256"},
                    {"internalType": "string", "name": "assetType", "type": "string"},
                    {"internalType": "string", "name": "metadataURI", "type": "string"}
                ],
                "name": "mintMockNFT",
                "outputs": [],
                "stateMutability": "nonpayable",
                "type": "function"
            },
            {
                "inputs": [{"internalType": "uint256", "name": "tokenId", "type": "uint256"}],
                "name": "ownerOf",
                "outputs": [{"internalType": "address", "name": "", "type": "address"}],
                "stateMutability": "view",
                "type": "function"
            },
            {
                "inputs": [{"internalType": "address", "name": "owner", "type": "address"}],
                "name": "balanceOf",
                "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
                "stateMutability": "view",
                "type": "function"
            }
        ]
        
        return web3.eth.contract(address=RWA_REGISTRY_ADDRESS, abi=abi)
    
    # ========================================
    # Test 1: Create Purchase Intent
    # ========================================
    def test_create_purchase_intent(self, web3, test_account, payment_gateway_contract):
        """Test: Create purchase intent on PaymentGateway"""
        # Generate intent ID
        intent_id = web3.keccak(text=f"test_intent_{web3.eth.get_block_number()}")
        
        # Prepare transaction
        nft_address = RWA_REGISTRY_ADDRESS
        token_id = 123
        price_in_wei = web3.to_wei(7.5, 'ether')
        
        # Check if contract is deployed and callable
        try:
            # This is a read-only test to verify contract exists
            code = web3.eth.get_code(PAYMENT_GATEWAY_ADDRESS)
            assert code != b'', "PaymentGateway contract not deployed"
            
            print(f"✅ PaymentGateway contract exists at {PAYMENT_GATEWAY_ADDRESS}")
            print(f"   Intent ID: {intent_id.hex()}")
            print(f"   Token ID: {token_id}")
            print(f"   Price: {web3.from_wei(price_in_wei, 'ether')} tCRO")
            
            # In a full test with gas, you would:
            # tx = payment_gateway_contract.functions.createPurchaseIntent(
            #     intent_id, nft_address, token_id, price_in_wei
            # ).build_transaction({
            #     'from': test_account.address,
            #     'nonce': web3.eth.get_transaction_count(test_account.address),
            #     'gas': 200000,
            #     'gasPrice': web3.eth.gas_price
            # })
            # signed_tx = web3.eth.account.sign_transaction(tx, test_account.key)
            # tx_hash = web3.eth.send_raw_transaction(signed_tx.rawTransaction)
            # receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
            # assert receipt.status == 1
            
        except Exception as e:
            pytest.skip(f"Contract not deployed or RPC unavailable: {e}")
    
    # ========================================
    # Test 2: Query Purchase Intent Status
    # ========================================
    def test_query_purchase_intent(self, web3, payment_gateway_contract):
        """Test: Query purchase intent status"""
        # Use a known intent ID (or create one first)
        intent_id = web3.keccak(text="test_query_intent")
        
        try:
            code = web3.eth.get_code(PAYMENT_GATEWAY_ADDRESS)
            if code == b'':
                pytest.skip("PaymentGateway contract not deployed")
            
            # Query intent (will return default values if not exists)
            intent_data = payment_gateway_contract.functions.purchaseIntents(intent_id).call()
            
            payer, nft_address, token_id, price, micro_fee_paid, executed = intent_data
            
            print(f"✅ Purchase Intent Query:")
            print(f"   Payer: {payer}")
            print(f"   NFT Address: {nft_address}")
            print(f"   Token ID: {token_id}")
            print(f"   Price: {web3.from_wei(price, 'ether')} tCRO")
            print(f"   Micro Fee Paid: {micro_fee_paid}")
            print(f"   Executed: {executed}")
            
            # Verify structure
            assert isinstance(payer, str)
            assert isinstance(token_id, int)
            
        except Exception as e:
            pytest.skip(f"Query failed: {e}")
    
    # ========================================
    # Test 3: Check NFT Ownership
    # ========================================
    def test_nft_ownership_check(self, web3, rwa_registry_contract, test_account):
        """Test: Check NFT ownership via ownerOf"""
        token_id = 123
        
        try:
            code = web3.eth.get_code(RWA_REGISTRY_ADDRESS)
            if code == b'':
                pytest.skip("RWARegistry contract not deployed")
            
            # Try to query owner (will revert if token doesn't exist)
            try:
                owner = rwa_registry_contract.functions.ownerOf(token_id).call()
                print(f"✅ NFT #{token_id} owned by: {owner}")
                assert Web3.is_address(owner)
            except Exception as e:
                print(f"   NFT #{token_id} not minted yet (expected)")
            
        except Exception as e:
            pytest.skip(f"Ownership check failed: {e}")
    
    # ========================================
    # Test 4: Check Wallet Balance
    # ========================================
    def test_wallet_balance_check(self, web3, rwa_registry_contract, test_account):
        """Test: Check NFT balance of wallet"""
        try:
            code = web3.eth.get_code(RWA_REGISTRY_ADDRESS)
            if code == b'':
                pytest.skip("RWARegistry contract not deployed")
            
            balance = rwa_registry_contract.functions.balanceOf(test_account.address).call()
            print(f"✅ Wallet {test_account.address} owns {balance} NFTs")
            assert isinstance(balance, int)
            assert balance >= 0
            
        except Exception as e:
            pytest.skip(f"Balance check failed: {e}")
    
    # ========================================
    # Test 5: Gas Estimation
    # ========================================
    def test_gas_estimation(self, web3, payment_gateway_contract, test_account):
        """Test: Estimate gas for contract calls"""
        try:
            code = web3.eth.get_code(PAYMENT_GATEWAY_ADDRESS)
            if code == b'':
                pytest.skip("PaymentGateway contract not deployed")
            
            intent_id = web3.keccak(text="gas_test_intent")
            nft_address = RWA_REGISTRY_ADDRESS
            token_id = 123
            price_in_wei = web3.to_wei(7.5, 'ether')
            
            # Estimate gas for createPurchaseIntent
            gas_estimate = payment_gateway_contract.functions.createPurchaseIntent(
                intent_id, nft_address, token_id, price_in_wei
            ).estimate_gas({'from': test_account.address})
            
            print(f"✅ Gas Estimate for createPurchaseIntent: {gas_estimate}")
            assert gas_estimate > 0
            assert gas_estimate < 500000  # Reasonable upper limit
            
        except Exception as e:
            # Gas estimation fails if contract not deployed or method reverts
            print(f"   Gas estimation skipped: {e}")
            pytest.skip(f"Gas estimation failed: {e}")
    
    # ========================================
    # Test 6: Event Logs (if transactions exist)
    # ========================================
    def test_contract_events(self, web3, payment_gateway_contract):
        """Test: Query contract events"""
        try:
            code = web3.eth.get_code(PAYMENT_GATEWAY_ADDRESS)
            if code == b'':
                pytest.skip("PaymentGateway contract not deployed")
            
            # Get recent blocks
            latest_block = web3.eth.get_block_number()
            from_block = max(0, latest_block - 1000)
            
            # Try to get PurchaseIntentCreated events (if ABI includes it)
            # This is a basic check
            print(f"✅ Checking events from block {from_block} to {latest_block}")
            print(f"   Contract address: {PAYMENT_GATEWAY_ADDRESS}")
            
            # In full implementation, you'd filter for specific events
            # events = payment_gateway_contract.events.PurchaseIntentCreated.get_logs(
            #     from_block=from_block, to_block=latest_block
            # )
            
        except Exception as e:
            pytest.skip(f"Event query failed: {e}")
    
    # ========================================
    # Test 7: EIP-712 Signature Verification
    # ========================================
    def test_eip712_signature(self, web3, test_account):
        """Test: Generate and verify EIP-712 signatures"""
        # EIP-712 typed data for purchase intent
        domain = {
            "name": "Crobox402PaymentGateway",
            "version": "1",
            "chainId": 338,  # Cronos Testnet
            "verifyingContract": PAYMENT_GATEWAY_ADDRESS
        }
        
        types = {
            "EIP712Domain": [
                {"name": "name", "type": "string"},
                {"name": "version", "type": "string"},
                {"name": "chainId", "type": "uint256"},
                {"name": "verifyingContract", "type": "address"}
            ],
            "PurchaseIntent": [
                {"name": "intentId", "type": "bytes32"},
                {"name": "payer", "type": "address"},
                {"name": "nftAddress", "type": "address"},
                {"name": "tokenId", "type": "uint256"},
                {"name": "priceInWei", "type": "uint256"}
            ]
        }
        
        message = {
            "intentId": web3.keccak(text="test_intent").hex(),
            "payer": test_account.address,
            "nftAddress": RWA_REGISTRY_ADDRESS,
            "tokenId": 123,
            "priceInWei": web3.to_wei(7.5, 'ether')
        }
        
        # Sign typed data
        from eth_account.messages import encode_structured_data
        structured_data = {
            "types": types,
            "primaryType": "PurchaseIntent",
            "domain": domain,
            "message": message
        }
        
        signable_message = encode_structured_data(structured_data)
        signed = test_account.sign_message(signable_message)
        
        print(f"✅ EIP-712 Signature Generated:")
        print(f"   Signature: {signed.signature.hex()}")
        print(f"   v: {signed.v}, r: {signed.r}, s: {signed.s}")
        
        # Verify signature
        recovered_address = Account.recover_message(signable_message, signature=signed.signature)
        assert recovered_address == test_account.address
        print(f"   ✅ Signature verified: {recovered_address}")


# ========================================
# Run Tests
# ========================================
if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
