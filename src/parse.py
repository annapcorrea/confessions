import re
import json
from pathlib import Path
import roman

RAW_FILE = Path("../data/raw/divine_comedy_inferno.txt")
OUTPUT_FILE = Path("../data/processed/inferno_lines.json")

text = RAW_FILE.read_text(encoding="utf-8")

start_marker = "*** START OF THE PROJECT GUTENBERG"
end_marker = "*** END OF THE PROJECT GUTENBERG"

start = text.find(start_marker)
end = text.find(end_marker)

if start != -1:
    text = text[start:]

if end != -1:
    text = text[:text.find(end_marker)]


canto_pattern = re.compile(
    r"^Inferno:\s*Canto\s+([IVXLCDM]+)\s*$",
    re.MULTILINE | re.IGNORECASE
)

matches = list(canto_pattern.finditer(text))

if not matches:
    raise ValueError("no canto headings found.")

cantos = []

for i, match in enumerate(matches):
    canto_number = canto_number = roman.fromRoman(match.group(1).upper())

    section_start = match.end()
    section_end = (
        matches[i + 1].start()
        if i + 1 < len(matches)
        else len(text)
    )

    section = text[section_start:section_end]

    lines = []

    for line in section.splitlines():
        line = line.strip()

        if not line:
            continue

        if line.startswith(("CHAPTER", "NOTES", "NOTE")):
            continue

        # Remove obvious page numbers
        if re.fullmatch(r"\d+", line):
            continue

        lines.append(line)

    cantos.append({
        "cantica": "Inferno",
        "canto": canto_number,
        "lines": lines
    })

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE.write_text(
    json.dumps(cantos, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"extracted {len(cantos)} cantos")

for canto in cantos[:3]:
    print(
        f"canto {canto['canto']}: "
        f"{len(canto['lines'])} lines"
    )