"""
Conditional Purchase Monitor
Monitors OpenSea prices and executes purchases when conditions are met
Charges 0.01 tCRO micro-fee upfront for monitoring service
"""

import asyncio
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import json
from pathlib import Path
from loguru import logger


@dataclass
class ConditionalPurchase:
    """Conditional purchase configuration"""
    id: str
    user_address: str
    collection_slug: str
    collection_name: str
    condition_type: str  # "below" or "above"
    target_price: float  # in USD
    max_purchase_amount: float  # in tCRO
    micro_fee_paid: bool = False
    micro_fee_tx: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=7))
    status: str = "active"  # active, executed, expired, cancelled
    last_check: Optional[datetime] = None
    current_price: Optional[float] = None
    execution_tx: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "user_address": self.user_address,
            "collection_slug": self.collection_slug,
            "collection_name": self.collection_name,
            "condition_type": self.condition_type,
            "target_price": self.target_price,
            "max_purchase_amount": self.max_purchase_amount,
            "micro_fee_paid": self.micro_fee_paid,
            "micro_fee_tx": self.micro_fee_tx,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "status": self.status,
            "last_check": self.last_check.isoformat() if self.last_check else None,
            "current_price": self.current_price,
            "execution_tx": self.execution_tx
        }


class ConditionalPurchaseMonitor:
    """Service for monitoring and executing conditional purchases"""
    
    def __init__(self):
        self.active_monitors: Dict[str, ConditionalPurchase] = {}
        self.check_interval = 300  # 5 minutes (300 seconds)
        self.monitoring_task = None
        self.is_running = False
        
        # Storage file
        self.storage_file = Path(__file__).parent.parent / "data" / "conditional_purchases.json"
        self.storage_file.parent.mkdir(exist_ok=True)
        
        # Load existing monitors
        self._load_monitors()
    
    def _load_monitors(self):
        """Load monitors from disk"""
        if self.storage_file.exists():
            try:
                with open(self.storage_file) as f:
                    data = json.load(f)
                    for monitor_data in data:
                        monitor = ConditionalPurchase(
                            id=monitor_data["id"],
                            user_address=monitor_data["user_address"],
                            collection_slug=monitor_data["collection_slug"],
                            collection_name=monitor_data["collection_name"],
                            condition_type=monitor_data["condition_type"],
                            target_price=monitor_data["target_price"],
                            max_purchase_amount=monitor_data["max_purchase_amount"],
                            micro_fee_paid=monitor_data.get("micro_fee_paid", False),
                            micro_fee_tx=monitor_data.get("micro_fee_tx"),
                            created_at=datetime.fromisoformat(monitor_data["created_at"]),
                            expires_at=datetime.fromisoformat(monitor_data["expires_at"]),
                            status=monitor_data.get("status", "active")
                        )
                        if monitor.status == "active":
                            self.active_monitors[monitor.id] = monitor
            except Exception as e:
                print(f"Failed to load monitors: {e}")
    
    def _save_monitors(self):
        """Save monitors to disk"""
        try:
            data = [m.to_dict() for m in self.active_monitors.values()]
            with open(self.storage_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Failed to save monitors: {e}")
    
    async def create_monitor(
        self,
        user_address: str,
        collection_slug: str,
        collection_name: str,
        condition_type: str,
        target_price: float,
        max_purchase_amount: float,
        duration_days: int = 7
    ) -> ConditionalPurchase:
        """
        Create a new conditional purchase monitor
        
        Args:
            user_address: User's wallet address
            collection_slug: OpenSea collection slug
            collection_name: Human-readable collection name
            condition_type: "below" or "above"
            target_price: Target price in USD
            max_purchase_amount: Maximum amount willing to pay (tCRO)
            duration_days: How long to monitor (default 7 days)
            
        Returns:
            ConditionalPurchase object
        """
        monitor_id = f"cp_{user_address[:10]}_{collection_slug}_{int(datetime.now().timestamp())}"
        
        monitor = ConditionalPurchase(
            id=monitor_id,
            user_address=user_address,
            collection_slug=collection_slug,
            collection_name=collection_name,
            condition_type=condition_type,
            target_price=target_price,
            max_purchase_amount=max_purchase_amount,
            expires_at=datetime.now() + timedelta(days=duration_days)
        )
        
        self.active_monitors[monitor_id] = monitor
        self._save_monitors()
        
        # Start monitoring if not already running
        if not self.is_running:
            await self.start_monitoring()
        
        return monitor
    
    async def pay_micro_fee(self, monitor_id: str, tx_hash: str) -> bool:
        """
        Mark micro-fee as paid for a monitor
        
        Args:
            monitor_id: Monitor ID
            tx_hash: Transaction hash of micro-fee payment
            
        Returns:
            True if successful
        """
        if monitor_id not in self.active_monitors:
            return False
        
        monitor = self.active_monitors[monitor_id]
        monitor.micro_fee_paid = True
        monitor.micro_fee_tx = tx_hash
        
        self._save_monitors()
        return True
    
    async def check_condition(self, monitor: ConditionalPurchase) -> bool:
        """
        Check if condition is met for a monitor
        
        Args:
            monitor: ConditionalPurchase object
            
        Returns:
            True if condition is met
        """
        # Import here to avoid circular imports
        try:
            from agents.opensea_mcp_client import OpenSeaMCPClient
            opensea_client = OpenSeaMCPClient()
            
            # Get current floor price
            stats = await opensea_client.get_collection_stats(monitor.collection_slug)
            
            if not stats:
                logger.warning(f"⚠️ Could not fetch stats for {monitor.collection_slug}")
                monitor.current_price = None
                monitor.last_check = datetime.now()
                return False
            
            floor_price_eth = stats.get("floor_price", 0)
            
            # Get ETH price in USD (fallback to 2000 if API fails)
            try:
                from backend.price_service import PriceService
                price_service = PriceService()
                eth_usd = await price_service.get_crypto_price("ETH")
                floor_price_usd = floor_price_eth * eth_usd
            except:
                floor_price_usd = floor_price_eth * 2000  # Fallback
            
            monitor.current_price = floor_price_usd
            monitor.last_check = datetime.now()
            
            # Check condition
            if monitor.condition_type == "below":
                return floor_price_usd < monitor.target_price
            elif monitor.condition_type == "above":
                return floor_price_usd > monitor.target_price
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Failed to check condition for {monitor.id}: {e}")
            monitor.current_price = None
            monitor.last_check = datetime.now()
            return False
    
    async def execute_purchase(self, monitor: ConditionalPurchase) -> bool:
        """
        Execute purchase when condition is met
        
        Args:
            monitor: ConditionalPurchase object
            
        Returns:
            True if successful
        """
        try:
            from agents.x402_purchase_service import get_purchase_service
            purchase_service = get_purchase_service()
            
            # Create purchase intent
            intent_result = await purchase_service.create_purchase_intent(
                payer_address=monitor.user_address,
                asset_price=monitor.max_purchase_amount,
                asset_id=f"{monitor.collection_slug}-conditional",
                nft_contract=purchase_service.rwa_registry_address or "0x0000000000000000000000000000000000000000",
                collection_name=monitor.collection_name
            )
            
            if intent_result["success"]:
                monitor.status = "executed"
                monitor.execution_tx = intent_result["intent_id"]
                self._save_monitors()
                
                # TODO: Notify user via WebSocket
                print(f"✅ Conditional purchase executed for {monitor.id}")
                return True
            else:
                print(f"❌ Failed to execute purchase for {monitor.id}: {intent_result['message']}")
                return False
                
        except Exception as e:
            print(f"❌ Purchase execution error for {monitor.id}: {e}")
            return False
    
    async def monitoring_loop(self):
        """Main monitoring loop - checks conditions every 5 minutes"""
        while self.is_running:
            print(f"🔍 Checking {len(self.active_monitors)} conditional purchases...")
            
            # Get list of monitors to check (copy to avoid modification during iteration)
            monitors_to_check = list(self.active_monitors.values())
            
            for monitor in monitors_to_check:
                # Check if expired
                if datetime.now() > monitor.expires_at:
                    monitor.status = "expired"
                    self.active_monitors.pop(monitor.id, None)
                    self._save_monitors()
                    print(f"⏰ Monitor {monitor.id} expired")
                    continue
                
                # Skip if micro-fee not paid
                if not monitor.micro_fee_paid:
                    print(f"⚠️ Monitor {monitor.id} waiting for micro-fee payment")
                    continue
                
                # Check condition
                condition_met = await self.check_condition(monitor)
                
                if condition_met:
                    print(f"✅ Condition met for {monitor.id}! Executing purchase...")
                    success = await self.execute_purchase(monitor)
                    
                    if success:
                        # Remove from active monitors
                        self.active_monitors.pop(monitor.id, None)
                        self._save_monitors()
            
            # Wait before next check
            await asyncio.sleep(self.check_interval)
    
    async def start_monitoring(self):
        """Start the monitoring loop"""
        if self.is_running:
            return
        
        self.is_running = True
        self.monitoring_task = asyncio.create_task(self.monitoring_loop())
        print("🚀 Conditional purchase monitoring started")
    
    async def stop_monitoring(self):
        """Stop the monitoring loop"""
        self.is_running = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        print("🛑 Conditional purchase monitoring stopped")
    
    def get_user_monitors(self, user_address: str) -> List[ConditionalPurchase]:
        """Get all monitors for a user"""
        return [m for m in self.active_monitors.values() if m.user_address.lower() == user_address.lower()]
    
    def cancel_monitor(self, monitor_id: str) -> bool:
        """Cancel a monitor"""
        if monitor_id in self.active_monitors:
            monitor = self.active_monitors[monitor_id]
            monitor.status = "cancelled"
            self.active_monitors.pop(monitor_id)
            self._save_monitors()
            return True
        return False


# Singleton instance
_monitor_service = None


def get_monitor_service() -> ConditionalPurchaseMonitor:
    """Get or create monitor service singleton"""
    global _monitor_service
    if _monitor_service is None:
        _monitor_service = ConditionalPurchaseMonitor()
    return _monitor_service


# Demo
async def demo_monitor():
    """Demo conditional purchase monitor"""
    service = get_monitor_service()
    
    print("🎯 Conditional Purchase Monitor Demo\n")
    
    # Create monitor
    monitor = await service.create_monitor(
        user_address="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266",
        collection_slug="doodles-official",
        collection_name="Doodles",
        condition_type="below",
        target_price=1200,
        max_purchase_amount=5.0,
        duration_days=7
    )
    
    print(f"✅ Monitor created: {monitor.id}")
    print(f"   Condition: Floor price below ${monitor.target_price}")
    print(f"   Expires: {monitor.expires_at.strftime('%Y-%m-%d %H:%M')}")
    
    # Mark micro-fee paid
    await service.pay_micro_fee(monitor.id, "0x1234...5678")
    print(f"✅ Micro-fee marked as paid")
    
    # Check condition once
    print(f"\n🔍 Checking condition...")
    condition_met = await service.check_condition(monitor)
    print(f"   Current price: ${monitor.current_price:.2f}")
    print(f"   Condition met: {condition_met}")
    
    # Stop monitoring
    await service.stop_monitoring()


if __name__ == "__main__":
    asyncio.run(demo_monitor())
