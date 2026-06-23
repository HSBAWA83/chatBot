import json
import uuid
from app.services.quadrant_service import QuadrantService

WMS_FILE = "wms_collection.jsonl"

if __name__ == "__main__":
    documents = []
    with open(WMS_FILE, "r") as f:
        for line in f:
            doc = json.loads(line)
            # Store original ID in metadata and use UUID for Qdrant
            metadata = doc.get("metadata", {})
            metadata["original_id"] = doc["id"]
            documents.append({
                "id": str(uuid.uuid4()),
                "content": doc["content"],
                "metadata": metadata
            })

    quadrant_service = QuadrantService()
    quadrant_service.upsert_documents(documents)
    print(f"Indexed {len(documents)} documents from {WMS_FILE} into Quadrant knowledge_base collection.")

