# rag.py
# Finds the most relevant law text for a question (used by the classifier),
# and can also answer a question directly (the Stage 1 test).

from gemini_client import embed_texts, generate_text
from vector_store import load_store, search

STORE_PATH = "data/knowledge_base.pkl"


def retrieve_context(question, how_many):
    # Find the most relevant chunks of law text and return them as one
    # string, with their sources. This is the "retrieval" part of RAG.
    items = load_store(STORE_PATH)
    query_vector = embed_texts([question], task_type="RETRIEVAL_QUERY")[0]
    top_chunks = search(query_vector, items, how_many)

    context = ""
    for chunk in top_chunks:
        context = context + "(Source: " + chunk["source"] + ", page " + str(chunk["page"]) + ")\n"
        context = context + chunk["text"] + "\n\n"
    return context


def ask(question):
    # Answer a question using the retrieved law text (the Stage 1 test).
    context = retrieve_context(question, how_many=5)
    prompt = (
        "You are a helpful assistant for Malaysia's PDPA. Answer using ONLY "
        "the context below. If the answer is not there, say you don't have "
        "enough information. Always mention the source and page.\n\n"
        "CONTEXT:\n" + context +
        "QUESTION: " + question + "\n\nANSWER:"
    )
    return generate_text(prompt)


if __name__ == "__main__":
    question = "What must a data controller do when a personal data breach happens?"
    print("Question:", question, "\n")
    print("Answer:\n", ask(question))