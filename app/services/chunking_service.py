from typing import List, Dict, Any
import re
from dataclasses import dataclass

@dataclass
class TextChunk:
    content: str
    start_index: int
    end_index: int
    metadata: Dict[str, Any]

class ChunkingService:
    def __init__(self, chunk_size: int = 1000, overlap_size: int = 200):
        self.chunk_size = chunk_size
        self.overlap_size = overlap_size

    def chunk_text(self, text: str, metadata: Dict[str, Any] = None) -> List[TextChunk]:
        """
        Split text into overlapping chunks for better context preservation
        """
        if not text:
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            # Calculate end position
            end = min(start + self.chunk_size, text_length)

            # Try to break at sentence boundaries
            if end < text_length:
                # Look for sentence endings within the last 100 characters
                last_part = text[max(0, end - 100):end]
                sentence_ends = [m.end() for m in re.finditer(r'[.!?]\s+', last_part)]

                if sentence_ends:
                    # Use the last sentence ending
                    end = max(0, end - 100) + sentence_ends[-1]

            # Extract chunk
            chunk_content = text[start:end].strip()

            if chunk_content:
                chunks.append(TextChunk(
                    content=chunk_content,
                    start_index=start,
                    end_index=end,
                    metadata=metadata or {}
                ))

            # Move start position with overlap
            start = max(start + 1, end - self.overlap_size)

        return chunks

    def combine_search_results(
            self,
            search_results: list,
            max_length: int = 4000
    ) -> str:
        """
        Combine multiple search results into a coherent context.
        Accepts a list of dicts or dataclass objects with 'content' and 'score'.
        """
        combined_content = []
        current_length = 0

        # Helper to extract content and score from either dict or dataclass
        def get_content_and_score(result):
            if isinstance(result, dict):
                return result.get('content', ''), result.get('score', 0)
            else:
                return getattr(result, 'content', ''), getattr(result, 'score', 0)

        # Sort by relevance score
        sorted_results = sorted(
            search_results,
            key=lambda x: get_content_and_score(x)[1],
            reverse=True
        )

        for result in sorted_results:
            content, _ = get_content_and_score(result)

            # Check if adding this content would exceed max length
            if current_length + len(content) > max_length:
                remaining_space = max_length - current_length
                if remaining_space > 100:  # Only add if meaningful space left
                    content = content[:remaining_space] + "..."
                    combined_content.append(content)
                break

            combined_content.append(content)
            current_length += len(content)

        return "\n\n---\n\n".join(combined_content)

    def decompose_complex_query(self, query: str) -> List[str]:
        """
        Break down complex queries into simpler sub-queries
        """
        # Identify question patterns
        question_patterns = [
            r'what (?:is|are|was|were)',
            r'how (?:do|does|did|can|could)',
            r'why (?:is|are|do|does|did)',
            r'when (?:is|are|was|were|do|does|did)',
            r'where (?:is|are|was|were|do|does|did)',
            r'who (?:is|are|was|were)',
            r'which (?:is|are|was|were)'
        ]

        # Split by conjunctions and question words
        conjunctions = ['and', 'or', 'but', 'also', 'additionally', 'furthermore']

        sub_queries = []

        # Split by sentences first
        sentences = re.split(r'[.!?]+', query)

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            # Split by conjunctions
            parts = [sentence]
            for conj in conjunctions:
                new_parts = []
                for part in parts:
                    new_parts.extend([p.strip() for p in part.split(f' {conj} ')])
                parts = new_parts

            # Filter and clean parts
            for part in parts:
                part = part.strip()
                if len(part) > 10:  # Filter out very short parts
                    # Ensure it's a proper question
                    if not part.endswith('?'):
                        part += '?'
                    sub_queries.append(part)

        # If no decomposition found, return original query
        if not sub_queries:
            sub_queries = [query]

        return sub_queries[:5]  # Limit to 5 sub-queries max

    def combine_responses(self, original_query: str, response_parts: List[str]) -> str:
        """
        Combine multiple response parts into a coherent final response
        """
        if not response_parts:
            return "I couldn't generate a comprehensive response for your query."

        if len(response_parts) == 1:
            return response_parts[0]

        # Create structured response
        combined_response = f"Here's a comprehensive answer to your question:\n\n"

        for i, part in enumerate(response_parts, 1):
            if len(response_parts) > 1:
                combined_response += f"**Part {i}:**\n{part}\n\n"
            else:
                combined_response += part

        # Add summary if multiple parts
        if len(response_parts) > 2:
            combined_response += "**Summary:**\n"
            combined_response += self._generate_summary(response_parts)

        return combined_response

    def _generate_summary(self, response_parts: List[str]) -> str:
        """
        Generate a brief summary from multiple response parts
        """
        # Extract key points from each part
        key_points = []
        for part in response_parts:
            # Simple extraction of first sentence from each part
            sentences = re.split(r'[.!?]+', part)
            if sentences and len(sentences[0]) > 20:
                key_points.append(sentences[0].strip())

        if key_points:
            return " ".join(key_points[:3])  # Limit to 3 key points

        return "The above information provides a comprehensive overview of your query."

