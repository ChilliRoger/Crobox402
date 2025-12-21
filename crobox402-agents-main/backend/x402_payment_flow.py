"""
x402 Protocol Payment Flow Integration (v2 Compliant)
Implements HTTP 402 Payment Required per x402.gitbook.io specification
Uses PAYMENT-SIGNATURE and PAYMENT-RESPONSE headers with Base64-encoded JSON
"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi import HTTPException, Response, status
from fastapi.responses import JSONResponse
from loguru import logger
import hashlib
import time
import base64
import json


class X402PaymentHeaders:
    """Generate x402 v2 protocol responses per x402.gitbook.io specification"""
    
    @staticmethod
    def create_payment_required_response(
        intent_id: str,
        amount_per_cycle: float,
        token: str,
        max_cycles: int,
        feature_name: str,
        payment_address: str,
        chain_id: int = 338,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create HTTP 402 Payment Required response per x402 v2 spec
        
        Per x402.gitbook.io:
        - Response body contains Payment Required Response JSON
        - No custom X-Payment-* headers (those are v1)
        - Client responds with PAYMENT-SIGNATURE header (Base64-encoded)
        - Server verifies via facilitator /verify endpoint
        
        Args:
            intent_id: Unique payment intent ID
            amount_per_cycle: Payment amount per cycle
            token: Token address (0x0 for CRO/native token)
            max_cycles: Maximum payment cycles
            feature_name: Feature being accessed
            payment_address: Contract address to receive payment
            chain_id: Blockchain chain ID (338 for Cronos Testnet)
            description: Human-readable description
        
        Returns:
            Response data with x402 v2 compliant body
        """
        
        # Calculate total amount and duration
        total_amount = amount_per_cycle * max_cycles
        duration_hours = max_cycles  # Assuming 1 hour per cycle
        
        # Default description
        if not description:
            description = f"{feature_name} monitoring service - ${amount_per_cycle:.4f} per hour"
        
        # Network identifier in CAIP-2 format (eip155:chainId)
        network_id = f"eip155:{chain_id}"
        
        # x402 v2 Payment Required Response (per specification)
        response_data = {
            "accepts": [
                {
                    "scheme": "exact",  # Using 'exact' payment scheme
                    "price": f"${amount_per_cycle}",  # Dollar amount
                    "network": network_id,  # CAIP-2 format
                    "payTo": payment_address,  # Receiving address
                    "token": token if token != "0x0000000000000000000000000000000000000000" else None,
                    "metadata": {
                        "intent_id": intent_id,
                        "cycles": max_cycles,
                        "total_amount": total_amount,
                        "duration_hours": duration_hours,
                        "feature_name": feature_name,
                        "expires_at": int(time.time()) + 900  # 15 min expiry
                    }
                }
            ],
            "description": description,
            "mimeType": "application/json",
            "extensions": {
                "crobox402": {
                    "feature_name": feature_name,
                    "recurring": True,
                    "cycles": max_cycles,
                    "interval": "1h"
                }
            }
        }
        
        # Legacy compatibility response (for existing frontend)
        legacy_response = {
            "status": "payment_required",
            "code": 402,
            "message": "Payment required to access this feature",
            "payment": {
                "intent_id": intent_id,
                "amount_per_cycle": amount_per_cycle,
                "token": token,
                "token_name": "CRO" if token == "0x0000000000000000000000000000000000000000" else "Token",
                "max_cycles": max_cycles,
                "total_amount": total_amount,
                "duration": f"{duration_hours} hours",
                "payment_address": payment_address,
                "chain_id": chain_id,
                "network": "cronos-testnet",
                "explorer": f"https://explorer.cronos.org/testnet/address/{payment_address}"
            },
            "feature": {
                "name": feature_name,
                "description": description,
                "type": "recurring_monitoring"
            },
            \"instructions\": {
                "step1": f"Deposit {total_amount} CRO to create micro-payment intent",
                "step2": "Backend will automatically execute payments every hour",
                "step3": "Monitoring will continue until cycles are exhausted",
                "step4": "You can add more cycles anytime with addDeposit()"
            },
            "contract_methods": {
                "create_intent": "createMicroIntent(intentId, payee, token, amountPerCycle, maxCycles, purposeHash)",
                "add_cycles": "addDeposit(intentId, additionalCycles)",
                "cancel": "cancelMicroIntent(intentId)"
            },
            # x402 v2 spec-compliant response
            "x402_v2": response_data
        }
        
        return {
            "body": legacy_response
        }
    
    @staticmethod
    def create_payment_accepted_response(
        intent_id: str,
        monitor_task_id: str,
        feature_name: str,
        check_interval: int,
        payment_count: int
    ) -> Dict[str, Any]:
        """
        Create response when payment is accepted and monitoring starts
        
        Returns:
            Success response data
        """
        return {
            "status": "payment_accepted",
            "code": 200,
            "message": "Payment accepted, monitoring started",
            "monitoring": {
                "task_id": monitor_task_id,
                "intent_id": intent_id,
                "feature": feature_name,
                "check_interval": check_interval,
                "check_interval_human": f"{check_interval // 60} minutes",
                "payment_cycle": payment_count,
                "status": "active",
                "started_at": datetime.now().isoformat()
            },
            "actions": {
                "view_status": f"/api/monitoring/tasks/{monitor_task_id}",
                "cancel": f"/api/monitoring/tasks/{monitor_task_id}/cancel",
                "add_cycles": f"/api/micropayments/intents/{intent_id}/add-deposit"
            }
        }


class X402PaymentFlow:
    """Manages x402 payment flow for features"""
    
    def __init__(
        self,
        micro_payment_service,
        monitoring_service,
        payment_gateway_address: str
    ):
        self.micro_payment_service = micro_payment_service
        self.monitoring_service = monitoring_service
        self.payment_gateway_address = payment_gateway_address
        
        # Feature pricing (in CRO)
        self.feature_pricing = {
            "price_monitoring": {"amount": 0.01, "check_interval": 300},  # $0.01 per hour, check every 5min
            "nft_alert": {"amount": 0.02, "check_interval": 300},          # $0.02 per hour
            "conditional_purchase": {"amount": 0.05, "check_interval": 600} # $0.05 per hour, check every 10min
        }
        
        logger.info("✅ X402PaymentFlow initialized")
    
    async def request_monitoring_payment(
        self,
        user_address: str,
        feature_type: str,
        config: Dict[str, Any],
        duration_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Request payment for monitoring feature
        Returns x402 response with payment details
        
        Args:
            user_address: User's wallet address
            feature_type: "price_monitoring", "nft_alert", etc.
            config: Feature configuration (symbol, threshold, etc.)
            duration_hours: Duration in hours
        
        Returns:
            x402 response with headers and payment instructions
        """
        
        # Get pricing for feature
        pricing = self.feature_pricing.get(feature_type)
        if not pricing:
            raise ValueError(f"Unknown feature type: {feature_type}")
        
        amount_per_cycle = pricing["amount"]
        check_interval = pricing["check_interval"]
        max_cycles = duration_hours  # 1 payment per hour
        
        # Generate intent ID
        intent_id = self.micro_payment_service.generate_intent_id(
            user_address,
            feature_type
        )
        
        # Create intent data for user to sign and submit
        intent_data = await self.micro_payment_service.create_micro_intent_data(
            payer_address=user_address,
            feature_type=feature_type,
            cycles=max_cycles,
            use_cro=True  # Use CRO for now
        )
        
        # Generate feature description
        description = self._generate_feature_description(feature_type, config)
        
        # Create x402 response
        x402_response = X402PaymentHeaders.create_payment_required_response(
            intent_id=intent_id.hex(),
            amount_per_cycle=amount_per_cycle,
            token="0x0000000000000000000000000000000000000000",  # CRO
            max_cycles=max_cycles,
            feature_name=feature_type,
            payment_address=self.payment_gateway_address,
            chain_id=338,
            description=description
        )
        
        # Add config to response for frontend
        x402_response["body"]["monitoring_config"] = config
        x402_response["body"]["check_interval"] = check_interval
        x402_response["body"]["intent_data"] = intent_data
        
        logger.info(f"💰 Payment requested for {user_address}")
        logger.info(f"   Feature: {feature_type}")
        logger.info(f"   Amount: {amount_per_cycle} CRO/hour × {max_cycles} hours = {amount_per_cycle * max_cycles} CRO")
        
        return x402_response
    
    async def verify_and_start_monitoring(
        self,
        intent_id: str,
        user_address: str,
        feature_type: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Verify payment and start monitoring
        
        Args:
            intent_id: Payment intent ID
            user_address: User's wallet address
            feature_type: Feature type
            config: Monitoring configuration
        
        Returns:
            Monitoring task details
        """
        
        # Verify intent exists on-chain
        intent = await self.micro_payment_service.get_micro_intent(intent_id)
        
        if not intent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment intent not found"
            )
        
        if intent["status"] != "Active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Intent status is {intent['status']}, expected Active"
            )
        
        # Create monitoring task
        pricing = self.feature_pricing.get(feature_type, {})
        check_interval = pricing.get("check_interval", 300)
        
        task = await self.monitoring_service.create_monitoring_task(
            user_address=user_address,
            intent_id=intent_id,
            monitor_type=feature_type,
            config=config,
            check_interval=check_interval
        )
        
        # Create success response
        response = X402PaymentHeaders.create_payment_accepted_response(
            intent_id=intent_id,
            monitor_task_id=task.task_id,
            feature_name=feature_type,
            check_interval=check_interval,
            payment_count=0
        )
        
        logger.info(f"✅ Monitoring started for {user_address}")
        logger.info(f"   Task: {task.task_id}")
        logger.info(f"   Intent: {intent_id}")
        
        return response
    
    def _generate_feature_description(self, feature_type: str, config: Dict[str, Any]) -> str:
        """Generate human-readable feature description"""
        
        if feature_type == "price_monitoring":
            symbol = config.get("symbol", "ASSET")
            condition = config.get("condition", "below")
            threshold = config.get("threshold", 0.0)
            return f"Alert when {symbol} price goes {condition} ${threshold:.4f}"
        
        elif feature_type == "nft_alert":
            collection = config.get("collection", "Collection")
            condition = config.get("condition", "below")
            threshold = config.get("threshold", 0.0)
            return f"Alert when {collection} floor price goes {condition} ${threshold:.2f}"
        
        elif feature_type == "conditional_purchase":
            asset = config.get("asset", "Asset")
            condition = config.get("condition", "below")
            threshold = config.get("threshold", 0.0)
            return f"Auto-buy {asset} when price goes {condition} ${threshold:.2f}"
        
        return f"{feature_type} monitoring service"


# Utility functions for creating x402 responses

def create_402_response(x402_data: Dict[str, Any]) -> JSONResponse:
    """
    Create FastAPI JSONResponse with 402 status and x402 headers
    
    Args:
        x402_data: Data from X402PaymentHeaders.create_payment_required_response()
    
    Returns:
        JSONResponse with 402 status and headers
    """
    return JSONResponse(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        content=x402_data["body"],
        headers=x402_data["headers"]
    )


def create_payment_accepted_response(response_data: Dict[str, Any]) -> JSONResponse:
    """Create 200 OK response for accepted payment"""
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=response_data
    )
