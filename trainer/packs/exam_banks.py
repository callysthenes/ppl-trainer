"""Pack: EASA Question Banks — plays question banks from banks/*.json.

Each bank file yields two games:
  · a mastery drill (weighted repetition until each question is mastered)
  · an exam run (every question once, in book order, graded like the exam)

Bank files are personal study material extracted from your own books —
they are gitignored and must not be distributed. See banks/README.md.
"""

import json
import random
from pathlib import Path

from trainer.engine import S

BANKS_DIR = Path(__file__).resolve().parent.parent.parent / "banks"
LETTERS = "ABCD"


def _valid(q):
    choices = q.get("choices")
    return (isinstance(choices, list) and len(choices) == 4
            and all(isinstance(c, str) and c.strip() for c in choices)
            and q.get("answer") in LETTERS
            and isinstance(q.get("q"), str) and len(q["q"]) >= 8)


def _reveal(q):
    correct = q["choices"][LETTERS.index(q["answer"])]
    out = f"{q['answer']} — {S.bold}{correct}{S.reset}"
    if q.get("explanation"):
        out += f"  {S.dim}· {q['explanation']}{S.reset}"
    if q.get("source"):
        out += f"\n   {S.dim}📖 {q['source']}{S.reset}"
    return out


def _make_mastery(by_id):
    def make_question(qid):
        q = by_id[qid]
        correct = q["choices"][LETTERS.index(q["answer"])]
        choices = list(q["choices"])
        random.shuffle(choices)          # learn the fact, not the letter
        return {
            "text": q["q"],
            "choices": choices,
            "answers": [correct],
            "reveal": _reveal(q),
            "pause_after": True,
        }
    return make_question


def _make_exam(ordered):
    state = {"i": 0}

    def generate():
        if state["i"] >= len(ordered):
            return None, None
        q = ordered[state["i"]]
        state["i"] += 1
        correct = q["choices"][LETTERS.index(q["answer"])]
        choices = list(q["choices"])
        random.shuffle(choices)
        item = {
            "text": f"{q['q']}  {S.dim}(paper {q.get('paper', '?')}){S.reset}",
            "inline": f"Paper {q.get('paper', '?')}: {q['q'][:60]}",
            "choices": choices,
            "answers": [correct],
            "reveal": _reveal(q),
            "pause_after": True,
        }
        return q["id"], item
    return generate


def _label_for(by_id):
    def label(qid):
        q = by_id.get(qid)
        return f"paper {q.get('paper', '?')} q: {q['q'][:45]}…" if q else qid
    return label


def load_pack():
    games = []
    for path in sorted(BANKS_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        questions = [q for q in data.get("questions", []) if _valid(q)]
        if not questions:
            continue
        title = data.get("title", path.stem.replace("-", " ").title())
        by_id = {q["id"]: q for q in questions}
        ordered = sorted(questions, key=lambda q: (q.get("paper", 0), q["id"]))

        games.append({
            "type": "quiz", "key": f"bank-{path.stem}",
            "name": f"{title}", "desc": f"{len(questions)} questions · mastery drill",
            "ids": [q["id"] for q in questions],
            "make_question": _make_mastery(by_id),
            "label": _label_for(by_id),
        })
        games.append({
            "type": "quiz", "key": f"bank-{path.stem}-exam",
            "name": f"{title} — exam run", "desc": "every question once, book order",
            "ids": [q["id"] for q in ordered],
            "mastered_at": 1,
            "generate": _make_exam(ordered),
            "label": _label_for(by_id),
        })

    if not games:
        return None
    return {
        "key": "banks",
        "title": "EASA Question Banks",
        "icon": "📚",
        "tagline": "real exam-style questions from your own books, with explanations",
        "games": games,
    }


PACK = load_pack()
