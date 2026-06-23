import streamlit as st
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models.chat_models import ChatMessage, MessageRole

class ChatInterface:
    def __init__(self):
        self.message_container = None

    def display_chat_history(self, messages: List[ChatMessage]):
        """Display chat history with proper formatting"""
        for message in messages:
            with st.chat_message(message.role.value):
                st.markdown(message.content)

                # Show metadata if available
                if message.metadata and st.session_state.get("show_metadata", False):
                    with st.expander("Message Details"):
                        st.json(message.metadata)

    def display_typing_indicator(self):
        """Show typing indicator"""
        with st.chat_message("assistant"):
            st.markdown("🤔 Thinking...")

    def display_error_message(self, error: str):
        """Display error message"""
        st.error(f"❌ {error}")

    def display_sources(self, sources: List[Dict[str, Any]]):
        """Display source information"""
        if sources:
            with st.expander("📚 Sources"):
                for i, source in enumerate(sources, 1):
                    st.markdown(f"**Source {i}:**")
                    st.markdown(f"- **Score:** {source.get('score', 'N/A')}")
                    st.markdown(f"- **Title:** {source.get('title', 'N/A')}")
                    st.markdown(f"- **Content Preview:** {source.get('content', '')[:200]}...")
                    st.markdown("---")

class SidebarComponents:
    def render(self):
        """Render sidebar components"""
        with st.sidebar:
            st.title("🤖 Chat Settings")

            # Session information
            self._render_session_info()

            # Search settings
            self._render_search_settings()

            # Chat controls
            self._render_chat_controls()

            # Analytics
            self._render_analytics()

            # Export options
            self._render_export_options()

    def _render_session_info(self):
        """Render session information"""
        st.subheader("📊 Session Info")

        if "session_id" in st.session_state:
            st.info(f"**Session ID:** {st.session_state.session_id}")
            st.info(f"**Messages:** {len(st.session_state.get('messages', []))}")

        # User ID input
        user_id = st.text_input(
            "User ID",
            value=st.session_state.get("user_id", "default_user"),
            help="Identify yourself for personalized responses"
        )
        if user_id != st.session_state.get("user_id"):
            st.session_state.user_id = user_id
            st.rerun()

    def _render_search_settings(self):
        """Render search configuration"""
        st.subheader("🔍 Search Settings")

        # Search limit
        search_limit = st.slider(
            "Max Search Results",
            min_value=1,
            max_value=20,
            value=st.session_state.get("search_limit", 5),
            help="Number of documents to retrieve from knowledge base"
        )
        st.session_state.search_limit = search_limit

        # Score threshold
        score_threshold = st.slider(
            "Relevance Threshold",
            min_value=0.0,
            max_value=1.0,
            value=st.session_state.get("score_threshold", 0.7),
            step=0.1,
            help="Minimum similarity score for search results"
        )
        st.session_state.score_threshold = score_threshold

        # Show metadata toggle
        show_metadata = st.checkbox(
            "Show Message Metadata",
            value=st.session_state.get("show_metadata", False)
        )
        st.session_state.show_metadata = show_metadata

    def _render_chat_controls(self):
        """Render chat control buttons"""
        st.subheader("💬 Chat Controls")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("🗑️ Clear Chat", use_container_width=True):
                st.session_state.messages = []
                st.rerun()

        with col2:
            if st.button("🔄 New Session", use_container_width=True):
                st.session_state.messages = []
                st.session_state.session_id = self._generate_session_id()
                st.rerun()

    def _render_analytics(self):
        """Render basic analytics"""
        st.subheader("📈 Analytics")

        if "messages" in st.session_state:
            messages = st.session_state.messages
            user_messages = [m for m in messages if m.role == MessageRole.USER]
            assistant_messages = [m for m in messages if m.role == MessageRole.ASSISTANT]

            col1, col2 = st.columns(2)
            with col1:
                st.metric("User Messages", len(user_messages))
            with col2:
                st.metric("Bot Responses", len(assistant_messages))

            # Average message length
            if user_messages:
                avg_length = sum(len(m.content) for m in user_messages) / len(user_messages)
                st.metric("Avg Message Length", f"{avg_length:.0f} chars")

    def _render_export_options(self):
        """Render export options"""
        st.subheader("📤 Export")

        if st.session_state.get("messages"):
            # Export as JSON
            if st.button("📄 Export as JSON", use_container_width=True):
                chat_data = {
                    "session_id": st.session_state.session_id,
                    "user_id": st.session_state.user_id,
                    "messages": [msg.to_dict() for msg in st.session_state.messages],
                    "exported_at": datetime.now().isoformat()
                }

                st.download_button(
                    label="💾 Download JSON",
                    data=str(chat_data),
                    file_name=f"chat_export_{st.session_state.session_id}.json",
                    mime="application/json"
                )

    def _generate_session_id(self) -> str:
        """Generate new session ID"""
        return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

class FileUploadComponent:
    def render(self):
        """Render file upload interface"""
        st.subheader("📁 Upload Documents")

        uploaded_files = st.file_uploader(
            "Upload documents to add to knowledge base",
            type=['txt', 'pdf', 'docx', 'md'],
            accept_multiple_files=True,
            help="Supported formats: TXT, PDF, DOCX, Markdown"
        )

        if uploaded_files:
            for file in uploaded_files:
                if st.button(f"Process {file.name}", key=f"process_{file.name}"):
                    with st.spinner(f"Processing {file.name}..."):
                        # Process file and add to knowledge base
                        success = self._process_uploaded_file(file)
                        if success:
                            st.success(f"✅ {file.name} added to knowledge base")
                        else:
                            st.error(f"❌ Failed to process {file.name}")

    def _process_uploaded_file(self, file) -> bool:
        """Process uploaded file and add to Quadrant DB"""
        try:
            # Extract text based on file type
            content = self._extract_text_from_file(file)

            if content:
                # Add to Quadrant DB via service
                # This would need to be implemented based on your specific setup
                return True

            return False

        except Exception as e:
            st.error(f"Error processing file: {str(e)}")
            return False

    def _extract_text_from_file(self, file) -> str:
        """Extract text content from uploaded file"""
        # Implement text extraction based on file type
        # This is a simplified version - you'd want more robust text extraction

        if file.type == "text/plain":
            return str(file.read(), "utf-8")
        elif file.type == "application/pdf":
            # Use PyPDF2 or similar
            pass
        elif file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            # Use python-docx
            pass

        return ""