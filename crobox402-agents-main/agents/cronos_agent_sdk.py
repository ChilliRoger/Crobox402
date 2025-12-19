"""
Cronos Agent SDK - Autonomous AI Agent Framework for Cronos x402 Paytech
Replaces Fetch.ai uAgents with lightweight autonomous agent system

Features:
- Autonomous execution loops
- Self-triggering payments
- Web3 integration for Cronos EVM
- NLP-driven blockchain interactions
- Event-driven architecture
"""

import asyncio
import time
import uuid
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum
from loguru import logger
import json
from datetime import datetime


class AgentState(Enum):
    """Agent lifecycle states"""
    INITIALIZING = "initializing"
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class AgentContext:
    """Context passed to agent handlers"""
    agent_name: str
    agent_id: str
    state: AgentState
    storage: Dict[str, Any] = field(default_factory=dict)
    
    def log_info(self, message: str):
        """Log info message"""
        logger.info(f"[{self.agent_name}] {message}")
    
    def log_warning(self, message: str):
        """Log warning message"""
        logger.warning(f"[{self.agent_name}] {message}")
    
    def log_error(self, message: str):
        """Log error message"""
        logger.error(f"[{self.agent_name}] {message}")
    
    def set(self, key: str, value: Any):
        """Store data in agent context"""
        self.storage[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve data from agent context"""
        return self.storage.get(key, default)
    
    def has(self, key: str) -> bool:
        """Check if key exists in storage"""
        return key in self.storage


@dataclass
class AgentMessage:
    """Message format for inter-agent communication"""
    id: str
    sender: str
    receiver: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)


class CronosAgent:
    """
    Autonomous AI Agent for Cronos EVM
    
    Example Usage:
        agent = CronosAgent(name="payment_agent", port=8100)
        
        @agent.on_event("startup")
        async def startup(ctx: AgentContext):
            ctx.log_info("Agent starting up!")
        
        @agent.on_interval(seconds=10)
        async def check_payments(ctx: AgentContext):
            # Autonomous payment checking
            pass
        
        agent.run()
    """
    
    def __init__(
        self,
        name: str,
        port: int = 8000,
        seed: Optional[str] = None,
        auto_start: bool = False
    ):
        self.name = name
        self.port = port
        self.agent_id = f"{name}_{seed or uuid.uuid4().hex[:8]}"
        self.context = AgentContext(
            agent_name=name,
            agent_id=self.agent_id,
            state=AgentState.INITIALIZING
        )
        
        # Event handlers
        self._startup_handlers: List[Callable] = []
        self._shutdown_handlers: List[Callable] = []
        self._interval_handlers: List[tuple[int, Callable]] = []
        self._message_handlers: Dict[str, List[Callable]] = {}
        
        # Message queue for inter-agent communication
        self._message_queue: asyncio.Queue = asyncio.Queue()
        
        # Task management
        self._tasks: List[asyncio.Task] = []
        self._running = False
        
        logger.info(f"🤖 Created agent: {self.name} (ID: {self.agent_id})")
    
    def on_event(self, event_type: str):
        """
        Decorator for event handlers
        
        Supported events:
        - "startup": Called when agent starts
        - "shutdown": Called when agent stops
        """
        def decorator(func: Callable):
            if event_type == "startup":
                self._startup_handlers.append(func)
            elif event_type == "shutdown":
                self._shutdown_handlers.append(func)
            else:
                logger.warning(f"Unknown event type: {event_type}")
            return func
        return decorator
    
    def on_interval(self, seconds: int):
        """
        Decorator for interval-based handlers
        Executes function every N seconds autonomously
        
        Example:
            @agent.on_interval(seconds=30)
            async def check_market(ctx):
                # Runs every 30 seconds
                pass
        """
        def decorator(func: Callable):
            self._interval_handlers.append((seconds, func))
            return func
        return decorator
    
    def on_message(self, message_type: str):
        """
        Decorator for message handlers
        
        Example:
            @agent.on_message("payment_request")
            async def handle_payment(ctx, msg):
                # Handle incoming payment requests
                pass
        """
        def decorator(func: Callable):
            if message_type not in self._message_handlers:
                self._message_handlers[message_type] = []
            self._message_handlers[message_type].append(func)
            return func
        return decorator
    
    async def send_message(
        self,
        receiver: str,
        message_type: str,
        payload: Dict[str, Any]
    ):
        """Send message to another agent"""
        msg = AgentMessage(
            id=uuid.uuid4().hex,
            sender=self.agent_id,
            receiver=receiver,
            message_type=message_type,
            payload=payload
        )
        await self._message_queue.put(msg)
        self.context.log_info(f"Sent {message_type} to {receiver}")
    
    async def _run_startup(self):
        """Execute all startup handlers"""
        self.context.state = AgentState.READY
        for handler in self._startup_handlers:
            try:
                await handler(self.context)
            except Exception as e:
                self.context.log_error(f"Startup handler error: {e}")
    
    async def _run_shutdown(self):
        """Execute all shutdown handlers"""
        self.context.state = AgentState.STOPPED
        for handler in self._shutdown_handlers:
            try:
                await handler(self.context)
            except Exception as e:
                self.context.log_error(f"Shutdown handler error: {e}")
    
    async def _run_interval_task(self, interval: int, handler: Callable):
        """Run interval-based task"""
        while self._running:
            try:
                await handler(self.context)
            except Exception as e:
                self.context.log_error(f"Interval handler error: {e}")
            await asyncio.sleep(interval)
    
    async def _process_messages(self):
        """Process incoming messages"""
        while self._running:
            try:
                msg = await asyncio.wait_for(
                    self._message_queue.get(),
                    timeout=1.0
                )
                
                # Find handlers for this message type
                handlers = self._message_handlers.get(msg.message_type, [])
                for handler in handlers:
                    try:
                        await handler(self.context, msg)
                    except Exception as e:
                        self.context.log_error(f"Message handler error: {e}")
            
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.context.log_error(f"Message processing error: {e}")
    
    async def _run_async(self):
        """Main async execution loop"""
        try:
            # Run startup handlers
            await self._run_startup()
            
            self.context.state = AgentState.RUNNING
            self.context.log_info(f"Agent running on port {self.port}")
            
            # Start interval tasks
            for interval, handler in self._interval_handlers:
                task = asyncio.create_task(
                    self._run_interval_task(interval, handler)
                )
                self._tasks.append(task)
            
            # Start message processing
            message_task = asyncio.create_task(self._process_messages())
            self._tasks.append(message_task)
            
            # Keep running until stopped
            while self._running:
                await asyncio.sleep(1)
            
            # Cancel all tasks
            for task in self._tasks:
                task.cancel()
            
            # Wait for tasks to complete
            await asyncio.gather(*self._tasks, return_exceptions=True)
            
            # Run shutdown handlers
            await self._run_shutdown()
        
        except KeyboardInterrupt:
            self.context.log_info("Received shutdown signal")
        except Exception as e:
            self.context.log_error(f"Agent error: {e}")
            self.context.state = AgentState.ERROR
        finally:
            self._running = False
    
    def run(self):
        """Start the agent (blocking call)"""
        self._running = True
        self.context.log_info("Starting agent...")
        
        try:
            asyncio.run(self._run_async())
        except KeyboardInterrupt:
            self.context.log_info("Agent stopped by user")


# Utility classes for Cronos integration

class CronosAgentWallet:
    """
    Web3 wallet integration for Cronos agents
    Enables autonomous blockchain interactions
    """
    
    def __init__(self, private_key: Optional[str] = None):
        self.private_key = private_key
        self.address: Optional[str] = None
        self.web3 = None
        
        # Try to import web3
        try:
            from web3 import Web3
            from eth_account import Account
            
            if private_key:
                account = Account.from_key(private_key)
                self.address = account.address
                logger.info(f"💳 Wallet initialized: {self.address}")
            else:
                logger.warning("No private key provided - read-only mode")
        
        except ImportError:
            logger.warning("web3.py not installed - wallet disabled")
    
    def get_address(self) -> Optional[str]:
        """Get wallet address"""
        return self.address
    
    async def sign_message(self, message: str) -> Optional[str]:
        """Sign a message with the wallet"""
        if not self.private_key:
            return None
        
        try:
            from eth_account import Account
            from eth_account.messages import encode_defunct
            from web3 import Web3
            
            w3 = Web3()
            account = Account.from_key(self.private_key)
            message_hash = encode_defunct(text=message)
            signed = account.sign_message(message_hash)
            return signed.signature.hex()
        
        except Exception as e:
            logger.error(f"Error signing message: {e}")
            return None


class AutoPaymentTrigger:
    """
    Autonomous payment trigger for recurring/scheduled payments
    Enables agents to self-trigger payments without user input
    """
    
    def __init__(
        self,
        agent: CronosAgent,
        interval_seconds: int = 60,
        condition_checker: Optional[Callable] = None
    ):
        self.agent = agent
        self.interval = interval_seconds
        self.condition_checker = condition_checker
        self.payments_triggered = 0
        
        logger.info(f"⚡ Auto-payment trigger initialized (interval: {interval_seconds}s)")
    
    async def check_and_trigger(self, ctx: AgentContext):
        """Check conditions and trigger payment if met"""
        try:
            # Check if conditions are met (if provided)
            should_pay = True
            if self.condition_checker:
                should_pay = await self.condition_checker(ctx)
            
            if should_pay:
                # Trigger payment
                ctx.log_info("💰 Auto-triggering payment...")
                self.payments_triggered += 1
                
                # You can customize this to call your payment logic
                # For now, just log and store in context
                ctx.set("last_payment_time", time.time())
                ctx.set("total_auto_payments", self.payments_triggered)
                
                return True
            
            return False
        
        except Exception as e:
            ctx.log_error(f"Error in auto-payment trigger: {e}")
            return False


# Export main classes
__all__ = [
    "CronosAgent",
    "AgentContext",
    "AgentMessage",
    "AgentState",
    "CronosAgentWallet",
    "AutoPaymentTrigger"
]
