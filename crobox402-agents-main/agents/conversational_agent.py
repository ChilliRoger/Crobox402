"""
Conversational Agent - Natural Language Interface (UPGRADED)
Handles user queries, coordinates specialized agents, returns structured responses
Now with Groq-powered NLP for intelligent understanding!
"""

import re
import sys
import os
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import asyncio

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.groq_service import get_groq_service, NLPIntent
    from backend.price_service import get_price_service
    DYNAMIC_SERVICES_AVAILABLE = True
except ImportError:
    DYNAMIC_SERVICES_AVAILABLE = False
    print("⚠️ Dynamic services not available, using fallback mode")


@dataclass
class Intent:
    """User intent classification"""
    type: str  # "search", "buy", "alert", "check_price", "monitor"
    entities: Dict[str, Any]  # Extracted entities (asset_type, price, condition, etc.)
    confidence: float  # 0.0 to 1.0
    original_query: str


@dataclass
class AgentResponse:
    """Structured response from conversational agent"""
    response: str  # Natural language response
    intent: Intent  # Detected intent
    assets: Optional[List[Dict]] = None  # Asset results
    monitor: Optional[Dict] = None  # Monitor configuration
    action: Optional[str] = None  # Suggested action
    metadata: Optional[Dict] = None  # Additional data


class IntentClassifier:
    """Simple rule-based intent classifier (can be replaced with ML model)"""
    
    # Intent patterns (order matters - more specific patterns first!)
    PATTERNS = {
        # Most specific patterns first
        "conditional_buy": [
            r"\b(buy|purchase)\b.*\b(if|when)\b",  # "buy if" or "purchase when"
            r"\b(buy|purchase)\b.*(below|above|drops|rises)",  # "buy below $X"
            r"\b(auto|automatically)\b.*(buy|purchase)",  # "automatically buy"
            r"\b(buy|purchase)\b.*\b(condition|trigger)",  # "buy on condition"
        ],
        "set_alert": [
            r"\b(alert|notify|tell me|let me know)\b.*\b(when|if)\b",  # "alert me when"
            r"\bset\b.*\balert\b",  # "set alert"
            r"\bmonitor\b.*\bprice\b",  # "monitor price"
        ],
        # Then less specific patterns
        "check_price": [
            r"(what|check|get).*price",
            r"how much.*cost",
            r"floor price",
            r"(cro|eth|btc).*price",
        ],
        "search_nft": [
            r"(show|find|get|search|list).*nft",
            r"nft.*under.*\$?(\d+)",
            r"cheap.*nft",
        ],
        "search_rwa": [
            r"(show|find|get|search|list).*rwa",
            r"(real world asset|tokenized|real estate|gold|oil|bond)",
            r"rwa.*under.*\$?(\d+)",
        ],
        "buy": [
            r"(buy|purchase|get).*this",
            r"i want to buy",
        ],
        "help": [
            r"^(help|what can you do|commands)",
        ],
    }
    
    def classify(self, query: str) -> Intent:
        """Classify user intent from query"""
        query_lower = query.lower()
        
        # Check each intent pattern
        # Priority is given to earlier patterns in the dict (more specific)
        best_intent = "help"
        best_confidence = 0.3
        entities = {}
        
        for intent_type, patterns in self.PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, query_lower)
                if match:
                    # Give higher confidence to patterns with capture groups
                    # and to earlier patterns (more specific)
                    confidence = 0.9 if match.groups() else 0.85
                    
                    # First match of a type wins (since dict is ordered by specificity)
                    if confidence > best_confidence:
                        best_intent = intent_type
                        best_confidence = confidence
                        entities = self._extract_entities(query_lower, match)
                        # Don't break - keep checking for even better matches
        
        return Intent(
            type=best_intent,
            entities=entities,
            confidence=best_confidence,
            original_query=query
        )
    
    def _extract_entities(self, query: str, match) -> Dict[str, Any]:
        """Extract entities from query"""
        entities = {}
        
        # Extract price
        price_match = re.search(r'\$?(\d+(?:\.\d+)?)', query)
        if price_match:
            entities["max_price"] = float(price_match.group(1))
        
        # Extract asset type
        if "nft" in query:
            entities["asset_type"] = "nft"
        elif any(word in query for word in ["rwa", "real world", "tokenized", "real estate", "gold", "oil"]):
            entities["asset_type"] = "rwa"
        
        # Extract collection names
        if "bayc" in query or "bored ape" in query:
            entities["collection"] = "BAYC"
        elif "mayc" in query or "mutant" in query:
            entities["collection"] = "MAYC"
        
        # Extract condition (for alerts)
        condition_match = re.search(r'(below|under|drops|above|exceeds)\s*\$?(\d+(?:\.\d+)?)', query)
        if condition_match:
            operator = condition_match.group(1)
            value = float(condition_match.group(2))
            entities["condition"] = {
                "operator": "<" if operator in ["below", "under", "drops"] else ">",
                "value": value
            }
        
        # Extract percentage
        percent_match = re.search(r'(\d+)%', query)
        if percent_match:
            entities["percentage"] = int(percent_match.group(1))
        
        return entities


class ConversationalAgent:
    """Main conversational agent with Groq-powered NLP"""
    
    def __init__(self):
        self.classifier = IntentClassifier()
        self.conversation_history = []
        
        # Initialize dynamic services
        if DYNAMIC_SERVICES_AVAILABLE:
            self.groq_service = get_groq_service()
            self.price_service = get_price_service()
            print("✅ Conversational Agent initialized with Groq NLP + Live Prices")
        else:
            self.groq_service = None
            self.price_service = None
            print("⚠️ Conversational Agent initialized in fallback mode")
        
    async def process_message(self, message: str, context: Optional[Dict] = None) -> AgentResponse:
        """Process user message and return structured response"""
        
        # Use Groq for intent classification (or fallback to regex)
        if self.groq_service and self.groq_service.is_available():
            # Groq-powered understanding
            nlp_intent = await self.groq_service.understand_query(message)
            intent = Intent(
                type=nlp_intent.intent,
                entities=nlp_intent.entities,
                confidence=nlp_intent.confidence,
                original_query=message
            )
        else:
            # Fallback to regex classifier
            intent = self.classifier.classify(message)
        
        # Store in history
        self.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "message": message,
            "intent": intent.type
        })
        
        # Route to appropriate handler
        if intent.type == "search_nft":
            return await self._handle_search_nft(intent)
        elif intent.type == "search_rwa":
            return await self._handle_search_rwa(intent)
        elif intent.type == "check_price":
            return await self._handle_check_price(intent)
        elif intent.type == "set_alert":
            return await self._handle_set_alert(intent)
        elif intent.type == "conditional_buy":
            return await self._handle_conditional_buy(intent)
        elif intent.type == "buy":
            return await self._handle_buy(intent)
        elif intent.type == "help":
            return self._handle_help(intent)
        else:
            return self._handle_unknown(intent)
    
    async def _handle_search_nft(self, intent: Intent) -> AgentResponse:
        """Handle NFT search queries"""
        entities = intent.entities
        max_price = entities.get("max_price", 10000)
        collection = entities.get("collection")
        
        response_text = f"🔍 Searching for NFTs"
        if max_price < 10000:
            response_text += f" under ${max_price}"
        if collection:
            response_text += f" in {collection} collection"
        response_text += "..."
        
        # Get live floor prices from OpenSea
        assets = []
        if self.price_service:
            # If specific collection requested
            if collection:
                price_data = await self.price_service.get_nft_floor_price(collection)
                if price_data and price_data['price'] <= max_price:
                    assets.append({
                        "id": collection,
                        "type": "nft",
                        "name": f"{collection} Collection",
                        "floor_price": price_data['price'],
                        "floor_price_eth": price_data.get('price_eth'),
                        "change_24h": price_data.get('change_24h', 0),
                        "num_owners": price_data.get('num_owners'),
                        "source": "opensea_live"
                    })
            else:
                # Search popular collections under max price
                popular_collections = ['BAYC', 'MAYC', 'AZUKI', 'DOODLES', 'MOONBIRDS']
                for col in popular_collections:
                    price_data = await self.price_service.get_nft_floor_price(col)
                    if price_data and price_data['price'] <= max_price:
                        assets.append({
                            "id": col,
                            "type": "nft",
                            "name": f"{col} Collection",
                            "floor_price": price_data['price'],
                            "floor_price_eth": price_data.get('price_eth'),
                            "change_24h": price_data.get('change_24h', 0),
                            "num_owners": price_data.get('num_owners'),
                            "image_url": price_data.get('image_url'),
                            "opensea_url": price_data.get('opensea_url'),
                            "source": "opensea_live"
                        })
                        if len(assets) >= 5:  # Limit to top 5
                            break
        
        if not assets:
            response_text = f"No NFT collections found under ${max_price:,.2f}. Try increasing your budget!"
        else:
            response_text = f"Found {len(assets)} NFT collection(s) matching your criteria (LIVE from OpenSea)!"
        
        return AgentResponse(
            response=response_text,
            intent=intent,
            assets=assets,
            action="display_assets",
            metadata={"search_type": "nft", "max_price": max_price}
        )
    
    async def _handle_search_rwa(self, intent: Intent) -> AgentResponse:
        """Handle RWA search queries"""
        entities = intent.entities
        max_price = entities.get("max_price", 1000000)
        keywords = entities.get("keywords", [])
        
        response_text = f"🏠 Searching for Real World Assets"
        if max_price < 1000000:
            response_text += f" under ${max_price:,.0f}"
        response_text += "..."
        
        # Get live RWA prices if available
        assets = []
        rwa_ids = ['rwa_gold_001', 'rwa_apartment_001', 'rwa_bond_001']
        
        if self.price_service:
            for rwa_id in rwa_ids:
                price_data = await self.price_service.get_rwa_price(rwa_id)
                if price_data and price_data['price'] <= max_price:
                    # Map keywords
                    if keywords:
                        if 'gold' in keywords and 'gold' not in rwa_id.lower():
                            continue
                        if 'real estate' in keywords and 'apartment' not in rwa_id.lower():
                            continue
                        if 'bond' in keywords and 'bond' not in rwa_id.lower():
                            continue
                    
                    assets.append({
                        "id": rwa_id,
                        "name": rwa_id.replace('_', ' ').title(),
                        "price": price_data['price'],
                        "currency": "USD",
                        "type": "RWA",
                        "commodity": price_data.get('commodity', 'N/A'),
                        "amount": price_data.get('amount', 'N/A'),
                        "source": f"{price_data['source']}_live"
                    })
        
        if not assets:
            response_text = f"No RWA assets found under ${max_price:,.2f}. Try the gold, oil, or silver assets!"
        else:
            response_text = f"Found {len(assets)} RWA(s) matching your criteria (LIVE from Chainlink)!"
        
        return AgentResponse(
            response=response_text,
            intent=intent,
            assets=assets,
            action="display_assets",
            metadata={"search_type": "rwa", "max_price": max_price}
        )
    
    async def _handle_check_price(self, intent: Intent) -> AgentResponse:
        """Handle price check queries with LIVE data"""
        entities = intent.entities
        asset = entities.get("asset", "CRO").upper()
        
        # Get live price if service available
        if self.price_service:
            price_data = await self.price_service.get_crypto_price(asset)
            
            if price_data:
                response_text = (
                    f"💰 {asset} Price: ${price_data['price']:.6f}\n"
                    f"📊 24h Change: {price_data['change_24h']:+.2f}%\n"
                    f"📈 24h High: ${price_data.get('high_24h', 0):.6f}\n"
                    f"📉 24h Low: ${price_data.get('low_24h', 0):.6f}\n"
                    f"🔄 Source: {price_data['source']}"
                )
                
                return AgentResponse(
                    response=response_text,
                    intent=intent,
                    action="display_price",
                    metadata={
                        "asset": asset,
                        "price": price_data['price'],
                        "change_24h": price_data['change_24h'],
                        "source": price_data['source'],
                        "live": True
                    }
                )
        
        # If no live price available, return helpful message
        return AgentResponse(
            response=f"❌ Unable to fetch live price for {asset}. Please try CRO, BTC, ETH, or USDT.",
            intent=intent,
            metadata={"error": "price_unavailable"}
        )
    
    async def _handle_set_alert(self, intent: Intent) -> AgentResponse:
        """Handle alert creation"""
        entities = intent.entities
        condition = entities.get("condition")
        price = entities.get("price", entities.get("value", 0))
        
        # Handle both dict and string conditions from different NLP sources
        if isinstance(condition, dict):
            operator = condition.get("operator", "<")
            value = condition.get("value", price)
        elif isinstance(condition, str):
            # Groq returns condition as string like "below", "above"
            operator = "<" if "below" in condition.lower() or "drop" in condition.lower() else ">"
            value = price
        else:
            # Default condition
            operator = "<"
            value = price
        
        if not value:
            return AgentResponse(
                response="Please specify a price for the alert (e.g., 'when price drops below $50')",
                intent=intent
            )
        
        operator_text = "drops below" if operator == "<" else "exceeds"
        
        monitor_config = {
            "id": f"monitor_{datetime.now().timestamp():.0f}",
            "condition": f"price {operator_text} ${value}",
            "alert_type": "price_alert",
            "status": "active",
            "created_at": datetime.now().isoformat()
        }
        
        return AgentResponse(
            response=f"✅ Alert created! I'll notify you when the price {operator_text} ${value:,.0f}.",
            intent=intent,
            monitor=monitor_config,
            action="create_monitor"
        )
    
    async def _handle_buy(self, intent: Intent) -> AgentResponse:
        """Handle buy requests"""
        entities = intent.entities
        
        response_text = "To purchase an asset:\n"
        response_text += "1️⃣ Browse assets using 'Show me NFTs' or 'Show me RWAs'\n"
        response_text += "2️⃣ Click 'Buy Now' on the asset you want\n"
        response_text += "3️⃣ I'll create a payment and execute the transaction!"
        
        # If conditional buy ("buy if price drops")
        if entities.get("condition"):
            return await self._handle_set_alert(intent)
        
        return AgentResponse(
            response=response_text,
            intent=intent,
            action="guide_purchase"
        )
    
    async def _handle_conditional_buy(self, intent: Intent) -> AgentResponse:
        """Handle conditional purchase requests (e.g., 'Buy DOODLES if floor drops below $1200')"""
        entities = intent.entities
        collection = entities.get("collection")
        condition = entities.get("condition", {})
        max_price = condition.get("value", 0)
        operator = condition.get("operator", "<")
        
        # Extract collection from query if not found
        if not collection:
            query_upper = intent.original_query.upper()
            popular_collections = ['BAYC', 'MAYC', 'AZUKI', 'DOODLES', 'MOONBIRDS', 'CRYPTOPUNKS']
            for col in popular_collections:
                if col in query_upper:
                    collection = col
                    break
        
        # Get current price
        current_price = None
        if self.price_service and collection:
            price_data = await self.price_service.get_nft_floor_price(collection)
            if price_data:
                current_price = price_data['price']
        
        if not collection or not max_price:
            return AgentResponse(
                response="🤔 I need more details for your conditional purchase:\n"
                        "• Which NFT collection? (e.g., BAYC, DOODLES, AZUKI)\n"
                        "• At what price? (e.g., 'if floor drops below $1200')\n\n"
                        "Example: 'Buy DOODLES if floor drops below $1200'",
                intent=intent,
                action="request_details"
            )
        
        # Calculate estimated costs
        service_fee = 0.05 * 7  # 7 days monitoring
        execution_fee = 0.02
        estimated_total = max_price + execution_fee + service_fee
        
        # Prepare conditional purchase data
        condition_type = "below" if operator == "<" else "above"
        
        response_text = f"🎯 **Conditional Purchase Setup**\n\n"
        response_text += f"**Asset:** {collection} NFT\n"
        response_text += f"**Condition:** Floor price {condition_type} ${max_price:,.0f}\n"
        if current_price:
            response_text += f"**Current Floor:** ${current_price:,.0f}\n"
            if condition_type == "below" and current_price > max_price:
                savings = ((current_price - max_price) / current_price) * 100
                response_text += f"**Potential Savings:** {savings:.1f}% if condition triggers\n"
        response_text += f"\n**Costs:**\n"
        response_text += f"• Monitoring (7 days): {service_fee:.3f} CRO\n"
        response_text += f"• Execution fee: {execution_fee:.3f} CRO\n"
        response_text += f"• Max purchase amount: ${max_price:,.0f}\n"
        response_text += f"• **Estimated Total:** ${estimated_total:,.2f}\n\n"
        response_text += f"⚠️ **Risk Notice:**\n"
        response_text += f"• Purchase executes automatically when condition met\n"
        response_text += f"• Funds will be escrowed until execution or expiry\n"
        response_text += f"• Monitor active for 7 days\n\n"
        response_text += f"💳 **Payment required to activate** (x402 micro-payment)"
        
        # Prepare purchase configuration
        purchase_config = {
            "type": "conditional_purchase",
            "asset_type": "nft",
            "asset_id": collection,
            "condition_type": condition_type,
            "target_price": max_price,
            "max_purchase_amount": max_price,
            "service_fee": service_fee,
            "execution_fee": execution_fee,
            "duration_days": 7,
            "estimated_total": estimated_total,
            "current_price": current_price
        }
        
        return AgentResponse(
            response=response_text,
            intent=intent,
            action="setup_conditional_purchase",
            metadata=purchase_config
        )
    
    def _handle_help(self, intent: Intent) -> AgentResponse:
        """Handle help requests"""
        response_text = "🤖 **I can help you with:**\n\n"
        response_text += "💎 **Find NFTs** - 'Show me cheap NFTs under $100'\n"
        response_text += "🏠 **Browse RWAs** - 'Find tokenized real estate'\n"
        response_text += "📊 **Check Prices** - 'What's the BAYC floor price?'\n"
        response_text += "🔔 **Set Alerts** - 'Alert me when CRO drops below $0.10'\n"
        response_text += "💰 **Auto-Trade** - 'Buy this if price drops 10%'\n\n"
        response_text += "Just type naturally - I understand everyday language!"
        
        return AgentResponse(
            response=response_text,
            intent=intent,
            action="display_help"
        )
    
    def _handle_unknown(self, intent: Intent) -> AgentResponse:
        """Handle unknown intents"""
        response_text = "I'm not sure I understood that. Try asking:\n"
        response_text += "• 'Show me NFTs under $100'\n"
        response_text += "• 'What's the CRO price?'\n"
        response_text += "• 'Set an alert for BAYC'\n"
        response_text += "Or type 'help' to see all commands."
        
        return AgentResponse(
            response=response_text,
            intent=intent
        )


# Singleton instance
conversational_agent = ConversationalAgent()


async def handle_user_query(message: str, context: Optional[Dict] = None) -> Dict:
    """Main entry point for conversational interface"""
    response = await conversational_agent.process_message(message, context)
    
    # Convert to API response format
    return {
        "response": response.response,
        "intent": response.intent.type,
        "confidence": response.intent.confidence,
        "assets": response.assets,
        "monitor": response.monitor,
        "action": response.action,
        "timestamp": datetime.now().isoformat()
    }


# Demo function
async def demo_conversations():
    """Demo the conversational agent"""
    print("🤖 Crobox402 Conversational Agent Demo\n")
    
    queries = [
        "Show me cheap NFTs under $100",
        "Find tokenized real estate",
        "What's the CRO price?",
        "Alert me when BAYC drops below $10,000",
        "Buy this if price drops 10%",
        "Help",
    ]
    
    for query in queries:
        print(f"\n👤 User: {query}")
        response = await handle_user_query(query)
        print(f"🤖 Agent: {response['response']}")
        print(f"   Intent: {response['intent']} (confidence: {response['confidence']:.0%})")
        if response.get('assets'):
            print(f"   Assets: {len(response['assets'])} found")
        if response.get('monitor'):
            print(f"   Monitor: {response['monitor']['condition']}")
        print("-" * 60)


if __name__ == "__main__":
    asyncio.run(demo_conversations())
