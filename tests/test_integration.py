import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from app.main import ChatbotApp
from app.services.chat_service import ChatService
from app.services.quadrant_service import QuadrantService
from app.models.chat_models import ChatMessage, MessageRole

class TestIntegration:
    @pytest.fixture
    async def app(self):
        """Create test app instance"""
        with patch('streamlit.session_state', {}), \
                patch('app.services.quadrant_service.QdrantClient'), \
                patch('app.services.chat_service.openai'):
            app = ChatbotApp()
            return app

    @pytest.mark.asyncio
    async def test_full_conversation_flow(self, app):
        """Test complete conversation flow"""
        # Mock dependencies
        app.quadrant_service.search_similar = AsyncMock(return_value=[
            {
                "content": "Test content about AI",
                "score": 0.9,
                "metadata": {"title": "AI Guide"}
            }
        ])

        app.chat_service._call_llm_api = AsyncMock(return_value="AI is a fascinating field...")

        # Simulate user message
        response = await app.process_user_message("What is AI?")

        # Assertions
        assert isinstance(response, str)
        assert len(response) > 0
        assert "AI" in response or "artificial intelligence" in response.lower()

    @pytest.mark.asyncio
    async def test_error_handling(self, app):
        """Test error handling in conversation flow"""
        # Mock service to raise exception
        app.chat_service.get_response = AsyncMock(side_effect=Exception("Test error"))

        # Process message
        response = await app.process_user_message("Test query")

        # Should return error message
        assert "error" in response.lower()
        assert "try again" in response.lower()

    @pytest.mark.asyncio
    async def test_session_persistence(self, app):
        """Test session data persistence"""
        # Add messages to session
        messages = [
            ChatMessage(role=MessageRole.USER, content="Hello"),
            ChatMessage(role=MessageRole.ASSISTANT, content="Hi there!")
        ]

        # Simulate session state
        import streamlit as st
        st.session_state.messages = messages

        # Verify messages persist
        assert len(st.session_state.messages) == 2
        assert st.session_state.messages[0].content == "Hello"

class TestQuadrantIntegration:
    @pytest.mark.asyncio
    async def test_document_add_and_search(self):
        """Test adding documents and searching"""
        # This would require a test Quadrant instance
        # Mock for unit testing, but use real instance for integration testing

        with patch('app.services.quadrant_service.QdrantClient') as mock_client:
            # Setup mocks
            mock_client.return_value.search.return_value = [
                Mock(
                    score=0.9,
                    payload={"content": "Test content", "title": "Test"},
                    id="test_id"
                )
            ]

            service = QuadrantService()

            # Test search
            results = await service.search_similar("test query")

            assert len(results) > 0
            assert results[0]["score"] == 0.9