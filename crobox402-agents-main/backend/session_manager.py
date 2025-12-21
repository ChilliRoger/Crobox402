"""
Session Management for Wallet-as-Account Authentication
Implements signature verification and JWT session tokens
"""

import os
import jwt
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from eth_account import Account
from eth_account.messages import encode_defunct
from web3 import Web3
from loguru import logger


# Configuration
JWT_SECRET = os.getenv("JWT_SECRET", secrets.token_hex(32))
JWT_ALGORITHM = "HS256"
SESSION_EXPIRY_HOURS = 24


class SessionManager:
    """Manages wallet authentication sessions with signature verification"""
    
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}  # In-memory session storage
        logger.info("SessionManager initialized")
    
    def verify_signature(
        self, 
        address: str, 
        message: str, 
        signature: str
    ) -> bool:
        """
        Verify EIP-191 signature matches the provided address
        
        Args:
            address: Ethereum address (0x...)
            message: Original message that was signed
            signature: Hex signature string
            
        Returns:
            True if signature is valid, False otherwise
        """
        try:
            # Debug logging
            logger.info(f"🔍 Verifying signature for address: {address}")
            logger.info(f"🔍 Message: {repr(message)}")
            logger.info(f"🔍 Signature: {signature[:20]}...{signature[-10:]}")
            
            # Normalize address to checksum format
            address = Web3.to_checksum_address(address)
            
            # Encode message for EIP-191
            message_hash = encode_defunct(text=message)
            
            # Recover signer address from signature
            recovered_address = Account.recover_message(
                message_hash, 
                signature=signature
            )
            
            # Compare addresses (case-insensitive)
            is_valid = recovered_address.lower() == address.lower()
            
            if is_valid:
                logger.info(f"✅ Valid signature for address: {address}")
            else:
                logger.warning(
                    f"❌ Invalid signature. Expected: {address}, "
                    f"Recovered: {recovered_address}"
                )
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Signature verification error: {e}")
            logger.error(f"   Address: {address}")
            logger.error(f"   Message: {repr(message)}")
            logger.error(f"   Signature: {signature}")
            return False
    
    def create_session(
        self, 
        address: str, 
        message: str, 
        signature: str
    ) -> Optional[Dict[str, Any]]:
        """
        Create a new session after verifying signature
        
        Args:
            address: Wallet address
            message: Signed message
            signature: Signature hex string
            
        Returns:
            Session data with JWT token, or None if verification fails
        """
        # Verify signature
        if not self.verify_signature(address, message, signature):
            logger.warning(f"Session creation failed: Invalid signature for {address}")
            return None
        
        # Normalize address
        address = Web3.to_checksum_address(address)
        
        # Generate session token (JWT)
        now = datetime.utcnow()
        expiry = now + timedelta(hours=SESSION_EXPIRY_HOURS)
        
        payload = {
            "address": address,
            "iat": now.timestamp(),
            "exp": expiry.timestamp(),
            "jti": secrets.token_hex(16)  # Unique session ID
        }
        
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        
        # Store session
        session_data = {
            "address": address,
            "token": token,
            "created_at": now.isoformat(),
            "expires_at": expiry.isoformat(),
            "last_activity": now.isoformat()
        }
        
        self.sessions[token] = session_data
        
        logger.info(
            f"✅ Session created for {address} "
            f"(expires: {expiry.strftime('%Y-%m-%d %H:%M:%S')})"
        )
        
        return session_data
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Verify JWT token and return session data
        
        Args:
            token: JWT token string
            
        Returns:
            Session data if valid, None otherwise
        """
        try:
            # Decode JWT
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            
            # Check if session exists
            if token not in self.sessions:
                logger.warning("Token not found in active sessions")
                return None
            
            session = self.sessions[token]
            
            # Update last activity
            session["last_activity"] = datetime.utcnow().isoformat()
            
            return session
            
        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            # Clean up expired session
            if token in self.sessions:
                del self.sessions[token]
            return None
            
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None
    
    def revoke_session(self, token: str) -> bool:
        """
        Revoke/logout a session
        
        Args:
            token: JWT token to revoke
            
        Returns:
            True if session was revoked, False if not found
        """
        if token in self.sessions:
            address = self.sessions[token]["address"]
            del self.sessions[token]
            logger.info(f"Session revoked for {address}")
            return True
        return False
    
    def get_active_sessions_count(self) -> int:
        """Get number of active sessions"""
        return len(self.sessions)
    
    def cleanup_expired_sessions(self) -> int:
        """
        Remove expired sessions from storage
        
        Returns:
            Number of sessions cleaned up
        """
        now = datetime.utcnow()
        expired_tokens = []
        
        for token, session in self.sessions.items():
            try:
                jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            except jwt.ExpiredSignatureError:
                expired_tokens.append(token)
        
        for token in expired_tokens:
            address = self.sessions[token]["address"]
            del self.sessions[token]
            logger.info(f"Cleaned up expired session for {address}")
        
        return len(expired_tokens)


# Global session manager instance
session_manager = SessionManager()
