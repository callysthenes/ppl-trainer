#!/usr/bin/env python3
"""Convert scraped aerotestppl.es test data (raw_es.json + raw_en.json)
into a bilingual bank JSON for the trainer.

Both raw files come from the same test (same question numbering):
raw_es = Spanish capture, raw_en = English capture of the same test in
your own account. Output goes to banks/private/<key>.json — that folder
is gitignored: the content is from the site's question database and is
for your personal offline study only. Do not commit or share it.

Usage:
    python3 tools/import_aerotest.py <raw_es.json> <raw_en.json> <key> "<Title>"
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "banks" / "private"
LETTERS = "abcd"


def load_options(entry):
    out = []
    for o in entry.get("options", []):
        out.append({"text": o.get("text", "").strip(),
                    "correct": bool(o.get("correct"))})
    return out


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    es_path, en_path, key, title = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    es = json.loads(Path(es_path).read_text(encoding="utf-8"))
    en = json.loads(Path(en_path).read_text(encoding="utf-8"))

    en_by_num = {e.get("num"): e for e in en}
    questions = []
    skipped = []
    for e in es:
        num = e.get("num")
        opts_es = load_options(e)
        correct_idx = next((i for i, o in enumerate(opts_es) if o["correct"]), None)
        if correct_idx is None or len(opts_es) != 4:
            skipped.append((num, "no/invalid correct option"))
            continue
        en = en_by_num.get(num)
        item = {
            "id": f"{key}-{int(num):03d}",
            "paper": 1,
            "topic": e.get("topic", ""),
            "q": en["q"] if en else e["q"],
            "choices": [o["text"] for o in load_options(en)] if en else [o["text"] for o in opts_es],
            "answer": LETTERS[correct_idx].upper(),
            "explanation": (en.get("explanation") if en else "") or e.get("explanation", ""),
            "q_es": e["q"],
            "choices_es": [o["text"] for o in opts_es],
            "explanation_es": e.get("explanation", ""),
            "source": f"aerotestppl.es test 861597 ({e.get('topic', '')})",
        }
        if e.get("estado") == "fallo":
            item["user_failed"] = True
        questions.append(item)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = {
        "title": title,
        "source": "aerotestppl.es — captured from your own account for personal offline study. Do not distribute.",
        "questions": questions,
    }
    path = OUT_DIR / f"{key}.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {path} ({len(questions)} questions)")
    for num, why in skipped:
        print(f"  skipped q{num}: {why}")


if __name__ == "__main__":
    main()
