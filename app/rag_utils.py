import os
import threading
import logging
from pathlib import Path
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer

_logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "all-MiniLM-L6-v2"

_logger.info(f"Model path: {MODEL_PATH}")

_vecdb = None
_model = None
_model_lock = threading.Lock()
_vecdb_lock = threading.Lock()

# lazy load the model and Qdrant client to avoid unnecessary initialization on import
def get_model():
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                _model = SentenceTransformer(
                    str(MODEL_PATH), 
                    local_files_only=True
                )
    return _model

def get_qdrant_client():
    global _vecdb
    if _vecdb is None:
        with _vecdb_lock:
            if _vecdb is None:
                qdrant_host = os.environ.get("QDRANT_HOST")
                qdrant_api_key = os.environ.get("QDRANT_API_KEY")
                _vecdb = QdrantClient(url=qdrant_host, api_key=qdrant_api_key)
    return _vecdb

def query_remedies(query, top_k=5):
    """
    Query the Qdrant vector database for remedies based on the input query.

    Args:
        query (str): The input query string.
        top_k (int): The number of top results to return.
    """
    # Initialize the Qdrant client
    client = get_qdrant_client()
    collection_name = os.environ.get("QDRANT_COLLECTION_NAME")

    # Load the sentence transformer model for embedding
    model = get_model()

    if not collection_name:
        raise ValueError("QDRANT_COLLECTION_NAME environment variable is not set.")
    if not model:
        raise ValueError("SentenceTransformer model is not loaded.")
    
    # Generate the embedding for the query
    _logger.info(f"Query: {query}")
    query_embedding = model.encode(query).tolist()

    # Perform the search in the Qdrant collection
    search_result = client.query_points(
        collection_name=collection_name,
        query=query_embedding,
        limit=top_k,
        # with_payload=True
    )

    # Extract and return the results
    results = []
    for point in search_result.points:
        p = point.payload
        result_data = {
            "score": point.score,
            "name": p.get("name"),
            "abbrevation": p.get("abbreviation"),
            "key_symptoms": p.get("key_symptoms"),
            "worse": p.get('modalities', {}).get('worse'),
            "better": p.get('modalities', {}).get('better'),
            "complementary": ', '.join(p.get('complementary', ['None']) or ['None']),
            "incompatible": ', '.join(p.get('incompatible', ['None']) or ['None']),
            "antidotes": ', '.join(p.get('antidotes', ['None']) or ['None']),
        }
        results.append(result_data)

    return results