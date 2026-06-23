from typing import List, Dict, Any, Optional
import logging
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer
import numpy as np

from app.utils.config import Config

logger = logging.getLogger(__name__)

class QuadrantService:
    def __init__(self):
        self.config = Config()
        self.client = QdrantClient(
            url=self.config.quadrant_url,
            api_key=self.config.quadrant_api_key
        )
        self.collection_name = self.config.quadrant_collection
        self.embedding_model = SentenceTransformer(self.config.embedding_model)

        # Initialize collection if it doesn't exist
        self._ensure_collection_exists()

    def _ensure_collection_exists(self):
        """Create collection if it doesn't exist"""
        try:
            collections = self.client.get_collections()
            collection_names = [col.name for col in collections.collections]

            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.embedding_model.get_sentence_embedding_dimension(),
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")

        except Exception as e:
            logger.error(f"Error ensuring collection exists: {str(e)}")
            raise

    async def search_similar(
            self,
            query: str,
            limit: int = 5,
            score_threshold: float = 0.3,
            filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents in Quadrant DB
        """
        try:
            # Generate embedding for query
            query_embedding = self.embedding_model.encode(query).tolist()

            # Prepare filters if provided
            query_filter = None
            if filters:
                query_filter = Filter(
                    must=[
                        FieldCondition(
                            key=key,
                            match=MatchValue(value=value)
                        ) for key, value in filters.items()
                    ]
                )

            # Search in Quadrant
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=query_filter
            )

            # Format results
            formatted_results = []
            for result in search_results:
                formatted_results.append({
                    "content": result.payload.get("content", ""),
                    "score": result.score,
                    "metadata": {
                        "id": result.id,
                        "source": result.payload.get("source", ""),
                        "title": result.payload.get("title", ""),
                        "category": result.payload.get("category", ""),
                        **result.payload
                    }
                })

            logger.info(f"Found {len(formatted_results)} similar documents for query")
            return formatted_results

        except Exception as e:
            logger.error(f"Error searching Quadrant DB: {str(e)}")
            return []

    async def add_document(
            self,
            content: str,
            metadata: Dict[str, Any],
            doc_id: Optional[str] = None
    ) -> bool:
        """
        Add a document to Quadrant DB
        """
        try:
            # Generate embedding
            embedding = self.embedding_model.encode(content).tolist()

            # Prepare point
            point = PointStruct(
                id=doc_id or self._generate_id(),
                vector=embedding,
                payload={
                    "content": content,
                    **metadata
                }
            )

            # Insert into collection
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )

            logger.info(f"Added document to Quadrant DB: {doc_id}")
            return True

        except Exception as e:
            logger.error(f"Error adding document to Quadrant DB: {str(e)}")
            return False

    async def batch_add_documents(
            self,
            documents: List[Dict[str, Any]]
    ) -> int:
        """
        Add multiple documents to Quadrant DB
        """
        try:
            points = []
            for doc in documents:
                content = doc["content"]
                metadata = doc.get("metadata", {})
                doc_id = doc.get("id")

                # Generate embedding
                embedding = self.embedding_model.encode(content).tolist()

                # Create point
                point = PointStruct(
                    id=doc_id or self._generate_id(),
                    vector=embedding,
                    payload={
                        "content": content,
                        **metadata
                    }
                )
                points.append(point)

            # Batch insert
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )

            logger.info(f"Added {len(points)} documents to Quadrant DB")
            return len(points)

        except Exception as e:
            logger.error(f"Error batch adding documents: {str(e)}")
            return 0

    def upsert_documents(self, documents: List[Dict[str, Any]]):
        """
        Upsert a list of documents into the Quadrant collection.
        Each document should have 'id', 'content', and 'metadata'.
        """
        try:
            points = []
            for doc in documents:
                embedding = self.embedding_model.encode(doc["content"]).tolist()
                points.append(
                    PointStruct(
                        id=doc["id"],
                        vector=embedding,
                        payload={
                            "content": doc["content"],
                            **doc.get("metadata", {})
                        }
                    )
                )
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            logger.info(f"Upserted {len(points)} documents into collection {self.collection_name}")
        except Exception as e:
            logger.error(f"Error upserting documents: {str(e)}")
            raise

    def _generate_id(self) -> str:
        """Generate unique ID for documents"""
        import uuid
        return str(uuid.uuid4())

    async def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": self.collection_name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count,
                "status": info.status
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {str(e)}")
            return {}
