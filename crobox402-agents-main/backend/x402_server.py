"""
x402 Payment Server for Crobox402
HTTP 402 Payment Required implementation for Cronos EVM
Integrates with payment_intent_agent for autonomous settlements
"""

import os
import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Request, Header, status, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from loguru import logger
import hashlib
import time

# Add parent directory to path to enable imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "agents"))
sys.path.insert(0, str(project_root / "backend"))

from agents.payment_intent_agent import PaymentIntentAgent, PaymentIntent
from backend.cronos_verifier import CronosPaymentVerifier
from backend.session_manager import session_manager

# Import conversational agent and workflow manager at startup
try:
    from agents.conversational_agent import handle_user_query
    from agents.agentic_workflow_manager import AgenticWorkflowManager
    from backend.monitoring_service import create_price_alert, monitoring_service
    IMPORTS_SUCCESSFUL = True
    logger.info("✅ All agent modules imported successfully")
except ImportError as e:
    IMPORTS_SUCCESSFUL = False
    logger.error(f"❌ Import error: {e}")
    logger.warning("Some features may not work correctly")

# Configure logger
logger.add("logs/x402_server.log", rotation="500 MB", retention="10 days")

# Initialize FastAPI app
app = FastAPI(
    title="Crobox402 x402 Payment Server",
    description="HTTP 402 Payment Required server for autonomous AI agent settlements on Cronos EVM",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
CRONOS_TESTNET_CONFIG = {
    "network": "cronos-testnet",
    "chain_id": 338,
    "rpc_url": "https://evm-t3.cronos.org",
    "explorer": "https://explorer.cronos.org/testnet",
    "currency": "TCRO",
    "usdc_address": "0x...",  # To be deployed in Step 4
}

# Environment variables
WALLET_ADDRESS = os.getenv("X402_WALLET_ADDRESS", "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb")
NETWORK = os.getenv("X402_NETWORK", "cronos-testnet")
FACILITATOR_URL = os.getenv("X402_FACILITATOR_URL", "https://x402.org/facilitator")

# Initialize payment intent agent
payment_agent = PaymentIntentAgent(payment_address=WALLET_ADDRESS)

# Initialize Cronos payment verifier for on-chain verification
payment_verifier = CronosPaymentVerifier(
    rpc_url=CRONOS_TESTNET_CONFIG["rpc_url"],
    chain_id=CRONOS_TESTNET_CONFIG["chain_id"],
    min_confirmations=int(os.getenv("MIN_CONFIRMATIONS", "3")),
    payment_gateway_address=os.getenv("PAYMENT_GATEWAY_ADDRESS"),
    batch_processor_address=os.getenv("BATCH_PROCESSOR_ADDRESS")
)

# In-memory storage for payment records (use database in production)
payment_records: Dict[str, Dict[str, Any]] = {}
active_intents: Dict[str, PaymentIntent] = {}

# Security scheme for JWT bearer tokens
security = HTTPBearer()


# Authentication dependency
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """
    Dependency to extract and verify JWT token from Authorization header
    Returns wallet address if valid, raises HTTPException if invalid
    """
    token = credentials.credentials
    session = session_manager.verify_token(token)
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )
    
    return session["address"]


# Optional authentication (returns None if not authenticated)
async def get_current_user_optional(request: Request) -> Optional[str]:
    """
    Optional authentication - returns wallet address if valid token provided,
    None otherwise. Does not raise exception.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header.split(" ")[1]
    session = session_manager.verify_token(token)
    
    return session["address"] if session else None


# Pydantic models
class PurchaseRequest(BaseModel):
    """Request model for creating a purchase"""
    asset_id: str
    asset_name: str
    price: float
    chain: str = "CRONOS"
    buyer_address: Optional[str] = None


class BatchPurchaseRequest(BaseModel):
    """Request model for batch purchases"""
    assets: list[dict]  # List of {asset_id, asset_name, price}
    buyer_address: Optional[str] = None


class PaymentProof(BaseModel):
    """Payment proof submitted by buyer"""
    payment_id: str
    tx_hash: str
    from_address: str
    amount: float
    timestamp: Optional[int] = None


class SessionCreateRequest(BaseModel):
    """Request model for creating a session"""
    address: str
    message: str
    signature: str


class SessionResponse(BaseModel):
    """Response model for session operations"""
    address: str
    token: str
    expires_at: str


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint (no payment required)"""
    return {
        "status": "healthy",
        "service": "Crobox402 x402 Payment Server",
        "network": CRONOS_TESTNET_CONFIG["network"],
        "chain_id": CRONOS_TESTNET_CONFIG["chain_id"],
        "wallet": WALLET_ADDRESS[:6] + "..." + WALLET_ADDRESS[-4:],
        "timestamp": datetime.now().isoformat()
    }


@app.get("/config")
async def get_config():
    """Get Cronos testnet configuration"""
    return {
        "network": CRONOS_TESTNET_CONFIG,
        "payment_wallet": WALLET_ADDRESS,
        "facilitator": FACILITATOR_URL,
        "supported_currencies": ["TCRO", "USDC"],
        "gas_token": "TCRO"
    }


# ============================================================================
# SESSION MANAGEMENT ENDPOINTS (Step 2)
# ============================================================================

@app.post("/api/session", response_model=SessionResponse)
async def create_session(request: SessionCreateRequest):
    """
    Create a new authenticated session with wallet signature verification
    
    Process:
    1. Verify the EIP-191 signature matches the provided address
    2. Generate a JWT session token (24h expiry)
    3. Return session data for frontend storage
    
    No gas fees - signature verification happens off-chain
    """
    try:
        # Create session with signature verification
        session = session_manager.create_session(
            address=request.address,
            message=request.message,
            signature=request.signature
        )
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature - could not verify wallet ownership"
            )
        
        logger.info(f"✅ Session created for wallet: {request.address}")
        
        return SessionResponse(
            address=session["address"],
            token=session["token"],
            expires_at=session["expires_at"]
        )
        
    except Exception as e:
        logger.error(f"Session creation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Session creation failed: {str(e)}"
        )


@app.get("/api/session/verify")
async def verify_session(address: str = Depends(get_current_user)):
    """
    Verify the current session is valid
    
    Requires: Authorization header with Bearer token
    Returns: Wallet address and session status
    """
    return {
        "valid": True,
        "address": address,
        "message": "Session is valid",
        "timestamp": datetime.now().isoformat()
    }


@app.delete("/api/session")
async def revoke_session(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Revoke/logout the current session
    
    Requires: Authorization header with Bearer token
    """
    token = credentials.credentials
    revoked = session_manager.revoke_session(token)
    
    if revoked:
        return {
            "success": True,
            "message": "Session revoked successfully"
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )


@app.get("/api/session/stats")
async def get_session_stats():
    """Get session statistics (for monitoring)"""
    return {
        "active_sessions": session_manager.get_active_sessions_count(),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/payment/create")
async def create_payment_request(purchase: PurchaseRequest):
    """
    Create a new payment intent for an asset purchase
    Returns HTTP 402 Payment Required with payment instructions
    """
    logger.info(f"Creating payment intent for {purchase.asset_name} at ${purchase.price}")
    
    # Create payment intent using our agent
    intent = payment_agent.create_intent(
        asset_id=purchase.asset_id,
        asset_name=purchase.asset_name,
        amount=purchase.price,
        chain=purchase.chain
    )
    
    # Store active intent
    active_intents[intent.payment_id] = intent
    
    # Prepare x402 payload
    x402_payload = payment_agent.prepare_x402_payload(intent)
    
    # Return 402 Payment Required
    logger.info(f"Payment intent created: {intent.payment_id}")
    
    return JSONResponse(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        content={
            "error": "Payment Required",
            "payment_id": intent.payment_id,
            "asset": {
                "id": purchase.asset_id,
                "name": purchase.asset_name,
                "price": purchase.price,
                "chain": purchase.chain
            },
            "payment_details": {
                "amount": intent.amount,
                "pay_to": intent.recipient_address,
                "network": CRONOS_TESTNET_CONFIG["network"],
                "chain_id": CRONOS_TESTNET_CONFIG["chain_id"],
                "currency": CRONOS_TESTNET_CONFIG["currency"],
                "expires_at": intent.expiration_time,
                "expires_in_seconds": intent.expiration_time - int(time.time())
            },
            "x402": x402_payload,
            "verification_url": f"/payment/verify/{intent.payment_id}",
            "instructions": [
                f"1. Send {intent.amount} TCRO to {intent.recipient_address}",
                f"2. On Cronos Testnet (Chain ID: {CRONOS_TESTNET_CONFIG['chain_id']})",
                f"3. Submit transaction hash to /payment/verify/{intent.payment_id}",
                f"4. Payment will be verified on-chain automatically"
            ],
            "facilitator": FACILITATOR_URL
        },
        headers={
            "X-Payment-Required": "true",
            "X-Payment-ID": intent.payment_id,
            "X-Payment-Network": CRONOS_TESTNET_CONFIG["network"],
            "X-Payment-Address": intent.recipient_address,
            "X-Payment-Amount": str(intent.amount),
            "X-Payment-Expiry": str(intent.expiration_time),
            "WWW-Authenticate": f'x402 network="{CRONOS_TESTNET_CONFIG["network"]}" address="{intent.recipient_address}" amount="{intent.amount}"'
        }
    )


@app.post("/payment/batch")
async def create_batch_payment(batch: BatchPurchaseRequest):
    """
    Create a batch payment intent for multiple assets
    Gas-optimized for multiple purchases
    """
    logger.info(f"Creating batch payment intent for {len(batch.assets)} assets")
    
    # Create batch intent
    intent = payment_agent.create_batch_intent(
        assets=batch.assets
    )
    
    # Store active intent
    active_intents[intent.payment_id] = intent
    
    # Prepare x402 payload
    x402_payload = payment_agent.prepare_x402_payload(intent)
    
    logger.info(f"Batch payment intent created: {intent.payment_id}")
    
    return JSONResponse(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        content={
            "error": "Batch Payment Required",
            "payment_id": intent.payment_id,
            "batch_size": len(batch.assets),
            "total_amount": intent.amount,
            "assets": batch.assets,
            "payment_details": {
                "amount": intent.amount,
                "pay_to": intent.recipient_address,
                "network": CRONOS_TESTNET_CONFIG["network"],
                "chain_id": CRONOS_TESTNET_CONFIG["chain_id"],
                "currency": CRONOS_TESTNET_CONFIG["currency"],
                "expires_at": intent.expiration_time,
                "gas_savings": "~70% vs individual transactions"
            },
            "x402": x402_payload,
            "verification_url": f"/payment/verify/{intent.payment_id}",
            "facilitator": FACILITATOR_URL
        },
        headers={
            "X-Payment-Required": "true",
            "X-Payment-ID": intent.payment_id,
            "X-Payment-Batch-Size": str(len(batch.assets)),
            "X-Payment-Network": CRONOS_TESTNET_CONFIG["network"],
            "X-Payment-Address": intent.recipient_address,
            "X-Payment-Amount": str(intent.amount)
        }
    )


@app.post("/payment/verify/{payment_id}")
async def verify_payment(payment_id: str, proof: PaymentProof):
    """
    Verify payment on Cronos blockchain
    This endpoint executes only after on-chain verification
    """
    logger.info(f"Verifying payment for ID: {payment_id}")
    
    # Check if payment intent exists
    if payment_id not in active_intents:
        raise HTTPException(
            status_code=404,
            detail=f"Payment intent {payment_id} not found or expired"
        )
    
    intent = active_intents[payment_id]
    
    # Check if payment intent hasn't expired
    if int(time.time()) > intent.expiration_time:
        logger.warning(f"Payment intent {payment_id} has expired")
        raise HTTPException(
            status_code=410,
            detail="Payment intent has expired"
        )
    
    # REAL ON-CHAIN VERIFICATION using Cronos blockchain
    logger.info(f"🔍 Verifying payment on-chain for {payment_id}")
    logger.info(f"   TX Hash: {proof.tx_hash}")
    logger.info(f"   Expected recipient: {WALLET_ADDRESS}")
    logger.info(f"   Expected amount: {intent.amount} CRO")
    
    # Verify transaction on Cronos blockchain
    verification_result = payment_verifier.verify_transaction(
        tx_hash=proof.tx_hash,
        expected_recipient=WALLET_ADDRESS,
        expected_amount=intent.amount,
        expected_sender=intent.buyer_address if hasattr(intent, 'buyer_address') else None,
        tolerance=0.01  # 1% tolerance for gas variations
    )
    
    if verification_result.get("verified"):
        # Payment verified on-chain!
        logger.success(f"✅ Payment {payment_id} VERIFIED on Cronos blockchain")
        
        payment_record = {
            "payment_id": payment_id,
            "status": "verified",
            "intent": intent.__dict__,
            "proof": proof.dict(),
            "verified_at": datetime.now().isoformat(),
            "tx_hash": proof.tx_hash,
            "explorer_url": f"{CRONOS_TESTNET_CONFIG['explorer']}/tx/{proof.tx_hash}",
            "network": CRONOS_TESTNET_CONFIG["network"],
            "verified_on_chain": True,  # ✅ Real on-chain verification
            "verification_details": {
                "confirmations": verification_result.get("confirmations", 0),
                "block_number": verification_result.get("block_number"),
                "amount_verified": verification_result.get("amount_verified"),
                "recipient_verified": verification_result.get("recipient_verified"),
                "sender": verification_result.get("sender"),
                "gas_used": verification_result.get("gas_used")
            }
        }
        
        payment_records[payment_id] = payment_record
        
        # Remove from active intents
        del active_intents[payment_id]
        
        logger.info(f"✅ Payment {payment_id} completed successfully")
        logger.info(f"   Confirmations: {verification_result.get('confirmations', 0)}")
        logger.info(f"   Block: {verification_result.get('block_number')}")
        
        return {
            "status": "paid",
            "payment_id": payment_id,
            "tx_hash": proof.tx_hash,
            "amount": intent.amount,
            "asset": intent.metadata.get("asset_name", "Unknown"),
            "verified": True,
            "on_chain_verified": True,
            "confirmations": verification_result.get("confirmations", 0),
            "block_number": verification_result.get("block_number"),
            "message": "Payment successfully verified on Cronos blockchain",
            "explorer_url": payment_record["explorer_url"],
            "timestamp": payment_record["verified_at"]
        }
    else:
        # Verification failed
        error = verification_result.get("error", "Unknown verification error")
        logger.error(f"❌ Payment verification failed for {payment_id}: {error}")
        
        raise HTTPException(
            status_code=400,
            detail=f"Payment verification failed: {error}. Please ensure you sent the correct amount to the correct address."
        )


@app.get("/payment/status/{payment_id}")
async def check_payment_status(payment_id: str):
    """Check the status of a payment (no payment required)"""
    
    # Check if payment is completed
    if payment_id in payment_records:
        return {
            "status": "completed",
            "payment": payment_records[payment_id]
        }
    
    # Check if payment is pending
    if payment_id in active_intents:
        intent = active_intents[payment_id]
        time_remaining = intent.expiration_time - int(time.time())
        
        return {
            "status": "pending",
            "payment_id": payment_id,
            "amount": intent.amount,
            "recipient": intent.recipient_address,
            "expires_in": time_remaining,
            "expired": time_remaining <= 0
        }
    
    # Payment not found
    return {
        "status": "not_found",
        "payment_id": payment_id,
        "message": "Payment intent not found"
    }


@app.get("/payments/active")
async def list_active_payments():
    """List all active payment intents"""
    return {
        "count": len(active_intents),
        "intents": [
            {
                "payment_id": intent.payment_id,
                "amount": intent.amount,
                "asset": intent.metadata.get("asset_name", "Unknown"),
                "expires_at": intent.expiration_time,
                "expires_in": intent.expiration_time - int(time.time())
            }
            for intent in active_intents.values()
        ]
    }


@app.get("/payments/completed")
async def list_completed_payments():
    """List all completed payment records"""
    return {
        "count": len(payment_records),
        "payments": list(payment_records.values())
    }


@app.delete("/payments/cleanup")
async def cleanup_expired_payments():
    """Remove expired payment intents"""
    current_time = int(time.time())
    expired = []
    
    for payment_id, intent in list(active_intents.items()):
        if current_time > intent.expiration_time:
            expired.append(payment_id)
            del active_intents[payment_id]
    
    logger.info(f"Cleaned up {len(expired)} expired payment intents")
    
    return {
        "message": f"Removed {len(expired)} expired intents",
        "expired_ids": expired,
        "remaining_active": len(active_intents)
    }


# ========== Conversational Interface & Monitoring ==========

class ChatRequest(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = None


class MonitorRequest(BaseModel):
    asset_id: str
    condition: str  # "price < 50", "price drops 10%", etc.
    duration_hours: Optional[int] = 24


class WorkflowRequest(BaseModel):
    asset_id: str
    workflow_type: Optional[str] = "purchase"  # "purchase", "limit_order", "stop_loss"
    params: Optional[Dict[str, Any]] = None


@app.post("/chat")
async def chat_endpoint(
    request: ChatRequest,
    user_address: Optional[str] = Depends(get_current_user_optional)
):
    """
    Conversational interface - accepts natural language queries
    Returns structured responses with assets, monitors, etc.
    
    Authentication: Optional - Some features require wallet connection
    """
    try:
        if not IMPORTS_SUCCESSFUL:
            raise HTTPException(status_code=500, detail="Agent modules not loaded. Please restart server.")
        
        # Add user context if authenticated
        context = request.context or {}
        if user_address:
            context["authenticated"] = True
            context["wallet_address"] = user_address
            logger.info(f"Chat request from authenticated user: {user_address}")
        else:
            context["authenticated"] = False
            logger.info("Chat request from unauthenticated user")
        
        # Process message using pre-imported function
        response = await handle_user_query(
            message=request.message,
            context=context
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/monitor/create")
async def create_monitor(
    request: MonitorRequest,
    user_address: str = Depends(get_current_user)
):
    """
    Create a price monitor/alert
    
    Authentication: Required - Premium feature for wallet-connected users
    """
    try:
        if not IMPORTS_SUCCESSFUL:
            raise HTTPException(status_code=500, detail="Monitoring service not loaded")
        
        logger.info(f"Creating monitor for user: {user_address}")
        
        # Parse condition
        condition_type = "below"  # default
        value = 0.0
        
        if "<" in request.condition or "below" in request.condition.lower():
            condition_type = "below"
            # Extract number
            import re
            match = re.search(r'(\d+(?:\.\d+)?)', request.condition)
            if match:
                value = float(match.group(1))
        elif ">" in request.condition or "above" in request.condition.lower():
            condition_type = "above"
            import re
            match = re.search(r'(\d+(?:\.\d+)?)', request.condition)
            if match:
                value = float(match.group(1))
        elif "%" in request.condition:
            if "drop" in request.condition.lower():
                condition_type = "drop"
            elif "rise" in request.condition.lower():
                condition_type = "rise"
            import re
            match = re.search(r'(\d+)%', request.condition)
            if match:
                value = float(match.group(1))
        
        # Create monitor
        monitor = create_price_alert(
            asset_id=request.asset_id,
            condition_type=condition_type,
            value=value,
            duration_hours=request.duration_hours or 24
        )
        
        return {
            "status": "success",
            "monitor": monitor.to_dict(),
            "message": f"Monitor created: {monitor.name}"
        }
        
    except Exception as e:
        logger.error(f"Monitor creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/monitor/list")
async def list_monitors():
    """List all active monitors"""
    try:
        from backend.monitoring_service import monitoring_service
        
        active = monitoring_service.get_active_monitors()
        
        return {
            "count": len(active),
            "monitors": [m.to_dict() for m in active]
        }
        
    except Exception as e:
        logger.error(f"List monitors error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/monitor/{monitor_id}")
async def cancel_monitor(monitor_id: str):
    """Cancel a monitor"""
    try:
        from backend.monitoring_service import monitoring_service
        
        success = monitoring_service.cancel_monitor(monitor_id)
        
        if success:
            return {"status": "success", "message": f"Monitor {monitor_id} cancelled"}
        else:
            raise HTTPException(status_code=404, detail="Monitor not found")
            
    except Exception as e:
        logger.error(f"Cancel monitor error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/workflow/purchase")
async def execute_purchase_workflow(request: WorkflowRequest):
    """Execute a purchase workflow"""
    try:
        if not IMPORTS_SUCCESSFUL:
            raise HTTPException(status_code=500, detail="Workflow manager not loaded")
        
        manager = AgenticWorkflowManager()
        
        # Create simple purchase workflow
        # In real implementation, fetch asset details first
        assets = [{
            "asset_id": request.asset_id,
            "asset_name": f"Asset {request.asset_id}",
            "price": request.params.get("price", 100) if request.params else 100
        }]
        
        workflow = await manager.create_batch_purchase_workflow(
            assets=assets,
            buyer_address=request.params.get("buyer_address", WALLET_ADDRESS) if request.params else WALLET_ADDRESS,
            max_total_amount=request.params.get("max_amount", 10000) if request.params else 10000,
            risk_threshold=0.7
        )
        
        result = await manager.execute_workflow(workflow)
        
        return {
            "status": "success" if result["status"] == "completed" else "failed",
            "workflow_id": workflow.workflow_id,
            "result": result,
            "message": "Purchase workflow completed" if result["status"] == "completed" else "Purchase workflow failed"
        }
        
    except Exception as e:
        logger.error(f"Purchase workflow error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/workflow/limit-order")
async def execute_limit_order_workflow(request: WorkflowRequest):
    """Execute a limit order workflow"""
    try:
        from agents.agentic_workflow_manager import AgenticWorkflowManager
        
        if not request.params:
            raise HTTPException(status_code=400, detail="Params required: target_price, quantity")
        
        manager = AgenticWorkflowManager()
        
        workflow = await manager.create_limit_order_workflow(
            asset_id=request.asset_id,
            target_price=request.params.get("target_price", 0),
            quantity=request.params.get("quantity", 1),
            order_type=request.params.get("order_type", "buy"),
            expires_hours=request.params.get("expires_hours", 24)
        )
        
        # Start workflow in background (in real implementation)
        result = await manager.execute_workflow(workflow)
        
        return {
            "status": "success",
            "workflow_id": workflow.workflow_id,
            "message": "Limit order created and monitoring started"
        }
        
    except Exception as e:
        logger.error(f"Limit order error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/workflow/stop-loss")
async def execute_stop_loss_workflow(request: WorkflowRequest):
    """Execute a stop-loss workflow"""
    try:
        from agents.agentic_workflow_manager import AgenticWorkflowManager
        
        if not request.params:
            raise HTTPException(status_code=400, detail="Params required: stop_price, quantity")
        
        manager = AgenticWorkflowManager()
        
        workflow = await manager.create_stop_loss_workflow(
            asset_id=request.asset_id,
            stop_price=request.params.get("stop_price", 0),
            quantity=request.params.get("quantity", 1),
            trailing_percent=request.params.get("trailing_percent")
        )
        
        # Start workflow in background
        result = await manager.execute_workflow(workflow)
        
        return {
            "status": "success",
            "workflow_id": workflow.workflow_id,
            "message": "Stop-loss order created and monitoring started"
        }
        
    except Exception as e:
        logger.error(f"Stop-loss error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Custom exception handler for 402 responses
@app.exception_handler(402)
async def payment_required_handler(request: Request, exc: HTTPException):
    """Global handler for 402 Payment Required"""
    return JSONResponse(
        status_code=402,
        content={
            "error": "Payment Required",
            "message": "This resource requires payment via x402 protocol",
            "network": CRONOS_TESTNET_CONFIG["network"],
            "facilitator": FACILITATOR_URL
        },
        headers={
            "X-Payment-Required": "true",
            "X-Payment-Network": CRONOS_TESTNET_CONFIG["network"]
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    
    port = int(os.getenv("X402_PORT", 8402))
    
    logger.info("="*60)
    logger.info("Crobox402 x402 Payment Server")
    logger.info("="*60)
    logger.info(f"Network: {CRONOS_TESTNET_CONFIG['network']}")
    logger.info(f"Chain ID: {CRONOS_TESTNET_CONFIG['chain_id']}")
    logger.info(f"RPC: {CRONOS_TESTNET_CONFIG['rpc_url']}")
    logger.info(f"Wallet: {WALLET_ADDRESS}")
    logger.info(f"Port: {port}")
    logger.info(f"Facilitator: {FACILITATOR_URL}")
    logger.info("="*60)
    
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
