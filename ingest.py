# ingest.py
# Run ONCE to read the PDFs and build the knowledge base.
#     python ingest.py

import os
import time
from pypdf import PdfReader

from gemini_client import embed_texts
from vector_store import save_store

PDF_FOLDER = "data/pdpa_docs"
STORE_PATH = "data/knowledge_base.pkl"

CHUNK_SIZE = 1000      # how many characters per chunk
CHUNK_OVERLAP = 150    # how much chunks overlap, so we don't cut sentences badly


def read_pdf_pages(file_path):
    # Read a PDF and return a list of (page_number, page_text).
    reader = PdfReader(file_path)
    pages = []
    page_number = 1
    for page in reader.pages:
        text = page.extract_text()
        if text:                      # skip blank pages
            pages.append((page_number, text))
        page_number = page_number + 1
    return pages


def split_into_chunks(text):
    # Cut a long text into smaller overlapping chunks.
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunks.append(text[start:end])
        start = end - CHUNK_OVERLAP
    return chunks


def build_knowledge_base():
    all_items = []

    # 1) Read every PDF and break it into chunks
    for file_name in os.listdir(PDF_FOLDER):
        if not file_name.lower().endswith(".pdf"):
            continue
        print("Reading:", file_name)
        pages = read_pdf_pages(os.path.join(PDF_FOLDER, file_name))
        for page_number, page_text in pages:
            for chunk in split_into_chunks(page_text):
                all_items.append({
                    "text": chunk,
                    "source": file_name,
                    "page": page_number,
                    "embedding": None,   # filled in next
                })

    print("Total chunks to embed:", len(all_items))

    # 2) Embed the chunks in small batches (kind to the free-tier limits)
    batch_size = 20
    start = 0
    while start < len(all_items):
        batch = all_items[start:start + batch_size]
        texts = [item["text"] for item in batch]

        vectors = embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")
        for i in range(len(batch)):
            batch[i]["embedding"] = vectors[i]

        print("Embedded", start + len(batch), "of", len(all_items))
        start = start + batch_size
        time.sleep(1)   # small pause to avoid hitting the rate limit

    # 3) Save everything
    save_store(all_items, STORE_PATH)
    print("Done. Saved to", STORE_PATH)


if __name__ == "__main__":
    build_knowledge_base()