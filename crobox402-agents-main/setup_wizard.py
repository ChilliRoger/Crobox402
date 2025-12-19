"""
FREE Setup Wizard for Crobox402
Guides user through 100% free testnet setup

This script helps you:
1. Configure Cronos testnet wallet
2. Verify you have free tCRO
3. Test Ollama (free local AI)
4. Verify Crypto.com public API
5. Create properly configured .env file

ZERO COST - Everything is FREE!
"""

import os
import sys
from pathlib import Path
import asyncio

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from web3 import Web3
from loguru import logger
import httpx


class SetupWizard:
    """Interactive setup wizard for free testnet configuration"""
    
    def __init__(self):
        self.config = {}
        self.cronos_rpc = "https://evm-t3.cronos.org"
        
    def print_header(self, title: str):
        """Print formatted header"""
        print("\n" + "="*80)
        print(f"  {title}")
        print("="*80 + "\n")
    
    def print_step(self, step: int, title: str):
        """Print step header"""
        print(f"\n{'─'*80}")
        print(f"STEP {step}: {title}")
        print(f"{'─'*80}\n")
    
    async def run(self):
        """Run the setup wizard"""
        self.print_header("🎉 CROBOX402 FREE SETUP WIZARD - 100% FREE TESTNET")
        
        print("This wizard will help you set up Crobox402 with:")
        print("  ✅ Free Cronos testnet wallet")
        print("  ✅ Free tCRO from faucet")
        print("  ✅ Free Ollama local AI (optional)")
        print("  ✅ Free Crypto.com market data API")
        print("\n💰 TOTAL COST: $0 - Everything is FREE!\n")
        
        input("Press Enter to continue...")
        
        # Step 1: Wallet Setup
        await self.step_wallet_setup()
        
        # Step 2: Verify Cronos Connection
        await self.step_verify_cronos()
        
        # Step 3: Check tCRO Balance
        await self.step_check_balance()
        
        # Step 4: Test Crypto.com API
        await self.step_test_crypto_api()
        
        # Step 5: Ollama Setup (optional)
        await self.step_ollama_setup()
        
        # Step 6: Generate .env file
        self.step_generate_env()
        
        # Final summary
        self.print_summary()
    
    async def step_wallet_setup(self):
        """Step 1: Get wallet information from user"""
        self.print_step(1, "CRONOS TESTNET WALLET SETUP")
        
        print("Do you have a Cronos testnet wallet with private key?\n")
        print("If NO:")
        print("  1. Install MetaMask: https://metamask.io")
        print("  2. Create new wallet → Save recovery phrase")
        print("  3. Add Cronos Testnet:")
        print("     - Network: Cronos Testnet")
        print("     - RPC: https://evm-t3.cronos.org")
        print("     - Chain ID: 338")
        print("     - Currency: tCRO")
        print("  4. Get your private key: MetaMask → Account Details → Export Private Key")
        print("  5. Get free tCRO: https://cronos.org/faucet\n")
        
        has_wallet = input("Do you have a testnet wallet and private key? (yes/no): ").strip().lower()
        
        if has_wallet in ['yes', 'y']:
            # Get private key
            print("\n⚠️ IMPORTANT: This should be a TESTNET wallet only!")
            print("⚠️ Never use mainnet private keys!\n")
            
            private_key = input("Enter your Cronos TESTNET private key (starts with 0x): ").strip()
            
            # Validate private key format
            if not private_key.startswith("0x"):
                private_key = "0x" + private_key
            
            if len(private_key) != 66:
                print("\n❌ Invalid private key length. Should be 64 characters + 0x prefix")
                print("Please run the wizard again with correct private key.\n")
                sys.exit(1)
            
            self.config['CRONOS_PRIVATE_KEY'] = private_key
            
            # Derive wallet address
            try:
                w3 = Web3()
                account = w3.eth.account.from_key(private_key)
                wallet_address = account.address
                self.config['X402_WALLET_ADDRESS'] = wallet_address
                
                print(f"\n✅ Wallet configured!")
                print(f"   Address: {wallet_address}")
                
            except Exception as e:
                print(f"\n❌ Error validating private key: {e}")
                sys.exit(1)
        else:
            print("\n📱 Please complete wallet setup first:")
            print("   1. Install MetaMask")
            print("   2. Create testnet wallet")
            print("   3. Get free tCRO from faucet")
            print("   4. Run this wizard again\n")
            sys.exit(0)
    
    async def step_verify_cronos(self):
        """Step 2: Verify Cronos RPC connection"""
        self.print_step(2, "VERIFY CRONOS TESTNET CONNECTION")
        
        print("Testing connection to Cronos testnet RPC...")
        
        try:
            w3 = Web3(Web3.HTTPProvider(self.cronos_rpc))
            
            if w3.is_connected():
                chain_id = w3.eth.chain_id
                block_number = w3.eth.block_number
                
                print(f"✅ Connected to Cronos Testnet!")
                print(f"   Chain ID: {chain_id}")
                print(f"   Current Block: {block_number:,}")
                
                self.config['CRONOS_RPC_URL'] = self.cronos_rpc
                self.config['CRONOS_CHAIN_ID'] = str(chain_id)
            else:
                print("❌ Failed to connect to Cronos RPC")
                print("   Using public RPC, but connectivity issues detected")
                
        except Exception as e:
            print(f"❌ Error connecting to Cronos: {e}")
    
    async def step_check_balance(self):
        """Step 3: Check wallet tCRO balance"""
        self.print_step(3, "CHECK tCRO BALANCE")
        
        if 'X402_WALLET_ADDRESS' not in self.config:
            print("⚠️ Wallet not configured, skipping balance check")
            return
        
        print(f"Checking balance for: {self.config['X402_WALLET_ADDRESS']}")
        
        try:
            w3 = Web3(Web3.HTTPProvider(self.cronos_rpc))
            balance_wei = w3.eth.get_balance(self.config['X402_WALLET_ADDRESS'])
            balance_cro = w3.from_wei(balance_wei, 'ether')
            
            print(f"\n💰 Balance: {balance_cro:.4f} tCRO")
            
            if balance_cro > 0:
                print("✅ You have tCRO! Ready for transactions.")
            else:
                print("⚠️ Zero balance!")
                print("\n💡 Get free tCRO from faucet:")
                print("   1. Visit: https://cronos.org/faucet")
                print(f"   2. Enter your address: {self.config['X402_WALLET_ADDRESS']}")
                print("   3. Click 'Request' - you'll receive free tCRO")
                print("   4. Wait 1-2 minutes and run this wizard again\n")
                
                proceed = input("Continue anyway? (yes/no): ").strip().lower()
                if proceed not in ['yes', 'y']:
                    sys.exit(0)
                    
        except Exception as e:
            print(f"❌ Error checking balance: {e}")
    
    async def step_test_crypto_api(self):
        """Step 4: Test Crypto.com public API"""
        self.print_step(4, "TEST CRYPTO.COM PUBLIC API (FREE)")
        
        print("Testing Crypto.com public API for CRO price...")
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "https://api.crypto.com/v2/public/get-ticker?instrument_name=CRO_USD"
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("code") == 0:
                        ticker = data["result"]["data"][0]
                        price = float(ticker.get("a", 0))
                        volume = float(ticker.get("v", 0))
                        
                        print(f"✅ Crypto.com API working!")
                        print(f"   CRO Price: ${price:.6f}")
                        print(f"   24h Volume: ${volume:,.0f}")
                        
                        self.config['CRYPTO_COM_USE_PUBLIC_API'] = 'true'
                    else:
                        print("⚠️ API returned error code")
                else:
                    print(f"❌ API error: {response.status_code}")
                    
        except Exception as e:
            print(f"❌ Error testing Crypto.com API: {e}")
    
    async def step_ollama_setup(self):
        """Step 5: Ollama setup (optional)"""
        self.print_step(5, "OLLAMA LOCAL AI SETUP (OPTIONAL - 100% FREE)")
        
        print("Ollama provides FREE local AI for NLP tasks.")
        print("Benefits:")
        print("  ✅ 100% free forever")
        print("  ✅ Runs on your computer (privacy)")
        print("  ✅ No API keys needed")
        print("  ✅ Fast responses")
        print("\nDownload size: ~1GB for fast model\n")
        
        install_ollama = input("Do you want to set up Ollama? (yes/no): ").strip().lower()
        
        if install_ollama in ['yes', 'y']:
            print("\n📥 Installing Ollama:")
            print("   1. Download from: https://ollama.ai")
            print("   2. Install (takes 2 minutes)")
            print("   3. It will start automatically")
            print("   4. Run: ollama pull llama3.2:1b")
            print("\n⏳ Complete the installation, then press Enter...")
            input()
            
            # Test Ollama
            print("\nTesting Ollama connection...")
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.get("http://localhost:11434/api/tags")
                    if response.status_code == 200:
                        models = response.json().get("models", [])
                        model_names = [m["name"] for m in models]
                        
                        print(f"✅ Ollama is running!")
                        print(f"   Available models: {', '.join(model_names)}")
                        
                        self.config['OLLAMA_ENABLED'] = 'true'
                        self.config['OLLAMA_BASE_URL'] = 'http://localhost:11434'
                        
                        if model_names:
                            self.config['OLLAMA_MODEL'] = model_names[0]
                        else:
                            print("\n💡 No models installed. Run: ollama pull llama3.2:1b")
                            self.config['OLLAMA_MODEL'] = 'llama3.2:1b'
                    else:
                        print("⚠️ Ollama not responding")
                        self.config['OLLAMA_ENABLED'] = 'false'
                        
            except Exception as e:
                print(f"⚠️ Ollama not detected: {e}")
                print("   You can install it later and update .env")
                self.config['OLLAMA_ENABLED'] = 'false'
        else:
            print("\n⏭️ Skipping Ollama setup (you can install it later)")
            self.config['OLLAMA_ENABLED'] = 'false'
    
    def step_generate_env(self):
        """Step 6: Generate .env file"""
        self.print_step(6, "GENERATE .ENV FILE")
        
        env_path = Path(__file__).parent.parent / ".env"
        
        # Build .env content
        env_content = f"""# ============================================================================
# CROBOX402 - AUTO-GENERATED CONFIGURATION
# Generated by: FREE Setup Wizard
# Date: {Path(__file__).stat().st_mtime}
# ============================================================================

# CRONOS TESTNET CONFIGURATION
CRONOS_RPC_URL={self.config.get('CRONOS_RPC_URL', 'https://evm-t3.cronos.org')}
CRONOS_CHAIN_ID={self.config.get('CRONOS_CHAIN_ID', '338')}
CRONOS_PRIVATE_KEY={self.config.get('CRONOS_PRIVATE_KEY', 'your_private_key_here')}

# X402 PAYMENT CONFIGURATION
X402_WALLET_ADDRESS={self.config.get('X402_WALLET_ADDRESS', 'your_wallet_address_here')}
X402_NETWORK=cronos-testnet
X402_PORT=8402

# CRYPTO.COM API (FREE PUBLIC API)
CRYPTO_COM_API_KEY=
CRYPTO_COM_USE_PUBLIC_API={self.config.get('CRYPTO_COM_USE_PUBLIC_API', 'true')}

# OLLAMA (FREE LOCAL AI)
OLLAMA_ENABLED={self.config.get('OLLAMA_ENABLED', 'false')}
OLLAMA_BASE_URL={self.config.get('OLLAMA_BASE_URL', 'http://localhost:11434')}
OLLAMA_MODEL={self.config.get('OLLAMA_MODEL', 'llama3.2:1b')}

# OPENSEA (FREE PUBLIC API)
OPENSEA_API_KEY=
OPENSEA_USE_PUBLIC_API=true

# AUTONOMOUS AGENT SETTINGS
AUTO_PURCHASE_ENABLED=false
AUTO_BUY_THRESHOLD_USD=10.0

# DEVELOPMENT SETTINGS
MOCK_MODE=false
USE_REAL_BLOCKCHAIN=true
LOG_LEVEL=INFO

# SECURITY
JWT_SECRET={os.urandom(32).hex()}
"""
        
        # Write .env file
        with open(env_path, 'w') as f:
            f.write(env_content)
        
        print(f"✅ Created .env file at: {env_path}")
        print("\n📄 Configuration saved!")
    
    def print_summary(self):
        """Print setup summary"""
        self.print_header("🎉 SETUP COMPLETE!")
        
        print("Your Crobox402 is now configured with:\n")
        
        if 'X402_WALLET_ADDRESS' in self.config:
            print(f"✅ Wallet: {self.config['X402_WALLET_ADDRESS']}")
        
        if self.config.get('CRONOS_RPC_URL'):
            print(f"✅ Cronos RPC: {self.config['CRONOS_RPC_URL']}")
        
        if self.config.get('CRYPTO_COM_USE_PUBLIC_API') == 'true':
            print("✅ Crypto.com API: FREE public API")
        
        if self.config.get('OLLAMA_ENABLED') == 'true':
            print(f"✅ Ollama AI: {self.config.get('OLLAMA_MODEL', 'installed')}")
        
        print("\n" + "─"*80)
        print("NEXT STEPS:")
        print("─"*80 + "\n")
        
        print("1. Test your setup:")
        print("   python examples/step6_mcp_demo.py\n")
        
        print("2. Run verification:")
        print("   python tests/verify_all_components.py\n")
        
        print("3. Start autonomous agent:")
        print("   python agents/autonomous_payment_agent.py\n")
        
        print("4. Deploy smart contracts:")
        print("   cd contracts")
        print("   npm install")
        print("   npx hardhat compile")
        print("   npx hardhat run scripts/deploy.js --network cronos-testnet\n")
        
        print("="*80)
        print("🚀 YOU'RE READY TO BUILD ON CRONOS!")
        print("💰 TOTAL COST: $0 - Everything is FREE!")
        print("="*80 + "\n")


async def main():
    """Run the setup wizard"""
    wizard = SetupWizard()
    await wizard.run()


if __name__ == "__main__":
    asyncio.run(main())
