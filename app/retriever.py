import json
import os
import faiss
from sentence_transformers import SentenceTransformer

# Initialize variables
model = None
index = None
catalog = []

def init_retriever():
    global model, index, catalog

    # Load model
    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")

    if not os.path.exists("data/catalog.json"):
        raise FileNotFoundError("catalog.json not found in data directory. Please run scraper.py first.")

    with open("data/catalog.json", "r") as f:
        catalog = json.load(f)

    if not catalog:
        index = faiss.IndexFlatIP(384) # all-MiniLM-L6-v2 dim is 384
        return

    texts = []
    for item in catalog:
        name = item.get("name", "")
        desc = item.get("description", "")
        levels = item.get("job_levels", [])
        test_type = item.get("test_type", "")

        text = f"{name}. {desc}. Job levels: {levels}. Type: {test_type}"
        texts.append(text)

    embeddings = model.encode(texts, normalize_embeddings=True)

    # Build FAISS inner product index
    d = embeddings.shape[1]
    index = faiss.IndexFlatIP(d)
    index.add(embeddings)

def search(query: str, top_k: int = 10) -> list[dict]:
    if index is None or not catalog:
        return []

    query_embed = model.encode([query], normalize_embeddings=True)
    D, I = index.search(query_embed, top_k)

    results = []
    for idx in I[0]:
        if idx >= 0 and idx < len(catalog):
            results.append(catalog[idx])

    return results
