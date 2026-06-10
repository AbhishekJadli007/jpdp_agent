# vector_store.py
# Saves documents + embeddings to a file, and finds the most similar
# ones to a question. Later, only THIS file changes to use Postgres.

import pickle
import numpy as np


def cosine_similarity(vector_a, vector_b):
    # Returns how similar two vectors are: 1 = identical, 0 = unrelated.
    a = np.array(vector_a)
    b = np.array(vector_b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def save_store(items, path):
    # Save the list of documents (with embeddings) to a file.
    with open(path, "wb") as f:
        pickle.dump(items, f)


def load_store(path):
    # Load the list of documents back from the file.
    with open(path, "rb") as f:
        return pickle.load(f)


def search(query_vector, items, top_k):
    # Compare the question to every stored document, return the closest ones.
    scored = []
    for item in items:
        score = cosine_similarity(query_vector, item["embedding"])
        scored.append((score, item))

    # Sort so the highest score comes first (the first value in each pair).
    scored.sort(key=lambda pair: pair[0], reverse=True)

    # Keep only the top_k documents.
    results = []
    for score, item in scored[:top_k]:
        results.append(item)
    return results