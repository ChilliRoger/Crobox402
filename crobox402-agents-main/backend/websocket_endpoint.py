"""
WebSocket Endpoint Addition for x402_server.py
Add this to x402_server.py after the monitoring endpoints
"""

# WebSocket imports (add to top of x402_server.py with other imports)
# from fastapi import WebSocket, WebSocketDisconnect
# from backend.websocket_manager import get_websocket_manager

# ==============================================================
# WEBSOCKET ENDPOINT - ADD THIS AFTER MONITORING ENDPOINTS
# ==============================================================

@app.websocket("/ws/{wallet_address}")
async def websocket_endpoint(websocket: WebSocket, wallet_address: str):
    """
    WebSocket endpoint for real-time notifications
    
    Clients connect with their wallet address to receive:
    - Price alerts when conditions are met
    - Task status updates (started, completed, cancelled)
    - Payment status notifications
    
    Connection URL: ws://localhost:8403/ws/{wallet_address}
    
    Message format:
    {
        "type": "price_alert" | "task_status" | "payment_status",
        "data": { ... }
    }
    """
    ws_manager = get_websocket_manager()
    
    try:
        # Accept connection
        await ws_manager.connect(websocket, wallet_address)
        
        # Send welcome message
        await websocket.send_json({
            "type": "connection",
            "data": {
                "status": "connected",
                "wallet": wallet_address,
                "message": "🔔 Connected to Crobox402 notifications"
            }
        })
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Receive ping/pong or commands from client
                data = await websocket.receive_text()
                
                # Echo back for now (can implement commands later)
                if data == "ping":
                    await websocket.send_json({"type": "pong"})
                    
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                break
    
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
    
    finally:
        # Clean up connection
        ws_manager.disconnect(websocket, wallet_address)
        logger.info(f"WebSocket closed for {wallet_address}")
