"""
Query Parser Agent - Natural Language Processing for Market Queries
Uses spaCy for NLP to interpret user queries about NFTs, RWAs, and tokenized assets
"""

import re
from typing import Dict, List, Optional
from dataclasses import dataclass
from loguru import logger

# Optional spaCy support
# Download with: python -m spacy download en_core_web_sm
try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
    SPACY_AVAILABLE = True
except (OSError, ImportError):
    logger.warning("spaCy not available. Install with: pip install spacy && python -m spacy download en_core_web_sm")
    nlp = None
    SPACY_AVAILABLE = False


@dataclass
class ParsedQuery:
    """Structured representation of a parsed user query"""
    intent: str  # buy, search, info, price
    asset_type: str  # nft, rwa, token, real_estate
    filters: Dict[str, any]
    raw_query: str
    confidence: float


class QueryParserAgent:
    """
    NLP-powered agent for parsing natural language market queries
    Examples:
    - "Find cheap tokenized real estate under $100"
    - "Buy NFTs from Bored Ape collection"
    - "Show me trending RWAs on Cronos"
    """
    
    def __init__(self):
        self.nlp = nlp if SPACY_AVAILABLE else None
        self.spacy_available = SPACY_AVAILABLE
        
        # Intent keywords
        self.intent_patterns = {
            'buy': ['buy', 'purchase', 'acquire', 'get'],
            'search': ['find', 'search', 'show', 'list', 'discover'],
            'info': ['info', 'details', 'about', 'tell me'],
            'price': ['price', 'cost', 'value', 'worth']
        }
        
        # Asset type keywords
        self.asset_patterns = {
            'nft': ['nft', 'non-fungible', 'collectible', 'digital art'],
            'rwa': ['rwa', 'real world asset', 'tokenized', 'real estate', 'property'],
            'token': ['token', 'coin', 'crypto', 'currency']
        }
        
        logger.info("QueryParserAgent initialized")
    
    def parse(self, query: str) -> ParsedQuery:
        """
        Parse a natural language query into structured format
        
        Args:
            query: User's natural language query
            
        Returns:
            ParsedQuery object with intent, asset type, and filters
        """
        logger.info(f"Parsing query: {query}")
        
        query_lower = query.lower()
        
        # Detect intent
        intent = self._detect_intent(query_lower)
        
        # Detect asset type
        asset_type = self._detect_asset_type(query_lower)
        
        # Extract filters
        filters = self._extract_filters(query_lower)
        
        # Calculate confidence (simple heuristic)
        confidence = self._calculate_confidence(intent, asset_type, filters)
        
        parsed = ParsedQuery(
            intent=intent,
            asset_type=asset_type,
            filters=filters,
            raw_query=query,
            confidence=confidence
        )
        
        logger.info(f"Parsed: intent={intent}, asset_type={asset_type}, filters={filters}")
        return parsed
    
    def _detect_intent(self, query: str) -> str:
        """Detect user intent from query"""
        for intent, keywords in self.intent_patterns.items():
            if any(keyword in query for keyword in keywords):
                return intent
        return 'search'  # Default intent
    
    def _detect_asset_type(self, query: str) -> str:
        """Detect asset type from query"""
        for asset_type, keywords in self.asset_patterns.items():
            if any(keyword in query for keyword in keywords):
                return asset_type
        return 'nft'  # Default asset type
    
    def _extract_filters(self, query: str) -> Dict[str, any]:
        """Extract filters like price, chain, collection name"""
        filters = {}
        
        # Price filters
        price_match = re.search(r'under\s+\$?(\d+(?:\.\d+)?)', query)
        if price_match:
            filters['max_price'] = float(price_match.group(1))
        
        price_match = re.search(r'above\s+\$?(\d+(?:\.\d+)?)', query)
        if price_match:
            filters['min_price'] = float(price_match.group(1))
        
        # Chain filters
        if 'cronos' in query:
            filters['chain'] = 'cronos'
        elif 'ethereum' in query:
            filters['chain'] = 'ethereum'
        elif 'polygon' in query:
            filters['chain'] = 'polygon'
        
        # Collection/project name extraction using spaCy
        if self.nlp and self.spacy_available:
            doc = self.nlp(query)
            for ent in doc.ents:
                if ent.label_ in ['ORG', 'PRODUCT']:
                    filters['collection'] = ent.text
                    break
        else:
            # Fallback: extract capitalized words as potential collection names
            capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', query)
            if capitalized and len(capitalized[0]) > 3:
                filters['collection'] = capitalized[0]
        
        # Extract quantity
        quantity_match = re.search(r'(\d+)\s+(?:nft|rwa|token)', query)
        if quantity_match:
            filters['quantity'] = int(quantity_match.group(1))
        
        # Trending/popular keywords
        if 'trending' in query or 'popular' in query:
            filters['trending'] = True
        
        if 'cheap' in query or 'affordable' in query:
            filters['sort_by'] = 'price_asc'
        
        return filters
    
    def _calculate_confidence(self, intent: str, asset_type: str, filters: Dict) -> float:
        """Calculate confidence score for the parse"""
        confidence = 0.5  # Base confidence
        
        # Boost if we have specific filters
        if filters:
            confidence += 0.1 * len(filters)
        
        # Boost if we detected collection name
        if 'collection' in filters:
            confidence += 0.2
        
        # Cap at 1.0
        return min(confidence, 1.0)
    
    def format_summary(self, parsed: ParsedQuery) -> str:
        """Format parsed query as human-readable summary"""
        summary = f"Intent: {parsed.intent.upper()}\n"
        summary += f"Asset Type: {parsed.asset_type.upper()}\n"
        summary += f"Confidence: {parsed.confidence:.2f}\n"
        
        if parsed.filters:
            summary += "Filters:\n"
            for key, value in parsed.filters.items():
                summary += f"  - {key}: {value}\n"
        
        return summary


# Test function
def test_query_parser():
    """Test the query parser with sample queries"""
    parser = QueryParserAgent()
    
    test_queries = [
        "Find cheap tokenized real estate under $100",
        "Buy 5 NFTs from Bored Ape collection",
        "Show me trending RWAs on Cronos",
        "What's the price of CryptoPunks?",
        "Search for affordable digital art above $50"
    ]
    
    print("\n" + "="*60)
    print("QUERY PARSER AGENT - TEST RESULTS")
    print("="*60 + "\n")
    
    for query in test_queries:
        print(f"Query: '{query}'")
        parsed = parser.parse(query)
        print(parser.format_summary(parsed))
        print("-" * 60 + "\n")


if __name__ == "__main__":
    test_query_parser()
