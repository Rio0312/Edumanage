
import chromadb
from django.conf import settings
from pathlib import Path


CHROMA_PATH = Path(settings.BASE_DIR) / "chroma_db"

client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name="edumanage_documents",
    metadata={"hnsw:space": "cosine"}
)


def add_chunks(document_id, chunks, embeddings):

    ids = [
        f"doc_{document_id}_chunk_{i}"
        for i in range(len(chunks))
    ]

    metadatas = [
        {
            "document_id": document_id,
            "chunk_index": i
        }
        for i in range(len(chunks))
    ]

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )


def search_chunks(query_embedding, n_results=5):

    if collection.count() == 0:
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    return results


def delete_document_chunks(document_id):

    collection.delete(
        where={"document_id": document_id}
    )
