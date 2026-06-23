import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from app.services.chat_service import ChatService
from app.models.chat_models import ChatMessage, ChatResponse
from app.utils.config import Config

class TestChatService:
    @pytest.fixture
    def chat_service(self):
        with patch('app.services.chat_service.QuadrantService'), \
                patch('app.services.chat_service.ChunkingService'):
            return ChatService()

    @pytest.fixture
    def sample_chat_history(self):
        return [
            ChatMessage(role="user", content="Hello"),
            ChatMessage(role="assistant", content="Hi there!"),
            ChatMessage(role="user", content="What is AI?")
        ]

    @pytest.mark.asyncio
    async def test_get_response_simple_query(self, chat_service, sample_chat_history):
        # Mock dependencies
        chat_service.quadrant_service.search_similar = AsyncMock(return_value=[
            {"content": "AI is artificial intelligence", "score": 0.9, "metadata": {}}
        ])
        chat_service._call_llm_api = AsyncMock(return_value="AI is a technology...")

        # Test
        response = await chat_service.get_response(
            query="What is AI?",
            session_id="test_session",
            chat_history=sample_chat_history
        )

        # Assertions
        assert isinstance(response, ChatResponse)
        assert response.content == "AI is a technology..."
        assert "query_complexity" in response.metadata
        assert response.metadata["query_complexity"] == "simple"

    @pytest.mark.asyncio
    async def test_get_response_complex_query(self, chat_service, sample_chat_history):
        # Mock dependencies
        chat_service.quadrant_service.search_similar = AsyncMock(return_value=[
            {"content": "Content 1", "score": 0.9, "metadata": {}},
            {"content": "Content 2", "score": 0.8, "metadata": {}}
        ])
        chat_service.chunking_service.combine_search_results = Mock(return_value="Combined content")
        chat_service.chunking_service.decompose_complex_query = Mock(return_value=["Query 1", "Query 2"])
        chat_service.chunking_service.combine_responses = Mock(return_value="Final response")
        chat_service._call_llm_api = AsyncMock(return_value="Response part")

        # Test
        response = await chat_service.get_response(
            query="Compare and analyze different AI approaches",
            session_id="test_session",
            chat_history=sample_chat_history
        )

        # Assertions
        assert isinstance(response, ChatResponse)
        assert response.metadata["query_complexity"] == "complex"

    def test_is_complex_query(self, chat_service):
        # Test complex queries
        assert chat_service._is_complex_query("Compare different approaches")
        assert chat_service._is_complex_query("Analyze the pros and cons")
        assert chat_service._is_complex_query("Explain in detail how this works")

        # Test simple queries
        assert not chat_service._is_complex_query("What is AI?")
        assert not chat_service._is_complex_query("Hello")

    def test_preprocess_query(self, chat_service, sample_chat_history):
        # Test query preprocessing with history
        processed = chat_service._preprocess_query("More details?", sample_chat_history)

        assert "Context:" in processed
        assert "Current question: More details?" in processed
        assert "What is AI?" in processed  # Should include recent user messages