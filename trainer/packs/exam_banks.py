"""Pack: EASA Question Banks — plays question banks from banks/*.json.

Each bank file yields games in the languages it provides:
  · a mastery drill (weighted repetition until each question is mastered)
  · an exam run (every question once, in book order, graded like the exam)
Questions may carry Spanish versions (q_es, choices_es, explanation_es);
when every question in a bank has them, a Spanish game is added too.

Bank files are adapted study material — see banks/README.md.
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


def _es_ok(q):
    choices = q.get("choices_es")
    return (isinstance(q.get("q_es"), str) and len(q["q_es"]) >= 8
            and isinstance(choices, list) and len(choices) == 4
            and all(isinstance(c, str) and c.strip() for c in choices)
            and isinstance(q.get("explanation_es"), str) and len(q["explanation_es"]) >= 8)


def _reveal(q, lang):
    correct = q["choices"][LETTERS.index(q["answer"])]
    out = f"{q['answer']} — {S.bold}{correct}{S.reset}"
    explanation = q.get("explanation_es") if lang == "es" else q.get("explanation")
    if explanation:
        out += f"  {S.dim}· {explanation}{S.reset}"
    if q.get("source"):
        out += f"\n   {S.dim}📖 {q['source']}{S.reset}"
    return out


def _build_item(q, lang):
    correct = q["choices"][LETTERS.index(q["answer"])]
    choices = list(q["choices"])
    random.shuffle(choices)          # learn the fact, not the letter position
    missed = bool(q.get("user_failed"))
    item = {
        "text": (f"⚠️ {q['q']}" if missed else q["q"]),
        "inline": f"{q['q'][:60]}",
        "choices": choices,
        "answers": [correct],
        "reveal": _reveal(q, lang) + (f"\n   {S.yellow}⚠ you missed this one in the real test{S.reset}"
                                      if missed else ""),
        "pause_after": True,
    }
    if lang == "es":
        correct_es = q["choices_es"][LETTERS.index(q["answer"])]
        choices_es = list(q["choices_es"])
        random.shuffle(choices_es)
        item.update({
            "text": (f"⚠️ {q['q_es']}" if missed else q["q_es"]),
            "inline": f"{q['q_es'][:60]}",
            "choices": choices_es,
            "answers": [correct_es],
        })
    return item


def _make_mastery(by_id, lang):
    def make_question(qid):
        return _build_item(by_id[qid], lang)
    return make_question


def _make_exam(ordered, lang):
    state = {"i": 0}

    def generate():
        if state["i"] >= len(ordered):
            return None, None
        q = ordered[state["i"]]
        state["i"] += 1
        item = _build_item(q, lang)
        paper = q.get("paper", "?")
        item["text"] = f"{item['text']}  {S.dim}(paper {paper}){S.reset}"
        item["inline"] = f"Paper {paper}: {item['inline']}"
        return q["id"], item
    return generate


def _label_for(by_id, lang):
    def label(qid):
        q = by_id.get(qid)
        if not q:
            return qid
        text = q["q_es"] if lang == "es" and q.get("q_es") else q["q"]
        return f"paper {q.get('paper', '?')}: {text[:45]}…"
    return label


def _bank_games(path, data, private=False):
    questions = [q for q in data.get("questions", []) if _valid(q)]
    if not questions:
        return []
    title = data.get("title", path.stem.replace("-", " ").title())
    tag = " · personal" if private else ""
    games = []
    for lang, suffix in (("en", " (English)"), ("es", " (Español)")):
        if lang == "es" and not all(_es_ok(q) for q in questions):
            continue
        by_id = {q["id"]: q for q in questions}
        ordered = sorted(questions, key=lambda q: (q.get("paper", 0), q["id"]))
        if lang == "es":
            name = f"{title}{suffix}{tag}"
            desc = f"{len(questions)} preguntas · repetición con dominio"
            exam_desc = "todas las preguntas una vez, en orden del libro"
        else:
            name = f"{title}{suffix}{tag}"
            desc = f"{len(questions)} questions · mastery drill"
            exam_desc = "every question once, book order"
        games.append({
            "type": "quiz", "key": f"bank-{path.stem}-{lang}",
            "name": name, "desc": desc,
            "ids": [q["id"] for q in questions],
            "make_question": _make_mastery(by_id, lang),
            "label": _label_for(by_id, lang),
        })
        if lang == "es":
            exam_name = f"{title} — simulacro de examen{tag}"
        else:
            exam_name = f"{title} — exam run{tag}"
        games.append({
            "type": "quiz", "key": f"bank-{path.stem}-{lang}-exam",
            "name": exam_name,
            "desc": exam_desc,
            "ids": [q["id"] for q in ordered],
            "mastered_at": 1,
            "generate": _make_exam(ordered, lang),
            "label": _label_for(by_id, lang),
        })
    return games


def load_pack():
    # public banks live in banks/, personal scraped ones in banks/private/
    # (gitignored) — private banks are listed first; only public ones are
    # ever committed
    public = sorted(BANKS_DIR.glob("*.json"))
    private = sorted((BANKS_DIR / "private").glob("*.json"))
    games = []
    for private_path in private:
        try:
            data = json.loads(private_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            games.extend(_bank_games(private_path, data, private=True))
    for path in public:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            games.extend(_bank_games(path, data))

    if not games:
        return None
    return {
        "key": "banks",
        "title": "EASA Question Banks",
        "icon": "📚",
        "tagline": "exam-style questions by subject — English & español, with explanations",
        "games": games,
    }


PACK = load_pack()
