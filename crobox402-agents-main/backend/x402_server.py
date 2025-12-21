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
from fastapi import FastAPI, HTTPException, Request, Header, status, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from loguru import logger
import hashlib
import time
from dotenv import load_dotenv

# Load environment variables
project_root = Path(__file__).parent.parent
load_dotenv(project_root / ".env")

# Add parent directory to path to enable imports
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

# Constants
NATIVE_TOKEN_ADDRESS = "0x0000000000000000000000000000000000000000"  # Zero address represents native token (CRO)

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
        # Log incoming request
        logger.info(f"🔐 Session creation request:")
        logger.info(f"   Address: {request.address}")
        logger.info(f"   Message: {repr(request.message)}")
        logger.info(f"   Signature: {request.signature[:20]}...{request.signature[-10:]}")
        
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
        
    except HTTPException:
        # Re-raise HTTP exceptions without wrapping
        raise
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
@app.post("/api/chat")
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


@app.post("/api/purchase/create-intent")
async def create_purchase_intent(
    request: Dict[str, Any],
    user_address: str = Depends(get_current_user)
):
    """
    Create x402 purchase intent for NFT/RWA
    Returns intent data with EIP-712 signature data for MetaMask
    
    x402 Headers:
    - WWW-Authenticate: x402 payment-required
    - X-Payment-ID: <intent_id>
    - X-Payment-Amount: <total_cost_wei>
    - X-Payment-Currency: tCRO
    """
    try:
        if not IMPORTS_SUCCESSFUL:
            raise HTTPException(status_code=500, detail="Purchase service not loaded")
        
        # Import purchase service
        from agents.x402_purchase_service import get_purchase_service
        purchase_service = get_purchase_service()
        
        # Extract parameters
        asset_price = request.get("asset_price", 0)  # in tCRO
        asset_id = request.get("asset_id")
        nft_contract = request.get("nft_contract")
        collection_name = request.get("collection_name", "")
        token_id = request.get("token_id")
        
        if not asset_id or not nft_contract:
            raise HTTPException(status_code=400, detail="Missing required fields: asset_id, nft_contract")
        
        logger.info(f"Creating purchase intent for user: {user_address}, asset: {asset_id}")
        
        # Create intent
        intent_result = await purchase_service.create_purchase_intent(
            payer_address=user_address,
            asset_price=asset_price,
            asset_id=asset_id,
            nft_contract=nft_contract,
            collection_name=collection_name,
            token_id=token_id
        )
        
        if not intent_result["success"]:
            raise HTTPException(status_code=500, detail=intent_result["message"])
        
        tx_data = intent_result["tx_data"]
        intent_id = intent_result["intent_id"]
        
        # Build x402 response with custom headers
        response_data = {
            "success": True,
            "intent_id": intent_id,
            "tx_data": tx_data,
            "message": "Purchase intent created. Sign with MetaMask to proceed.",
            "x402": {
                "protocol": "x402",
                "version": "1.0",
                "payment_required": True,
                "intent_id": intent_id,
                "amount": str(tx_data["total_cost"]),
                "currency": "tCRO",
                "chain_id": tx_data["chain_id"]
            }
        }
        
        # Return with x402 headers
        return JSONResponse(
            content=response_data,
            status_code=402,  # HTTP 402 Payment Required
            headers={
                "WWW-Authenticate": f'x402 payment-required intent-id="{intent_id}"',
                "X-Payment-ID": intent_id,
                "X-Payment-Amount": str(tx_data["total_cost"]),
                "X-Payment-Currency": "tCRO",
                "X-Payment-Chain": str(tx_data["chain_id"]),
                "X-Payment-Contract": tx_data["contract_address"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Purchase intent error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/purchase/execute")
async def execute_purchase(
    request: Dict[str, Any],
    user_address: str = Depends(get_current_user)
):
    """
    Execute purchase after user signs with MetaMask
    Frontend sends signed transaction hash or confirmation
    
    Request body:
    {
        "intent_id": "0x...",
        "tx_hash": "0x...",  # Transaction hash from MetaMask
        "signature": "0x..."  # Optional EIP-712 signature
    }
    """
    try:
        from agents.x402_purchase_service import get_purchase_service
        purchase_service = get_purchase_service()
        
        intent_id = request.get("intent_id")
        tx_hash = request.get("tx_hash")
        
        if not intent_id or not tx_hash:
            raise HTTPException(status_code=400, detail="Missing intent_id or tx_hash")
        
        logger.info(f"Executing purchase for user: {user_address}, intent: {intent_id[:16]}..., tx: {tx_hash[:16]}...")
        
        # Wait for transaction confirmation
        w3 = purchase_service.w3
        try:
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if receipt["status"] != 1:
                raise HTTPException(status_code=400, detail="Transaction failed on-chain")
            
            # Check intent status
            intent_status = await purchase_service.get_purchase_intent_status(intent_id)
            
            return {
                "success": True,
                "intent_id": intent_id,
                "tx_hash": tx_hash,
                "status": intent_status.get("status", "Unknown"),
                "block_number": receipt["blockNumber"],
                "gas_used": receipt["gasUsed"],
                "message": "Purchase completed successfully!"
            }
            
        except Exception as tx_error:
            logger.error(f"Transaction error: {tx_error}")
            raise HTTPException(status_code=400, detail=f"Transaction error: {str(tx_error)}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Purchase execution error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/purchase/status/{intent_id}")
async def get_purchase_status(intent_id: str):
    """Get status of a purchase intent"""
    try:
        from agents.x402_purchase_service import get_purchase_service
        purchase_service = get_purchase_service()
        
        status = await purchase_service.get_purchase_intent_status(intent_id)
        
        return status
        
    except Exception as e:
        logger.error(f"Status check error: {e}")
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


# ============================================================================
# x402 MICRO-PAYMENT ENDPOINTS (Step 4)
# ============================================================================

class MonitoringRequest(BaseModel):
    """Request to start monitoring with micro-payments"""
    feature_type: str  # "price_monitoring", "nft_alert", "conditional_purchase"
    config: Dict[str, Any]  # Feature-specific configuration
    duration_hours: int = 24  # Duration in hours


class PaymentVerificationRequest(BaseModel):
    """Verify payment intent and start monitoring"""
    intent_id: str
    feature_type: str
    config: Dict[str, Any]


@app.post("/api/monitoring/request")
async def request_monitoring_with_payment(
    request: MonitoringRequest,
    user_address: str = Depends(get_current_user)
):
    """
    Request monitoring service - returns 402 Payment Required with x402 headers
    
    Step 1 of x402 flow: User requests feature, backend responds with payment details
    
    Requires: Wallet authentication
    Returns: HTTP 402 with x402 payment headers and instructions
    """
    try:
        from backend.x402_payment_flow import X402PaymentFlow
        from backend.micro_payment_service import get_micro_payment_service
        
        # Initialize services if needed
        micro_payment_svc = get_micro_payment_service()
        
        # Create x402 payment flow
        payment_flow = X402PaymentFlow(
            micro_payment_service=micro_payment_svc,
            monitoring_service=None,  # Will be set after payment
            payment_gateway_address=os.getenv("PAYMENT_GATEWAY_ADDRESS")
        )
        
        # Generate x402 response with payment details
        x402_response = await payment_flow.request_monitoring_payment(
            user_address=user_address,
            feature_type=request.feature_type,
            config=request.config,
            duration_hours=request.duration_hours
        )
        
        # Return 402 Payment Required with x402 headers
        return JSONResponse(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            content=x402_response["body"],
            headers=x402_response["headers"]
        )
        
    except Exception as e:
        logger.error(f"Failed to request monitoring: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create payment request: {str(e)}"
        )


@app.post("/api/monitoring/verify")
async def verify_payment_and_start_monitoring(
    request: PaymentVerificationRequest,
    user_address: str = Depends(get_current_user)
):
    """
    Verify payment and start monitoring
    
    Step 2 of x402 flow: After user creates on-chain intent, verify and start monitoring
    
    Requires: Wallet authentication
    Returns: 200 OK with monitoring task details
    """
    try:
        from backend.x402_payment_flow import X402PaymentFlow
        from backend.micro_payment_service import get_micro_payment_service
        from backend.monitoring_service import get_monitoring_service
        
        micro_payment_svc = get_micro_payment_service()
        monitoring_svc = get_monitoring_service()
        
        if not monitoring_svc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Monitoring service not initialized"
            )
        
        payment_flow = X402PaymentFlow(
            micro_payment_service=micro_payment_svc,
            monitoring_service=monitoring_svc,
            payment_gateway_address=os.getenv("PAYMENT_GATEWAY_ADDRESS")
        )
        
        # Verify payment and start monitoring
        response = await payment_flow.verify_and_start_monitoring(
            intent_id=request.intent_id,
            user_address=user_address,
            feature_type=request.feature_type,
            config=request.config
        )
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content=response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to verify payment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to verify payment: {str(e)}"
        )


@app.get("/api/monitoring/tasks/{task_id}")
async def get_monitoring_task(
    task_id: str,
    user_address: str = Depends(get_current_user)
):
    """Get monitoring task status"""
    try:
        from backend.monitoring_service import get_monitoring_service
        
        monitoring_svc = get_monitoring_service()
        if not monitoring_svc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Monitoring service not available"
            )
        
        task = monitoring_svc.get_task(task_id)
        
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        # Verify ownership
        if task.user_address.lower() != user_address.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        return task.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get task: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/monitoring/tasks")
async def get_user_monitoring_tasks(user_address: str = Depends(get_current_user)):
    """Get all monitoring tasks for authenticated user"""
    try:
        from backend.monitoring_service import get_monitoring_service
        
        monitoring_svc = get_monitoring_service()
        if not monitoring_svc:
            return {"tasks": []}
        
        tasks = monitoring_svc.get_user_tasks(user_address)
        
        return {
            "tasks": [task.to_dict() for task in tasks],
            "count": len(tasks)
        }
        
    except Exception as e:
        logger.error(f"Failed to get tasks: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.delete("/api/monitoring/tasks/{task_id}/cancel")
async def cancel_monitoring_task(
    task_id: str,
    user_address: str = Depends(get_current_user)
):
    """Cancel a monitoring task and refund remaining deposit"""
    try:
        from backend.monitoring_service import get_monitoring_service
        
        monitoring_svc = get_monitoring_service()
        if not monitoring_svc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Monitoring service not available"
            )
        
        # Verify ownership
        task = monitoring_svc.get_task(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        if task.user_address.lower() != user_address.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        # Cancel task
        cancelled = await monitoring_svc.cancel_task(task_id)
        
        if cancelled:
            return {
                "success": True,
                "message": "Task cancelled successfully",
                "task_id": task_id
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to cancel task"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel task: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================================================
# LEGACY WORKFLOW ENDPOINTS
# ============================================================================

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


# ============================================================================
# CONDITIONAL PURCHASE ENDPOINTS (STEP 5)
# ============================================================================

class ConditionalPurchaseRequest(BaseModel):
    """Request to create conditional purchase"""
    asset_type: str  # "nft" or "rwa"
    asset_id: str
    condition_type: str  # "below" or "above"
    target_price: float
    max_purchase_amount: float
    duration_days: int = 7


class ActivatePurchaseRequest(BaseModel):
    """Request to activate purchase after payment"""
    purchase_id: str
    payment_tx_hash: str


@app.post("/api/conditional-purchase/create")
async def create_conditional_purchase_endpoint(
    request: ConditionalPurchaseRequest,
    user_address: str = Depends(get_current_user)
):
    """
    Create a conditional purchase (Step 5: Autonomous Conditional Purchases)
    
    Returns x402 payment requirement with service fee + escrow amounts
    
    Requires: Wallet authentication
    Returns: 402 Payment Required with purchase configuration
    """
    try:
        from backend.conditional_purchase_service import get_conditional_purchase_service
        
        conditional_purchase_svc = get_conditional_purchase_service()
        if not conditional_purchase_svc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Conditional purchase service not initialized"
            )
        
        # Create conditional purchase (generates payment intent)
        purchase_data = await conditional_purchase_svc.create_conditional_purchase(
            user_address=user_address,
            asset_type=request.asset_type,
            asset_id=request.asset_id,
            condition_type=request.condition_type,
            target_price=request.target_price,
            max_purchase_amount=request.max_purchase_amount,
            duration_days=request.duration_days
        )
        
        # Return 402 Payment Required with x402 v2 compliant response
        from backend.x402_payment_flow import X402PaymentHeaders
        
        # Create payment response
        payment_gateway_address = os.getenv("PAYMENT_GATEWAY_ADDRESS")
        
        payment_response = X402PaymentHeaders.create_payment_required_response(
            intent_id=purchase_data["intent_id"],
            amount_per_cycle=purchase_data["service_fee"],
            token=NATIVE_TOKEN_ADDRESS,  # CRO native token
            max_cycles=purchase_data["duration_days"],
            feature_name="conditional_purchase",
            payment_address=payment_gateway_address,
            chain_id=338,
            description=f"Conditional purchase: {request.asset_id} {request.condition_type} ${request.target_price:,.0f}"
        )
        
        # Add purchase_id to metadata for client
        if "body" in payment_response and "x402_v2" in payment_response["body"]:
            if "accepts" in payment_response["body"]["x402_v2"]:
                payment_response["body"]["x402_v2"]["accepts"][0]["metadata"]["purchase_id"] = purchase_data["purchase_id"]
                payment_response["body"]["x402_v2"]["accepts"][0]["metadata"]["asset_id"] = request.asset_id
                payment_response["body"]["x402_v2"]["accepts"][0]["metadata"]["condition_type"] = request.condition_type
                payment_response["body"]["x402_v2"]["accepts"][0]["metadata"]["target_price"] = request.target_price
        
        logger.info(f"Created conditional purchase: {purchase_data['purchase_id']}")
        logger.info(f"  Asset: {request.asset_id} {request.condition_type} ${request.target_price}")
        
        return JSONResponse(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            content=payment_response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create conditional purchase: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create conditional purchase: {str(e)}"
        )


@app.post("/api/conditional-purchase/activate")
async def activate_conditional_purchase_endpoint(
    request: ActivatePurchaseRequest,
    user_address: str = Depends(get_current_user)
):
    """
    Activate conditional purchase after payment verified
    
    Starts monitoring and will execute purchase when condition met
    
    Requires: Wallet authentication, Valid payment tx
    Returns: 200 OK with active purchase details
    """
    try:
        from backend.conditional_purchase_service import get_conditional_purchase_service
        
        conditional_purchase_svc = get_conditional_purchase_service()
        if not conditional_purchase_svc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Conditional purchase service not initialized"
            )
        
        # Activate purchase
        purchase = await conditional_purchase_svc.activate_purchase(
            purchase_id=request.purchase_id,
            payment_tx_hash=request.payment_tx_hash
        )
        
        return {
            "success": True,
            "message": "Conditional purchase activated and monitoring started",
            "purchase": {
                "purchase_id": purchase["purchase_id"],
                "status": purchase["status"],
                "asset": purchase["asset_id"],
                "condition": f"{purchase['condition_type']} ${purchase['target_price']:,.0f}",
                "expires_at": purchase.get("activated_at"),  # Add duration_days to get expiry
                "payment_tx": purchase["payment_tx"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to activate purchase: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to activate purchase: {str(e)}"
        )


@app.get("/api/conditional-purchase/list")
async def list_conditional_purchases(user_address: str = Depends(get_current_user)):
    """Get all conditional purchases for authenticated user"""
    try:
        from backend.conditional_purchase_service import get_conditional_purchase_service
        
        conditional_purchase_svc = get_conditional_purchase_service()
        if not conditional_purchase_svc:
            return {"purchases": []}
        
        purchases = conditional_purchase_svc.get_user_purchases(user_address)
        
        return {
            "purchases": purchases,
            "count": len(purchases)
        }
        
    except Exception as e:
        logger.error(f"Failed to list purchases: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/api/conditional-purchase/{purchase_id}")
async def get_conditional_purchase(
    purchase_id: str,
    user_address: str = Depends(get_current_user)
):
    """Get details of a specific conditional purchase"""
    try:
        from backend.conditional_purchase_service import get_conditional_purchase_service
        
        conditional_purchase_svc = get_conditional_purchase_service()
        if not conditional_purchase_svc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Service not available"
            )
        
        purchase = conditional_purchase_svc.get_purchase(purchase_id)
        
        if not purchase:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Purchase not found"
            )
        
        # Verify ownership
        if purchase["user_address"].lower() != user_address.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        return purchase
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get purchase: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.delete("/api/conditional-purchase/{purchase_id}/cancel")
async def cancel_conditional_purchase(
    purchase_id: str,
    user_address: str = Depends(get_current_user)
):
    """Cancel an active conditional purchase"""
    try:
        from backend.conditional_purchase_service import get_conditional_purchase_service
        
        conditional_purchase_svc = get_conditional_purchase_service()
        if not conditional_purchase_svc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Service not available"
            )
        
        result = await conditional_purchase_svc.cancel_purchase(purchase_id, user_address)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel purchase: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# ============================================================================
# WALLET & PAYMENT HISTORY ENDPOINTS (Step 6)
# ============================================================================

@app.get("/api/wallet/balance")
async def get_wallet_balance(user_address: str = Depends(get_current_user)):
    """
    Get wallet balance for connected user
    
    Returns CRO and USDC balances from Cronos testnet
    """
    try:
        from web3 import Web3
        
        rpc_url = os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
        w3 = Web3(Web3.HTTPProvider(rpc_url))
        
        # Get CRO balance
        balance_wei = w3.eth.get_balance(user_address)
        balance_cro = w3.from_wei(balance_wei, 'ether')
        
        # Get live CRO price from price service
        try:
            # Use the global price_service instance
            cro_price_data = await price_service.get_price("CRO")
            cro_price_usd = float(cro_price_data.get("price", 0.08))
            logger.info(f"💰 Live CRO price: ${cro_price_usd:.4f}")
        except Exception as e:
            logger.warning(f"Failed to fetch live CRO price, using fallback: {e}")
            cro_price_usd = 0.08  # Fallback only if API fails
        
        balance_usd = float(balance_cro) * cro_price_usd
        
        return {
            "address": user_address,
            "cro": {
                "balance": float(balance_cro),
                "balance_wei": balance_wei,
                "usd_value": balance_usd
            },
            "network": "Cronos Testnet",
            "chain_id": 338,
            "explorer_url": f"https://explorer.cronos.org/testnet/address/{user_address}"
        }
        
    except Exception as e:
        logger.error(f"Failed to get balance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch wallet balance: {str(e)}"
        )


@app.get("/api/payment/history")
async def get_payment_history(user_address: str = Depends(get_current_user)):
    """
    Get payment history for user
    
    Returns all payments (monitoring, conditional purchases, etc.)
    """
    try:
        # Combine payments from different services
        history = []
        
        # Get monitoring tasks
        from backend.monitoring_service import get_monitoring_service
        monitoring_svc = get_monitoring_service()
        
        if monitoring_svc:
            tasks = monitoring_svc.get_user_tasks(user_address)
            for task in tasks:
                history.append({
                    "id": task.task_id,
                    "type": "monitoring",
                    "description": f"Price monitoring: {task.asset_id}",
                    "amount_cro": 0.01 * task.cycles,
                    "status": task.status,
                    "created_at": task.created_at,
                    "intent_id": task.intent_id
                })
        
        # Get conditional purchases
        from backend.conditional_purchase_service import get_conditional_purchase_service
        conditional_purchase_svc = get_conditional_purchase_service()
        
        if conditional_purchase_svc:
            purchases = conditional_purchase_svc.get_user_purchases(user_address)
            for purchase in purchases:
                history.append({
                    "id": purchase["purchase_id"],
                    "type": "conditional_purchase",
                    "description": f"Conditional purchase: {purchase['asset_id']} {purchase['condition_type']} ${purchase['target_price']:,.0f}",
                    "amount_cro": purchase["service_fee"] + purchase["execution_fee"],
                    "escrow_amount": purchase.get("total_escrow", 0),
                    "status": purchase["status"],
                    "created_at": purchase["created_at"],
                    "intent_id": purchase.get("intent_id")
                })
        
        # Sort by created_at descending
        history.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        
        # Calculate totals
        total_spent = sum(h["amount_cro"] for h in history if h["status"] in ["active", "completed", "executed"])
        total_escrowed = sum(h.get("escrow_amount", 0) for h in history if h["status"] == "active")
        
        return {
            "history": history,
            "count": len(history),
            "total_spent_cro": total_spent,
            "total_escrowed_cro": total_escrowed,
            "user_address": user_address
        }
        
    except Exception as e:
        logger.error(f"Failed to get payment history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch payment history: {str(e)}"
        )


@app.get("/api/dashboard/summary")
async def get_dashboard_summary(user_address: str = Depends(get_current_user)):
    """
    Get dashboard summary with all active services and balances
    
    Returns combined data for dashboard display
    """
    try:
        # Get wallet balance
        from web3 import Web3
        rpc_url = os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
        w3 = Web3(Web3.HTTPProvider(rpc_url))
        balance_wei = w3.eth.get_balance(user_address)
        balance_cro = float(w3.from_wei(balance_wei, 'ether'))
        
        # Get active monitoring tasks
        from backend.monitoring_service import get_monitoring_service
        monitoring_svc = get_monitoring_service()
        active_monitors = []
        if monitoring_svc:
            tasks = monitoring_svc.get_user_tasks(user_address)
            active_monitors = [t.to_dict() for t in tasks if t.status == "active"]
        
        # Get active conditional purchases
        from backend.conditional_purchase_service import get_conditional_purchase_service
        conditional_purchase_svc = get_conditional_purchase_service()
        active_purchases = []
        if conditional_purchase_svc:
            purchases = conditional_purchase_svc.get_user_purchases(user_address)
            active_purchases = [p for p in purchases if p["status"] in ["active", "pending_payment"]]
        
        # Calculate costs
        monitor_cost = sum(0.01 * t.get("cycles", 24) for t in active_monitors)
        purchase_cost = sum(p.get("service_fee", 0) + p.get("execution_fee", 0) for p in active_purchases)
        total_escrowed = sum(p.get("total_escrow", 0) for p in active_purchases if p["status"] == "active")
        
        return {
            "wallet": {
                "address": user_address,
                "balance_cro": balance_cro,
                "balance_usd": balance_cro * cro_price_usd  # Live CRO price
            },
            "active_services": {
                "monitoring": {
                    "count": len(active_monitors),
                    "cost_cro": monitor_cost,
                    "tasks": active_monitors[:5]  # Last 5
                },
                "conditional_purchases": {
                    "count": len(active_purchases),
                    "cost_cro": purchase_cost,
                    "escrowed_cro": total_escrowed,
                    "purchases": active_purchases[:5]  # Last 5
                }
            },
            "totals": {
                "monthly_cost_cro": monitor_cost + purchase_cost,
                "monthly_cost_usd": (monitor_cost + purchase_cost) * 0.08,
                "escrowed_cro": total_escrowed
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get dashboard summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch dashboard summary: {str(e)}"
        )


# ============================================================================
# STARTUP/SHUTDOWN EVENTS
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("🚀 Initializing services...")
    
    try:
        # Initialize micro-payment service
        from backend.micro_payment_service import initialize_micro_payments
        
        rpc_url = os.getenv("CRONOS_RPC_URL", "https://evm-t3.cronos.org")
        contract_address = os.getenv("PAYMENT_GATEWAY_ADDRESS")
        private_key = os.getenv("CRONOS_PRIVATE_KEY")
        
        if contract_address and private_key:
            micro_payment_svc = initialize_micro_payments(
                rpc_url=rpc_url,
                contract_address=contract_address,
                private_key=private_key
            )
            logger.info(f"✅ Micro-payment service initialized")
            logger.info(f"   Contract: {contract_address}")
            
            # Initialize monitoring service
            from backend.monitoring_service import init_monitoring_service
            monitoring_svc = await init_monitoring_service(micro_payment_svc)
            logger.info(f"✅ Monitoring service initialized")
            
            # Initialize WebSocket manager
            from backend.websocket_manager import init_websocket_manager
            websocket_mgr = init_websocket_manager()
            logger.info(f"✅ WebSocket manager initialized")
            
            # Initialize price service
            from backend.price_service import get_price_service
            price_svc = get_price_service()
            logger.info(f"✅ Price service initialized")
            
            # Initialize batch processor service (placeholder)
            from backend.batch_processor_service import init_batch_processor_service
            batch_processor_address = os.getenv("BATCH_PROCESSOR_ADDRESS")
            batch_svc = init_batch_processor_service(
                rpc_url=rpc_url,
                contract_address=batch_processor_address,
                private_key=private_key
            )
            logger.info(f"✅ Batch processor service initialized")
            logger.info(f"   Contract: {batch_processor_address}")
            
            # Initialize conditional purchase service
            from backend.conditional_purchase_service import init_conditional_purchase_service
            conditional_purchase_svc = init_conditional_purchase_service(
                micro_payment_svc,
                batch_svc,
                price_svc,
                websocket_mgr
            )
            logger.info(f"✅ Conditional purchase service initialized")
            
        else:
            logger.warning("⚠️  Micro-payment service not initialized - missing configuration")
            logger.warning("   Set PAYMENT_GATEWAY_ADDRESS and CRONOS_PRIVATE_KEY in .env")
    
    except Exception as e:
        logger.error(f"❌ Service initialization error: {e}")
        logger.warning("⚠️  Server will start but some features may not work")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down services...")
    
    try:
        from backend.monitoring_service import get_monitoring_service
        monitoring_svc = get_monitoring_service()
        if monitoring_svc:
            # Cancel all active tasks
            task_ids = list(monitoring_svc.tasks.keys())
            for task_id in task_ids:
                await monitoring_svc.cancel_task(task_id)
            logger.info(f"✅ Cancelled {len(task_ids)} monitoring tasks")
    except Exception as e:
        logger.error(f"❌ Shutdown error: {e}")


# ============================================================================
# WEBSOCKET ENDPOINT FOR REAL-TIME NOTIFICATIONS
# ============================================================================

@app.websocket("/ws/{wallet_address}")
async def websocket_endpoint(websocket: WebSocket, wallet_address: str):
    """
    WebSocket endpoint for real-time notifications
    
    Clients connect with their wallet address to receive:
    - Price alerts when conditions are met
    - Task status updates (started, completed, cancelled)
    - Payment status notifications
    
    Connection URL: ws://localhost:8403/ws/{wallet_address}
    
    Message types:
    - price_alert: When price condition is met
    - task_status: Task started/completed/cancelled  
    - payment_status: Payment intent updates
    - connection: Initial connection confirmation
    """
    from backend.websocket_manager import get_websocket_manager
    
    ws_manager = get_websocket_manager()
    
    try:
        # Accept connection
        await ws_manager.connect(websocket, wallet_address)
        logger.info(f"🔔 WebSocket connected: {wallet_address}")
        
        # Send welcome message
        await websocket.send_json({
            "type": "connection",
            "data": {
                "status": "connected",
                "wallet": wallet_address,
                "message": "🔔 Connected to Crobox402 real-time notifications",
                "timestamp": datetime.now().isoformat()
            }
        })
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Receive ping/pong or commands from client
                data = await websocket.receive_text()
                
                # Handle ping
                if data == "ping":
                    await websocket.send_json({"type": "pong", "timestamp": datetime.now().isoformat()})
                # Handle status request
                elif data == "status":
                    connections = ws_manager.get_connection_count(wallet_address)
                    await websocket.send_json({
                        "type": "status",
                        "data": {
                            "connections": connections,
                            "wallet": wallet_address
                        }
                    })
                    
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected: {wallet_address}")
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                break
    
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
    
    finally:
        # Clean up connection
        ws_manager.disconnect(websocket, wallet_address)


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
