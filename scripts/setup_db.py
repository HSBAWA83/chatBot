#!/usr/bin/env python3
"""
Database and Quadrant DB setup script
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.utils.config import Config
from app.services.quadrant_service import QuadrantService
from app.models.database import Base
from sqlalchemy import create_engine

async def setup_database():
    """Setup SQL database tables"""
    print("Setting up SQL database...")

    config = Config()
    engine = create_engine(config.database_url)

    # Create all tables
    Base.metadata.create_all(engine)
    print("✅ SQL database tables created")

async def setup_quadrant():
    """Setup Quadrant DB collection"""
    print("Setting up Quadrant DB...")

    try:
        quadrant_service = QuadrantService()

        # Collection is created automatically in the service
        collection_info = await quadrant_service.get_collection_info()
        print(f"✅ Quadrant collection ready: {collection_info}")

    except Exception as e:
        print(f"❌ Error setting up Quadrant DB: {e}")
        return False

    return True

async def load_sample_data():
    """Load sample documents into Quadrant DB"""
    print("Loading sample data...")

    try:
        quadrant_service = QuadrantService()

        sample_documents = [
            {
                "content": "Artificial Intelligence (AI) is a branch of computer science that aims to create intelligent machines capable of performing tasks that typically require human intelligence.",
                "metadata": {
                    "title": "Introduction to AI",
                    "category": "technology",
                    "source": "sample_data"
                }
            },
            {
                "content": "Machine Learning is a subset of AI that enables computers to learn and improve from experience without being explicitly programmed for every task.",
                "metadata": {
                    "title": "Machine Learning Basics",
                    "category": "technology",
                    "source": "sample_data"
                }
            },
            {
                "content": "Natural Language Processing (NLP) is a field of AI that focuses on the interaction between computers and humans through natural language.",
                "metadata": {
                    "title": "NLP Overview",
                    "category": "technology",
                    "source": "sample_data"
                }
            }
        ]

        count = await quadrant_service.batch_add_documents(sample_documents)
        print(f"✅ Loaded {count} sample documents")

    except Exception as e:
        print(f"❌ Error loading sample data: {e}")

async def main():
    """Main setup function"""
    print("🚀 Starting chatbot setup...")

    # Setup database
    await setup_database()

    # Setup Quadrant DB
    success = await setup_quadrant()
    if not success:
        print("❌ Setup failed")
        return

    # Load sample data
    await load_sample_data()

    print("✅ Setup completed successfully!")
    print("\nNext steps:")
    print("1. Configure your .env file with API keys")
    print("2. Run: streamlit run app/main.py")

if __name__ == "__main__":
    asyncio.run(main())
