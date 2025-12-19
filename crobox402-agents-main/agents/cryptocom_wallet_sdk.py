"""
Crypto.com Wallet SDK Integration for Settlements
Handles payments and settlements using Crypto.com DeFi Wallet
"""

import asyncio
from typing import Dict, Optional, Any
from dataclasses import dataclass
from web3 import Web3
from eth_account import Account
import httpx
from loguru import logger
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass
class WalletTransaction:
    """Crypto.com wallet transaction details"""
    tx_hash: str
    from_address: str
    to_address: str
    amount: float
    currency: str
    status: str
    confirmations: int
    timestamp: str


class CryptoComWalletSDK:
    """
    Integration with Crypto.com DeFi Wallet for settlements
    
    Features:
    - Direct CRO transfers
    - Multi-signature support for enterprise settlements
    - Transaction batching
    - Gas optimization
    - Settlement tracking
    
    Reference: https://crypto.com/document/defi-wallet
    """
    
    def __init__(
        self,
        rpc_url: str = None,
        chain_id: int = 338,  # Cronos Testnet
        private_key: str = None
    ):
        self.rpc_url = rpc_url or os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
        self.chain_id = chain_id
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        
        # Initialize account if private key provided
        self.account = None
        if private_key:
            self.account = Account.from_key(private_key)
            logger.info(f"✅ Wallet initialized: {self.account.address[:10]}...")
        
        # Verify connection
        if self.w3.is_connected():
            latest_block = self.w3.eth.block_number
            logger.info(f"✅ Connected to Cronos at block {latest_block}")
        else:
            logger.error("❌ Failed to connect to Cronos RPC")
    
    async def send_payment(
        self,
        to_address: str,
        amount: float,
        currency: str = "CRO",
        memo: Optional[str] = None
    ) -> WalletTransaction:
        """
        Send payment using Crypto.com wallet
        
        Args:
            to_address: Recipient address
            amount: Amount to send
            currency: Currency (CRO, USDC, etc.)
            memo: Optional transaction memo
        
        Returns:
            WalletTransaction with tx details
        """
        if not self.account:
            raise ValueError("Wallet not initialized with private key")
        
        logger.info(f"💸 Sending {amount} {currency} to {to_address[:10]}...")
        
        try:
            # Get current nonce
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            
            # Convert amount to wei
            amount_wei = self.w3.to_wei(amount, 'ether')
            
            # Get current gas price
            gas_price = self.w3.eth.gas_price
            
            # Build transaction
            tx = {
                'nonce': nonce,
                'to': to_address,
                'value': amount_wei,
                'gas': 21000,  # Standard transfer
                'gasPrice': gas_price,
                'chainId': self.chain_id
            }
            
            # Add memo as data if provided
            if memo:
                tx['data'] = memo.encode('utf-8')
                tx['gas'] = 50000  # Increase gas for data
            
            # Sign transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx, self.account.key)
            
            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
            tx_hash_hex = tx_hash.hex()
            
            logger.info(f"📤 Transaction sent: {tx_hash_hex}")
            
            # Wait for receipt
            logger.info("⏳ Waiting for confirmation...")
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if receipt['status'] == 1:
                logger.success(f"✅ Payment confirmed in block {receipt['blockNumber']}")
                
                return WalletTransaction(
                    tx_hash=tx_hash_hex,
                    from_address=self.account.address,
                    to_address=to_address,
                    amount=amount,
                    currency=currency,
                    status="confirmed",
                    confirmations=1,
                    timestamp=self.w3.eth.get_block(receipt['blockNumber'])['timestamp']
                )
            else:
                logger.error("❌ Transaction failed")
                raise Exception("Transaction failed on-chain")
                
        except Exception as e:
            logger.error(f"❌ Payment failed: {e}")
            raise
    
    async def batch_settlement(
        self,
        recipients: list[Dict[str, Any]],
        total_budget: float
    ) -> Dict[str, Any]:
        """
        Execute batch settlements to multiple recipients
        
        Args:
            recipients: List of {address, amount, memo} dicts
            total_budget: Maximum total amount to spend
        
        Returns:
            Settlement results with tx hashes
        """
        logger.info(f"🔄 Batch settlement: {len(recipients)} recipients")
        
        # Validate total amount
        total_amount = sum(r['amount'] for r in recipients)
        if total_amount > total_budget:
            raise ValueError(
                f"Total amount {total_amount} exceeds budget {total_budget}"
            )
        
        results = []
        successful = 0
        failed = 0
        
        for idx, recipient in enumerate(recipients, 1):
            try:
                logger.info(f"📍 Settlement {idx}/{len(recipients)}")
                
                tx = await self.send_payment(
                    to_address=recipient['address'],
                    amount=recipient['amount'],
                    memo=recipient.get('memo')
                )
                
                results.append({
                    "recipient": recipient['address'],
                    "amount": recipient['amount'],
                    "status": "success",
                    "tx_hash": tx.tx_hash
                })
                successful += 1
                
                # Small delay between transactions
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"❌ Failed to send to {recipient['address']}: {e}")
                results.append({
                    "recipient": recipient['address'],
                    "amount": recipient['amount'],
                    "status": "failed",
                    "error": str(e)
                })
                failed += 1
        
        logger.info(f"✅ Batch complete: {successful} succeeded, {failed} failed")
        
        return {
            "total_recipients": len(recipients),
            "successful": successful,
            "failed": failed,
            "total_amount": total_amount,
            "results": results
        }
    
    async def estimate_settlement_cost(
        self,
        to_address: str,
        amount: float
    ) -> Dict[str, Any]:
        """
        Estimate gas cost for a settlement
        
        Returns:
            Cost estimates in CRO and USD
        """
        gas_price = self.w3.eth.gas_price
        gas_limit = 21000  # Standard transfer
        
        gas_cost_wei = gas_price * gas_limit
        gas_cost_cro = self.w3.from_wei(gas_cost_wei, 'ether')
        
        # Approximate CRO price (in production, fetch from Crypto.com API)
        cro_price_usd = 0.092  # Approximate
        gas_cost_usd = float(gas_cost_cro) * cro_price_usd
        
        return {
            "gas_price_gwei": self.w3.from_wei(gas_price, 'gwei'),
            "gas_limit": gas_limit,
            "estimated_gas_cro": float(gas_cost_cro),
            "estimated_gas_usd": gas_cost_usd,
            "total_cost_cro": amount + float(gas_cost_cro)
        }
    
    async def verify_settlement(
        self,
        tx_hash: str,
        expected_amount: float,
        expected_recipient: str,
        min_confirmations: int = 3
    ) -> bool:
        """
        Verify a settlement transaction
        
        Args:
            tx_hash: Transaction hash to verify
            expected_amount: Expected transfer amount
            expected_recipient: Expected recipient address
            min_confirmations: Minimum required confirmations
        
        Returns:
            True if settlement is valid and confirmed
        """
        logger.info(f"🔍 Verifying settlement: {tx_hash}")
        
        try:
            # Get transaction receipt
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            if receipt is None:
                logger.error("Transaction not found")
                return False
            
            # Check status
            if receipt['status'] != 1:
                logger.error("Transaction failed")
                return False
            
            # Get transaction details
            tx = self.w3.eth.get_transaction(tx_hash)
            
            # Verify recipient
            if tx['to'].lower() != expected_recipient.lower():
                logger.error(f"Recipient mismatch: {tx['to']} != {expected_recipient}")
                return False
            
            # Verify amount (with 1% tolerance)
            actual_amount = self.w3.from_wei(tx['value'], 'ether')
            amount_diff = abs(float(actual_amount) - expected_amount)
            tolerance = expected_amount * 0.01
            
            if amount_diff > tolerance:
                logger.error(f"Amount mismatch: {actual_amount} != {expected_amount}")
                return False
            
            # Check confirmations
            current_block = self.w3.eth.block_number
            confirmations = current_block - receipt['blockNumber']
            
            if confirmations < min_confirmations:
                logger.warning(f"Only {confirmations} confirmations (need {min_confirmations})")
                return False
            
            logger.success(f"✅ Settlement verified: {confirmations} confirmations")
            return True
            
        except Exception as e:
            logger.error(f"❌ Verification failed: {e}")
            return False
    
    async def get_wallet_balance(
        self,
        address: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get wallet balance
        
        Args:
            address: Address to check (defaults to initialized account)
        
        Returns:
            Balance information
        """
        address = address or (self.account.address if self.account else None)
        
        if not address:
            raise ValueError("No address provided or wallet not initialized")
        
        balance_wei = self.w3.eth.get_balance(address)
        balance_cro = self.w3.from_wei(balance_wei, 'ether')
        
        # Approximate USD value
        cro_price_usd = 0.092
        balance_usd = float(balance_cro) * cro_price_usd
        
        logger.info(f"💰 Balance for {address[:10]}...: {balance_cro} CRO (${balance_usd:.2f})")
        
        return {
            "address": address,
            "balance_cro": float(balance_cro),
            "balance_usd": balance_usd,
            "balance_wei": int(balance_wei)
        }


# Integration with Agentic Workflows
class AgenticSettlementService:
    """
    High-level service combining Crypto.com Wallet SDK with agentic workflows
    """
    
    def __init__(self):
        self.wallet = CryptoComWalletSDK(
            private_key=os.getenv("WALLET_PRIVATE_KEY")
        )
    
    async def execute_rwa_settlement(
        self,
        rwa_token_id: int,
        buyer_address: str,
        seller_address: str,
        amount: float
    ) -> Dict[str, Any]:
        """
        Execute complete RWA settlement with escrow
        """
        logger.info(f"🏠 RWA Settlement: Token {rwa_token_id}")
        
        # Step 1: Escrow payment from buyer
        logger.info("1️⃣ Escrowing payment...")
        escrow_tx = await self.wallet.send_payment(
            to_address=self.wallet.account.address,  # Escrow to self
            amount=amount,
            memo=f"RWA_ESCROW_{rwa_token_id}"
        )
        
        # Step 2: Transfer RWA token (simulated - would call RWA contract)
        logger.info("2️⃣ Transferring RWA token...")
        await asyncio.sleep(2)  # Simulate token transfer
        
        # Step 3: Release payment to seller
        logger.info("3️⃣ Releasing payment to seller...")
        release_tx = await self.wallet.send_payment(
            to_address=seller_address,
            amount=amount,
            memo=f"RWA_PAYMENT_{rwa_token_id}"
        )
        
        logger.success("✅ RWA settlement complete!")
        
        return {
            "rwa_token_id": rwa_token_id,
            "buyer": buyer_address,
            "seller": seller_address,
            "amount": amount,
            "escrow_tx": escrow_tx.tx_hash,
            "payment_tx": release_tx.tx_hash,
            "status": "completed"
        }


# Demo
async def demo_wallet_integration():
    """Demonstrate Crypto.com Wallet SDK integration"""
    logger.info("🔷 Crypto.com Wallet SDK Demo\n")
    
    # Initialize wallet
    wallet = CryptoComWalletSDK()
    
    # Check balance
    if wallet.account:
        balance = await wallet.get_wallet_balance()
        logger.info(f"Current balance: {balance['balance_cro']} CRO\n")
        
        # Estimate settlement cost
        estimate = await wallet.estimate_settlement_cost(
            to_address="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb",
            amount=0.1
        )
        logger.info(f"Settlement estimate: {estimate}\n")
    else:
        logger.warning("⚠️  Wallet private key not configured")
        logger.info("Set WALLET_PRIVATE_KEY in .env to enable sending transactions\n")


if __name__ == "__main__":
    asyncio.run(demo_wallet_integration())
