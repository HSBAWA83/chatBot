import streamlit as st

def load_custom_css():
    """Load custom CSS styles for the UI"""
    st.markdown("""
        <style>
        /* Main container */
        .main {
            padding: 2rem;
        }
        
        /* Chat messages */
        .stChatMessage {
            padding: 1rem;
            border-radius: 10px;
            margin-bottom: 1rem;
        }
        
        .stChatMessage.user {
            background-color: #e6f3ff;
        }
        
        .stChatMessage.assistant {
            background-color: #f0f0f0;
        }
        
        /* Sidebar */
        .css-1d391kg {
            padding: 2rem 1rem;
        }
        
        /* Buttons */
        .stButton>button {
            border-radius: 20px;
            padding: 0.5rem 1rem;
        }
        
        /* Input fields */
        .stTextInput>div>div>input {
            border-radius: 20px;
        }
        
        /* Custom scrollbar */
        ::-webkit-scrollbar {
            width: 10px;
        }
        
        ::-webkit-scrollbar-track {
            background: #f1f1f1;
        }
        
        ::-webkit-scrollbar-thumb {
            background: #888;
            border-radius: 5px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: #555;
        }
        </style>
    """, unsafe_allow_html=True) 