from app.rag.loader import load_document


text = load_document("data/documents/test.txt")

print("========== DOCUMENT ==========")
print(text)
print("==============================")