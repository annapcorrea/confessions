import json
import numpy as np

from pathlib import Path
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

INPUT_FILE = Path("../data/processed/inferno_fragments.json")
OUTPUT_DIR = Path("../data/processed")

fragments = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

model = SentenceTransformer("all-MiniLM-L6-v2")

texts = [fragment["text"] for fragment in fragments]

embeddings = model.encode(
    texts,
    batch_size=32,
    show_progress_bar=True,
    normalize_embeddings=True
)

np.save(
    OUTPUT_DIR / "inferno_embeddings.npy",
    embeddings
)

print("embeddings shape:", embeddings.shape)