import streamlit as st
import asyncio
from typing import List, Dict, Any
from datetime import datetime

from app.services.chat_service import ChatService
from app.services.logging_service import LoggingService
from app.models.chat_models import ChatMessage, ChatSession, MessageRole
from app.utils.config import Config
from app.ui.components import ChatInterface, SidebarComponents
from app.ui.styles import load_custom_css

# Configure page
st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

class ChatbotApp:
    def __init__(self):
        self.config = Config()
        self.chat_service = ChatService()
        self.logging_service = LoggingService()
        self.chat_interface = ChatInterface()
        self.sidebar = SidebarComponents()

        # Initialize session state
        self._initialize_session_state()

    def _initialize_session_state(self):
        """Initialize Streamlit session state variables"""
        if "messages" not in st.session_state:
            st.session_state.messages = []
        if "session_id" not in st.session_state:
            st.session_state.session_id = self._generate_session_id()
        if "user_id" not in st.session_state:
            st.session_state.user_id = "default_user"

    def _generate_session_id(self) -> str:
        """Generate unique session ID"""
        return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    async def process_user_message(self, user_input: str) -> str:
        """Process user message and get response"""
        try:
            # Log user request
            await self.logging_service.log_request(
                session_id=st.session_state.session_id,
                user_id=st.session_state.user_id,
                message=user_input
            )

            # Get response from chat service
            response = await self.chat_service.get_response(
                query=user_input,
                session_id=st.session_state.session_id,
                chat_history=st.session_state.messages
            )

            # Log response
            await self.logging_service.log_response(
                session_id=st.session_state.session_id,
                response=response.content,
                metadata=response.metadata
            )

            return response.content

        except Exception as e:
            error_msg = f"Error processing message: {str(e)}"
            await self.logging_service.log_error(
                session_id=st.session_state.session_id,
                error=error_msg
            )
            return "I apologize, but I encountered an error. Please try again."

    def run(self):
        """Main application runner"""
        # Load custom CSS
        load_custom_css()

        # Sidebar
        self.sidebar.render()

        # Main chat interface
        st.title("🤖 AI Chatbot Assistant")
        st.markdown("Ask me anything! I'll search through our knowledge base to help you.")

        # Display chat messages
        self.chat_interface.display_chat_history(st.session_state.messages)

        # Chat input
        if prompt := st.chat_input("What would you like to know?"):
            # Add user message to chat history
            st.session_state.messages.append(ChatMessage(
                role=MessageRole.USER,
                content=prompt,
                timestamp=datetime.now()
            ))

            # Display user message
            with st.chat_message("user"):
                st.markdown(prompt)

            # Get and display assistant response
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    response = asyncio.run(self.process_user_message(prompt))
                    st.markdown(response)

                    # Add assistant message to chat history
                    st.session_state.messages.append(ChatMessage(
                        role=MessageRole.ASSISTANT,
                        content=response,
                        timestamp=datetime.now()
                    ))

def main():
    """Application entry point"""
    app = ChatbotApp()
    app.run()

if __name__ == "__main__":
    main()
