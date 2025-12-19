"""
Blockchain NLP Agent for Cronos
Natural language interface for blockchain interactions

Features:
- Parse natural language blockchain queries
- Execute on-chain actions via smart contracts
- Query blockchain state (balances, transactions, contracts)
- Autonomous decision-making for payments
"""

import os
import asyncio
import sys
import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.cronos_agent_sdk import CronosAgent, AgentContext, AgentMessage
from agents.query_parser_agent import QueryParserAgent
from backend.cronos_verifier import get_verifier
from loguru import logger

load_dotenv()


class BlockchainNLPAgent:
    """
    NLP-powered agent for blockchain interactions
    
    Understands queries like:
    - "Check my CRO balance"
    - "Show payment intent status for 0x123..."
    - "Create a payment for 10 CRO to buy premium data"
    - "What's the current block number?"
    - "Is payment 0xabc... paid?"
    """
    
    def __init__(self, port: int = 8101):
        # Create Cronos agent
        self.agent = CronosAgent(
            name="blockchain_nlp_agent",
            port=port,
            seed="cronos_nlp_2025"
        )
        
        # Initialize query parser
        self.query_parser = QueryParserAgent()
        
        # Initialize Cronos verifier
        self.verifier = get_verifier()
        
        # Command patterns for blockchain queries
        self.command_patterns = {
            "balance": r"(?:check|show|get|what'?s?)\s+(?:my\s+)?(?:balance|cro|funds?)",
            "block": r"(?:current|latest)\s+block\s*(?:number)?",
            "payment_status": r"(?:check|is|show)\s+payment\s+(?:intent\s+)?(?:status\s+)?(?:for\s+)?([0-9a-fx]+)",
            "create_payment": r"(?:create|make|send)\s+(?:a\s+)?payment\s+(?:for\s+)?(\d+\.?\d*)\s+(?:cro|cronos)",
            "contract_stats": r"(?:show|get|check)\s+(?:contract|platform)\s+stats",
            "gas_price": r"(?:current|what'?s?)\s+(?:the\s+)?gas\s+price",
        }
        
        # Setup handlers
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup agent event handlers"""
        
        @self.agent.on_event("startup")
        async def startup(ctx: AgentContext):
            """Startup initialization"""
            ctx.log_info("==============================================")
            ctx.log_info("  Blockchain NLP Agent for Cronos")
            ctx.log_info("==============================================")
            ctx.log_info("")
            
            # Check Cronos connection
            if self.verifier.connected:
                ctx.log_info(f"🔗 Connected to Cronos (Chain ID: {self.verifier.chain_id})")
                try:
                    block = self.verifier.w3.eth.block_number
                    ctx.log_info(f"📊 Current Block: {block:,}")
                except:
                    pass
            else:
                ctx.log_warning("⚠️  Cronos verifier not connected (mock mode)")
            
            # Check NLP capabilities
            if self.query_parser.spacy_available:
                ctx.log_info("🧠 spaCy NLP engine loaded")
            else:
                ctx.log_info("🧠 Using pattern-based NLP")
            
            ctx.log_info("")
            ctx.log_info("✅ Ready to process blockchain queries!")
            ctx.log_info("")
            ctx.log_info("Example queries:")
            ctx.log_info('  - "Check my CRO balance"')
            ctx.log_info('  - "Show current block number"')
            ctx.log_info('  - "Create a payment for 5 CRO"')
            ctx.log_info('  - "Check payment status for 0x123..."')
            ctx.log_info("")
        
        @self.agent.on_message("nlp_query")
        async def handle_nlp_query(ctx: AgentContext, msg: AgentMessage):
            """
            Handle natural language queries
            
            Message payload should contain:
            - query: str (the natural language query)
            - user_address: str (optional, user's wallet address)
            """
            query = msg.payload.get("query", "")
            user_address = msg.payload.get("user_address")
            
            ctx.log_info(f'📝 Processing query: "{query}"')
            
            # Process the query
            result = await self._process_query(ctx, query, user_address)
            
            # Send response
            await self.agent.send_message(
                receiver=msg.sender,
                message_type="nlp_response",
                payload={
                    "query": query,
                    "result": result
                }
            )
        
        @self.agent.on_interval(seconds=60)
        async def autonomous_monitoring(ctx: AgentContext):
            """
            Autonomous blockchain monitoring
            Self-triggers every 60 seconds
            """
            ctx.log_info("🔍 Running autonomous blockchain monitoring...")
            
            if not self.verifier.connected:
                return
            
            try:
                # Get blockchain stats
                block = self.verifier.w3.eth.block_number
                
                # Check if block number changed significantly (potential issue)
                last_block = ctx.get("last_block", 0)
                
                if last_block > 0:
                    block_diff = block - last_block
                    if block_diff > 100:  # More than 100 blocks in 60 seconds = potential issue
                        ctx.log_warning(f"⚠️  Large block jump detected: {block_diff} blocks")
                    elif block_diff == 0:
                        ctx.log_warning("⚠️  No new blocks detected in last 60 seconds")
                    else:
                        ctx.log_info(f"✅ Blockchain healthy: +{block_diff} blocks")
                
                ctx.set("last_block", block)
                
                # Check contract stats if available
                if hasattr(self.verifier, 'payment_gateway') and self.verifier.payment_gateway:
                    stats = self.verifier.get_contract_stats()
                    if "error" not in stats:
                        total_volume = stats.get("total_volume", 0)
                        ctx.log_info(f"💰 Platform volume: {total_volume} CRO")
            
            except Exception as e:
                ctx.log_error(f"Error in monitoring: {e}")
    
    async def _process_query(
        self,
        ctx: AgentContext,
        query: str,
        user_address: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a natural language query and execute blockchain actions
        
        Returns:
            Dict with query result and action taken
        """
        query_lower = query.lower()
        
        # Check balance query
        if re.search(self.command_patterns["balance"], query_lower):
            return await self._handle_balance_query(ctx, user_address)
        
        # Check block number
        elif re.search(self.command_patterns["block"], query_lower):
            return await self._handle_block_query(ctx)
        
        # Check payment status
        elif match := re.search(self.command_patterns["payment_status"], query_lower):
            payment_id = match.group(1)
            return await self._handle_payment_status_query(ctx, payment_id)
        
        # Create payment
        elif match := re.search(self.command_patterns["create_payment"], query_lower):
            amount = float(match.group(1))
            return await self._handle_create_payment(ctx, amount, user_address)
        
        # Contract stats
        elif re.search(self.command_patterns["contract_stats"], query_lower):
            return await self._handle_contract_stats_query(ctx)
        
        # Gas price
        elif re.search(self.command_patterns["gas_price"], query_lower):
            return await self._handle_gas_price_query(ctx)
        
        # Unknown query
        else:
            ctx.log_warning(f"Could not understand query: {query}")
            return {
                "success": False,
                "message": "I couldn't understand that query. Try asking about balance, blocks, payments, or contract stats.",
                "suggestions": [
                    "Check my CRO balance",
                    "Show current block number",
                    "Create a payment for 5 CRO",
                    "Check payment status for 0x123...",
                    "Show contract stats"
                ]
            }
    
    async def _handle_balance_query(
        self,
        ctx: AgentContext,
        address: Optional[str]
    ) -> Dict[str, Any]:
        """Handle balance query"""
        if not address:
            return {
                "success": False,
                "message": "No wallet address provided"
            }
        
        if not self.verifier.connected:
            return {
                "success": False,
                "message": "Not connected to Cronos network"
            }
        
        try:
            balance_wei = self.verifier.w3.eth.get_balance(address)
            balance_cro = self.verifier.w3.from_wei(balance_wei, 'ether')
            
            ctx.log_info(f"💰 Balance for {address[:10]}...: {balance_cro} CRO")
            
            return {
                "success": True,
                "action": "balance_check",
                "address": address,
                "balance": float(balance_cro),
                "currency": "CRO",
                "message": f"Balance: {balance_cro} CRO"
            }
        
        except Exception as e:
            ctx.log_error(f"Error checking balance: {e}")
            return {
                "success": False,
                "message": f"Error checking balance: {str(e)}"
            }
    
    async def _handle_block_query(self, ctx: AgentContext) -> Dict[str, Any]:
        """Handle block number query"""
        if not self.verifier.connected:
            return {
                "success": False,
                "message": "Not connected to Cronos network"
            }
        
        try:
            block = self.verifier.w3.eth.block_number
            block_data = self.verifier.w3.eth.get_block(block)
            
            ctx.log_info(f"📊 Current block: {block:,}")
            
            return {
                "success": True,
                "action": "block_check",
                "block_number": block,
                "timestamp": block_data.timestamp,
                "message": f"Current block: {block:,}"
            }
        
        except Exception as e:
            ctx.log_error(f"Error getting block: {e}")
            return {
                "success": False,
                "message": f"Error getting block: {str(e)}"
            }
    
    async def _handle_payment_status_query(
        self,
        ctx: AgentContext,
        payment_id: str
    ) -> Dict[str, Any]:
        """Handle payment status query"""
        try:
            # Ensure payment ID is properly formatted
            if not payment_id.startswith('0x'):
                payment_id = '0x' + payment_id
            
            is_paid = self.verifier.is_payment_intent_paid(payment_id)
            intent_data = self.verifier.check_payment_intent(payment_id)
            
            ctx.log_info(f"💳 Payment {payment_id[:16]}... paid: {is_paid}")
            
            return {
                "success": True,
                "action": "payment_status_check",
                "payment_id": payment_id,
                "is_paid": is_paid,
                "intent_data": intent_data,
                "message": f"Payment {payment_id[:16]}... is {'PAID' if is_paid else 'PENDING'}"
            }
        
        except Exception as e:
            ctx.log_error(f"Error checking payment status: {e}")
            return {
                "success": False,
                "message": f"Error checking payment: {str(e)}"
            }
    
    async def _handle_create_payment(
        self,
        ctx: AgentContext,
        amount: float,
        user_address: Optional[str]
    ) -> Dict[str, Any]:
        """Handle payment creation"""
        ctx.log_info(f"💰 Creating payment intent for {amount} CRO")
        
        # This would integrate with PaymentIntentAgent
        # For now, return a placeholder
        return {
            "success": True,
            "action": "create_payment",
            "amount": amount,
            "currency": "CRO",
            "message": f"Payment intent for {amount} CRO created (integration pending)"
        }
    
    async def _handle_contract_stats_query(self, ctx: AgentContext) -> Dict[str, Any]:
        """Handle contract stats query"""
        try:
            stats = self.verifier.get_contract_stats()
            
            if "error" in stats:
                return {
                    "success": False,
                    "message": stats.get("error", "Error getting stats")
                }
            
            ctx.log_info(f"📊 Contract stats: Volume={stats['total_volume']} CRO")
            
            return {
                "success": True,
                "action": "contract_stats",
                "stats": stats,
                "message": f"Platform volume: {stats.get('total_volume', 0)} CRO, Fees: {stats.get('total_fees', 0)} CRO"
            }
        
        except Exception as e:
            ctx.log_error(f"Error getting contract stats: {e}")
            return {
                "success": False,
                "message": f"Error getting stats: {str(e)}"
            }
    
    async def _handle_gas_price_query(self, ctx: AgentContext) -> Dict[str, Any]:
        """Handle gas price query"""
        if not self.verifier.connected:
            return {
                "success": False,
                "message": "Not connected to Cronos network"
            }
        
        try:
            gas_price_wei = self.verifier.w3.eth.gas_price
            gas_price_gwei = self.verifier.w3.from_wei(gas_price_wei, 'gwei')
            
            ctx.log_info(f"⛽ Current gas price: {gas_price_gwei} gwei")
            
            return {
                "success": True,
                "action": "gas_price_check",
                "gas_price_gwei": float(gas_price_gwei),
                "message": f"Current gas price: {gas_price_gwei} gwei"
            }
        
        except Exception as e:
            ctx.log_error(f"Error getting gas price: {e}")
            return {
                "success": False,
                "message": f"Error getting gas price: {str(e)}"
            }
    
    def run(self):
        """Start the NLP agent"""
        self.agent.run()


def main():
    """Main entry point"""
    logger.info("Starting Blockchain NLP Agent for Cronos")
    
    # Get port from environment or use default
    port = int(os.getenv("NLP_AGENT_PORT", 8101))
    
    # Create and run agent
    nlp_agent = BlockchainNLPAgent(port=port)
    nlp_agent.run()


if __name__ == "__main__":
    main()
