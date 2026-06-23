from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass
from datetime import datetime

from app.services.quadrant_singleton import quadrant_service
from app.services.chunking_service import ChunkingService
from app.services.prompt_service import PromptService, PromptContext, ContextInfo
from app.models.chat_models import ChatMessage, ChatResponse
from app.utils.config import Config

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    content: str
    score: float
    metadata: Dict[str, Any]

class ChatService:
    def __init__(self):
        self.config = Config()
        self.quadrant_service = quadrant_service  # Use singleton instance
        self.chunking_service = ChunkingService()
        self.prompt_service = PromptService()  # New prompt service
        
        # Initialize OpenAI client with API key
        import openai
        openai.api_key = self.config.openai_api_key
        if not openai.api_key:
            raise ValueError("OpenAI API key not found in environment variables")

    async def get_response(
            self,
            query: str,
            session_id: str,
            chat_history: List[ChatMessage],
            max_history: int = None
    ) -> ChatResponse:
        """
        Generate response for user query using Quadrant DB and chat history
        """
        try:
            # Use configurable max history
            max_history = max_history or self.config.max_history_messages
            
            # Analyze query complexity using prompt service
            complexity_analysis = self.prompt_service.analyze_query_complexity(query)
            
            # Enhance query with context from chat history
            enhanced_query = self.prompt_service.enhance_query_with_context(query, chat_history)

            # Search relevant documents in Quadrant DB
            search_results = await self.quadrant_service.search_similar(
                query=enhanced_query,
                limit=self.config.search_limit
            )

            # Convert dict results to SearchResult dataclass instances
            search_results = [
                SearchResult(
                    content=doc.get("content", ""),
                    score=doc.get("score", 0),
                    metadata=doc.get("metadata", {})
                ) for doc in search_results
            ]

            # Filter results by score threshold
            filtered_results = [
                result for result in search_results 
                if result.score >= self.config.context_score_threshold
            ]

            # Convert to ContextInfo for prompt service
            context_info = [
                ContextInfo(
                    content=result.content,
                    score=result.score,
                    metadata=result.metadata
                ) for result in filtered_results
            ]

            # Determine query type and create prompt context
            if not filtered_results:
                query_type = "no_context"
            elif complexity_analysis["is_complex"]:
                query_type = "complex"
            else:
                query_type = "simple"

            # Create prompt context
            prompt_context = PromptContext(
                query=query,
                context=context_info,
                chat_history=chat_history[-max_history:],
                query_type=query_type,
                metadata={
                    "session_id": session_id,
                    "query_complexity": complexity_analysis["detected_types"],
                    "search_results_count": len(filtered_results),
                    "complexity_score": complexity_analysis["complexity_score"]
                }
            )

            # Generate response using enhanced prompt engineering
            response = await self._generate_response_with_prompt_service(prompt_context)

            return ChatResponse(
                content=response,
                metadata={
                    "search_results_count": len(filtered_results),
                    "query_complexity": query_type,
                    "session_id": session_id,
                    "timestamp": datetime.now().isoformat(),
                    "context_score_threshold": self.config.context_score_threshold,
                    "top_result_score": filtered_results[0].score if filtered_results else 0,
                    "complexity_analysis": complexity_analysis
                }
            )

        except Exception as e:
            logger.error(f"Error in get_response: {str(e)}")
            raise

    async def _generate_response_with_prompt_service(self, prompt_context: PromptContext) -> str:
        """
        Generate response using the enhanced prompt service
        """
        try:
            # Create optimized prompt using prompt service
            prompt = self.prompt_service.create_prompt(prompt_context)
            
            # Log the final prompt for LLM inference
            logger.info(f"LLM Final Prompt:\n{prompt}")
            
            # Create messages list for LLM API call
            messages = self.prompt_service.create_messages_list(
                prompt=prompt,
                chat_history=prompt_context.chat_history,
                max_history=3
            )

            # Call LLM API with enhanced parameters
            response = await self._call_llm_api_with_messages(messages)
            
            return response

        except Exception as e:
            logger.error(f"Error generating response with prompt service: {str(e)}")
            return "I apologize, but I'm having trouble generating a response right now. Please try again."

    async def _call_llm_api_with_messages(self, messages: List[Dict[str, str]]) -> str:
        """
        Enhanced LLM API call with pre-formatted messages
        """
        from openai import AsyncOpenAI

        try:
            # Initialize the async client
            client = AsyncOpenAI(api_key=self.config.openai_api_key)
            
            # Make the API call with enhanced parameters
            response = await client.chat.completions.create(
                model=self.config.llm_model,
                messages=messages,
                max_tokens=self.config.max_response_tokens,
                temperature=self.config.config.get("llm", {}).get("temperature", 0.7),
                top_p=0.9,
                frequency_penalty=0.1,
                presence_penalty=0.1
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"LLM API call failed: {str(e)}")
            return "I apologize, but I'm having trouble generating a response right now. Please try again."

    # Legacy methods for backward compatibility
    def _is_complex_query(self, query: str) -> bool:
        """
        Legacy method - now uses prompt service analysis
        """
        complexity_analysis = self.prompt_service.analyze_query_complexity(query)
        return complexity_analysis["is_complex"]

    async def _call_llm_api(self, prompt: str, chat_history: List[ChatMessage]) -> str:
        """
        Legacy method - now uses enhanced prompt service
        """
        # Create a simple prompt context for backward compatibility
        prompt_context = PromptContext(
            query="",
            context=[],
            chat_history=chat_history,
            query_type="simple",
            metadata={}
        )
        
        # Override the prompt
        messages = self.prompt_service.create_messages_list(prompt, chat_history)
        return await self._call_llm_api_with_messages(messages)

