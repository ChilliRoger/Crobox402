"""
Groq NLP Service - Intelligent Natural Language Understanding
Uses Groq's FREE ultra-fast LLM inference for conversational understanding
Fallback to regex patterns if API unavailable
"""

import os
import json
from typing import Dict, Optional, List, Any
from dataclasses import dataclass
import asyncio
from loguru import logger

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    logger.warning("⚠️ Groq package not installed. Install with: pip install groq")


@dataclass
class NLPIntent:
    """Structured intent from NLP"""
    intent: str  # search_nft, search_rwa, check_price, set_alert, buy, help
    confidence: float
    entities: Dict[str, Any]
    reasoning: str


class GroqNLPService:
    """
    Groq-powered NLP service for understanding natural language queries
    FREE TIER: 30 requests/minute (very generous)
    Model: Llama 3 70B (ultra-fast, high quality)
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('GROQ_API_KEY')
        self.client = None
        self.model = "llama-3.3-70b-versatile"  # Latest Llama 3.3 - Fast and smart
        
        if self.api_key and GROQ_AVAILABLE:
            try:
                self.client = Groq(api_key=self.api_key)
                logger.info("🚀 Groq NLP Service initialized (Llama 3 70B)")
            except Exception as e:
                logger.warning(f"⚠️ Groq initialization failed: {e}")
                self.client = None
        else:
            if not GROQ_AVAILABLE:
                logger.warning("⚠️ Groq package not available. Using fallback NLP.")
            else:
                logger.warning("⚠️ No GROQ_API_KEY found. Using fallback NLP.")
    
    async def understand_query(self, user_query: str) -> NLPIntent:
        """
        Understand user intent using Groq LLM
        Falls back to regex if Groq unavailable
        """
        if self.client:
            try:
                return await self._groq_understand(user_query)
            except Exception as e:
                logger.error(f"Groq understanding failed: {e}")
                return self._fallback_understand(user_query)
        else:
            return self._fallback_understand(user_query)
    
    async def _groq_understand(self, user_query: str) -> NLPIntent:
        """Use Groq LLM to understand intent"""
        
        system_prompt = """You are an AI assistant for Crobox402, a crypto trading platform.
Analyze user queries and extract:
1. Intent: search_nft, search_rwa, check_price, set_alert, conditional_buy, buy, sell, help, unknown
2. Entities: prices, percentages, collections, conditions, assets
3. Confidence: 0.0 to 1.0

IMPORTANT: Distinguish between:
- "conditional_buy": User wants to BUY/PURCHASE when a condition is met (e.g., "buy DOODLES if floor drops below $1200")
- "set_alert": User only wants a NOTIFICATION when condition is met (e.g., "alert me when BAYC drops")

Respond ONLY with valid JSON in this format:
{
    "intent": "intent_type",
    "confidence": 0.95,
    "entities": {
        "asset_type": "nft|rwa|crypto",
        "collection": "collection_name",
        "max_price": 100.0,
        "min_price": 10.0,
        "condition": "below|above|drops|rises",
        "percentage": 10.0,
        "quantity": 1,
        "target_price": 1200.0,
        "condition_type": "below|above"
    },
    "reasoning": "brief explanation"
}

Examples:
- "Show me cheap NFTs under $100" -> {"intent": "search_nft", "confidence": 0.9, "entities": {"asset_type": "nft", "max_price": 100.0}}
- "Alert me when BAYC drops below 10k" -> {"intent": "set_alert", "confidence": 0.95, "entities": {"collection": "BAYC", "condition": "below", "price": 10000.0}}
- "Buy DOODLES if floor drops below $1200" -> {"intent": "conditional_buy", "confidence": 0.95, "entities": {"collection": "DOODLES", "condition_type": "below", "target_price": 1200.0}}
- "Purchase AZUKI when price below 5000" -> {"intent": "conditional_buy", "confidence": 0.9, "entities": {"collection": "AZUKI", "condition_type": "below", "target_price": 5000.0}}
- "What's the price of CRO?" -> {"intent": "check_price", "confidence": 0.95, "entities": {"asset": "CRO"}}
- "I want to invest in tokenized gold" -> {"intent": "search_rwa", "confidence": 0.9, "entities": {"asset_type": "rwa", "keywords": ["gold"]}}
"""
        
        user_message = f"User query: {user_query}\n\nAnalyze and respond with JSON only."
        
        # Call Groq API (async)
        response = await asyncio.to_thread(
            self.client.chat.completions.create,
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.1,  # Low temp for consistent parsing
            max_tokens=500,
            response_format={"type": "json_object"}
        )
        
        # Parse response
        content = response.choices[0].message.content
        result = json.loads(content)
        
        return NLPIntent(
            intent=result.get('intent', 'unknown'),
            confidence=result.get('confidence', 0.5),
            entities=result.get('entities', {}),
            reasoning=result.get('reasoning', '')
        )
    
    def _fallback_understand(self, user_query: str) -> NLPIntent:
        """Fallback regex-based understanding"""
        import re
        
        query_lower = user_query.lower()
        
        # Search NFT
        if re.search(r'(show|find|get|search|list).*nft', query_lower):
            entities = {}
            
            # Extract price
            price_match = re.search(r'(?:under|below|less than|<)\s*\$?(\d+)', query_lower)
            if price_match:
                entities['max_price'] = float(price_match.group(1))
            
            # Extract collection
            collections = ['bayc', 'bored ape', 'azuki', 'doodles', 'mutant']
            for coll in collections:
                if coll in query_lower:
                    entities['collection'] = coll.upper()
                    break
            
            return NLPIntent(
                intent='search_nft',
                confidence=0.8,
                entities=entities,
                reasoning='Regex: NFT search pattern detected'
            )
        
        # Search RWA
        if re.search(r'(real world asset|tokenized|real estate|gold|rwa)', query_lower):
            entities = {'asset_type': 'rwa'}
            
            # Extract keywords
            keywords = []
            if 'gold' in query_lower:
                keywords.append('gold')
            if 'real estate' in query_lower or 'apartment' in query_lower:
                keywords.append('real estate')
            if 'bond' in query_lower:
                keywords.append('bond')
            
            if keywords:
                entities['keywords'] = keywords
            
            return NLPIntent(
                intent='search_rwa',
                confidence=0.8,
                entities=entities,
                reasoning='Regex: RWA search pattern detected'
            )
        
        # Check price
        if re.search(r'(what|check|get|show).*price', query_lower) or \
           re.search(r'price.*of|how much', query_lower):
            entities = {}
            
            # Extract asset
            assets = ['cro', 'btc', 'eth', 'bitcoin', 'ethereum']
            for asset in assets:
                if asset in query_lower:
                    entities['asset'] = asset.upper()
                    break
            
            return NLPIntent(
                intent='check_price',
                confidence=0.85,
                entities=entities,
                reasoning='Regex: Price check pattern detected'
            )
        
        # Conditional buy (check BEFORE set_alert)
        if re.search(r'\b(buy|purchase)\b.*(if|when)', query_lower):
            entities = {}
            
            # Extract condition type
            if re.search(r'(drop|fall|below|under|less than|<)', query_lower):
                entities['condition_type'] = 'below'
            elif re.search(r'(rise|above|over|more than|>)', query_lower):
                entities['condition_type'] = 'above'
            
            # Extract target price
            price_match = re.search(r'\$?(\d+(?:,\d+)?(?:\.\d+)?)\s*(?:k|thousand)?', query_lower)
            if price_match:
                value = float(price_match.group(1).replace(',', ''))
                if 'k' in query_lower or 'thousand' in query_lower:
                    value *= 1000
                entities['target_price'] = value
            
            # Extract collection
            collections = ['bayc', 'bored ape', 'azuki', 'doodles', 'mutant', 'moonbirds', 'cryptopunks']
            for coll in collections:
                if coll in query_lower:
                    entities['collection'] = coll.upper().replace('BORED APE', 'BAYC')
                    break
            
            return NLPIntent(
                intent='conditional_buy',
                confidence=0.9,
                entities=entities,
                reasoning='Regex: Conditional buy pattern detected (buy/purchase + if/when)'
            )
        
        # Set alert (only if NOT a buy query)
        if re.search(r'(alert|notify|tell me when|let me know)', query_lower):
            entities = {}
            
            # Extract condition
            if re.search(r'(drop|fall|below|under|less than|<)', query_lower):
                entities['condition'] = 'below'
            elif re.search(r'(rise|above|over|more than|>)', query_lower):
                entities['condition'] = 'above'
            
            # Extract value
            value_match = re.search(r'\$?(\d+(?:,\d+)?(?:\.\d+)?)\s*(?:k|thousand)?', query_lower)
            if value_match:
                value = float(value_match.group(1).replace(',', ''))
                if 'k' in query_lower or 'thousand' in query_lower:
                    value *= 1000
                entities['value'] = value
            
            # Extract percentage
            pct_match = re.search(r'(\d+)\s*%', query_lower)
            if pct_match:
                entities['percentage'] = float(pct_match.group(1))
            
            # Extract collection/asset
            collections = ['bayc', 'bored ape', 'azuki', 'cro', 'btc', 'eth']
            for coll in collections:
                if coll in query_lower:
                    entities['asset'] = coll.upper()
                    break
            
            return NLPIntent(
                intent='set_alert',
                confidence=0.8,
                entities=entities,
                reasoning='Regex: Alert pattern detected'
            )
        
        # Buy
        if re.search(r'(buy|purchase|get|acquire)', query_lower):
            entities = {}
            
            # Extract quantity
            qty_match = re.search(r'(\d+)\s*(?:nft|token|piece)', query_lower)
            if qty_match:
                entities['quantity'] = int(qty_match.group(1))
            
            return NLPIntent(
                intent='buy',
                confidence=0.75,
                entities=entities,
                reasoning='Regex: Buy pattern detected'
            )
        
        # Help
        if re.search(r'(help|what can you|how to|guide|tutorial)', query_lower):
            return NLPIntent(
                intent='help',
                confidence=0.9,
                entities={},
                reasoning='Regex: Help pattern detected'
            )
        
        # Unknown
        return NLPIntent(
            intent='unknown',
            confidence=0.3,
            entities={},
            reasoning='No clear pattern detected'
        )
    
    def is_available(self) -> bool:
        """Check if Groq service is available"""
        return self.client is not None
    
    def get_status(self) -> Dict[str, Any]:
        """Get service status"""
        return {
            'service': 'groq',
            'available': self.is_available(),
            'model': self.model if self.is_available() else None,
            'fallback': 'regex' if not self.is_available() else None
        }


# Global singleton
_groq_service = None

def get_groq_service(api_key: Optional[str] = None) -> GroqNLPService:
    """Get or create global Groq service"""
    global _groq_service
    if _groq_service is None:
        _groq_service = GroqNLPService(api_key=api_key)
    return _groq_service


# Demo
async def demo():
    """Demo: Test Groq NLP understanding"""
    print("🤖 Groq NLP Service Demo\n")
    
    service = get_groq_service()
    print(f"Status: {service.get_status()}\n")
    
    # Test queries
    queries = [
        "Show me cheap NFTs under $100",
        "Find tokenized real estate",
        "What's the price of CRO?",
        "Alert me when BAYC drops below 10,000",
        "I want to invest in something safe",
        "Buy 2 NFTs from the Azuki collection",
        "Help me get started"
    ]
    
    for query in queries:
        print(f"Query: {query}")
        intent = await service.understand_query(query)
        print(f"  Intent: {intent.intent} ({intent.confidence:.0%} confidence)")
        print(f"  Entities: {intent.entities}")
        print(f"  Reasoning: {intent.reasoning}\n")


if __name__ == "__main__":
    asyncio.run(demo())
