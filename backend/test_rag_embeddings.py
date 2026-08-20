from app.rag.loader import load_document
from app.rag.chunker import chunk_text
from app.rag.embeddings import embedding_service


text = load_document(
    "data/documents/test.txt"
)

chunks = chunk_text(
    text,
    chunk_size=200,
    chunk_overlap=50,
)

embeddings = embedding_service.embed_chunks(
    chunks
)

print("Total chunks:", len(chunks))
print("Total embeddings:", len(embeddings))

if embeddings:
    print(
        "Vector dimensions:",
        len(embeddings[0])
    )

    print(
        "First 5 values:",
        embeddings[0][:5]
    )