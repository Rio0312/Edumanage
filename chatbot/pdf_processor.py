
import pymupdf

from .models import DocumentChunk
from .chunking import split_into_chunks
from .embedding_service import generate_embedding
from .vector_store import add_chunks, delete_document_chunks


def extract_text(pdf_path):
    text = ""

    pdf = pymupdf.open(pdf_path)

    for page in pdf:
        text += page.get_text() + "\n"

    pdf.close()

    return text


def process_document(document):

    text = extract_text(document.file.path)

    chunks = split_into_chunks(text)

    # Remove old chunks and embeddings if reprocessing
    document.chunks.all().delete()
    delete_document_chunks(document.id)

    embeddings = []

    for chunk in chunks:
        embedding = generate_embedding(chunk)
        embeddings.append(embedding)

    # Save chunks in Django database
    for index, chunk in enumerate(chunks):
        DocumentChunk.objects.create(
            document=document,
            content=chunk,
            chunk_index=index
        )

    # Save chunks and embeddings in ChromaDB
    if chunks:
        add_chunks(
            document.id,
            chunks,
            embeddings
        )

    return len(chunks)
