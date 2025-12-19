"""
Cronos Blockchain Payment Verifier
On-chain transaction verification for x402 payments
Uses web3.py to validate payments on Cronos EVM and interact with smart contracts
"""

import os
from typing import Dict, Any, Optional
from decimal import Decimal
from loguru import logger
import time
import json

# web3.py
try:
    from web3 import Web3
    from web3.exceptions import TransactionNotFound, ContractLogicError
    WEB3_AVAILABLE = True
except ImportError:
    logger.warning("web3.py not installed - running in MOCK mode")
    logger.warning("Install with: pip install web3")
    WEB3_AVAILABLE = False


class CronosPaymentVerifier:
    """Verifies payments on Cronos blockchain and interacts with payment contracts"""
    
    def __init__(
        self,
        rpc_url: str = None,
        chain_id: int = 338,
        min_confirmations: int = 3,
        payment_gateway_address: str = None,
        batch_processor_address: str = None
    ):
        """
        Initialize Cronos payment verifier
        
        Args:
            rpc_url: Cronos testnet RPC endpoint (defaults to env or public RPC)
            chain_id: Cronos testnet chain ID (338)
            min_confirmations: Minimum confirmations before accepting payment
            payment_gateway_address: Deployed PaymentGateway contract address
            batch_processor_address: Deployed BatchPaymentProcessor contract address
        """
        self.rpc_url = rpc_url or os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
        self.chain_id = chain_id
        self.min_confirmations = min_confirmations
        self.payment_gateway_address = payment_gateway_address or os.getenv("PAYMENT_GATEWAY_ADDRESS")
        self.batch_processor_address = batch_processor_address or os.getenv("BATCH_PROCESSOR_ADDRESS")
        
        if WEB3_AVAILABLE:
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            self.connected = self.w3.is_connected()
            
            if self.connected:
                logger.info(f"Connected to Cronos at {self.rpc_url}")
                logger.info(f"Chain ID: {self.chain_id}")
                logger.info(f"Latest block: {self.w3.eth.block_number}")
                
                # Load contract ABIs if addresses provided
                if self.payment_gateway_address:
                    self._load_payment_gateway()
                if self.batch_processor_address:
                    self._load_batch_processor()
            else:
                logger.error(f"Failed to connect to Cronos at {self.rpc_url}")
        else:
            self.w3 = None
            self.connected = False
            logger.warning("Web3 not available - running in MOCK mode")
    
    def _load_payment_gateway(self):
        """Load PaymentGateway contract"""
        try:
            # Minimal ABI for PaymentGateway
            payment_gateway_abi = [
                {
                    "inputs": [{"internalType": "bytes32", "name": "intentId", "type": "bytes32"}],
                    "name": "getIntent",
                    "outputs": [
                        {"internalType": "bytes32", "name": "intentId", "type": "bytes32"},
                        {"internalType": "address", "name": "buyer", "type": "address"},
                        {"internalType": "address", "name": "seller", "type": "address"},
                        {"internalType": "uint256", "name": "amount", "type": "uint256"},
                        {"internalType": "uint256", "name": "createdAt", "type": "uint256"},
                        {"internalType": "uint256", "name": "expiresAt", "type": "uint256"},
                        {"internalType": "uint8", "name": "status", "type": "uint8"},
                        {"internalType": "string", "name": "assetId", "type": "string"},
                        {"internalType": "string", "name": "metadata", "type": "string"}
                    ],
                    "stateMutability": "view",
                    "type": "function"
                },
                {
                    "inputs": [{"internalType": "bytes32", "name": "intentId", "type": "bytes32"}],
                    "name": "isPaid",
                    "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
                    "stateMutability": "view",
                    "type": "function"
                },
                {
                    "inputs": [],
                    "name": "getStats",
                    "outputs": [
                        {"internalType": "uint256", "name": "volume", "type": "uint256"},
                        {"internalType": "uint256", "name": "fees", "type": "uint256"},
                        {"internalType": "uint256", "name": "fee", "type": "uint256"}
                    ],
                    "stateMutability": "view",
                    "type": "function"
                }
            ]
            
            self.payment_gateway = self.w3.eth.contract(
                address=Web3.to_checksum_address(self.payment_gateway_address),
                abi=payment_gateway_abi
            )
            logger.info(f"PaymentGateway contract loaded at {self.payment_gateway_address}")
        except Exception as e:
            logger.error(f"Failed to load PaymentGateway contract: {e}")
            self.payment_gateway = None
    
    def _load_batch_processor(self):
        """Load BatchPaymentProcessor contract"""
        try:
            # Minimal ABI for BatchPaymentProcessor
            batch_processor_abi = [
                {
                    "inputs": [{"internalType": "bytes32", "name": "batchId", "type": "bytes32"}],
                    "name": "getBatch",
                    "outputs": [
                        {"internalType": "address", "name": "buyer", "type": "address"},
                        {"internalType": "address", "name": "seller", "type": "address"},
                        {"internalType": "uint256", "name": "totalAmount", "type": "uint256"},
                        {"internalType": "uint256", "name": "itemCount", "type": "uint256"},
                        {"internalType": "bool", "name": "executed", "type": "bool"}
                    ],
                    "stateMutability": "view",
                    "type": "function"
                }
            ]
            
            self.batch_processor = self.w3.eth.contract(
                address=Web3.to_checksum_address(self.batch_processor_address),
                abi=batch_processor_abi
            )
            logger.info(f"BatchPaymentProcessor contract loaded at {self.batch_processor_address}")
        except Exception as e:
            logger.error(f"Failed to load BatchPaymentProcessor contract: {e}")
            self.batch_processor = None
    
    def verify_transaction(
        self,
        tx_hash: str,
        expected_recipient: str,
        expected_amount: float,
        expected_sender: Optional[str] = None,
        tolerance: float = 0.001  # 0.1% tolerance for amount
    ) -> Dict[str, Any]:
        """
        Verify a transaction on Cronos blockchain
        
        Args:
            tx_hash: Transaction hash to verify
            expected_recipient: Expected recipient address
            expected_amount: Expected amount in CRO
            expected_sender: Optional expected sender address
            tolerance: Acceptable difference in amount (as fraction)
        
        Returns:
            Dict with verification result
        """
        logger.info(f"Verifying transaction: {tx_hash}")
        
        if not WEB3_AVAILABLE:
            raise Exception(
                "Web3 not available - cannot verify transactions. "
                "Install with: pip install web3"
            )
        
        if not self.connected:
            raise Exception(
                f"Not connected to Cronos RPC at {self.rpc_url}. "
                "Check your CRONOS_RPC_URL configuration."
            )
        
        try:
            # Get transaction receipt
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            if not tx_receipt:
                return {
                    "verified": False,
                    "error": "Transaction not found",
                    "tx_hash": tx_hash
                }
            
            # Get transaction details
            tx = self.w3.eth.get_transaction(tx_hash)
            
            # Check transaction status
            if tx_receipt.status != 1:
                return {
                    "verified": False,
                    "error": "Transaction failed on-chain",
                    "tx_hash": tx_hash,
                    "status": tx_receipt.status
                }
            
            # Verify recipient address
            recipient = Web3.to_checksum_address(tx['to'])
            expected_recipient_checksum = Web3.to_checksum_address(expected_recipient)
            
            if recipient != expected_recipient_checksum:
                return {
                    "verified": False,
                    "error": "Recipient address mismatch",
                    "expected": expected_recipient_checksum,
                    "actual": recipient,
                    "tx_hash": tx_hash
                }
            
            # Verify amount (convert Wei to CRO)
            actual_amount = float(Web3.from_wei(tx['value'], 'ether'))
            expected_amount_float = float(expected_amount)
            
            amount_diff = abs(actual_amount - expected_amount_float)
            max_diff = expected_amount_float * tolerance
            
            if amount_diff > max_diff:
                return {
                    "verified": False,
                    "error": "Amount mismatch",
                    "expected": expected_amount_float,
                    "actual": actual_amount,
                    "difference": amount_diff,
                    "tx_hash": tx_hash
                }
            
            # Verify sender (if provided)
            if expected_sender:
                sender = Web3.to_checksum_address(tx['from'])
                expected_sender_checksum = Web3.to_checksum_address(expected_sender)
                
                if sender != expected_sender_checksum:
                    return {
                        "verified": False,
                        "error": "Sender address mismatch",
                        "expected": expected_sender_checksum,
                        "actual": sender,
                        "tx_hash": tx_hash
                    }
            
            # Check confirmations
            current_block = self.w3.eth.block_number
            tx_block = tx_receipt.blockNumber
            confirmations = current_block - tx_block
            
            if confirmations < self.min_confirmations:
                return {
                    "verified": False,
                    "error": f"Insufficient confirmations (need {self.min_confirmations}, have {confirmations})",
                    "confirmations": confirmations,
                    "required_confirmations": self.min_confirmations,
                    "tx_hash": tx_hash,
                    "pending": True
                }
            
            # All checks passed!
            logger.info(f"Transaction {tx_hash} verified successfully")
            
            return {
                "verified": True,
                "tx_hash": tx_hash,
                "from": tx['from'],
                "to": recipient,
                "amount": actual_amount,
                "amount_wei": int(tx['value']),
                "block_number": tx_block,
                "confirmations": confirmations,
                "gas_used": tx_receipt.gasUsed,
                "gas_price": int(tx['gasPrice']),
                "timestamp": self._get_block_timestamp(tx_block),
                "status": "confirmed"
            }
            
        except TransactionNotFound:
            return {
                "verified": False,
                "error": "Transaction not found on blockchain",
                "tx_hash": tx_hash
            }
        except Exception as e:
            logger.error(f"Error verifying transaction {tx_hash}: {str(e)}")
            return {
                "verified": False,
                "error": f"Verification error: {str(e)}",
                "tx_hash": tx_hash
            }
    
    def verify_usdc_transfer(
        self,
        tx_hash: str,
        usdc_contract_address: str,
        expected_recipient: str,
        expected_amount: float,
        expected_sender: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Verify USDC ERC20 token transfer on Cronos
        
        Args:
            tx_hash: Transaction hash
            usdc_contract_address: USDC contract address on Cronos
            expected_recipient: Expected recipient address
            expected_amount: Expected amount in USDC (not wei)
            expected_sender: Optional sender address
        
        Returns:
            Verification result dict
        """
        if not WEB3_AVAILABLE:
            raise Exception(
                "Web3 not available - cannot verify USDC transfers. "
                "Install with: pip install web3"
            )
        
        if not self.connected:
            raise Exception(
                f"Not connected to Cronos RPC at {self.rpc_url}. "
                "Check your CRONOS_RPC_URL configuration."
            )
        
        try:
            # Get transaction receipt
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            if not tx_receipt or tx_receipt.status != 1:
                return {
                    "verified": False,
                    "error": "Transaction failed or not found",
                    "tx_hash": tx_hash
                }
            
            # Parse Transfer event from logs
            # Transfer event signature: Transfer(address,address,uint256)
            transfer_signature = self.w3.keccak(text="Transfer(address,address,uint256)").hex()
            
            usdc_logs = [
                log for log in tx_receipt.logs
                if log.address.lower() == usdc_contract_address.lower()
                and log.topics[0].hex() == transfer_signature
            ]
            
            if not usdc_logs:
                return {
                    "verified": False,
                    "error": "No USDC transfer found in transaction",
                    "tx_hash": tx_hash
                }
            
            # Parse the first Transfer event
            log = usdc_logs[0]
            
            # Decode event data
            from_address = Web3.to_checksum_address("0x" + log.topics[1].hex()[-40:])
            to_address = Web3.to_checksum_address("0x" + log.topics[2].hex()[-40:])
            amount_raw = int(log.data.hex(), 16)
            
            # USDC has 6 decimals
            amount_usdc = amount_raw / (10 ** 6)
            
            # Verify recipient
            expected_recipient_checksum = Web3.to_checksum_address(expected_recipient)
            if to_address != expected_recipient_checksum:
                return {
                    "verified": False,
                    "error": "Recipient mismatch",
                    "expected": expected_recipient_checksum,
                    "actual": to_address,
                    "tx_hash": tx_hash
                }
            
            # Verify amount (allow 0.01 USDC tolerance)
            if abs(amount_usdc - expected_amount) > 0.01:
                return {
                    "verified": False,
                    "error": "Amount mismatch",
                    "expected": expected_amount,
                    "actual": amount_usdc,
                    "tx_hash": tx_hash
                }
            
            # Verify sender if provided
            if expected_sender:
                expected_sender_checksum = Web3.to_checksum_address(expected_sender)
                if from_address != expected_sender_checksum:
                    return {
                        "verified": False,
                        "error": "Sender mismatch",
                        "expected": expected_sender_checksum,
                        "actual": from_address,
                        "tx_hash": tx_hash
                    }
            
            # Check confirmations
            current_block = self.w3.eth.block_number
            confirmations = current_block - tx_receipt.blockNumber
            
            if confirmations < self.min_confirmations:
                return {
                    "verified": False,
                    "error": f"Insufficient confirmations",
                    "confirmations": confirmations,
                    "required": self.min_confirmations,
                    "pending": True
                }
            
            logger.info(f"USDC transfer {tx_hash} verified successfully")
            
            return {
                "verified": True,
                "tx_hash": tx_hash,
                "from": from_address,
                "to": to_address,
                "amount": amount_usdc,
                "token": "USDC",
                "contract": usdc_contract_address,
                "block_number": tx_receipt.blockNumber,
                "confirmations": confirmations,
                "status": "confirmed"
            }
            
        except Exception as e:
            logger.error(f"Error verifying USDC transfer {tx_hash}: {str(e)}")
            return {
                "verified": False,
                "error": f"Verification error: {str(e)}",
                "tx_hash": tx_hash
            }
    
    def get_balance(self, address: str) -> Dict[str, Any]:
        """Get CRO balance for an address"""
        if not WEB3_AVAILABLE or not self.connected:
            return {
                "address": address,
                "balance": 1000.0,  # Mock balance
                "balance_wei": "1000000000000000000000",
                "mock": True
            }
        
        try:
            checksum_addr = Web3.to_checksum_address(address)
            balance_wei = self.w3.eth.get_balance(checksum_addr)
            balance_cro = float(Web3.from_wei(balance_wei, 'ether'))
            
            return {
                "address": checksum_addr,
                "balance": balance_cro,
                "balance_wei": str(balance_wei),
                "currency": "CRO"
            }
        except Exception as e:
            return {
                "address": address,
                "error": str(e)
            }
    
    def _get_block_timestamp(self, block_number: int) -> int:
        """Get timestamp of a block"""
        try:
            block = self.w3.eth.get_block(block_number)
            return block.timestamp
        except:
            return int(time.time())
    
    def _mock_verification(
        self,
        tx_hash: str,
        expected_recipient: str,
        expected_amount: float,
        is_erc20: bool = False
    ) -> Dict[str, Any]:
        """Mock verification for testing without web3"""
        logger.warning(f"MOCK verification for {tx_hash}")
        
        return {
            "verified": True,
            "tx_hash": tx_hash,
            "from": "0x1234567890123456789012345678901234567890",
            "to": expected_recipient,
            "amount": expected_amount,
            "token": "USDC" if is_erc20 else "CRO",
            "block_number": 12345678,
            "confirmations": 10,
            "gas_used": 21000,
            "timestamp": int(time.time()),
            "status": "confirmed",
            "mock": True,
            "warning": "This is a MOCK verification - web3.py not installed"
        }
    
    # ========================================================================
    # Smart Contract Interaction Methods
    # ========================================================================
    
    def check_payment_intent(self, intent_id: str) -> Dict[str, Any]:
        """
        Check payment intent status on PaymentGateway contract
        
        Args:
            intent_id: Payment intent ID (hex string)
        
        Returns:
            Dict with intent details or error
        """
        if not WEB3_AVAILABLE or not self.connected:
            return {"error": "Web3 not available", "mock": True}
        
        if not hasattr(self, 'payment_gateway') or self.payment_gateway is None:
            return {"error": "PaymentGateway contract not loaded"}
        
        try:
            # Convert intent ID to bytes32
            if isinstance(intent_id, str):
                if intent_id.startswith('0x'):
                    intent_id_bytes = bytes.fromhex(intent_id[2:])
                else:
                    intent_id_bytes = bytes.fromhex(intent_id)
            else:
                intent_id_bytes = intent_id
            
            # Pad to 32 bytes
            intent_id_bytes32 = intent_id_bytes.ljust(32, b'\x00')
            
            # Call contract
            intent = self.payment_gateway.functions.getIntent(intent_id_bytes32).call()
            
            status_names = ["Pending", "Paid", "Released", "Refunded", "Expired"]
            
            return {
                "intent_id": "0x" + intent[0].hex(),
                "buyer": intent[1],
                "seller": intent[2],
                "amount": float(self.w3.from_wei(intent[3], 'ether')),
                "created_at": intent[4],
                "expires_at": intent[5],
                "status": status_names[intent[6]] if intent[6] < len(status_names) else "Unknown",
                "status_code": intent[6],
                "asset_id": intent[7],
                "metadata": intent[8]
            }
        except Exception as e:
            logger.error(f"Error checking payment intent: {e}")
            return {"error": str(e)}
    
    def is_payment_intent_paid(self, intent_id: str) -> bool:
        """
        Check if payment intent is paid
        
        Args:
            intent_id: Payment intent ID
        
        Returns:
            True if paid, False otherwise
        """
        if not WEB3_AVAILABLE or not self.connected:
            return False
        
        if not hasattr(self, 'payment_gateway') or self.payment_gateway is None:
            return False
        
        try:
            # Convert to bytes32
            if isinstance(intent_id, str):
                if intent_id.startswith('0x'):
                    intent_id_bytes = bytes.fromhex(intent_id[2:])
                else:
                    intent_id_bytes = bytes.fromhex(intent_id)
                intent_id_bytes32 = intent_id_bytes.ljust(32, b'\x00')
            else:
                intent_id_bytes32 = intent_id
            
            return self.payment_gateway.functions.isPaid(intent_id_bytes32).call()
        except Exception as e:
            logger.error(f"Error checking if paid: {e}")
            return False
    
    def get_contract_stats(self) -> Dict[str, Any]:
        """
        Get PaymentGateway contract statistics
        
        Returns:
            Dict with volume, fees, and platform fee
        """
        if not WEB3_AVAILABLE or not self.connected:
            return {"error": "Web3 not available", "mock": True}
        
        if not hasattr(self, 'payment_gateway') or self.payment_gateway is None:
            return {"error": "PaymentGateway contract not loaded"}
        
        try:
            stats = self.payment_gateway.functions.getStats().call()
            
            return {
                "total_volume": float(self.w3.from_wei(stats[0], 'ether')),
                "total_fees": float(self.w3.from_wei(stats[1], 'ether')),
                "platform_fee_bps": stats[2],
                "platform_fee_percent": stats[2] / 100,
                "currency": "CRO"
            }
        except Exception as e:
            logger.error(f"Error getting contract stats: {e}")
            return {"error": str(e)}
    
    def check_batch_payment(self, batch_id: str) -> Dict[str, Any]:
        """
        Check batch payment status
        
        Args:
            batch_id: Batch payment ID
        
        Returns:
            Dict with batch details or error
        """
        if not WEB3_AVAILABLE or not self.connected:
            return {"error": "Web3 not available", "mock": True}
        
        if not hasattr(self, 'batch_processor') or self.batch_processor is None:
            return {"error": "BatchPaymentProcessor contract not loaded"}
        
        try:
            # Convert to bytes32
            if isinstance(batch_id, str):
                if batch_id.startswith('0x'):
                    batch_id_bytes = bytes.fromhex(batch_id[2:])
                else:
                    batch_id_bytes = bytes.fromhex(batch_id)
                batch_id_bytes32 = batch_id_bytes.ljust(32, b'\x00')
            else:
                batch_id_bytes32 = batch_id
            
            batch = self.batch_processor.functions.getBatch(batch_id_bytes32).call()
            
            return {
                "buyer": batch[0],
                "seller": batch[1],
                "total_amount": float(self.w3.from_wei(batch[2], 'ether')),
                "item_count": batch[3],
                "executed": batch[4],
                "currency": "CRO"
            }
        except Exception as e:
            logger.error(f"Error checking batch payment: {e}")
            return {"error": str(e)}


# Singleton instance
_verifier: Optional[CronosPaymentVerifier] = None


def get_verifier() -> CronosPaymentVerifier:
    """Get or create the global verifier instance"""
    global _verifier
    if _verifier is None:
        _verifier = CronosPaymentVerifier()
    return _verifier

