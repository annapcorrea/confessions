import json
import re
import numpy as np
import pandas as pd
import torch
from pathlib import Path
from tqdm import tqdm
from transformers import pipeline
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# literary quality score (lqs):
# ranks each passage by combining five normalized metrics:
# 1. emotional salience (25%): strength of the dominant detected emotion.
# 2. semantic coherence (25%): consistency of meaning across consecutive lines.
# 3. structural completeness (15%): likelihood that the passage forms a complete, readable unit.
# 4. emotional complexity (20%): combination of emotional ambiguity and volatility.
# 5. distinctiveness (15%): how semantically different the passage is from other candidates.
#
# each metric is normalized to a 0-1 scale and weighted according to its
# contribution to the final score, which ranges from 0 to 100.
# higher scores indicate stronger candidates for the curated corpus.
# this is a heuristic ranking system, not an objective measure of literary quality.


INPUT = Path("../data/processed/inferno_fragments.json")
OUTPUT_JSON = Path("../data/processed/scored_fragments.json")
OUTPUT_CSV = Path("../data/processed/scored_fragments.csv")

EMOTION_MODEL = "j-hartmann/emotion-english-distilroberta-base"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

DEVICE = 0 if torch.cuda.is_available() else -1

# labels 

THEMES = [
    "love and romantic attachment",
    "betrayal and broken trust",
    "identity and self-discovery",
    "exile and isolation",
    "death and mortality",
    "guilt and moral responsibility",
    "desire and obsession",
    "fear and uncertainty",
    "hope and redemption",
    "suffering and grief",
    "power and corruption",
    "faith and spirituality",
    "freedom and imprisonment",
    "memory and nostalgia",
    "transformation and personal growth",
]

EMOTIONAL_TONES = {
    "despair": ["sadness", "fear"],
    "anger": ["anger", "disgust"],
    "hope": ["joy", "surprise"],
    "longing": ["sadness", "joy"],
    "acceptance": ["neutral", "sadness"],
    "anxiety": ["fear", "surprise"],
}

EMOTIONS = [
    "anger",
    "disgust",
    "fear",
    "joy",
    "neutral",
    "sadness",
    "surprise",
]


#load models and fragments 

emotion_classifier = pipeline(
    "text-classification",
    model=EMOTION_MODEL,
    tokenizer=EMOTION_MODEL,
    top_k=None,
    device=DEVICE
)

embedding_model = SentenceTransformer(EMBEDDING_MODEL)


fragments = json.loads(INPUT.read_text(encoding="utf-8"))

texts = [f["text"] for f in fragments]

print(f"Analyzing {len(texts)} fragments...")


#emotion classification

emotion_results = []

for text in tqdm(texts, desc="Emotion analysis"):
    predictions = emotion_classifier(
        text[:1500],
        truncation=True
    )[0]

    scores = {
        item["label"].lower(): float(item["score"])
        for item in predictions
    }

    emotion_results.append(scores)


#semantic embeddings

embeddings = embedding_model.encode(
    texts,
    batch_size=32,
    normalize_embeddings=True,
    show_progress_bar=True
)

theme_embeddings = embedding_model.encode(
    THEMES,
    normalize_embeddings=True
)

#theme detection

theme_results = []

for embedding in embeddings:

    similarities = cosine_similarity(
        embedding.reshape(1, -1),
        theme_embeddings
    )[0]

    top_indices = np.argsort(similarities)[-3:][::-1]

    detected = [
        {
            "theme": THEMES[i],
            "score": round(float(similarities[i]), 4)
        }
        for i in top_indices
    ]

    theme_results.append(detected)


# emotional metrics

def calculate_emotional_metrics(scores):

    values = np.array([
        scores.get(emotion, 0)
        for emotion in EMOTIONS
    ])

    # Intensity: strength of the dominant emotion
    intensity = float(values.max())

    # Normalized entropy: emotional ambiguity
    probabilities = values / (values.sum() + 1e-10)

    entropy = -np.sum(
        probabilities * np.log(probabilities + 1e-10)
    )

    ambiguity = entropy / np.log(len(EMOTIONS))

    # Emotional complexity: presence of competing emotions
    sorted_values = np.sort(values)[::-1]

    emotional_mix = (
        sorted_values[1] / (sorted_values[0] + 1e-10)
    )

    # Volatility: intensity combined with emotional competition
    volatility = intensity * (
        0.5 + 0.5 * emotional_mix
    )

    # Dominant emotion
    dominant = EMOTIONS[int(np.argmax(values))]

    return {
        "emotion": dominant,
        "intensity": round(intensity * 5, 2),
        "ambiguity": round(float(ambiguity) * 5, 2),
        "volatility": round(float(volatility) * 5, 2),
    }


#emotional tone 

def detect_tone(scores):

    tone_scores = {}

    for tone, emotions in EMOTIONAL_TONES.items():

        tone_scores[tone] = sum(
            scores.get(emotion, 0)
            for emotion in emotions
        ) / len(emotions)

    return max(tone_scores, key=tone_scores.get)


#semantic coherence

def calculate_coherence(fragment):

    lines = fragment.get("lines", [])

    if len(lines) < 2:
        return 0.5

    line_embeddings = embedding_model.encode(
        lines,
        normalize_embeddings=True
    )

    similarities = cosine_similarity(line_embeddings)

    # Mean similarity between adjacent lines
    adjacent = [
        similarities[i][i + 1]
        for i in range(len(lines) - 1)
    ]

    return float(np.mean(adjacent))


#structural compleness

def calculate_structure(text):

    score = 0.0

    text = text.strip()

    # Ending punctuation
    if re.search(r'[.!?;:"\']$', text):
        score += 0.4

    # Reasonable length
    word_count = len(text.split())

    if 20 <= word_count <= 100:
        score += 0.4
    elif 12 <= word_count <= 120:
        score += 0.25

    # Avoid obvious fragments beginning with lowercase
    if text and text[0].isupper():
        score += 0.2

    return min(score, 1.0)


#distinctiveness 

def calculate_distinctiveness(embeddings):

    similarity_matrix = cosine_similarity(embeddings)

    scores = []

    for i in range(len(embeddings)):

        similarities = similarity_matrix[i].copy()

        # Exclude the fragment itself
        similarities[i] = -1

        nearest_similarity = similarities.max()

        # Higher score = less redundant with other fragments
        distinctiveness = 1 - nearest_similarity

        scores.append(float(distinctiveness))

    return scores


#normalization 

def normalize(values):

    values = np.array(values, dtype=float)

    minimum = values.min()
    maximum = values.max()

    if maximum == minimum:
        return np.full(len(values), 0.5)

    return (values - minimum) / (maximum - minimum)


#build scores 

distinctiveness_scores = calculate_distinctiveness(
    embeddings
)

results = []

for i, fragment in enumerate(tqdm(fragments)):

    emotion_scores = emotion_results[i]

    emotional = calculate_emotional_metrics(
        emotion_scores
    )

    coherence = calculate_coherence(fragment)

    structure = calculate_structure(
        fragment["text"]
    )

    results.append({
        **fragment,

        "emotion": emotional["emotion"],

        "emotions": emotion_scores,

        "themes": theme_results[i],

        "emotional_tone": detect_tone(emotion_scores),

        "intensity": emotional["intensity"],

        "ambiguity": emotional["ambiguity"],

        "volatility": emotional["volatility"],

        "coherence": coherence,

        "structure": structure,

        "distinctiveness": distinctiveness_scores[i],
    })


# literary quality score (LQS) calculation

emotion_values = normalize([
    max(r["emotions"].values())
    for r in results
])

coherence_values = normalize([
    r["coherence"]
    for r in results
])

structure_values = normalize([
    r["structure"]
    for r in results
])

complexity_values = normalize([
    (r["ambiguity"] + r["volatility"]) / 10
    for r in results
])

distinctiveness_values = normalize([
    r["distinctiveness"]
    for r in results
])


for i, result in enumerate(results):

    lqs = (
        0.25 * emotion_values[i] +
        0.25 * coherence_values[i] +
        0.15 * structure_values[i] +
        0.20 * complexity_values[i] +
        0.15 * distinctiveness_values[i]
    ) * 100

    result["literary_quality_score"] = round(
        float(lqs), 2
    )


#saving results

results.sort(
    key=lambda x: x["literary_quality_score"],
    reverse=True
)

OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)

OUTPUT_JSON.write_text(
    json.dumps(results, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

pd.DataFrame(results).to_csv(
    OUTPUT_CSV,
    index=False
)

print("\nTop 10 fragments:\n")

for result in results[:10]:

    print(
        result["id"],
        result["literary_quality_score"],
        result["emotion"],
        result["emotional_tone"]
    )

print("\nScoring complete!")

# diversity selection using Maximal Marginal Relevance (MMR)

TARGET_SIZE = 150
MAX_PER_CANTO = 6
QUALITY_WEIGHT = 0.75

selected_indices = []
remaining_indices = set(range(len(results)))

quality = np.array([
    r["literary_quality_score"] / 100
    for r in results
])

similarity_matrix = cosine_similarity(embeddings)

canto_counts = {}

while remaining_indices and len(selected_indices) < TARGET_SIZE:

    best_index = None
    best_score = -float("inf")

    for idx in remaining_indices:

        canto = results[idx]["canto"]

        if canto_counts.get(canto, 0) >= MAX_PER_CANTO:
            continue

        if selected_indices:

            max_similarity = max(
                similarity_matrix[idx][selected]
                for selected in selected_indices
            )

        else:
            max_similarity = 0

        diversity = 1 - max_similarity

        mmr_score = (
            QUALITY_WEIGHT * quality[idx] +
            (1 - QUALITY_WEIGHT) * diversity
        )

        if mmr_score > best_score:
            best_score = mmr_score
            best_index = idx

    if best_index is None:
        break

    selected_indices.append(best_index)
    remaining_indices.remove(best_index)

    canto = results[best_index]["canto"]

    canto_counts[canto] = (
        canto_counts.get(canto, 0) + 1
    )


selected = [results[i] for i in selected_indices]

Path("data/curated").mkdir(parents=True, exist_ok=True)

Path("data/curated/passages.json").write_text(
    json.dumps(selected, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"Selected {len(selected)} passages")