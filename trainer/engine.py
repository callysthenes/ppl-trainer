#!/usr/bin/env python3
"""Shared engine for the PPL Trainer suite.

A "pack" is a subject. It is a dict with:

    {
        "key":     unique short id,
        "title":   display name,
        "icon":    emoji for the menu,
        "tagline": one-line description,
        "games":   list of game dicts (see below),
        "study":   optional callable showing a reference sheet,
    }

A "game" dict comes in three flavours:

    quiz       {"type": "quiz",   "ids": [...], "make_question": fn(id) -> question}
               or fully dynamic: {"generate": fn() -> (id, question)}
    timed      {"type": "timed",  ... same question machinery as quiz}
    flashcards {"type": "flashcards", "cards": fn() -> [card, ...]}

A "question" dict:

    {"text":    prompt shown to the player,
     "answers": [acceptable raw answers] (compared leniently),
     "reveal":  rich answer line shown afterwards (word + emoji + mnemonic),
     "choices": optional list of option strings -> rendered as A–D,
     "inline":  optional short prompt for timed mode}

A "card" dict: {"big": str, "emo": str, "lines": [str, ...], "note": str}
"""

import json
import os
import random
import re
import sys
import time

MASTERED_AT = 2  # consecutive correct answers needed to master an item

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIGHSCORE_FILE = os.path.join(_ROOT, "ppl_trainer_scores.json")

# ---------------------------------------------------------------- style

class Style:
    """ANSI colors, disabled automatically when output isn't a terminal."""

    def __init__(self):
        enabled = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"
        codes = {
            "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
            "green": "\033[32m", "red": "\033[31m", "yellow": "\033[33m",
            "blue": "\033[34m", "cyan": "\033[36m", "magenta": "\033[35m",
        }
        for name, code in codes.items():
            setattr(self, name, code if enabled else "")

S = Style()


def clear():
    print("\033[2J\033[H" if S.reset else "\n" * 2, end="")


def input_pause():
    input(f"{S.dim}Press Enter to return…{S.reset}")


def header(title, tagline=""):
    print(f"{S.cyan}{S.bold}═══ {title} ═══{S.reset}")
    if tagline:
        print(f"{S.dim}{tagline}{S.reset}")
    print()


# ---------------------------------------------------------------- answers

def normalize(text):
    """Lowercase, strip punctuation/spaces so answers are forgiving."""
    text = str(text).strip().lower()
    replacements = {"-": "", "_": "", " ": "", "–": "", "—": "",
                    ".": "", "'": "", ",": ""}
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def answers_match(user, answers):
    """True if `user` matches any acceptable answer, leniently.

    Exact normalized match first, then a digits-only fallback so
    "3,500 ft", "3500ft" and "3500" all count as the same level.
    """
    u = normalize(user)
    if u and any(u == normalize(a) for a in answers):
        return True
    u_digits = re.sub(r"\D", "", user)
    if not u_digits:
        return False
    for a in answers:
        a_digits = re.sub(r"\D", "", str(a))
        if len(a_digits) >= 3 and u_digits == a_digits:
            return True
    return False


def parse_number(text):
    """Extract the first number from free text.

    Handles "59", "-40", "29.92", "1,500" (thousands) and "1,5"
    (decimal comma, the Spanish convention).
    """
    m = re.search(r"-?\d[\d.,]*", str(text))
    if not m:
        return None
    s = m.group(0)
    if "," in s and "." in s:
        s = s.replace(",", "")                # 1,500.25 → 1500.25
    elif s.count(",") == 1 and re.search(r",\d{3}$", s):
        s = s.replace(",", "")                # 1,500 → 1500
    else:
        s = s.replace(",", ".")               # 1,5 → 1.5
    try:
        return float(s)
    except ValueError:
        return None


def check_answer(raw, q):
    """answers_match, plus optional numeric tolerance.

    A question may carry "tolerance": 0.02 — the answer is then accepted
    if the typed number is within 2% of the expected value, because real
    conversions are done with mental-math shortcuts.
    """
    if answers_match(raw, q["answers"]):
        return True
    tol = q.get("tolerance")
    if tol is None:
        return False
    got = parse_number(raw)
    if got is None:
        return False
    for a in q["answers"]:
        exp = parse_number(str(a))
        if exp is None:
            continue
        if exp != 0 and abs(got - exp) / abs(exp) <= tol:
            return True
        if exp == 0 and abs(got - exp) <= tol:
            return True
    return False


# ---------------------------------------------------------------- scores

def load_highscores():
    try:
        with open(HIGHSCORE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_highscore(key, score):
    scores = load_highscores()
    if score > scores.get(key, 0):
        scores[key] = score
        try:
            with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
                json.dump(scores, f, indent=2)
        except OSError:
            pass
        return True
    return False


def highscore_line(key):
    best = load_highscores().get(key)
    if best is None:
        return f"{S.dim}Personal best: none yet{S.reset}"
    return f"{S.dim}Personal best: {best}{S.reset}"


# ---------------------------------------------------------------- mastery engine

class Trainer:
    """Chooses items intelligently:

    1. New items are introduced first.
    2. Unmastered items come up most; misses boost priority.
    3. Mastered items (2 correct in a row) rest until *every* item
       is mastered — then everything becomes mixed review.
    """

    def __init__(self, ids, mastered_at=MASTERED_AT):
        self.focus = list(ids)
        self.mastered_at = mastered_at
        self.stats = {i: {"asked": 0, "right": 0} for i in self.focus}
        self.consecutive = {i: 0 for i in self.focus}
        self.streak = 0
        self.best_streak = 0
        self.score = 0
        self.celebrated = False

    def mastered(self, item_id):
        return self.consecutive[item_id] >= self.mastered_at

    def mastered_count(self):
        return sum(1 for i in self.focus if self.mastered(i))

    def all_mastered(self):
        return self.mastered_count() == len(self.focus)

    def pick_id(self):
        fresh = [i for i in self.focus if self.stats[i]["asked"] == 0]
        if fresh and random.random() < 0.85:
            return random.choice(fresh)

        unmastered = [i for i in self.focus if not self.mastered(i)]
        if unmastered:
            weights = []
            for i in unmastered:
                wrong = self.stats[i]["asked"] - self.stats[i]["right"]
                needs = self.mastered_at - self.consecutive[i]
                weights.append(1 + 5 * wrong + 3 * needs)
            return random.choices(unmastered, weights=weights, k=1)[0]

        return random.choice(self.focus)  # full review mode

    def record(self, item_id, ok):
        stats = self.stats[item_id]
        stats["asked"] += 1
        just_mastered = False
        if ok:
            stats["right"] += 1
            self.streak += 1
            self.score += 10 + min(self.streak, 10)
            self.best_streak = max(self.best_streak, self.streak)
            self.consecutive[item_id] += 1
            just_mastered = (self.consecutive[item_id] == MASTERED_AT)
        else:
            self.streak = 0
            self.score = max(0, self.score - 5)
            self.consecutive[item_id] = 0
        return just_mastered

    @property
    def asked(self):
        return sum(s["asked"] for s in self.stats.values())

    @property
    def right(self):
        return sum(s["right"] for s in self.stats.values())


def status_line(trainer):
    total = len(trainer.focus)
    m = trainer.mastered_count()
    filled = int(12 * m / total)
    bar = "█" * filled + "░" * (12 - filled)
    return (f"{S.dim}{bar} {m}/{total} mastered · score {trainer.score} "
            f"· streak {trainer.streak}{S.reset}")


# ---------------------------------------------------------------- asking

def get_answer(q):
    """Show the question and collect an answer. None means 'quit'."""
    if q.get("choices"):
        print(f"\n{q['text']}")
        labels = "ABCD"
        for label, opt in zip(labels, q["choices"]):
            print(f"   {S.cyan}{label}){S.reset} {opt}")
        while True:
            choice = input(f"{S.dim}Your choice [A–D, or Q to quit]:{S.reset} ").strip().upper()
            if choice == "Q":
                return None
            if choice in labels:
                return q["choices"][labels.index(choice)]
            print(f"{S.yellow}Please pick A, B, C or D.{S.reset}")
    print(f"\n{q['text']}")
    return input(f"{S.dim}Your answer (or Q to quit):{S.reset} ")


def feedback(ok, q, just_mastered=False):
    if ok:
        print(f"{S.green}✔ Correct!{S.reset} {q['reveal']}")
        if just_mastered:
            print(f"{S.yellow}🎯 Mastered — off your active list!{S.reset}")
    else:
        if q.get("last_raw"):
            print(f"{S.red}✘ You said “{q['last_raw'].strip()}”.{S.reset}", end=" ")
        print(f"{S.red}Correct answer:{S.reset} {q['reveal']}")
    if q.get("pause_after"):
        # bank questions carry explanations worth reading — no auto-skip
        input(f"{S.dim}Press Enter for the next question…{S.reset}")
    else:
        time.sleep(1.0 if ok else 2.0)


# ---------------------------------------------------------------- game loops

def _next_question(game, trainer):
    if "generate" in game:
        return game["generate"]()
    item_id = trainer.pick_id()
    return item_id, game["make_question"](item_id)


def run_quiz(game, timed=False):
    trainer = Trainer(game.get("ids", []),
                      mastered_at=game.get("mastered_at", MASTERED_AT))
    clear()
    header(f"{game['name']}", game.get("desc", ""))
    print(highscore_line(game["key"]))
    if not timed:
        print(f"{S.dim}Each item needs {MASTERED_AT} correct in a row to be mastered, "
              f"then it rests until you've covered them all.{S.reset}")
    input(f"{S.dim}Press Enter to start…{S.reset}")
    clear()

    duration = 60
    start = time.time()
    last_id = None

    while True:
        if timed:
            remaining = duration - (time.time() - start)
            if remaining <= 0:
                break
        else:
            print(status_line(trainer))

        item_id, q = _next_question(game, trainer)
        if q is None:              # sequential generator ran out (exam mode)
            break
        if timed and item_id == last_id:
            item_id, q = _next_question(game, trainer)
        last_id = item_id

        if timed:
            raw = input(f"{S.cyan}[{int(remaining):>2}s]{S.reset} {q.get('inline', q['text'])} ")
            if raw.strip().upper() == "Q":
                break
            ok = check_answer(raw, q)
            just_mastered = trainer.record(item_id, ok)
            mark = f"{S.green}✔{S.reset} {q['reveal']}" if ok else f"{S.red}✘{S.reset} {q['reveal']}"
            if ok and just_mastered:
                mark += f"  {S.yellow}🎯{S.reset}"
            print(f"   {mark}")
        else:
            raw = get_answer(q)
            if raw is None or raw.strip().upper() == "Q":
                break
            ok = check_answer(raw, q)
            q["last_raw"] = raw
            just_mastered = trainer.record(item_id, ok)
            feedback(ok, q, just_mastered)
            if trainer.all_mastered() and not trainer.celebrated:
                trainer.celebrated = True
                print(f"\n{S.yellow}{S.bold}🎉 ALL ITEMS MASTERED! 🛫 Cleared for takeoff!{S.reset}\n")
                time.sleep(1.5)

    finish(trainer, game)


def run_flashcards(cards_fn, game):
    clear()
    header(game["name"], game.get("desc", ""))
    cards = list(cards_fn())
    order = input(f"Order — (a)lphabetical/as-listed or (s)huffled? "
                  f"[{S.bold}a{S.reset}{S.dim}]:{S.reset} ").strip().lower()
    if order == "s":
        random.shuffle(cards)

    i = 0
    while i < len(cards):
        card = cards[i]
        clear()
        header(game["name"], game.get("desc", ""))
        print(f"  {S.dim}── card {i + 1}/{len(cards)} ──{S.reset}\n")
        print(f"        {S.cyan}{S.bold}{card['big']}{S.reset}\n")
        if card.get("emo"):
            print(f"        {card['emo'] * 3}\n")
        for line in card.get("lines", []):
            print(f"        {line}")
        if card.get("lines"):
            print()
        if card.get("note"):
            print(f"        {S.dim}“{card['note']}”{S.reset}\n")
        cmd = input(f"  {S.dim}[Enter = next card · b = back one · q = stop]{S.reset} ").strip().lower()
        if cmd == "q":
            break
        if cmd == "b" and i > 0:
            i -= 1
        elif cmd != "b":
            i += 1

    print(f"\n{S.cyan}Pictures first, then the quiz — that's how it sticks. ✈{S.reset}")
    input(f"{S.dim}Press Enter to return…{S.reset}")


def finish(trainer, game):
    if trainer.asked == 0:
        print(f"\n{S.dim}No questions answered.{S.reset}")
        return
    pct = 100 * trainer.right / trainer.asked
    label_of = game.get("label", lambda i: str(i))
    print(f"\n{S.bold}{S.blue}── Session summary ──{S.reset}")
    print(f"  Score:        {S.bold}{trainer.score}{S.reset}")
    if save_highscore(game["key"], trainer.score):
        print(f"  {S.yellow}★ New personal best!{S.reset}")
    print(f"  Answered:     {trainer.asked}")
    print(f"  Correct:      {trainer.right} ({pct:.0f}%)")
    print(f"  Best streak:  {trainer.best_streak}")
    print(f"  Mastered:     {trainer.mastered_count()}/{len(trainer.focus)} items")

    remaining = [i for i in trainer.focus if not trainer.mastered(i)]
    if remaining:
        print(f"  Remaining:    {S.yellow}{len(remaining)}/{len(trainer.focus)}{S.reset} to master")
        preview = ", ".join(label_of(i) for i in remaining[:8])
        more = f" … +{len(remaining) - 8} more" if len(remaining) > 8 else ""
        print(f"  {S.dim}→ {preview}{more}{S.reset}")
    else:
        print(f"  Remaining:    none — full set mastered {S.yellow}🏆{S.reset}")

    if trainer.all_mastered():
        print(f"\n  {S.yellow}🏆 Every item mastered this session — flawless work!{S.reset}")
    else:
        weak = [i for i, s in trainer.stats.items() if s["asked"] and s["right"] < s["asked"]]
        if weak:
            names = ", ".join(label_of(i) for i in weak[:6])
            print(f"\n  {S.yellow}Worth reviewing:{S.reset} {names}")

    input(f"\n{S.dim}Press Enter to return…{S.reset}")


def play(game):
    if game["type"] == "sim":
        game["run"]()
        return
    if game["type"] == "flashcards":
        run_flashcards(game["cards"], game)
    elif game["type"] == "timed":
        run_quiz(game, timed=True)
    else:
        run_quiz(game)


# ---------------------------------------------------------------- menus

def suite_menu(packs):
    while True:
        clear()
        header("🎓 PPL TRAINER", "Memorize the theory — master it twice in a row and it rests.")
        print("  Subjects:\n")
        for n, pack in enumerate(packs, 1):
            print(f"  {S.cyan}{n}){S.reset} {pack['icon']}  {S.bold}{pack['title']}{S.reset}"
                  f"  {S.dim}— {pack['tagline']}{S.reset}")
        print(f"\n  {S.dim}q) Quit{S.reset}")
        choice = input(f"\n{S.dim}Choose a subject:{S.reset} ").strip().lower()
        if choice in ("q", "quit", "exit"):
            print(f"\n{S.cyan}Good luck, and happy landings! ✈{S.reset}\n")
            return
        try:
            pack = packs[int(choice) - 1]
        except (ValueError, IndexError):
            print(f"{S.yellow}Pick a number or q.{S.reset}")
            time.sleep(0.8)
            continue
        pack_menu(pack)


def pack_menu(pack):
    games = pack["games"]
    while True:
        clear()
        header(f"{pack['icon']} {pack['title']}", pack["tagline"])
        for n, game in enumerate(games, 1):
            print(f"  {S.cyan}{n}){S.reset} {game['name']:<26} {S.dim}{game.get('desc', '')}{S.reset}")
        if pack.get("study"):
            print(f"  {S.cyan}s){S.reset} {'Study sheet':<26} {S.dim}the full reference tables{S.reset}")
        print(f"\n  {S.dim}b) Back to subjects{S.reset}")
        choice = input(f"\n{S.dim}Choose a game:{S.reset} ").strip().lower()
        if choice == "b":
            return
        if choice == "s" and pack.get("study"):
            clear()
            pack["study"]()
        try:
            play(games[int(choice) - 1])
        except (ValueError, IndexError):
            print(f"{S.yellow}Pick a number, s or b.{S.reset}")
            time.sleep(0.8)


def main():
    from trainer.packs import PACKS
    suite_menu(PACKS)
