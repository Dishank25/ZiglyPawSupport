# NOTE: Run from repo root or ensure PYTHONPATH includes repo root.
from backend.rag.chunking import load_faqs, chunk_faqs

faq_path = "backend/data/faqs_customer.txt"

raw_text = load_faqs(faq_path)
chunks = chunk_faqs(raw_text)

print(f"Total chunks created: {len(chunks)}")

for i, chunk in enumerate(chunks, start=1):
    print(f"\n--- CHUNK {i} ---")
    print(chunk)
