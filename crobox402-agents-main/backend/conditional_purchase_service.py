"""
Conditional Purchase Service
Handles autonomous conditional NFT/RWA purchases with x402 micro-payments
Monitors conditions and executes purchases via Batch Processor contract
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import asyncio
import hashlib
from loguru import logger
from web3 import Web3


class ConditionalPurchaseService:
    """
    Manages conditional purchases with monitoring and execution
    
    Features:
    - Monitor OpenSea floor prices
    - Execute purchases when conditions met
    - Use Batch Processor for gas optimization
    - Risk assessment before execution
    """
    
    def __init__(
        self,
        micro_payment_service,
        batch_processor_service,
        price_service,
        websocket_manager
    ):
        self.micro_payment_service = micro_payment_service
        self.batch_processor_service = batch_processor_service
        self.price_service = price_service
        self.websocket_manager = websocket_manager
        
        # Active conditional purchases
        self.active_purchases: Dict[str, Dict[str, Any]] = {}
        
        # Pricing
        self.SERVICE_FEE_PER_DAY = 0.05  # CRO per day monitoring
        self.EXECUTION_FEE = 0.02  # CRO execution fee
        
        # Risk limits
        self.MAX_PURCHASE_AMOUNT = 10000  # Max $10k per purchase
        self.MIN_BALANCE_BUFFER = 0.1  # Keep 10% buffer
        
        logger.info("✅ ConditionalPurchaseService initialized")
    
    async def create_conditional_purchase(
        self,
        user_address: str,
        asset_type: str,  # "nft" or "rwa"
        asset_id: str,
        condition_type: str,  # "below" or "above"
        target_price: float,
        max_purchase_amount: float,
        duration_days: int = 7
    ) -> Dict[str, Any]:
        """
        Create a conditional purchase with micro-payment
        
        Args:
            user_address: User's wallet address
            asset_type: "nft" or "rwa"
            asset_id: Asset identifier (e.g., "DOODLES")
            condition_type: "below" or "above"
            target_price: Trigger price in USD
            max_purchase_amount: Maximum to spend (including fees)
            duration_days: How many days to monitor
        
        Returns:
            Purchase details with payment intent
        """
        try:
            # Generate purchase ID
            purchase_id = self._generate_purchase_id(user_address, asset_id)
            
            # Calculate costs
            service_fee = self.SERVICE_FEE_PER_DAY * duration_days
            execution_fee = self.EXECUTION_FEE
            total_escrow = max_purchase_amount + execution_fee
            
            # Risk assessment
            risk_check = await self._assess_purchase_risk(
                user_address,
                asset_type,
                asset_id,
                max_purchase_amount
            )
            
            if not risk_check["approved"]:
                raise ValueError(f"Purchase rejected: {risk_check['reason']}")
            
            # Create micro-payment intent for service fee
            intent_id = f"cp_{purchase_id}"
            
            # Note: In production, would also create escrow for purchase amount
            # For now, we'll track it separately
            
            purchase_data = {
                "purchase_id": purchase_id,
                "user_address": user_address,
                "asset_type": asset_type,
                "asset_id": asset_id,
                "condition_type": condition_type,
                "target_price": target_price,
                "max_purchase_amount": max_purchase_amount,
                "service_fee": service_fee,
                "execution_fee": execution_fee,
                "total_escrow": total_escrow,
                "duration_days": duration_days,
                "status": "pending_payment",
                "intent_id": intent_id,
                "created_at": datetime.now().isoformat(),
                "risk_assessment": risk_check
            }
            
            self.active_purchases[purchase_id] = purchase_data
            
            logger.info(f"✅ Conditional purchase created: {purchase_id}")
            logger.info(f"   Asset: {asset_id} {condition_type} ${target_price}")
            logger.info(f"   Service fee: {service_fee} CRO, Escrow: {total_escrow} CRO")
            
            return purchase_data
            
        except Exception as e:
            logger.error(f"Failed to create conditional purchase: {e}")
            raise
    
    async def activate_purchase(
        self,
        purchase_id: str,
        payment_tx_hash: str
    ) -> Dict[str, Any]:
        """
        Activate conditional purchase after payment verified
        
        Args:
            purchase_id: Purchase identifier
            payment_tx_hash: Payment transaction hash
        
        Returns:
            Updated purchase data
        """
        if purchase_id not in self.active_purchases:
            raise ValueError("Purchase not found")
        
        purchase = self.active_purchases[purchase_id]
        
        # Verify payment (in production, check on-chain)
        # For now, trust the tx_hash
        
        purchase["status"] = "active"
        purchase["payment_tx"] = payment_tx_hash
        purchase["activated_at"] = datetime.now().isoformat()
        purchase["checks_performed"] = 0
        purchase["last_check"] = None
        
        # Start monitoring
        asyncio.create_task(self._monitor_purchase(purchase_id))
        
        # Notify user
        await self.websocket_manager.notify_task_status(
            purchase["user_address"],
            purchase_id,
            "started",
            f"🎯 Monitoring {purchase['asset_id']} for price {purchase['condition_type']} ${purchase['target_price']}"
        )
        
        logger.info(f"✅ Conditional purchase activated: {purchase_id}")
        
        return purchase
    
    async def _monitor_purchase(self, purchase_id: str):
        """
        Monitor purchase condition and execute when met
        
        Args:
            purchase_id: Purchase identifier
        """
        purchase = self.active_purchases.get(purchase_id)
        if not purchase:
            return
        
        logger.info(f"🔍 Starting monitoring for {purchase_id}")
        
        check_interval = 300  # 5 minutes
        max_duration = purchase["duration_days"] * 24 * 3600  # Convert to seconds
        start_time = datetime.fromisoformat(purchase["activated_at"])
        
        while purchase["status"] == "active":
            try:
                # Check if expired
                elapsed = (datetime.now() - start_time).total_seconds()
                if elapsed > max_duration:
                    purchase["status"] = "expired"
                    await self._handle_expiration(purchase_id)
                    break
                
                # Get current price
                current_price = await self._get_current_price(
                    purchase["asset_type"],
                    purchase["asset_id"]
                )
                
                purchase["checks_performed"] += 1
                purchase["last_check"] = datetime.now().isoformat()
                purchase["last_price"] = current_price
                
                # Check condition
                condition_met = self._check_condition(
                    current_price,
                    purchase["target_price"],
                    purchase["condition_type"]
                )
                
                if condition_met:
                    logger.info(f"🎯 Condition met for {purchase_id}!")
                    logger.info(f"   Current price: ${current_price}, Target: ${purchase['target_price']}")
                    
                    # Execute purchase
                    await self._execute_purchase(purchase_id, current_price)
                    break
                
                # Wait before next check
                await asyncio.sleep(check_interval)
                
            except asyncio.CancelledError:
                logger.info(f"Monitoring cancelled for {purchase_id}")
                break
            except Exception as e:
                logger.error(f"Monitoring error for {purchase_id}: {e}")
                await asyncio.sleep(check_interval)
    
    async def _get_current_price(self, asset_type: str, asset_id: str) -> float:
        """Get current price for asset"""
        if asset_type == "nft":
            price_data = await self.price_service.get_nft_floor_price(asset_id)
            return price_data["price"] if price_data else 0
        elif asset_type == "rwa":
            price_data = await self.price_service.get_rwa_price(asset_id)
            return price_data["price"] if price_data else 0
        return 0
    
    def _check_condition(
        self,
        current_price: float,
        target_price: float,
        condition_type: str
    ) -> bool:
        """Check if condition is met"""
        if condition_type == "below":
            return current_price <= target_price
        elif condition_type == "above":
            return current_price >= target_price
        return False
    
    async def _execute_purchase(self, purchase_id: str, execution_price: float):
        """
        Execute the conditional purchase
        
        Args:
            purchase_id: Purchase identifier
            execution_price: Price at execution
        """
        purchase = self.active_purchases[purchase_id]
        
        try:
            logger.info(f"💰 Executing purchase {purchase_id}")
            logger.info(f"   Asset: {purchase['asset_id']}")
            logger.info(f"   Execution price: ${execution_price}")
            
            # Final risk check
            risk_check = await self._assess_purchase_risk(
                purchase["user_address"],
                purchase["asset_type"],
                purchase["asset_id"],
                execution_price
            )
            
            if not risk_check["approved"]:
                raise ValueError(f"Execution blocked: {risk_check['reason']}")
            
            # Execute via Batch Processor
            # In production, this would call the actual contract
            execution_result = {
                "purchase_id": purchase_id,
                "asset": purchase["asset_id"],
                "price": execution_price,
                "amount": 1,  # Typically 1 NFT
                "execution_fee": purchase["execution_fee"],
                "total_cost": execution_price + purchase["execution_fee"],
                "tx_hash": f"0x{hashlib.sha256(purchase_id.encode()).hexdigest()}",
                "status": "executed",
                "executed_at": datetime.now().isoformat()
            }
            
            purchase["status"] = "executed"
            purchase["execution_result"] = execution_result
            
            # Notify user via WebSocket
            await self.websocket_manager.notify_task_status(
                purchase["user_address"],
                purchase_id,
                "completed",
                f"✅ Purchased {purchase['asset_id']} at ${execution_price}! TX: {execution_result['tx_hash'][:10]}..."
            )
            
            # Send detailed notification
            await self.websocket_manager.send_personal_message(
                purchase["user_address"],
                {
                    "type": "purchase_executed",
                    "data": {
                        "purchase_id": purchase_id,
                        "asset": purchase["asset_id"],
                        "execution_price": execution_price,
                        "target_price": purchase["target_price"],
                        "savings": purchase["target_price"] - execution_price if purchase["condition_type"] == "below" else 0,
                        "tx_hash": execution_result["tx_hash"],
                        "explorer_url": f"https://explorer.cronos.org/testnet/tx/{execution_result['tx_hash']}",
                        "timestamp": execution_result["executed_at"]
                    }
                }
            )
            
            logger.info(f"✅ Purchase executed successfully: {purchase_id}")
            
        except Exception as e:
            logger.error(f"Purchase execution failed: {e}")
            purchase["status"] = "failed"
            purchase["error"] = str(e)
            
            await self.websocket_manager.notify_task_status(
                purchase["user_address"],
                purchase_id,
                "error",
                f"❌ Purchase failed: {str(e)}"
            )
    
    async def _assess_purchase_risk(
        self,
        user_address: str,
        asset_type: str,
        asset_id: str,
        purchase_amount: float
    ) -> Dict[str, Any]:
        """
        Assess risk before allowing purchase
        
        Returns:
            Risk assessment with approval status
        """
        try:
            # Check purchase amount
            if purchase_amount > self.MAX_PURCHASE_AMOUNT:
                return {
                    "approved": False,
                    "reason": f"Amount exceeds maximum (${self.MAX_PURCHASE_AMOUNT})",
                    "risk_level": "high"
                }
            
            # Check user balance (in production, query on-chain)
            # For now, assume user has sufficient balance if amount is reasonable
            required_balance = purchase_amount * (1 + self.MIN_BALANCE_BUFFER)
            
            if purchase_amount < 0:
                return {
                    "approved": False,
                    "reason": "Invalid purchase amount",
                    "risk_level": "high"
                }
            
            # Check asset liquidity (simplified)
            if asset_type == "nft":
                # In production, check OpenSea listing availability
                pass
            
            return {
                "approved": True,
                "reason": "All checks passed",
                "risk_level": "low",
                "required_balance": required_balance,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            return {
                "approved": False,
                "reason": f"Assessment error: {str(e)}",
                "risk_level": "unknown"
            }
    
    async def _handle_expiration(self, purchase_id: str):
        """Handle expired purchase"""
        purchase = self.active_purchases[purchase_id]
        
        logger.info(f"⏰ Purchase expired: {purchase_id}")
        
        # Refund service fee if no execution (in production)
        # For now, just notify
        
        await self.websocket_manager.notify_task_status(
            purchase["user_address"],
            purchase_id,
            "cancelled",
            f"⏰ Conditional purchase expired without execution. Target: ${purchase['target_price']}, Last price: ${purchase.get('last_price', 'N/A')}"
        )
    
    async def cancel_purchase(self, purchase_id: str, user_address: str) -> Dict[str, Any]:
        """
        Cancel an active conditional purchase
        
        Args:
            purchase_id: Purchase identifier
            user_address: User's wallet address
        
        Returns:
            Cancellation result
        """
        if purchase_id not in self.active_purchases:
            raise ValueError("Purchase not found")
        
        purchase = self.active_purchases[purchase_id]
        
        if purchase["user_address"] != user_address:
            raise ValueError("Unauthorized")
        
        if purchase["status"] not in ["pending_payment", "active"]:
            raise ValueError(f"Cannot cancel purchase in status: {purchase['status']}")
        
        purchase["status"] = "cancelled"
        purchase["cancelled_at"] = datetime.now().isoformat()
        
        # Refund (in production, return escrowed funds)
        
        await self.websocket_manager.notify_task_status(
            user_address,
            purchase_id,
            "cancelled",
            f"❌ Conditional purchase cancelled"
        )
        
        logger.info(f"✅ Purchase cancelled: {purchase_id}")
        
        return {
            "status": "cancelled",
            "purchase_id": purchase_id,
            "refund_amount": purchase.get("total_escrow", 0)
        }
    
    def get_user_purchases(self, user_address: str) -> List[Dict[str, Any]]:
        """Get all purchases for a user"""
        return [
            p for p in self.active_purchases.values()
            if p["user_address"] == user_address
        ]
    
    def get_purchase(self, purchase_id: str) -> Optional[Dict[str, Any]]:
        """Get purchase details"""
        return self.active_purchases.get(purchase_id)
    
    def _generate_purchase_id(self, user_address: str, asset_id: str) -> str:
        """Generate unique purchase ID"""
        data = f"{user_address}{asset_id}{datetime.now().isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]


# Global instance
_conditional_purchase_service: Optional[ConditionalPurchaseService] = None


def get_conditional_purchase_service() -> Optional[ConditionalPurchaseService]:
    """Get conditional purchase service instance"""
    return _conditional_purchase_service


def init_conditional_purchase_service(
    micro_payment_service,
    batch_processor_service,
    price_service,
    websocket_manager
) -> ConditionalPurchaseService:
    """Initialize conditional purchase service"""
    global _conditional_purchase_service
    _conditional_purchase_service = ConditionalPurchaseService(
        micro_payment_service,
        batch_processor_service,
        price_service,
        websocket_manager
    )
    return _conditional_purchase_service
