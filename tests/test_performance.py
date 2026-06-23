import pytest
import asyncio
import time
from unittest.mock import AsyncMock, patch

from app.services.chat_service import ChatService

class TestPerformance:
    @pytest.mark.asyncio
    async def test_response_time(self):
        """Test response time is within acceptable limits"""
        with patch('app.services.chat_service.QuadrantService'), \
                patch('app.services.chat_service.ChunkingService'):

            service = ChatService()
            service.quadrant_service.search_similar = AsyncMock(return_value=[
                {"content": "Test", "score": 0.9, "metadata": {}}
            ])
            service._call_llm_api = AsyncMock(return_value="Response")

            start_time = time.time()

            response = await service.get_response(
                query="Test query",
                session_id="test",
                chat_history=[]
            )

            end_time = time.time()
            response_time = end_time - start_time

            # Response should be under 5 seconds
            assert response_time < 5.0
            assert response.content == "Response"

    @pytest.mark.asyncio
    async def test_concurrent_requests(self):
        """Test handling multiple concurrent requests"""
        with patch('app.services.chat_service.QuadrantService'), \
                patch('app.services.chat_service.ChunkingService'):

            service = ChatService()
            service.quadrant_service.search_similar = AsyncMock(return_value=[])
            service._call_llm_api = AsyncMock(return_value="Concurrent response")

            # Create multiple concurrent requests
            tasks = []
            for i in range(10):
                task = service.get_response(
                    query=f"Query {i}",
                    session_id=f"session_{i}",
                    chat_history=[]
                )
                tasks.append(task)

            # Execute all tasks concurrently
            start_time = time.time()
            responses = await asyncio.gather(*tasks)
            end_time = time.time()

            # All should complete
            assert len(responses) == 10
            assert all(r.content == "Concurrent response" for r in responses)

            # Should not take more than 10 seconds total
            assert (end_time - start_time) < 10.0