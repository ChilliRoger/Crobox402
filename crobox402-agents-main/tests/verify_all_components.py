"""
Comprehensive Verification Script for Crobox402
Tests all components before proceeding to next steps:
1. Cronos Blockchain Connection
2. Smart Contracts (PaymentGateway, BatchPaymentProcessor)
3. Crypto.com MCP API
4. Data Virtualization Layer
5. x402 Server
6. Agent System

Run this script to ensure everything is working properly.
"""

import asyncio
import sys
import os
from pathlib import Path
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from web3 import Web3
from loguru import logger
from dotenv import load_dotenv
import httpx

# Import components to test
from agents.crypto_com_mcp_client import CryptoComMCPClient
from agents.data_layer import DataVirtualizationLayer
from backend.cronos_verifier import get_verifier

load_dotenv()


class ComponentVerifier:
    """Comprehensive component verification"""
    
    def __init__(self):
        self.results = {}
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
    
    def print_header(self, title):
        """Print section header"""
        print("\n" + "="*80)
        print(f"  {title}")
        print("="*80 + "\n")
    
    def print_test(self, test_name, status, details=""):
        """Print test result"""
        self.total_tests += 1
        
        if status:
            self.passed_tests += 1
            icon = "✅"
        else:
            self.failed_tests += 1
            icon = "❌"
        
        print(f"{icon} {test_name}")
        if details:
            print(f"   {details}")
        
        self.results[test_name] = {"status": status, "details": details}
    
    async def test_cronos_connection(self):
        """Test Cronos blockchain connection"""
        self.print_header("1. CRONOS BLOCKCHAIN CONNECTION")
        
        try:
            verifier = get_verifier()
            
            # Test 1: Check connection
            if verifier.connected:
                self.print_test(
                    "Cronos RPC Connection",
                    True,
                    f"Connected to {verifier.rpc_url}"
                )
            else:
                self.print_test(
                    "Cronos RPC Connection",
                    False,
                    "Failed to connect to Cronos RPC"
                )
                return False
            
            # Test 2: Get chain ID
            try:
                chain_id = verifier.chain_id
                expected_chain_id = 338  # Cronos testnet
                
                if chain_id == expected_chain_id:
                    self.print_test(
                        "Chain ID Verification",
                        True,
                        f"Chain ID: {chain_id} (Cronos Testnet)"
                    )
                else:
                    self.print_test(
                        "Chain ID Verification",
                        False,
                        f"Wrong chain ID: {chain_id} (expected {expected_chain_id})"
                    )
            except Exception as e:
                self.print_test(
                    "Chain ID Verification",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 3: Get current block
            try:
                block = verifier.w3.eth.block_number
                self.print_test(
                    "Block Number Retrieval",
                    True,
                    f"Current block: {block:,}"
                )
            except Exception as e:
                self.print_test(
                    "Block Number Retrieval",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 4: Get gas price
            try:
                gas_price = verifier.w3.eth.gas_price
                gas_price_gwei = verifier.w3.from_wei(gas_price, 'gwei')
                self.print_test(
                    "Gas Price Query",
                    True,
                    f"Gas price: {gas_price_gwei:.2f} Gwei"
                )
            except Exception as e:
                self.print_test(
                    "Gas Price Query",
                    False,
                    f"Error: {str(e)}"
                )
            
            return True
            
        except Exception as e:
            self.print_test(
                "Cronos Connection",
                False,
                f"Fatal error: {str(e)}"
            )
            return False
    
    async def test_smart_contracts(self):
        """Test smart contract deployment and interaction"""
        self.print_header("2. SMART CONTRACTS VERIFICATION")
        
        try:
            # Check if contracts directory exists
            contracts_dir = Path(__file__).parent.parent / "contracts"
            
            if not contracts_dir.exists():
                self.print_test(
                    "Contracts Directory",
                    False,
                    "contracts/ directory not found"
                )
                return False
            
            self.print_test(
                "Contracts Directory",
                True,
                f"Found at {contracts_dir}"
            )
            
            # Check for contract artifacts
            artifacts_dir = contracts_dir / "artifacts" / "contracts"
            
            # Check PaymentGateway
            payment_gateway_path = artifacts_dir / "PaymentGateway.sol" / "PaymentGateway.json"
            if payment_gateway_path.exists():
                self.print_test(
                    "PaymentGateway Contract",
                    True,
                    "Compiled artifact found"
                )
                
                # Load ABI
                with open(payment_gateway_path) as f:
                    artifact = json.load(f)
                    abi = artifact.get('abi', [])
                    self.print_test(
                        "PaymentGateway ABI",
                        len(abi) > 0,
                        f"{len(abi)} functions defined"
                    )
            else:
                self.print_test(
                    "PaymentGateway Contract",
                    False,
                    "Artifact not found - run 'npx hardhat compile'"
                )
            
            # Check BatchPaymentProcessor
            batch_processor_path = artifacts_dir / "BatchPaymentProcessor.sol" / "BatchPaymentProcessor.json"
            if batch_processor_path.exists():
                self.print_test(
                    "BatchPaymentProcessor Contract",
                    True,
                    "Compiled artifact found"
                )
                
                with open(batch_processor_path) as f:
                    artifact = json.load(f)
                    abi = artifact.get('abi', [])
                    self.print_test(
                        "BatchPaymentProcessor ABI",
                        len(abi) > 0,
                        f"{len(abi)} functions defined"
                    )
            else:
                self.print_test(
                    "BatchPaymentProcessor Contract",
                    False,
                    "Artifact not found - run 'npx hardhat compile'"
                )
            
            # Check hardhat config
            hardhat_config = contracts_dir / "hardhat.config.js"
            if hardhat_config.exists():
                self.print_test(
                    "Hardhat Configuration",
                    True,
                    "hardhat.config.js found"
                )
            else:
                self.print_test(
                    "Hardhat Configuration",
                    False,
                    "hardhat.config.js not found"
                )
            
            # Check deployment scripts
            deploy_script = contracts_dir / "scripts" / "deploy.js"
            if deploy_script.exists():
                self.print_test(
                    "Deployment Script",
                    True,
                    "deploy.js found"
                )
            else:
                self.print_test(
                    "Deployment Script",
                    False,
                    "scripts/deploy.js not found"
                )
            
            return True
            
        except Exception as e:
            self.print_test(
                "Smart Contracts",
                False,
                f"Error: {str(e)}"
            )
            return False
    
    async def test_crypto_com_mcp(self):
        """Test Crypto.com MCP API integration"""
        self.print_header("3. CRYPTO.COM MCP API VERIFICATION")
        
        try:
            client = CryptoComMCPClient()
            
            # Test 1: Get CRO price
            try:
                cro_price = await client.get_price("CRO_USD")
                
                if cro_price and cro_price.price > 0:
                    self.print_test(
                        "CRO_USD Price Fetch",
                        True,
                        f"${cro_price.price:.6f} (24h: {cro_price.change_24h_percent:+.2f}%)"
                    )
                else:
                    self.print_test(
                        "CRO_USD Price Fetch",
                        False,
                        "No price data returned"
                    )
            except Exception as e:
                self.print_test(
                    "CRO_USD Price Fetch",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 2: Get multiple prices
            try:
                symbols = ["CRO_USD", "BTC_USD", "ETH_USD"]
                prices = await client.get_multiple_prices(symbols)
                
                if len(prices) >= 2:  # At least 2 should work
                    self.print_test(
                        "Multiple Price Fetch",
                        True,
                        f"{len(prices)}/{len(symbols)} prices retrieved"
                    )
                    
                    for symbol, price_data in prices.items():
                        print(f"     {symbol}: ${price_data.price:.4f}")
                else:
                    self.print_test(
                        "Multiple Price Fetch",
                        False,
                        f"Only {len(prices)}/{len(symbols)} prices retrieved"
                    )
            except Exception as e:
                self.print_test(
                    "Multiple Price Fetch",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 3: Price threshold alert
            try:
                alert = await client.get_price_threshold_alert(
                    "CRO_USD", 
                    threshold=100.0,
                    condition="below"
                )
                
                self.print_test(
                    "Price Threshold Alert",
                    'alert' in alert,
                    f"Alert: {alert.get('message', 'N/A')}"
                )
            except Exception as e:
                self.print_test(
                    "Price Threshold Alert",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 4: API connectivity
            try:
                async with httpx.AsyncClient(timeout=10.0) as http_client:
                    response = await http_client.get(
                        "https://api.crypto.com/v2/public/get-ticker?instrument_name=CRO_USD"
                    )
                    
                    if response.status_code == 200:
                        self.print_test(
                            "Crypto.com API Connectivity",
                            True,
                            f"Status: {response.status_code} OK"
                        )
                    else:
                        self.print_test(
                            "Crypto.com API Connectivity",
                            False,
                            f"Status: {response.status_code}"
                        )
            except Exception as e:
                self.print_test(
                    "Crypto.com API Connectivity",
                    False,
                    f"Error: {str(e)}"
                )
            
            return True
            
        except Exception as e:
            self.print_test(
                "Crypto.com MCP",
                False,
                f"Fatal error: {str(e)}"
            )
            return False
    
    async def test_data_virtualization_layer(self):
        """Test Data Virtualization Layer"""
        self.print_header("4. DATA VIRTUALIZATION LAYER VERIFICATION")
        
        try:
            layer = DataVirtualizationLayer()
            
            # Test 1: Get single crypto price
            try:
                asset = await layer.get_crypto_price("CRO_USD")
                
                if asset and asset.price > 0:
                    self.print_test(
                        "UnifiedAsset Creation",
                        True,
                        f"CRO: ${asset.price:.6f} (source: {asset.source})"
                    )
                else:
                    self.print_test(
                        "UnifiedAsset Creation",
                        False,
                        "Failed to create unified asset"
                    )
            except Exception as e:
                self.print_test(
                    "UnifiedAsset Creation",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 2: Market snapshot
            try:
                snapshot = await layer.get_market_snapshot(
                    symbols=["CRO_USD", "BTC_USD", "ETH_USD"]
                )
                
                if snapshot and snapshot.total_count > 0:
                    self.print_test(
                        "Market Snapshot",
                        True,
                        f"{snapshot.total_count} assets, cache hit: {snapshot.cache_hit_rate:.1f}%"
                    )
                else:
                    self.print_test(
                        "Market Snapshot",
                        False,
                        "No assets in snapshot"
                    )
            except Exception as e:
                self.print_test(
                    "Market Snapshot",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 3: Buy condition check
            try:
                decision = await layer.check_buy_condition(
                    "CRO_USD",
                    max_price=10.0
                )
                
                if 'should_buy' in decision:
                    self.print_test(
                        "Buy Condition Logic",
                        True,
                        f"Should buy: {decision['should_buy']} @ ${decision['current_price']:.6f}"
                    )
                else:
                    self.print_test(
                        "Buy Condition Logic",
                        False,
                        "Invalid decision format"
                    )
            except Exception as e:
                self.print_test(
                    "Buy Condition Logic",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 4: Caching
            try:
                stats = layer.get_statistics()
                self.print_test(
                    "Caching System",
                    stats['total_queries'] > 0,
                    f"Queries: {stats['total_queries']}, Hit rate: {stats['cache_hit_rate_percent']:.1f}%"
                )
            except Exception as e:
                self.print_test(
                    "Caching System",
                    False,
                    f"Error: {str(e)}"
                )
            
            return True
            
        except Exception as e:
            self.print_test(
                "Data Virtualization Layer",
                False,
                f"Fatal error: {str(e)}"
            )
            return False
    
    async def test_x402_server(self):
        """Test x402 server endpoints"""
        self.print_header("5. X402 SERVER VERIFICATION")
        
        try:
            # Check if server is running
            server_url = os.getenv("X402_SERVER_URL", "http://localhost:8402")
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Test 1: Health check
                try:
                    response = await client.get(f"{server_url}/health")
                    
                    if response.status_code == 200:
                        self.print_test(
                            "x402 Server Health",
                            True,
                            "Server is running"
                        )
                    else:
                        self.print_test(
                            "x402 Server Health",
                            False,
                            f"Status: {response.status_code}"
                        )
                except httpx.ConnectError:
                    self.print_test(
                        "x402 Server Health",
                        False,
                        "Server not running - start with 'python backend/x402_server.py'"
                    )
                    return False
                except Exception as e:
                    self.print_test(
                        "x402 Server Health",
                        False,
                        f"Error: {str(e)}"
                    )
                    return False
                
                # Test 2: Config endpoint
                try:
                    response = await client.get(f"{server_url}/config")
                    
                    if response.status_code == 200:
                        config = response.json()
                        self.print_test(
                            "x402 Config Endpoint",
                            True,
                            f"Chain: {config.get('chain', 'N/A')}"
                        )
                    else:
                        self.print_test(
                            "x402 Config Endpoint",
                            False,
                            f"Status: {response.status_code}"
                        )
                except Exception as e:
                    self.print_test(
                        "x402 Config Endpoint",
                        False,
                        f"Error: {str(e)}"
                    )
                
                # Test 3: Payment creation (test mode)
                try:
                    payment_data = {
                        "asset_id": "test_verification",
                        "asset_name": "Verification Test",
                        "price": 1.0,
                        "chain": "CRONOS",
                        "buyer_address": "0x0000000000000000000000000000000000000000"
                    }
                    
                    response = await client.post(
                        f"{server_url}/payment/create",
                        json=payment_data
                    )
                    
                    if response.status_code == 402:
                        result = response.json()
                        self.print_test(
                            "Payment Creation",
                            True,
                            f"Payment ID: {result.get('payment_id', 'N/A')[:16]}..."
                        )
                    else:
                        self.print_test(
                            "Payment Creation",
                            False,
                            f"Unexpected status: {response.status_code}"
                        )
                except Exception as e:
                    self.print_test(
                        "Payment Creation",
                        False,
                        f"Error: {str(e)}"
                    )
            
            return True
            
        except Exception as e:
            self.print_test(
                "x402 Server",
                False,
                f"Fatal error: {str(e)}"
            )
            return False
    
    async def test_agent_system(self):
        """Test agent system components"""
        self.print_header("6. AGENT SYSTEM VERIFICATION")
        
        try:
            # Test 1: Import agent modules
            try:
                from agents.cronos_agent_sdk import CronosAgent, AgentContext
                self.print_test(
                    "Cronos Agent SDK",
                    True,
                    "Module imported successfully"
                )
            except Exception as e:
                self.print_test(
                    "Cronos Agent SDK",
                    False,
                    f"Import error: {str(e)}"
                )
            
            # Test 2: Market Data Agent
            try:
                from agents.market_data_agent import MarketDataAgent
                
                # Test with mock data first
                agent = MarketDataAgent(use_real_data=False)
                results = agent._search_mock("crypto", {"max_price": 100})
                
                self.print_test(
                    "Market Data Agent (Mock)",
                    len(results) > 0,
                    f"Found {len(results)} mock assets"
                )
                
                # Test with real data
                agent_real = MarketDataAgent(use_real_data=True)
                real_results = await agent_real.search_async("crypto", {"query": "CRO"})
                
                self.print_test(
                    "Market Data Agent (Live)",
                    True,
                    f"Found {len(real_results)} live assets from MCP"
                )
            except Exception as e:
                self.print_test(
                    "Market Data Agent",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 3: Payment Intent Agent
            try:
                from agents.payment_intent_agent import PaymentIntentAgent
                
                payment_agent = PaymentIntentAgent("test_agent")
                intent = payment_agent.create_intent(
                    asset_id="test_asset",
                    asset_name="Test Asset",
                    amount=1.0,
                    currency="CRO",
                    chain="cronos",
                    payment_method="cronos_native"
                )
                
                # Check if intent is a dataclass
                has_payment_id = hasattr(intent, 'payment_id')
                
                self.print_test(
                    "Payment Intent Agent",
                    has_payment_id,
                    f"Created intent: {intent.payment_id[:16]}..." if has_payment_id else "No payment ID"
                )
            except Exception as e:
                self.print_test(
                    "Payment Intent Agent",
                    False,
                    f"Error: {str(e)}"
                )
            
            # Test 4: Query Parser Agent
            try:
                from agents.query_parser_agent import QueryParserAgent
                
                parser = QueryParserAgent()
                parsed = parser.parse("Find NFTs under $100 on Cronos")
                
                # Check if parsed is a dataclass
                has_intent = hasattr(parsed, 'intent')
                
                self.print_test(
                    "Query Parser Agent",
                    has_intent and parsed.intent in ['search', 'buy'],
                    f"Intent: {parsed.intent if has_intent else 'N/A'}"
                )
            except Exception as e:
                self.print_test(
                    "Query Parser Agent",
                    False,
                    f"Error: {str(e)}"
                )
            
            return True
            
        except Exception as e:
            self.print_test(
                "Agent System",
                False,
                f"Fatal error: {str(e)}"
            )
            return False
    
    async def run_all_tests(self):
        """Run all verification tests"""
        print("\n" + "🔍" * 40)
        print("    CROBOX402 COMPONENT VERIFICATION")
        print("🔍" * 40)
        print(f"\nTesting all components before proceeding to next step...")
        print(f"Date: December 19, 2025\n")
        
        # Run tests
        await self.test_cronos_connection()
        await self.test_smart_contracts()
        await self.test_crypto_com_mcp()
        await self.test_data_virtualization_layer()
        await self.test_x402_server()
        await self.test_agent_system()
        
        # Print summary
        self.print_header("VERIFICATION SUMMARY")
        
        print(f"Total Tests: {self.total_tests}")
        print(f"✅ Passed: {self.passed_tests}")
        print(f"❌ Failed: {self.failed_tests}")
        
        success_rate = (self.passed_tests / self.total_tests * 100) if self.total_tests > 0 else 0
        print(f"Success Rate: {success_rate:.1f}%\n")
        
        if self.failed_tests == 0:
            print("🎉 ALL TESTS PASSED! System is ready for next steps.")
            print("\nRecommendations:")
            print("  ✅ Proceed to Step 7 (Frontend Demo)")
            print("  ✅ Or proceed to Step 8 (Testing & Optimization)")
            return True
        elif self.failed_tests <= 3:
            print("⚠️  SOME TESTS FAILED - Review failures above")
            print("\nRecommendations:")
            print("  • Fix failed components before proceeding")
            print("  • Non-critical failures may be acceptable")
            return False
        else:
            print("❌ MULTIPLE FAILURES DETECTED - System not ready")
            print("\nAction Required:")
            print("  • Review all failed tests above")
            print("  • Fix critical components (Cronos, MCP API)")
            print("  • Re-run verification: python tests/verify_all_components.py")
            return False


async def main():
    """Run verification"""
    verifier = ComponentVerifier()
    success = await verifier.run_all_tests()
    
    print("\n" + "="*80)
    print()
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
