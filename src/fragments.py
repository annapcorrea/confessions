import json
from pathlib import Path

INPUT_FILE = Path("../data/processed/inferno_lines.json")
OUTPUT_FILE = Path("../data/processed/inferno_fragments.json")

MIN_LINES = 3
MAX_LINES = 6
STEP = 2

cantos = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

fragments = []

for canto in cantos:
    lines = canto["lines"]

    for window_size in range(MIN_LINES, MAX_LINES + 1):
        for start in range(0, len(lines) - window_size + 1, STEP):

            selected_lines = lines[start:start + window_size]

            fragment = {
                "id": (
                    f"inferno_"
                    f"{canto['canto']:02d}_"
                    f"{start + 1:03d}"
                ),
                "cantica": canto["cantica"],
                "canto": canto["canto"],
                "line_start": start + 1,
                "line_end": start + window_size,
                "text": " ".join(selected_lines),
                "lines": selected_lines
            }

            fragments.append(fragment)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE.write_text(
    json.dumps(fragments, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"created {len(fragments)} fragments")