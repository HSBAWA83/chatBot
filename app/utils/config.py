import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path

class Config:
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or "config/config.yaml"
        self._load_config()
        self._load_env_variables()

    def _load_config(self):
        """Load configuration from YAML file"""
        try:
            config_path = Path(self.config_file)
            if config_path.exists():
                with open(config_path, 'r') as f:
                    self.config = yaml.safe_load(f)
            else:
                self.config = {}
        except Exception as e:
            print(f"Error loading config file: {e}")
            self.config = {}

    def _load_env_variables(self):
        """Load environment variables"""
        # Load from .env file if it exists
        from dotenv import load_dotenv
        load_dotenv()

    # Database settings
    @property
    def database_url(self) -> str:
        return os.getenv("DATABASE_URL", "sqlite:///chatbot.db")

    # Quadrant DB settings
    @property
    def quadrant_url(self) -> str:
        return os.getenv("QUADRANT_URL", "http://localhost:6333")

    @property
    def quadrant_api_key(self) -> Optional[str]:
        return os.getenv("QUADRANT_API_KEY")

    @property
    def quadrant_collection(self) -> str:
        return os.getenv("QUADRANT_COLLECTION", "knowledge_base")

    # LLM settings
    @property
    def openai_api_key(self) -> str:
        return os.getenv("OPENAI_API_KEY", "")

    @property
    def llm_model(self) -> str:
        return self.config.get("llm", {}).get("model", "gpt-3.5-turbo")

    @property
    def max_response_tokens(self) -> int:
        return self.config.get("llm", {}).get("max_tokens", 1000)

    # Embedding settings
    @property
    def embedding_model(self) -> str:
        return self.config.get("embedding", {}).get("model", "all-MiniLM-L6-v2")

    # Search settings
    @property
    def search_limit(self) -> int:
        return self.config.get("search", {}).get("limit", 5)

    @property
    def max_context_length(self) -> int:
        return self.config.get("search", {}).get("max_context_length", 4000)

    # Prompt Engineering settings
    @property
    def system_prompt(self) -> str:
        return self.config.get("prompts", {}).get("system_prompt", "You are a helpful AI assistant.")

    @property
    def context_template(self) -> str:
        return self.config.get("prompts", {}).get("context_template", "Context: {context}\nQuestion: {query}")

    @property
    def simple_query_template(self) -> str:
        return self.config.get("prompts", {}).get("simple_query_template", "Based on: {context}\nAnswer: {query}")

    @property
    def complex_query_template(self) -> str:
        return self.config.get("prompts", {}).get("complex_query_template", "Analyze: {query}\nContext: {context}")

    @property
    def no_context_template(self) -> str:
        return self.config.get("prompts", {}).get("no_context_template", "No context found for: {query}")

    # Context Processing settings
    @property
    def max_history_messages(self) -> int:
        return self.config.get("context", {}).get("max_history_messages", 5)

    @property
    def include_metadata(self) -> bool:
        return self.config.get("context", {}).get("include_metadata", True)

    @property
    def format_sources(self) -> bool:
        return self.config.get("context", {}).get("format_sources", True)

    @property
    def context_score_threshold(self) -> float:
        return self.config.get("context", {}).get("score_threshold", 0.3)

    @property
    def context_combine_strategy(self) -> str:
        return self.config.get("context", {}).get("combine_strategy", "weighted")

    # Logging settings
    @property
    def log_level(self) -> str:
        return os.getenv("LOG_LEVEL", "INFO")

    @property
    def log_file(self) -> str:
        return self.config.get("logging", {}).get("file", "logs/chatbot.log")