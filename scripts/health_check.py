#!/usr/bin/env python3
"""
Health check script for the chatbot application
"""

import asyncio
import sys
import requests
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.utils.config import Config
from app.services.quadrant_service import QuadrantService

class HealthChecker:
    def __init__(self):
        self.config = Config()
        self.results = []

    async def check_quadrant_db(self):
        """Check Quadrant DB connectivity"""
        try:
            quadrant_service = QuadrantService()
            collection_info = await quadrant_service.get_collection_info()

            if collection_info:
                self.results.append(("✅ Quadrant DB", "Connected"))
                return True
            else:
                self.results.append(("❌ Quadrant DB", "No collection found"))
                return False

        except Exception as e:
            self.results.append(("❌ Quadrant DB", f"Error: {str(e)}"))
            return False

    def check_database_connection(self):
        """Check SQL database connectivity"""
        try:
            from sqlalchemy import create_engine
            engine = create_engine(self.config.database_url)

            with engine.connect() as conn:
                conn.execute("SELECT 1")

            self.results.append(("✅ SQL Database", "Connected"))
            return True

        except Exception as e:
            self.results.append(("❌ SQL Database", f"Error: {str(e)}"))
            return False

    def check_openai_api(self):
        """Check OpenAI API key"""
        if self.config.openai_api_key:
            self.results.append(("✅ OpenAI API Key", "Configured"))
            return True
        else:
            self.results.append(("❌ OpenAI API Key", "Not configured"))
            return False

    def check_streamlit_health(self, port=8501):
        """Check if Streamlit app is running"""
        try:
            response = requests.get(f"http://localhost:{port}/_stcore/health", timeout=5)
            if response.status_code == 200:
                self.results.append(("✅ Streamlit App", "Running"))
                return True
            else:
                self.results.append(("❌ Streamlit App", f"Status: {response.status_code}"))
                return False

        except requests.RequestException as e:
            self.results.append(("❌ Streamlit App", "Not running"))
            return False

    async def run_all_checks(self):
        """Run all health checks"""
        print("🏥 Running health checks...\n")

        # Database checks
        self.check_database_connection()
        await self.check_quadrant_db()

        # API checks
        self.check_openai_api()

        # Application checks
        self.check_streamlit_health()

        # Print results
        print("Health Check Results:")
        print("=" * 50)

        all_healthy = True
        for status, message in self.results:
            print(f"{status}: {message}")
            if "❌" in status:
                all_healthy = False

        print("=" * 50)

        if all_healthy:
            print("🎉 All systems healthy!")
            return True
        else:
            print("⚠️  Some issues detected. Please check the configuration.")
            return False

async def main():
    checker = HealthChecker()
    success = await checker.run_all_checks()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    asyncio.run(main())