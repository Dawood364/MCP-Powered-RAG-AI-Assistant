from app.rag.loader import load_document
from app.rag.chunker import chunk_text
from app.rag.vector_store import vector_store


# Load document
text = load_document(
    "data/documents/test.txt"
)

# Create chunks
chunks = chunk_text(
    text,
    chunk_size=200,
    chunk_overlap=50,
)

# Store chunks
added = vector_store.add_chunks(
    chunks=chunks,
    source="test.txt",
)

print("Chunks added:", added)
print("Total stored:", vector_store.count())


# Search
results = vector_store.search(
    "What framework does the backend use?",
    top_k=3,
)

print()
print("========== SEARCH RESULTS ==========")

for result in results:
    print()
    print("Source:", result["source"])
    print("Chunk:", result["chunk_index"])
    print("Distance:", result["distance"])
    print("Text:", result["text"])