from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from openai import OpenAI
import os

# It's a good practice to use environment variables for API keys
# For this exercise, since we can't set env vars, the user will use their own key.
# client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
client = OpenAI()

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["OPTIONS", "POST"],
    allow_headers=["*"],
)

class SimilarityRequest(BaseModel):
    docs: List[str]
    query: str

class SimilarityResponse(BaseModel):
    matches: List[str]

def get_embeddings(texts: List[str], model="text-embedding-3-small"):
    """Gets embeddings for a list of texts."""
    try:
        response = client.embeddings.create(input=texts, model=model)
        return [item.embedding for item in response.data]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting embeddings: {str(e)}")


@app.post("/similarity", response_model=SimilarityResponse)
async def get_similarity(request: SimilarityRequest):
    if not request.docs or not request.query:
        raise HTTPException(status_code=400, detail="Docs and query cannot be empty")

    # Get embeddings for the query and all documents in a single call for the docs
    query_embedding_list = get_embeddings([request.query])
    doc_embeddings_list = get_embeddings(request.docs)

    if not query_embedding_list or not doc_embeddings_list:
        raise HTTPException(status_code=500, detail="Failed to generate embeddings.")

    query_embedding = np.array(query_embedding_list[0]).reshape(1, -1)
    doc_embeddings = np.array(doc_embeddings_list)

    # Compute cosine similarity
    similarities = cosine_similarity(query_embedding, doc_embeddings)[0]

    # Get the indices of the top 3 most similar documents
    # Ensure we don't request more indices than there are documents
    num_matches = min(3, len(request.docs))
    top_indices = np.argsort(similarities)[-num_matches:][::-1]

    # Get the actual documents based on the indices
    top_docs = [request.docs[i] for i in top_indices]

    return SimilarityResponse(matches=top_docs)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
