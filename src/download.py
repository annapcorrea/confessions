from pathlib import Path
import requests

URL = "https://www.gutenberg.org/cache/epub/1001/pg1001.txt"

output = Path("../data/raw/divine_comedy_inferno.txt")
output.parent.mkdir(parents=True, exist_ok=True)

response = requests.get(URL, timeout=30)
response.raise_for_status()

response.encoding = "utf-8"
output.write_text(response.text, encoding="utf-8")

print("Downloaded")