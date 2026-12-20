
import json
import numpy as np

from sentence_transformers import SentenceTransformer

INPUT = "../data/processed/scored_fragments.json"
OUTPUT = "../data/processed/scored_fragments_embeddings.npy"

MODEL_NAME = "all-MiniLM-L6-v2"

# Load scored fragments
with open(INPUT, "r", encoding="utf-8") as f:
    fragments = json.load(f)

# Load embedding model
model = SentenceTransformer(MODEL_NAME)

# Extract passage texts in their current order
texts = [fragment["text"] for fragment in fragments]

# Generate normalized embeddings
embeddings = model.encode(
    texts,
    batch_size=32,
    normalize_embeddings=True,
    show_progress_bar=True
)

# Save embeddings
np.save(OUTPUT, embeddings)

print("Embeddings generated successfully!")
print("Passages:", len(fragments))
print("Embedding shape:", embeddings.shape)
