from openai import OpenAI
from dotenv import load_dotenv
import os

def test_api_key():
    # Load environment variables from .env file
    load_dotenv()
    
    # Get the API key
    api_key = os.getenv('OPENAI_API_KEY')
    
    if not api_key:
        print("❌ Error: OPENAI_API_KEY not found in .env file")
        return
    
    print(f"API Key found: {api_key[:6]}...{api_key[-4:]}")
    
    try:
        # Initialize the client
        client = OpenAI(api_key=api_key)
        
        # Make a simple test request
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Say 'Hello, testing 1-2-3'"}],
            max_tokens=10
        )
        
        print("✅ API Key is valid! Response received:")
        print(response.choices[0].message.content)
        
    except Exception as e:
        print("❌ Error testing API key:")
        print(str(e))

if __name__ == "__main__":
    test_api_key() 