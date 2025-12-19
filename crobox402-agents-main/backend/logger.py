"""
Advanced Logging & Observability for Agentic Finance
Tracks all agent transactions, decisions, and workflows
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from loguru import logger
import sys

# Configure loguru
log_dir = Path(__file__).parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

# Remove default handler
logger.remove()

# Console output with colors
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    colorize=True
)

# File output - general logs
logger.add(
    log_dir / "crobox402_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="30 days",
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}"
)

# File output - agent transactions only
logger.add(
    log_dir / "agent_transactions_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="90 days",
    level="INFO",
    filter=lambda record: "agent_transaction" in record["extra"],
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {extra[agent_type]} | {extra[agent_id]} | {message}"
)

# File output - errors only
logger.add(
    log_dir / "errors_{time:YYYY-MM-DD}.log",
    rotation="10 MB",
    retention="60 days",
    level="ERROR",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}\n{exception}"
)


class AgentTransactionLogger:
    """
    Structured logging for agent transactions
    Tracks: decisions, workflows, batch operations, risk assessments
    """
    
    def __init__(self, agent_type: str, agent_id: str):
        self.agent_type = agent_type
        self.agent_id = agent_id
        self.session_id = f"{agent_type}_{int(time.time() * 1000)}"
        self.transaction_count = 0
        
    def log_decision(
        self,
        decision_type: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
        reasoning: str,
        confidence: float = 1.0
    ):
        """Log an agent decision with full context"""
        self.transaction_count += 1
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "transaction_id": f"{self.session_id}_{self.transaction_count}",
            "decision_type": decision_type,
            "input": input_data,
            "output": output_data,
            "reasoning": reasoning,
            "confidence": confidence,
            "agent_type": self.agent_type,
            "agent_id": self.agent_id
        }
        
        logger.bind(
            agent_transaction=True,
            agent_type=self.agent_type,
            agent_id=self.agent_id
        ).info(f"DECISION: {decision_type} | {reasoning} | Confidence: {confidence:.2%}")
        
        return log_entry
    
    def log_workflow_step(
        self,
        workflow_id: str,
        step_name: str,
        step_number: int,
        total_steps: int,
        status: str,
        data: Dict[str, Any]
    ):
        """Log a step in a multi-step workflow"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "workflow_id": workflow_id,
            "step_name": step_name,
            "step_number": step_number,
            "total_steps": total_steps,
            "status": status,
            "data": data
        }
        
        logger.bind(
            agent_transaction=True,
            agent_type=self.agent_type,
            agent_id=self.agent_id
        ).info(f"WORKFLOW [{step_number}/{total_steps}]: {workflow_id} - {step_name} - {status}")
        
        return log_entry
    
    def log_batch_operation(
        self,
        batch_id: str,
        operation_type: str,
        items: List[Dict[str, Any]],
        total_value: float,
        status: str
    ):
        """Log batch transaction operations"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "batch_id": batch_id,
            "operation_type": operation_type,
            "item_count": len(items),
            "total_value": total_value,
            "status": status,
            "items": items
        }
        
        logger.bind(
            agent_transaction=True,
            agent_type=self.agent_type,
            agent_id=self.agent_id
        ).info(f"BATCH: {batch_id} | {operation_type} | {len(items)} items | ${total_value:.2f} | {status}")
        
        return log_entry
    
    def log_risk_assessment(
        self,
        assessment_id: str,
        asset_type: str,
        risk_level: str,
        risk_score: float,
        factors: Dict[str, Any],
        recommendation: str
    ):
        """Log risk assessment for automated trading decisions"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "assessment_id": assessment_id,
            "asset_type": asset_type,
            "risk_level": risk_level,
            "risk_score": risk_score,
            "factors": factors,
            "recommendation": recommendation
        }
        
        logger.bind(
            agent_transaction=True,
            agent_type=self.agent_type,
            agent_id=self.agent_id
        ).warning(f"RISK: {assessment_id} | {asset_type} | {risk_level} ({risk_score:.2f}) | {recommendation}")
        
        return log_entry
    
    def log_settlement(
        self,
        settlement_id: str,
        asset_type: str,
        amount: float,
        from_address: str,
        to_address: str,
        tx_hash: Optional[str],
        status: str
    ):
        """Log RWA or asset settlement"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "settlement_id": settlement_id,
            "asset_type": asset_type,
            "amount": amount,
            "from_address": from_address,
            "to_address": to_address,
            "tx_hash": tx_hash,
            "status": status
        }
        
        logger.bind(
            agent_transaction=True,
            agent_type=self.agent_type,
            agent_id=self.agent_id
        ).success(f"SETTLEMENT: {settlement_id} | {asset_type} | {amount} | {status} | TX: {tx_hash}")
        
        return log_entry
    
    def log_error(
        self,
        error_type: str,
        error_message: str,
        context: Dict[str, Any],
        recoverable: bool = True
    ):
        """Log agent errors with recovery context"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "error_type": error_type,
            "error_message": error_message,
            "context": context,
            "recoverable": recoverable
        }
        
        logger.bind(
            agent_transaction=True,
            agent_type=self.agent_type,
            agent_id=self.agent_id
        ).error(f"ERROR: {error_type} | {error_message} | Recoverable: {recoverable}")
        
        return log_entry


class PerformanceTracker:
    """Track agent performance metrics"""
    
    def __init__(self):
        self.metrics = {
            "total_decisions": 0,
            "successful_transactions": 0,
            "failed_transactions": 0,
            "total_value_processed": 0.0,
            "average_decision_time": 0.0,
            "risk_assessments_performed": 0
        }
        self.decision_times = []
    
    def record_decision(self, duration: float, success: bool, value: float = 0.0):
        """Record a decision and its outcome"""
        self.metrics["total_decisions"] += 1
        self.decision_times.append(duration)
        
        if success:
            self.metrics["successful_transactions"] += 1
            self.metrics["total_value_processed"] += value
        else:
            self.metrics["failed_transactions"] += 1
        
        # Update average
        self.metrics["average_decision_time"] = sum(self.decision_times) / len(self.decision_times)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        success_rate = 0.0
        if self.metrics["total_decisions"] > 0:
            success_rate = self.metrics["successful_transactions"] / self.metrics["total_decisions"]
        
        return {
            **self.metrics,
            "success_rate": success_rate,
            "timestamp": datetime.now().isoformat()
        }
    
    def log_metrics(self):
        """Log current metrics"""
        metrics = self.get_metrics()
        logger.info(f"📊 PERFORMANCE METRICS:")
        logger.info(f"   Total Decisions: {metrics['total_decisions']}")
        logger.info(f"   Success Rate: {metrics['success_rate']:.2%}")
        logger.info(f"   Total Value: ${metrics['total_value_processed']:,.2f}")
        logger.info(f"   Avg Decision Time: {metrics['average_decision_time']:.3f}s")
        return metrics


# Global performance tracker
performance_tracker = PerformanceTracker()


def get_agent_logger(agent_type: str, agent_id: str) -> AgentTransactionLogger:
    """Factory function to create agent loggers"""
    return AgentTransactionLogger(agent_type, agent_id)


# Export
__all__ = [
    "logger",
    "AgentTransactionLogger",
    "PerformanceTracker",
    "get_agent_logger",
    "performance_tracker"
]
