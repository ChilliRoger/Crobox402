"""
Conditional Monitoring Service
Monitors market conditions and triggers actions when conditions are met
"""

import asyncio
import time
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import uuid
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from logger import logger
except ImportError:
    # Fallback to basic logging
    import logging
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO)


class MonitorStatus(Enum):
    """Monitor status"""
    ACTIVE = "active"
    TRIGGERED = "triggered"
    PAUSED = "paused"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class ConditionType(Enum):
    """Condition types"""
    PRICE_BELOW = "price_below"
    PRICE_ABOVE = "price_above"
    PRICE_DROP_PERCENT = "price_drop_percent"
    PRICE_RISE_PERCENT = "price_rise_percent"
    VOLUME_SPIKE = "volume_spike"
    TIME_BASED = "time_based"


@dataclass
class MonitorCondition:
    """Condition to monitor"""
    type: ConditionType
    value: float
    asset_id: Optional[str] = None
    collection: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def evaluate(self, current_value: float, baseline_value: Optional[float] = None) -> bool:
        """Evaluate if condition is met"""
        if self.type == ConditionType.PRICE_BELOW:
            return current_value < self.value
        elif self.type == ConditionType.PRICE_ABOVE:
            return current_value > self.value
        elif self.type == ConditionType.PRICE_DROP_PERCENT:
            if baseline_value is None:
                return False
            drop_percent = ((baseline_value - current_value) / baseline_value) * 100
            return drop_percent >= self.value
        elif self.type == ConditionType.PRICE_RISE_PERCENT:
            if baseline_value is None:
                return False
            rise_percent = ((current_value - baseline_value) / baseline_value) * 100
            return rise_percent >= self.value
        return False
    
    def to_human_readable(self) -> str:
        """Convert condition to human-readable text"""
        if self.type == ConditionType.PRICE_BELOW:
            return f"Price drops below ${self.value:,.2f}"
        elif self.type == ConditionType.PRICE_ABOVE:
            return f"Price exceeds ${self.value:,.2f}"
        elif self.type == ConditionType.PRICE_DROP_PERCENT:
            return f"Price drops {self.value}% or more"
        elif self.type == ConditionType.PRICE_RISE_PERCENT:
            return f"Price rises {self.value}% or more"
        return str(self.type)


@dataclass
class MonitorAction:
    """Action to execute when condition is met"""
    type: str  # "alert", "buy", "sell", "notify", "execute_workflow"
    params: Dict[str, Any] = field(default_factory=dict)
    callback: Optional[Callable] = None
    
    async def execute(self, monitor_id: str, trigger_data: Dict):
        """Execute the action"""
        logger.info(f"🎯 Executing action {self.type} for monitor {monitor_id}")
        
        if self.type == "alert":
            await self._send_alert(monitor_id, trigger_data)
        elif self.type == "buy":
            await self._execute_buy(monitor_id, trigger_data)
        elif self.type == "notify":
            await self._send_notification(monitor_id, trigger_data)
        elif self.callback:
            await self.callback(monitor_id, trigger_data)
    
    async def _send_alert(self, monitor_id: str, trigger_data: Dict):
        """Send alert notification"""
        message = f"🔔 Alert triggered for monitor {monitor_id}\n"
        message += f"Condition: {trigger_data.get('condition', 'N/A')}\n"
        message += f"Current Value: ${trigger_data.get('current_value', 0):,.2f}"
        logger.info(message)
        # In real implementation, send via email/SMS/webhook
    
    async def _execute_buy(self, monitor_id: str, trigger_data: Dict):
        """Execute automatic purchase"""
        asset_id = trigger_data.get('asset_id')
        logger.info(f"💰 Auto-buy triggered for asset {asset_id}")
        # In real implementation, call workflow engine to execute purchase
    
    async def _send_notification(self, monitor_id: str, trigger_data: Dict):
        """Send notification"""
        logger.info(f"📢 Notification sent for monitor {monitor_id}")


@dataclass
class PriceMonitor:
    """Price monitor instance"""
    id: str
    name: str
    condition: MonitorCondition
    action: MonitorAction
    status: MonitorStatus = MonitorStatus.ACTIVE
    check_interval: int = 60  # seconds
    baseline_value: Optional[float] = None
    last_checked: Optional[datetime] = None
    last_value: Optional[float] = None
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    trigger_count: int = 0
    max_triggers: int = 1  # How many times to trigger before auto-cancelling
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_active(self) -> bool:
        """Check if monitor is active"""
        if self.status != MonitorStatus.ACTIVE:
            return False
        if self.expires_at and datetime.now() > self.expires_at:
            self.status = MonitorStatus.EXPIRED
            return False
        if self.trigger_count >= self.max_triggers:
            self.status = MonitorStatus.TRIGGERED
            return False
        return True
    
    async def check(self, current_value: float) -> bool:
        """Check if condition is met"""
        self.last_checked = datetime.now()
        self.last_value = current_value
        
        if not self.is_active():
            return False
        
        # Evaluate condition
        is_triggered = self.condition.evaluate(current_value, self.baseline_value)
        
        if is_triggered:
            logger.success(f"✅ Monitor {self.id} triggered! Condition met.")
            self.trigger_count += 1
            
            # Execute action
            trigger_data = {
                "monitor_id": self.id,
                "condition": self.condition.to_human_readable(),
                "current_value": current_value,
                "baseline_value": self.baseline_value,
                "asset_id": self.condition.asset_id,
                "timestamp": datetime.now().isoformat()
            }
            
            await self.action.execute(self.id, trigger_data)
            
            # Check if should auto-cancel
            if self.trigger_count >= self.max_triggers:
                self.status = MonitorStatus.TRIGGERED
                logger.info(f"Monitor {self.id} auto-cancelled after {self.trigger_count} triggers")
            
            return True
        
        return False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "name": self.name,
            "condition": self.condition.to_human_readable(),
            "status": self.status.value,
            "last_checked": self.last_checked.isoformat() if self.last_checked else None,
            "last_value": self.last_value,
            "baseline_value": self.baseline_value,
            "trigger_count": self.trigger_count,
            "max_triggers": self.max_triggers,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }


class MonitoringService:
    """Service for managing price monitors"""
    
    def __init__(self):
        self.monitors: Dict[str, PriceMonitor] = {}
        self.running = False
        self.check_task = None
        
    def create_monitor(
        self,
        name: str,
        condition: MonitorCondition,
        action: MonitorAction,
        check_interval: int = 60,
        duration_hours: Optional[int] = None,
        max_triggers: int = 1
    ) -> PriceMonitor:
        """Create a new price monitor"""
        monitor_id = str(uuid.uuid4())[:8]
        
        expires_at = None
        if duration_hours:
            expires_at = datetime.now() + timedelta(hours=duration_hours)
        
        monitor = PriceMonitor(
            id=monitor_id,
            name=name,
            condition=condition,
            action=action,
            check_interval=check_interval,
            expires_at=expires_at,
            max_triggers=max_triggers
        )
        
        self.monitors[monitor_id] = monitor
        logger.info(f"📊 Created monitor {monitor_id}: {condition.to_human_readable()}")
        
        return monitor
    
    def get_monitor(self, monitor_id: str) -> Optional[PriceMonitor]:
        """Get monitor by ID"""
        return self.monitors.get(monitor_id)
    
    def get_active_monitors(self) -> List[PriceMonitor]:
        """Get all active monitors"""
        return [m for m in self.monitors.values() if m.is_active()]
    
    def cancel_monitor(self, monitor_id: str) -> bool:
        """Cancel a monitor"""
        monitor = self.monitors.get(monitor_id)
        if monitor:
            monitor.status = MonitorStatus.CANCELLED
            logger.info(f"❌ Cancelled monitor {monitor_id}")
            return True
        return False
    
    def pause_monitor(self, monitor_id: str) -> bool:
        """Pause a monitor"""
        monitor = self.monitors.get(monitor_id)
        if monitor:
            monitor.status = MonitorStatus.PAUSED
            logger.info(f"⏸️ Paused monitor {monitor_id}")
            return True
        return False
    
    def resume_monitor(self, monitor_id: str) -> bool:
        """Resume a paused monitor"""
        monitor = self.monitors.get(monitor_id)
        if monitor and monitor.status == MonitorStatus.PAUSED:
            monitor.status = MonitorStatus.ACTIVE
            logger.info(f"▶️ Resumed monitor {monitor_id}")
            return True
        return False
    
    async def check_monitor(self, monitor: PriceMonitor, current_price: float):
        """Check a single monitor"""
        try:
            await monitor.check(current_price)
        except Exception as e:
            logger.error(f"Error checking monitor {monitor.id}: {e}")
    
    async def check_all_monitors(self, price_feed: Dict[str, float]):
        """Check all active monitors against price feed"""
        active_monitors = self.get_active_monitors()
        
        if not active_monitors:
            return
        
        logger.info(f"🔍 Checking {len(active_monitors)} active monitors...")
        
        tasks = []
        for monitor in active_monitors:
            # Get current price for this monitor's asset
            asset_id = monitor.condition.asset_id
            collection = monitor.condition.collection
            
            current_price = None
            if asset_id and asset_id in price_feed:
                current_price = price_feed[asset_id]
            elif collection and collection in price_feed:
                current_price = price_feed[collection]
            
            if current_price is not None:
                # Set baseline if not set
                if monitor.baseline_value is None:
                    monitor.baseline_value = current_price
                    logger.info(f"Set baseline for {monitor.id}: ${current_price:,.2f}")
                
                tasks.append(self.check_monitor(monitor, current_price))
        
        await asyncio.gather(*tasks)
    
    async def start_monitoring(self, price_fetcher: Callable):
        """Start continuous monitoring"""
        self.running = True
        logger.info("🚀 Starting monitoring service...")
        
        while self.running:
            try:
                # Fetch current prices
                prices = await price_fetcher()
                
                # Check all monitors
                await self.check_all_monitors(prices)
                
                # Wait before next check
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.running = False
        logger.info("🛑 Stopping monitoring service...")


# Singleton instance
monitoring_service = MonitoringService()


# Helper functions for common use cases
def create_price_alert(
    asset_id: str,
    condition_type: str,
    value: float,
    name: Optional[str] = None,
    duration_hours: int = 24
) -> PriceMonitor:
    """Create a simple price alert"""
    condition_map = {
        "below": ConditionType.PRICE_BELOW,
        "above": ConditionType.PRICE_ABOVE,
        "drop": ConditionType.PRICE_DROP_PERCENT,
        "rise": ConditionType.PRICE_RISE_PERCENT,
    }
    
    condition = MonitorCondition(
        type=condition_map.get(condition_type, ConditionType.PRICE_BELOW),
        value=value,
        asset_id=asset_id
    )
    
    action = MonitorAction(type="alert")
    
    monitor_name = name or f"Alert: {asset_id} {condition_type} {value}"
    
    return monitoring_service.create_monitor(
        name=monitor_name,
        condition=condition,
        action=action,
        duration_hours=duration_hours
    )


def create_auto_buy(
    asset_id: str,
    trigger_price: float,
    duration_hours: int = 24
) -> PriceMonitor:
    """Create an automatic buy order when price drops"""
    condition = MonitorCondition(
        type=ConditionType.PRICE_BELOW,
        value=trigger_price,
        asset_id=asset_id
    )
    
    action = MonitorAction(
        type="buy",
        params={"asset_id": asset_id, "max_price": trigger_price}
    )
    
    return monitoring_service.create_monitor(
        name=f"Auto-buy {asset_id} at ${trigger_price}",
        condition=condition,
        action=action,
        duration_hours=duration_hours,
        max_triggers=1  # Only buy once
    )


# Demo function
async def demo_monitoring():
    """Demo the monitoring service"""
    print("🔍 Monitoring Service Demo\n")
    
    # Create some monitors
    print("Creating monitors...")
    
    # Alert when BAYC drops below $10,000
    monitor1 = create_price_alert(
        asset_id="BAYC",
        condition_type="below",
        value=10000.0,
        name="BAYC Price Alert"
    )
    print(f"✅ Created: {monitor1.name} ({monitor1.id})")
    
    # Auto-buy when Gold drops below $600
    monitor2 = create_auto_buy(
        asset_id="rwa_gold_001",
        trigger_price=600.0
    )
    print(f"✅ Created: {monitor2.name} ({monitor2.id})")
    
    # Alert when CRO rises 20%
    monitor3 = monitoring_service.create_monitor(
        name="CRO Price Surge Alert",
        condition=MonitorCondition(
            type=ConditionType.PRICE_RISE_PERCENT,
            value=20.0,
            asset_id="CRO"
        ),
        action=MonitorAction(type="alert"),
        duration_hours=24
    )
    print(f"✅ Created: {monitor3.name} ({monitor3.id})")
    
    print(f"\nActive monitors: {len(monitoring_service.get_active_monitors())}")
    
    # Simulate price feed
    print("\nSimulating price checks...")
    
    async def mock_price_fetcher():
        return {
            "BAYC": 11000.0,
            "rwa_gold_001": 650.0,
            "CRO": 0.15
        }
    
    # Check with initial prices
    prices = await mock_price_fetcher()
    await monitoring_service.check_all_monitors(prices)
    
    # Simulate price drop for BAYC
    print("\n📉 BAYC price drops to $9,500...")
    prices["BAYC"] = 9500.0
    await monitoring_service.check_all_monitors(prices)
    
    # Simulate gold price drop
    print("\n📉 Gold price drops to $590...")
    prices["rwa_gold_001"] = 590.0
    await monitoring_service.check_all_monitors(prices)
    
    print(f"\nFinal status:")
    for monitor in monitoring_service.monitors.values():
        print(f"  {monitor.name}: {monitor.status.value} (triggers: {monitor.trigger_count})")


# ============================================================================
# x402 MICRO-PAYMENT INTEGRATION
# ============================================================================

_global_monitoring_service: Optional['MicroPaymentMonitoringService'] = None


class MicroPaymentMonitoringService:
    """Enhanced monitoring service with x402 micro-payment integration"""
    
    def __init__(self, micro_payment_service):
        self.micro_payment_service = micro_payment_service
        self.tasks: Dict[str, Any] = {}
        self.running = False
        self._task_lock = asyncio.Lock()
        logger.info("✅ MicroPaymentMonitoringService initialized")
    
    async def create_monitoring_task(
        self,
        user_address: str,
        intent_id: str,
        monitor_type: str,
        config: Dict[str, Any],
        check_interval: int = 300
    ):
        """Create a new monitoring task"""
        task_id = f"{user_address[:8]}_{monitor_type}_{int(time.time())}"
        
        async with self._task_lock:
            self.tasks[task_id] = {
                "task_id": task_id,
                "user_address": user_address,
                "intent_id": intent_id,
                "monitor_type": monitor_type,
                "config": config,
                "check_interval": check_interval,
                "status": "active",
                "created_at": datetime.now(),
                "last_check": None,
                "last_payment": None,
                "check_count": 0,
                "payment_count": 0,
                "alerts_sent": []
            }
        
        logger.info(f"✅ Task created: {task_id}")
        return self.tasks[task_id]
    
    def get_task(self, task_id: str):
        """Get a monitoring task"""
        return self.tasks.get(task_id)
    
    def get_user_tasks(self, user_address: str):
        """Get all tasks for a user"""
        return [
            task for task in self.tasks.values()
            if task["user_address"].lower() == user_address.lower()
        ]
    
    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a monitoring task"""
        if task_id not in self.tasks:
            return False
        
        task = self.tasks[task_id]
        task["status"] = "cancelled"
        
        # Cancel on-chain intent
        try:
            await self.micro_payment_service.cancel_micro_intent(task["intent_id"])
            logger.info(f"✅ Task cancelled: {task_id}")
        except Exception as e:
            logger.error(f"❌ Failed to cancel on-chain intent: {e}")
        
        del self.tasks[task_id]
        return True


def get_monitoring_service():
    """Get the global monitoring service instance"""
    return _global_monitoring_service


async def init_monitoring_service(micro_payment_service):
    """Initialize the global monitoring service"""
    global _global_monitoring_service
    _global_monitoring_service = MicroPaymentMonitoringService(micro_payment_service)
    logger.info("✅ Global monitoring service initialized")
    return _global_monitoring_service


if __name__ == "__main__":
    asyncio.run(demo_monitoring())
