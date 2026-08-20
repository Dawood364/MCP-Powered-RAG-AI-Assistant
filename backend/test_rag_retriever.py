import asyncio

from app.rag.retriever import retriever


async def main():
    query = "What framework does the backend use?"

    context = await retriever.get_context(
        query
    )

    print("========== RETRIEVED CONTEXT ==========")
    print(context)


if __name__ == "__main__":
    asyncio.run(main())