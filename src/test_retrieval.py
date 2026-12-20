
import json
import numpy as np

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


CORPUS_PATH = "../data/processed/scored_fragments.json"

EMBEDDINGS_PATH = (
    "../data/processed/scored_fragments_embeddings.npy"
)

MODEL_NAME = "all-MiniLM-L6-v2"

TOP_K = 5


with open(CORPUS_PATH, "r", encoding="utf-8") as f:
    passages = json.load(f)

passage_embeddings = np.load(EMBEDDINGS_PATH)

model = SentenceTransformer(MODEL_NAME)

assert len(passages) == len(passage_embeddings), (
    "Corpus and embedding count do not match."
)


def retrieve_passages(confession, top_k=TOP_K):

    query_embedding = model.encode(
        [confession],
        normalize_embeddings=True
    )

    similarities = cosine_similarity(
        query_embedding,
        passage_embeddings
    )[0]

    top_indices = np.argsort(similarities)[::-1][:top_k]

    results = []

    for index in top_indices:

        passage = passages[index].copy()

        passage["similarity_score"] = round(
            float(similarities[index]), 4
        )

        results.append(passage)

    return results


def display_results(results):

    print("\n" + "=" * 60)
    print("CONFESSIONS — DANTE RETRIEVAL")
    print("=" * 60)

    for rank, passage in enumerate(results, start=1):

        print(f"\nRANK: {rank}")
        print(f"SIMILARITY: {passage['similarity_score']}")
        print(f"CANTICA: {passage['cantica']}")
        print(f"CANTO: {passage['canto']}")
        print(f"EMOTION: {passage.get('emotion', 'N/A')}")
        print(f"THEMES: {passage.get('themes', [])}")

        print("\nPASSAGE:")
        print(passage["text"])

        print("-" * 60)


# INTERACTIVE LOOP

if __name__ == "__main__":

    print("\nWelcome to Confessions.")
    print("Write a confession or type 'exit' to quit.")

    while True:

        confession = input("\nYour confession: ").strip()

        if confession.lower() == "exit":
            break

        if not confession:
            continue

        results = retrieve_passages(confession)

        display_results(results)
