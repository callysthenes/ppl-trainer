#!/usr/bin/env python3
"""Convert a captured aerotestppl.es batch (raw/batch.json) into one
bilingual bank for the trainer.

batch.json comes from the browser capture flow: { "cap_es_<id>": [...],
"cap_en_<id>": [...] } where each entry is {num, q, topic, estado, options,
explanation}. Questions are paired across languages by test id + question
number, deduplicated by stem (tests repeat questions), and merged into a
single bank. Questions you failed on the site are flagged user_failed.

Output: banks/private/<out-key>.json — gitignored, personal use only.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LETTERS = "abcd"


def norm_stem(s):
    return re.sub(r"[^a-z0-9áéíóúüñ]+", "", s.lower())[:90]


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    batch_path, out_key, title = sys.argv[1], sys.argv[2], sys.argv[3]
    batch = json.loads(Path(batch_path).read_text(encoding="utf-8"))

    # collect per test id
    tests = {}
    for stash_key, entries_json in batch.items():
        m = re.match(r"cap_(es|en)_(.+)$", stash_key)
        if not m:
            continue
        lang, test_id = m.group(1), m.group(2)
        tests.setdefault(test_id, {})[lang] = json.loads(entries_json)

    out_path = ROOT / "banks" / "private" / f"{out_key}.json"
    # merge with the existing bank so re-running accumulates instead of replacing
    existing_items = []
    seen = set()
    if out_path.exists():
        try:
            existing_items = json.loads(out_path.read_text(encoding="utf-8")).get("questions", [])
        except (OSError, json.JSONDecodeError):
            existing_items = []
    for q in existing_items:
        seen.add(norm_stem(q.get("q_es") or q.get("q", "")))

    items, skipped = [], []
    for test_id in sorted(tests):
        langs = tests[test_id]
        es_entries = langs.get("es", [])
        en_by_num = {e.get("num"): e for e in langs.get("en", [])}
        for e in es_entries:
            num = e.get("num")
            opts_es = e.get("options", [])
            idx = next((i for i, o in enumerate(opts_es) if o.get("correct")), None)
            en = en_by_num.get(num, {})
            opts_en = en.get("options", [])
            if idx is None or len(opts_es) != 4:
                skipped.append((test_id, num, "missing correct option"))
                continue
            stem_key = norm_stem(e.get("q", ""))
            if stem_key and stem_key in seen:
                skipped.append((test_id, num, "duplicate question"))
                continue
            if stem_key:
                seen.add(stem_key)
            correct_es = opts_es[idx]["text"]
            correct_en = opts_en[idx]["text"] if len(opts_en) == 4 else correct_es
            item = {
                "id": f"{out_key}-{test_id}-{int(num):03d}",
                "paper": 1,
                "topic": e.get("topic", ""),
                "q": (en.get("q") or e.get("q", "")),
                "choices": [o["text"] for o in opts_en] if len(opts_en) == 4 else [o["text"] for o in opts_es],
                "answer": LETTERS[idx].upper(),
                "explanation": (en.get("explanation") or e.get("explanation", "")),
                "q_es": e.get("q", ""),
                "choices_es": [o["text"] for o in opts_es],
                "explanation_es": e.get("explanation", ""),
                "source": f"aerotestppl.es test {test_id} — captured from your own account for personal offline study",
            }
            if e.get("estado") == "fallo":
                item["user_failed"] = True
            items.append(item)

    merged = existing_items + items
    out_path.write_text(json.dumps({
        "title": title,
        "source": "aerotestppl.es — captured from your own account for personal offline study. Do not distribute.",
        "questions": merged,
    }, indent=1, ensure_ascii=False), encoding="utf-8")

    failed = sum(1 for i in items if i.get("user_failed"))
    topics = sorted({i.get("topic", "") for i in items})
    print(f"wrote {out_path}")
    print(f"questions: {len(merged)} total ({len(items)} new)  "
          f"duplicates/invalid skipped: {len(skipped)}  failed-flagged: {failed}")
    print("topics:", ", ".join(t for t in topics if t))


if __name__ == "__main__":
    main()
