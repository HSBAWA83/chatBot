from app.services.quadrant_service import QuadrantService

# Singleton instance of QuadrantService to ensure embedding model is loaded only once
quadrant_service = QuadrantService()

