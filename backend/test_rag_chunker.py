from app.rag.vector_store import vector_store
from app.rag.retriever import retriever


print("=" * 60)
print("VECTOR STORE DEBUG")
print("=" * 60)

print("DB PATH:")
print(vector_store.db_path)

print()

print("COLLECTION:")
print(vector_store.COLLECTION_NAME)

print()

print("TOTAL CHUNKS:")
print(vector_store.count())

print()
print("=" * 60)
print("DIRECT CHROMA SEARCH")
print("=" * 60)

results = vector_store.search(
    query="According to my CV, describe my skills",
    top_k=5,
)

print("RESULT COUNT:", len(results))

for i, result in enumerate(results, start=1):
    print()
    print("-" * 60)
    print("RESULT:", i)
    print("SOURCE:", result.get("source"))
    print("CHUNK:", result.get("chunk_index"))
    print("DISTANCE:", result.get("distance"))
    print("TEXT:")
    print(result.get("text"))


print()
print("=" * 60)
print("RETRIEVER SEARCH")
print("=" * 60)


import asyncio


async def test_retriever():

    results = await retriever.retrieve(
        "According to my CV, describe my skills"
    )

    print("RESULT COUNT:", len(results))

    for i, result in enumerate(results, start=1):
        print()
        print("-" * 60)
        print("RESULT:", i)
        print("SOURCE:", result.get("source"))
        print("CHUNK:", result.get("chunk_index"))
        print("DISTANCE:", result.get("distance"))
        print("TEXT:")
        print(result.get("text"))

    print()
    print("=" * 60)
    print("CONTEXT")
    print("=" * 60)

    context = await retriever.get_context(
        "According to my CV, describe my skills"
    )

    print(context)


asyncio.run(test_retriever())