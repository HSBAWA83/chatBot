from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass
from app.models.chat_models import ChatMessage
from app.utils.config import Config

logger = logging.getLogger(__name__)

@dataclass
class ContextInfo:
    content: str
    score: float
    metadata: Dict[str, Any]
    source: Optional[str] = None

@dataclass
class PromptContext:
    query: str
    context: List[ContextInfo]
    chat_history: List[ChatMessage]
    query_type: str  # "simple", "complex", "no_context"
    metadata: Dict[str, Any]

class PromptService:
    """
    Advanced prompt engineering service for context-aware LLM interactions
    """
    
    def __init__(self):
        self.config = Config()
        
    def create_prompt(self, prompt_context: PromptContext) -> str:
        """
        Create a well-structured prompt based on context and query type
        """
        if prompt_context.query_type == "no_context":
            return self._create_no_context_prompt(prompt_context)
        elif prompt_context.query_type == "complex":
            return self._create_complex_query_prompt(prompt_context)
        else:
            return self._create_simple_query_prompt(prompt_context)
    
    def _create_simple_query_prompt(self, context: PromptContext) -> str:
        """
        Create prompt for simple, direct questions
        """
        formatted_context = self._format_context(context.context)
        formatted_history = self._format_chat_history(context.chat_history)
        
        prompt = self.config.simple_query_template.format(
            context=formatted_context,
            query=context.query
        )
        
        return self._add_context_metadata(prompt, context)
    
    def _create_complex_query_prompt(self, context: PromptContext) -> str:
        """
        Create prompt for complex, analytical questions
        """
        formatted_context = self._format_context(context.context)
        formatted_history = self._format_chat_history(context.chat_history)
        
        prompt = self.config.complex_query_template.format(
            context=formatted_context,
            query=context.query
        )
        
        return self._add_context_metadata(prompt, context)
    
    def _create_no_context_prompt(self, context: PromptContext) -> str:
        """
        Create prompt when no relevant context is found
        """
        formatted_history = self._format_chat_history(context.chat_history)
        
        prompt = self.config.no_context_template.format(
            query=context.query
        )
        
        return self._add_context_metadata(prompt, context)
    
    def _format_context(self, context_info: List[ContextInfo]) -> str:
        """
        Format context information with metadata and relevance scores
        """
        if not context_info:
            return "No relevant information found."
        
        formatted_parts = []
        for i, info in enumerate(context_info, 1):
            content = info.content.strip()
            score = info.score
            metadata = info.metadata
            
            # Build source information
            source_parts = []
            if self.config.include_metadata and metadata:
                if "title" in metadata:
                    source_parts.append(f"Title: {metadata['title']}")
                if "source" in metadata:
                    source_parts.append(f"Source: {metadata['source']}")
                if "date" in metadata:
                    source_parts.append(f"Date: {metadata['date']}")
                if "author" in metadata:
                    source_parts.append(f"Author: {metadata['author']}")
            
            # Add relevance score
            score_info = f" [Relevance: {score:.2f}]" if self.config.format_sources else ""
            
            # Format the context entry
            context_entry = f"{i}. {content}"
            if source_parts:
                context_entry += f" ({', '.join(source_parts)})"
            context_entry += score_info
            
            formatted_parts.append(context_entry)
        
        return "\n\n".join(formatted_parts)
    
    def _format_chat_history(self, messages: List[ChatMessage]) -> str:
        """
        Format chat history for context
        """
        if not messages:
            return "No previous conversation."
        
        formatted = []
        for msg in messages:
            role = "User" if msg.role.value == "user" else "Assistant"
            formatted.append(f"{role}: {msg.content}")
        
        return "\n".join(formatted)
    
    def _add_context_metadata(self, prompt: str, context: PromptContext) -> str:
        """
        Add metadata information to the prompt if configured
        """
        if not self.config.include_metadata:
            return prompt
        
        metadata_info = []
        if context.metadata:
            if "session_id" in context.metadata:
                metadata_info.append(f"Session: {context.metadata['session_id']}")
            if "query_complexity" in context.metadata:
                metadata_info.append(f"Query Type: {context.metadata['query_complexity']}")
            if "search_results_count" in context.metadata:
                metadata_info.append(f"Sources Found: {context.metadata['search_results_count']}")
        
        if metadata_info:
            prompt += f"\n\n[Context Metadata: {', '.join(metadata_info)}]"
        
        return prompt
    
    def create_system_message(self) -> Dict[str, str]:
        """
        Create system message for LLM conversation
        """
        return {
            "role": "system",
            "content": self.config.system_prompt
        }
    
    def create_messages_list(
        self, 
        prompt: str, 
        chat_history: List[ChatMessage],
        max_history: int = 3
    ) -> List[Dict[str, str]]:
        """
        Create the complete messages list for LLM API call
        """
        messages = [self.create_system_message()]
        
        # Add recent chat history
        recent_history = chat_history[-max_history:]
        for msg in recent_history:
            messages.append({
                "role": msg.role.value,  # Convert enum to string
                "content": msg.content
            })
        
        # Add current prompt
        messages.append({
            "role": "user",
            "content": prompt
        })
        
        return messages
    
    def analyze_query_complexity(self, query: str) -> Dict[str, Any]:
        """
        Analyze query complexity and provide insights
        """
        complexity_indicators = {
            "analytical": ["analyze", "compare", "evaluate", "assess", "examine"],
            "procedural": ["how to", "step by step", "process", "procedure"],
            "comprehensive": ["comprehensive", "detailed", "complete", "thorough"],
            "comparative": ["compare", "difference", "similar", "versus", "vs"],
            "list": ["list", "enumerate", "what are", "examples of"],
            "explanation": ["explain", "describe", "define", "what is"]
        }
        
        query_lower = query.lower()
        detected_types = []
        
        for query_type, indicators in complexity_indicators.items():
            if any(indicator in query_lower for indicator in indicators):
                detected_types.append(query_type)
        
        is_complex = len(detected_types) > 1 or any(
            query_type in ["analytical", "comprehensive", "comparative"] 
            for query_type in detected_types
        )
        
        return {
            "is_complex": is_complex,
            "detected_types": detected_types,
            "complexity_score": len(detected_types) / len(complexity_indicators),
            "recommended_template": "complex" if is_complex else "simple"
        }
    
    def enhance_query_with_context(self, query: str, chat_history: List[ChatMessage]) -> str:
        """
        Enhance query with context from recent conversation
        """
        if not chat_history:
            return query
        
        # Extract recent user messages for context
        recent_user_messages = [
            msg.content for msg in chat_history[-3:] 
            if msg.role.value == "user"
        ]
        
        if recent_user_messages:
            context = " ".join(recent_user_messages[-2:])  # Last 2 user messages
            enhanced_query = f"Context: {context}\nCurrent Question: {query}"
            return enhanced_query
        
        return query 