"""
Autonomous Payment Agent for Cronos x402
Handles payment intent creation, verification, and settlement autonomously

Features:
- Self-triggering recurring payments
- x402 payment protocol integration
- Cronos smart contract interaction
- NLP-driven payment queries
"""

import os
import asyncio
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.cronos_agent_sdk import (
    CronosAgent,
    AgentContext,
    AgentMessage,
    CronosAgentWallet,
    AutoPaymentTrigger
)
from agents.payment_intent_agent import PaymentIntentAgent
from backend.cronos_verifier import get_verifier
from loguru import logger

load_dotenv()


class AutonomousPaymentAgent:
    """
    Autonomous agent for x402 payments on Cronos
    
    Capabilities:
    - Create payment intents from NLP queries
    - Self-trigger recurring payments
    - Verify payment status on-chain
    - Settle payments automatically
    """
    
    def __init__(self, port: int = 8100):
        # Create Cronos agent
        self.agent = CronosAgent(
            name="autonomous_payment_agent",
            port=port,
            seed="cronos_x402_2025"
        )
        
        # Initialize payment intent generator
        self.payment_intent_agent = PaymentIntentAgent("autonomous_agent")
        
        # Initialize Cronos verifier for on-chain checks
        self.verifier = get_verifier()
        
        # Initialize wallet (if private key available)
        private_key = os.getenv("CRONOS_PRIVATE_KEY")
        self.wallet = CronosAgentWallet(private_key)
        
        # Track payment intents
        self.pending_payments: Dict[str, Dict[str, Any]] = {}
        self.completed_payments: list = []
        
        # Setup event handlers
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup agent event handlers"""
        
        @self.agent.on_event("startup")
        async def startup(ctx: AgentContext):
            """Agent startup initialization"""
            ctx.log_info("==============================================")
            ctx.log_info("  Autonomous Payment Agent for Cronos x402")
            ctx.log_info("==============================================")
            ctx.log_info("")
            
            # Initialize components
            ctx.log_info("🔧 Initializing components...")
            
            # Check wallet
            if self.wallet.address:
                ctx.log_info(f"💳 Wallet Address: {self.wallet.address}")
                ctx.set("wallet_address", self.wallet.address)
            else:
                ctx.log_warning("⚠️  No wallet configured (read-only mode)")
            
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
            
            # Initialize auto-payment system
            ctx.log_info("⚡ Auto-payment system enabled")
            ctx.log_info("")
            ctx.log_info("✅ Agent ready for autonomous payments!")
            ctx.log_info("")
        
        @self.agent.on_event("shutdown")
        async def shutdown(ctx: AgentContext):
            """Agent shutdown cleanup"""
            ctx.log_info("")
            ctx.log_info("Shutting down autonomous payment agent...")
            ctx.log_info(f"Total payments processed: {len(self.completed_payments)}")
            ctx.log_info(f"Pending payments: {len(self.pending_payments)}")
        
        @self.agent.on_interval(seconds=30)
        async def check_pending_payments(ctx: AgentContext):
            """
            Autonomously check status of pending payments
            Self-triggers every 30 seconds
            """
            if not self.pending_payments:
                return
            
            ctx.log_info(f"🔍 Checking {len(self.pending_payments)} pending payments...")
            
            completed = []
            for payment_id, payment_data in self.pending_payments.items():
                try:
                    # Check if payment is complete on-chain
                    is_paid = self.verifier.is_payment_intent_paid(payment_id)
                    
                    if is_paid:
                        ctx.log_info(f"✅ Payment {payment_id[:16]}... completed!")
                        completed.append(payment_id)
                        self.completed_payments.append(payment_data)
                    else:
                        # Check if expired
                        intent_data = self.verifier.check_payment_intent(payment_id)
                        if "error" not in intent_data:
                            status = intent_data.get("status", "Unknown")
                            ctx.log_info(f"⏳ Payment {payment_id[:16]}... status: {status}")
                
                except Exception as e:
                    ctx.log_error(f"Error checking payment {payment_id[:16]}...: {e}")
            
            # Remove completed payments
            for payment_id in completed:
                del self.pending_payments[payment_id]
        
        @self.agent.on_interval(seconds=120)
        async def autonomous_market_check(ctx: AgentContext):
            """
            Autonomous market checking and potential auto-purchase
            Self-triggers every 2 minutes
            
            This demonstrates autonomous agent behavior:
            - Check market conditions
            - Make decisions without user input
            - Trigger payments automatically
            """
            ctx.log_info("🤖 Running autonomous market check...")
            
            # Example: Check if we should auto-purchase based on conditions
            # This is where you'd add your custom logic:
            # - Price thresholds
            # - Market conditions
            # - Scheduled purchases
            # - Recurring subscriptions
            
            auto_purchase_enabled = os.getenv("AUTO_PURCHASE_ENABLED", "false").lower() == "true"
            
            if auto_purchase_enabled:
                ctx.log_info("💡 Auto-purchase conditions met - creating payment intent...")
                
                # Example: Create a payment intent for a data subscription
                try:
                    intent = self.payment_intent_agent.create_intent(
                        asset_id="auto_data_subscription",
                        asset_name="Market Data Feed (Auto-Renewal)",
                        amount=0.1,
                        currency="CRO",
                        chain="cronos",
                        payment_method="cronos_native"
                    )
                    
                    payment_id = intent["payment_id"]
                    self.pending_payments[payment_id] = {
                        "intent": intent,
                        "created_at": intent["created_at"],
                        "type": "auto_subscription"
                    }
                    
                    ctx.log_info(f"📝 Auto-payment intent created: {payment_id[:16]}...")
                    ctx.log_info(f"   Amount: {intent['amount']} CRO")
                    ctx.log_info(f"   Asset: {intent['asset_name']}")
                
                except Exception as e:
                    ctx.log_error(f"Error creating auto-payment: {e}")
            else:
                ctx.log_info("ℹ️  Auto-purchase disabled (set AUTO_PURCHASE_ENABLED=true to enable)")
        
        @self.agent.on_message("create_payment")
        async def handle_payment_request(ctx: AgentContext, msg: AgentMessage):
            """
            Handle incoming payment creation requests
            
            Message payload should contain:
            - asset_id
            - asset_name
            - amount
            - currency
            """
            ctx.log_info(f"📨 Received payment request from {msg.sender}")
            
            try:
                payload = msg.payload
                
                # Create payment intent
                intent = self.payment_intent_agent.create_intent(
                    asset_id=payload.get("asset_id", "unknown"),
                    asset_name=payload.get("asset_name", "Unnamed Asset"),
                    amount=payload.get("amount", 1.0),
                    currency=payload.get("currency", "CRO"),
                    chain="cronos",
                    payment_method="cronos_native"
                )
                
                payment_id = intent["payment_id"]
                self.pending_payments[payment_id] = {
                    "intent": intent,
                    "created_at": intent["created_at"],
                    "type": "manual",
                    "requester": msg.sender
                }
                
                ctx.log_info(f"✅ Payment intent created: {payment_id[:16]}...")
                
                # Send response back to requester
                await self.agent.send_message(
                    receiver=msg.sender,
                    message_type="payment_created",
                    payload={"payment_intent": intent}
                )
            
            except Exception as e:
                ctx.log_error(f"Error creating payment: {e}")
                
                # Send error response
                await self.agent.send_message(
                    receiver=msg.sender,
                    message_type="payment_error",
                    payload={"error": str(e)}
                )
        
        @self.agent.on_message("check_payment_status")
        async def handle_status_check(ctx: AgentContext, msg: AgentMessage):
            """Handle payment status check requests"""
            payment_id = msg.payload.get("payment_id")
            
            if not payment_id:
                ctx.log_warning("Status check request missing payment_id")
                return
            
            ctx.log_info(f"🔍 Checking status for payment {payment_id[:16]}...")
            
            try:
                # Check on-chain status
                is_paid = self.verifier.is_payment_intent_paid(payment_id)
                intent_data = self.verifier.check_payment_intent(payment_id)
                
                # Send response
                await self.agent.send_message(
                    receiver=msg.sender,
                    message_type="payment_status",
                    payload={
                        "payment_id": payment_id,
                        "is_paid": is_paid,
                        "intent_data": intent_data
                    }
                )
                
                ctx.log_info(f"✅ Status sent: Paid={is_paid}")
            
            except Exception as e:
                ctx.log_error(f"Error checking status: {e}")
    
    def run(self):
        """Start the autonomous agent"""
        self.agent.run()


def main():
    """Main entry point"""
    # Configure logging
    logger.info("Starting Autonomous Payment Agent for Cronos x402")
    
    # Get port from environment or use default
    port = int(os.getenv("PAYMENT_AGENT_PORT", 8100))
    
    # Create and run agent
    payment_agent = AutonomousPaymentAgent(port=port)
    payment_agent.run()


if __name__ == "__main__":
    main()
