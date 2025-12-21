"""
WebSocket Manager for Real-Time Notifications
Handles WebSocket connections and broadcasts alerts to connected clients
"""

from typing import Dict, Set, Optional
from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger
import json
import asyncio


class WebSocketManager:
    """Manages WebSocket connections for real-time notifications"""
    
    def __init__(self):
        # Map of wallet address -> set of websocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()
        logger.info("WebSocketManager initialized")
    
    async def connect(self, websocket: WebSocket, wallet_address: str):
        """
        Connect a WebSocket for a specific wallet address
        
        Args:
            websocket: WebSocket connection
            wallet_address: User's wallet address
        """
        await websocket.accept()
        
        async with self._lock:
            if wallet_address not in self.active_connections:
                self.active_connections[wallet_address] = set()
            self.active_connections[wallet_address].add(websocket)
        
        logger.info(f"🔌 WebSocket connected for {wallet_address} ({len(self.active_connections[wallet_address])} active)")
    
    def disconnect(self, websocket: WebSocket, wallet_address: str):
        """
        Disconnect a WebSocket
        
        Args:
            websocket: WebSocket connection
            wallet_address: User's wallet address
        """
        if wallet_address in self.active_connections:
            self.active_connections[wallet_address].discard(websocket)
            
            # Clean up empty sets
            if not self.active_connections[wallet_address]:
                del self.active_connections[wallet_address]
            
            logger.info(f"🔌 WebSocket disconnected for {wallet_address}")
    
    async def send_personal_message(
        self, 
        wallet_address: str, 
        message: dict
    ):
        """
        Send a message to all connections for a specific wallet
        
        Args:
            wallet_address: Target wallet address
            message: Message dict to send
        """
        if wallet_address not in self.active_connections:
            logger.debug(f"No active connections for {wallet_address}")
            return
        
        # Get connections to send to
        connections = list(self.active_connections[wallet_address])
        
        # Send to all connections
        disconnected = []
        for connection in connections:
            try:
                await connection.send_json(message)
                logger.debug(f"📤 Sent message to {wallet_address}: {message.get('type')}")
            except Exception as e:
                logger.error(f"Failed to send message: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected
        async with self._lock:
            for connection in disconnected:
                self.disconnect(connection, wallet_address)
    
    async def broadcast(self, message: dict):
        """
        Broadcast a message to all connected clients
        
        Args:
            message: Message dict to broadcast
        """
        if not self.active_connections:
            return
        
        # Flatten all connections
        all_connections = []
        for connections in self.active_connections.values():
            all_connections.extend(connections)
        
        # Send to all
        disconnected = []
        for connection in all_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to broadcast: {e}")
                disconnected.append(connection)
        
        logger.info(f"📡 Broadcast to {len(all_connections)} connections")
    
    async def notify_price_alert(
        self,
        wallet_address: str,
        task_id: str,
        symbol: str,
        current_price: float,
        condition: str,
        threshold: float
    ):
        """
        Send price alert notification
        
        Args:
            wallet_address: User's wallet address
            task_id: Monitoring task ID
            symbol: Asset symbol
            current_price: Current price
            condition: Condition type (above/below)
            threshold: Threshold price
        """
        message = {
            "type": "price_alert",
            "data": {
                "task_id": task_id,
                "symbol": symbol,
                "current_price": current_price,
                "condition": condition,
                "threshold": threshold,
                "message": f"🚨 {symbol} is {condition} ${threshold:.4f}! Current: ${current_price:.4f}",
                "timestamp": asyncio.get_event_loop().time()
            }
        }
        await self.send_personal_message(wallet_address, message)
    
    async def notify_task_status(
        self,
        wallet_address: str,
        task_id: str,
        status: str,
        message: str
    ):
        """
        Send task status notification
        
        Args:
            wallet_address: User's wallet address
            task_id: Task ID
            status: Status (started, completed, cancelled, error)
            message: Status message
        """
        notification = {
            "type": "task_status",
            "data": {
                "task_id": task_id,
                "status": status,
                "message": message,
                "timestamp": asyncio.get_event_loop().time()
            }
        }
        await self.send_personal_message(wallet_address, notification)
    
    async def notify_payment_status(
        self,
        wallet_address: str,
        intent_id: str,
        status: str,
        details: dict
    ):
        """
        Send payment status notification
        
        Args:
            wallet_address: User's wallet address
            intent_id: Payment intent ID
            status: Payment status
            details: Additional details
        """
        notification = {
            "type": "payment_status",
            "data": {
                "intent_id": intent_id,
                "status": status,
                "details": details,
                "timestamp": asyncio.get_event_loop().time()
            }
        }
        await self.send_personal_message(wallet_address, notification)
    
    def get_connection_count(self, wallet_address: Optional[str] = None) -> int:
        """Get number of active connections"""
        if wallet_address:
            return len(self.active_connections.get(wallet_address, set()))
        return sum(len(conns) for conns in self.active_connections.values())


# Global instance
_websocket_manager: Optional[WebSocketManager] = None


def get_websocket_manager() -> WebSocketManager:
    """Get or create the global WebSocket manager"""
    global _websocket_manager
    if _websocket_manager is None:
        _websocket_manager = WebSocketManager()
    return _websocket_manager


def init_websocket_manager() -> WebSocketManager:
    """Initialize the WebSocket manager (for startup)"""
    return get_websocket_manager()
