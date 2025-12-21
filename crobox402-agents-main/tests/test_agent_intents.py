"""
Comprehensive Agent Intent Testing with Mock APIs
Tests all intent patterns with mocked external services
"""
import pytest
import asyncio
import sys
import os
from unittest.mock import Mock, patch, AsyncMock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.conversational_agent import conversational_agent, Intent


class TestAgentIntents:
    """Test suite for agent intent detection and response generation"""
    
    @pytest.fixture
    def mock_opensea_client(self):
        """Mock OpenSea API responses"""
        mock = AsyncMock()
        mock.get_collection_stats.return_value = {
            "floor_price": 0.5,
            "total_volume": 1000,
            "num_owners": 500
        }
        mock.get_nfts.return_value = [
            {
                "identifier": "123",
                "collection": "test-collection",
                "name": "Test NFT #123",
                "image_url": "https://example.com/nft.png",
                "floor_price": 0.5
            }
        ]
        return mock
    
    @pytest.fixture
    def mock_coingecko_client(self):
        """Mock CoinGecko API responses"""
        mock = AsyncMock()
        mock.get_price.return_value = 0.08
        mock.search_coins.return_value = [
            {"id": "crypto-com-chain", "symbol": "cro", "name": "Cronos"}
        ]
        return mock
    
    @pytest.fixture
    def mock_purchase_service(self):
        """Mock x402 Purchase Service"""
        mock = AsyncMock()
        mock.create_purchase_intent.return_value = {
            "intent_id": "0x123abc...",
            "total_cost_tCRO": 7.51,
            "eip712_data": {
                "domain": {"name": "Crobox402PaymentGateway"},
                "types": {},
                "message": {}
            }
        }
        mock.validate_nft_availability.return_value = {
            "available": True,
            "price_tCRO": 7.5,
            "price_usd": 1500
        }
        return mock
    
    # ========================================
    # Test 1: Buy Specific NFT Intent
    # ========================================
    @pytest.mark.asyncio
    async def test_buy_specific_nft_intent(self, mock_opensea_client, mock_purchase_service):
        """Test: 'buy me lazy ape #123' should trigger buy_specific_nft"""
        with patch('agents.conversational_agent.get_opensea_client', return_value=mock_opensea_client), \
             patch('agents.conversational_agent.get_purchase_service', return_value=mock_purchase_service):
            
            query = "buy me lazy ape #123"
            response = await conversational_agent.process_message(
                query, 
                user_address="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
            )
            
            assert response.intent.type == "buy_specific_nft"
            assert response.intent.confidence >= 0.8
            assert "123" in str(response.intent.entities.get("token_id", ""))
            assert response.metadata is not None
            assert "intent_id" in response.metadata
            
            # Verify mock was called
            mock_purchase_service.validate_nft_availability.assert_called_once()
    
    # ========================================
    # Test 2: Conditional Purchase Intent
    # ========================================
    @pytest.mark.asyncio
    async def test_conditional_buy_intent(self, mock_opensea_client):
        """Test: 'buy doodles if floor drops below $1200' should trigger conditional_buy"""
        with patch('agents.opensea_mcp_client.OpenSeaMCPClient', return_value=mock_opensea_client):
            
            query = "buy doodles if floor drops below $1200"
            response = await conversational_agent.process_message(
                query,
                user_address="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
            )
            
            assert response.intent.type == "conditional_buy"
            assert response.intent.confidence >= 0.8
            assert "doodles" in str(response.intent.entities.get("asset", "")).lower()
            assert response.intent.entities.get("condition_type") == "below"
            assert response.intent.entities.get("target_price") == 1200.0
    
    # ========================================
    # Test 3: Price Check Intent
    # ========================================
    @pytest.mark.asyncio
    async def test_check_price_intent(self, mock_opensea_client):
        """Test: 'what's the BAYC floor price?' should trigger check_price"""
        with patch('agents.opensea_mcp_client.OpenSeaMCPClient', return_value=mock_opensea_client):
            
            query = "what's the BAYC floor price?"
            response = await conversational_agent.process_message(query)
            
            assert response.intent.type == "check_price"
            assert response.intent.confidence >= 0.7
            assert "bayc" in str(response.intent.entities.get("asset", "")).lower()
    
    # ========================================
    # Test 4: Search NFT Intent
    # ========================================
    @pytest.mark.asyncio
    async def test_search_nft_intent(self, mock_opensea_client):
        """Test: 'show me cheap NFTs under $100' should trigger search_nft"""
        with patch('agents.opensea_mcp_client.OpenSeaMCPClient', return_value=mock_opensea_client):
            
            query = "show me cheap NFTs under $100"
            response = await conversational_agent.process_message(query)
            
            assert response.intent.type == "search_nft"
            assert response.intent.confidence >= 0.7
            assert response.intent.entities.get("max_price") == 100
    
    # ========================================
    # Test 5: Set Alert Intent
    # ========================================
    @pytest.mark.asyncio
    async def test_set_alert_intent(self, mock_coingecko_client):
        """Test: 'alert me when CRO drops below $0.10' should trigger set_alert"""
        with patch('agents.coingecko_client.CoinGeckoClient', return_value=mock_coingecko_client):
            
            query = "alert me when CRO drops below $0.10"
            response = await conversational_agent.process_message(
                query,
                user_address="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
            )
            
            assert response.intent.type == "set_alert"
            assert response.intent.confidence >= 0.8
            assert "cro" in str(response.intent.entities.get("asset", "")).lower()
            assert response.intent.entities.get("condition_type") == "below"
            assert response.intent.entities.get("target_price") == 0.10
    
    # ========================================
    # Test 6: Help Intent
    # ========================================
    @pytest.mark.asyncio
    async def test_help_intent(self):
        """Test: 'help' should trigger help intent"""
        query = "help"
        response = await conversational_agent.process_message(query)
        
        assert response.intent.type == "help"
        assert "can help" in response.response.lower() or "commands" in response.response.lower()
    
    # ========================================
    # Test 7: Invalid Wallet Error
    # ========================================
    @pytest.mark.asyncio
    async def test_buy_without_wallet(self):
        """Test: Buy intent without wallet should return error"""
        query = "buy me lazy ape #123"
        response = await conversational_agent.process_message(query, user_address=None)
        
        assert "wallet" in response.response.lower() or "connect" in response.response.lower()
        assert response.action == "show_error" or "error" in response.response.lower()
    
    # ========================================
    # Test 8: Entity Extraction
    # ========================================
    @pytest.mark.asyncio
    async def test_entity_extraction_nft(self):
        """Test: Entity extraction for NFT collections"""
        test_cases = [
            ("buy lazy ape #123", {"collection": "lazy-ape-yacht-club", "token_id": 123}),
            ("show me doodles", {"collection": "doodles-official"}),
            ("BAYC floor price", {"asset": "bayc"}),
        ]
        
        for query, expected_entities in test_cases:
            response = await conversational_agent.process_message(query)
            
            for key, expected_value in expected_entities.items():
                actual_value = response.intent.entities.get(key)
                assert actual_value == expected_value, \
                    f"Query '{query}': Expected {key}={expected_value}, got {actual_value}"
    
    # ========================================
    # Test 9: Confidence Scoring
    # ========================================
    @pytest.mark.asyncio
    async def test_confidence_scoring(self):
        """Test: Confidence scores are reasonable"""
        high_confidence_queries = [
            "buy me lazy ape #123",
            "alert me when CRO drops below $0.10",
            "what's the BAYC floor price?"
        ]
        
        for query in high_confidence_queries:
            response = await conversational_agent.process_message(query)
            assert response.intent.confidence >= 0.7, \
                f"Query '{query}' has low confidence: {response.intent.confidence}"
    
    # ========================================
    # Test 10: Response Metadata
    # ========================================
    @pytest.mark.asyncio
    async def test_response_metadata(self, mock_purchase_service):
        """Test: Responses include proper metadata for frontend"""
        with patch('agents.conversational_agent.get_purchase_service', return_value=mock_purchase_service):
            
            query = "buy me lazy ape #123"
            response = await conversational_agent.process_message(
                query,
                user_address="0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
            )
            
            # Should have metadata for purchase intent
            assert response.metadata is not None
            assert isinstance(response.metadata, dict)
            
            # Check for x402 purchase fields
            if "intent_id" in response.metadata:
                assert "eip712_data" in response.metadata or "tx_data" in response.metadata


# ========================================
# Run Tests
# ========================================
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])
