#!/usr/bin/env python3
"""Aviation Alphabet Trainer.

A terminal game for memorizing the ICAO/NATO phonetic alphabet
(Alpha, Bravo, Charlie, ...) with picture mnemonics.

Run:  python3 aviation_alphabet.py
"""

import json
import os
import random
import sys
import time

NATO_ALPHABET = {
    "A": "Alfa",
    "B": "Bravo",
    "C": "Charlie",
    "D": "Delta",
    "E": "Echo",
    "F": "Foxtrot",
    "G": "Golf",
    "H": "Hotel",
    "I": "India",
    "J": "Juliett",
    "K": "Kilo",
    "L": "Lima",
    "M": "Mike",
    "N": "November",
    "O": "Oscar",
    "P": "Papa",
    "Q": "Quebec",
    "R": "Romeo",
    "S": "Sierra",
    "T": "Tango",
    "U": "Uniform",
    "V": "Victor",
    "W": "Whiskey",
    "X": "X-ray",
    "Y": "Yankee",
    "Z": "Zulu",
}

# A picture for every word: see it, link it, remember it.
EMOJI = {
    "A": "🅰️",   "B": "👏",   "C": "🍫",   "D": "🔺",   "E": "📣",
    "F": "🦊",   "G": "⛳",   "H": "🏨",   "I": "🇮🇳",   "J": "💔",
    "K": "⚖️",   "L": "🦙",   "M": "🎤",   "N": "🍂",   "O": "🏆",
    "P": "👨",   "Q": "🍁",   "R": "🌹",   "S": "⛰️",   "T": "💃",
    "U": "🎖️",   "V": "✌️",   "W": "🥃",   "X": "🦴",   "Y": "🧢",
    "Z": "🛡️",
}

# One-line memory hooks that pair the picture with the word.
MNEMONIC = {
    "A": "first in line — α, the alpha",
    "B": "BRAVO! applause for a job well done",
    "C": "Charlie and the Chocolate Factory",
    "D": "DELTA = triangle Δ (think river delta)",
    "E": "shout “E!” and hear the ECHO bounce back",
    "F": "a dancing FOX does the FOXTROT",
    "G": "tee off on the GOLF green",
    "H": "check into the HOTEL",
    "I": "the flag of INDIA",
    "J": "JULIETT waits on her balcony for Romeo",
    "K": "a KILO of sugar on the scales",
    "L": "a LLAMA trekking near Lima, Peru",
    "M": "MIKE talks into the microphone",
    "N": "NO-vember: the leaves are falling",
    "O": "an OSCAR for best picture",
    "P": "PAPA reads the bedtime story",
    "Q": "maple syrup from QUEBEC",
    "R": "ROMEO woos Juliet with a rose",
    "S": "the SIERRA mountain range",
    "T": "TANGO in Buenos Aires",
    "U": "dress in your military UNIFORM",
    "V": "V for VICTORY",
    "W": "a glass of WHISKEY",
    "X": "the X-RAY shows the bones",
    "Y": "a YANKEE baseball cap",
    "Z": "a ZULU warrior with a shield",
}

# Common alternative spellings so near-misses aren't marked wrong.
ALIASES = {
    "A": {"alpha"},          # ICAO spells it ALFA, but ALPHA is ubiquitous
    "J": {"juliet", "juliett"},
    "X": {"xray", "x ray", "x–ray"},
}

HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "aviation_alphabet_scores.json")

# How many consecutive correct answers make a letter "mastered"
# (it then stops coming up until every letter is mastered).
MASTERED_AT = 2

# ---------------------------------------------------------------- utilities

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


def normalize(text):
    """Lowercase, strip punctuation/spaces so answers are forgiving."""
    text = text.strip().lower()
    replacements = {"-": "", "_": "", " ": "", "–": "", ".": "", "'": ""}
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def is_correct(letter, answer):
    answer = normalize(answer)
    correct = normalize(NATO_ALPHABET[letter])
    if answer == correct:
        return True
    return answer in {normalize(a) for a in ALIASES.get(letter, set())}


def clear():
    print("\033[2J\033[H" if S.reset else "\n" * 2, end="")


def banner():
    print(f"""{S.cyan}{S.bold}
     _    _   _ ____   _____   ____    _    ____  _____ ____  _  _______ ____  
    / \\  | | | |  _ \\|_   _| / ___|  / \\  |  _ \\|_   _|  _ \\| |/ / ____|  _ \\ 
   / _ \\ | | | | |_) | | |  | |  _  / _ \\ | |_) | | | | |_) | ' /|  _| | |_) |
  / ___ \\| |_| |  _ <  | |  | |_| |/ ___ \\|  _ <  | | |  _ <| . \\| |___|  _ < 
 /_/   \\_\\\\___/|_| \\_\\ |_|   \\____/_/   \\_\\_| \\_\\ |_| |_| \\_\\_|\\_\\_____|_| \\_\\{S.reset}
{S.dim}        ICAO / NATO phonetic alphabet trainer — say it like a controller{S.reset}
""")


def load_highscores():
    try:
        with open(HIGHSCORE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_highscore(mode, score):
    scores = load_highscores()
    if score > scores.get(mode, 0):
        scores[mode] = score
        try:
            with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
                json.dump(scores, f, indent=2)
        except OSError:
            pass
        return True
    return False


def highscore_line(mode):
    best = load_highscores().get(mode)
    if best is None:
        return f"{S.dim}Personal best: none yet{S.reset}"
    return f"{S.dim}Personal best: {best}{S.reset}"


# ---------------------------------------------------------------- question engine

class Trainer:
    """Chooses letters intelligently:

    1. New letters are introduced first.
    2. Letters you haven't mastered come up most (misses boost priority).
    3. Mastered letters (2 correct in a row) rest until *every* letter
       is mastered — then everything becomes mixed review.
    """

    def __init__(self, focus_letters=None):
        self.focus = focus_letters or list(NATO_ALPHABET)
        self.stats = {l: {"asked": 0, "right": 0} for l in self.focus}
        self.consecutive = {l: 0 for l in self.focus}
        self.streak = 0
        self.best_streak = 0
        self.score = 0
        self.celebrated = False

    def mastered(self, letter):
        return self.consecutive[letter] >= MASTERED_AT

    def mastered_count(self):
        return sum(1 for l in self.focus if self.mastered(l))

    def all_mastered(self):
        return self.mastered_count() == len(self.focus)

    def pick_letter(self):
        fresh = [l for l in self.focus if self.stats[l]["asked"] == 0]
        if fresh and random.random() < 0.85:
            return random.choice(fresh)  # meet the whole alphabet early

        unmastered = [l for l in self.focus if not self.mastered(l)]
        if unmastered:
            weights = []
            for l in unmastered:
                wrong = self.stats[l]["asked"] - self.stats[l]["right"]
                needs = MASTERED_AT - self.consecutive[l]
                weights.append(1 + 5 * wrong + 3 * needs)
            return random.choices(unmastered, weights=weights, k=1)[0]

        return random.choice(self.focus)  # full review mode

    def record(self, letter, ok):
        stats = self.stats[letter]
        stats["asked"] += 1
        just_mastered = False
        if ok:
            stats["right"] += 1
            self.streak += 1
            self.score += 10 + min(self.streak, 10)  # streak bonus
            self.best_streak = max(self.best_streak, self.streak)
            self.consecutive[letter] += 1
            just_mastered = (self.consecutive[letter] == MASTERED_AT)
        else:
            self.streak = 0
            self.score = max(0, self.score - 5)
            self.consecutive[letter] = 0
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


# ---------------------------------------------------------------- questions

def ask_multiple_choice(letter):
    options = [letter]
    while len(options) < 4:
        pick = random.choice(list(NATO_ALPHABET))
        if pick not in options:
            options.append(pick)
    random.shuffle(options)
    word = NATO_ALPHABET[letter]
    print(f"\n{S.bold}Which letter does {S.magenta}“{word}”{EMOJI[letter]} "
          f"stand for?{S.reset}")
    labels = "ABCD"
    for label, opt in zip(labels, options):
        print(f"   {S.cyan}{label}){S.reset} {opt}")
    choice = input(f"{S.dim}Your choice [A–D, or Q to quit]:{S.reset} ").strip().upper()
    if choice == "Q":
        return None
    if choice not in labels:
        print(f"{S.yellow}Please pick A, B, C or D.{S.reset}")
        return ask_multiple_choice(letter)
    picked = options[labels.index(choice)]
    return picked == letter, picked


def ask_letter_to_word(letter):
    # No picture shown here: recall the word yourself, then see the image.
    print(f"\n{S.bold}What is the phonetic word for {S.magenta}“{letter}”{S.reset}{S.bold}?{S.reset}")
    answer = input(f"{S.dim}Your answer (or Q to quit):{S.reset} ")
    if answer.strip().upper() == "Q":
        return None
    return is_correct(letter, answer), answer


def ask_word_to_letter(letter):
    # The picture appears with the word — pure reinforcement, no spoiler.
    word = NATO_ALPHABET[letter]
    print(f"\n{S.bold}Which letter is {S.magenta}“{word}”{S.reset} {EMOJI[letter]}{S.bold}?{S.reset}")
    answer = input(f"{S.dim}Your answer (or Q to quit):{S.reset} ")
    if answer.strip().upper() == "Q":
        return None
    return normalize(answer) == letter.lower(), answer


def feedback(ok, letter, answer="", just_mastered=False):
    word = NATO_ALPHABET[letter]
    picture = f"{word} {EMOJI[letter]}  {S.dim}({MNEMONIC[letter]}){S.reset}"
    if ok:
        print(f"{S.green}✔ Correct!{S.reset} {letter} — {picture}")
        if just_mastered:
            print(f"{S.yellow}🎯 {letter} mastered — off your active list!{S.reset}")
    else:
        if answer.strip():
            print(f"{S.red}✘ You said “{answer.strip()}”.{S.reset}", end=" ")
        print(f"{S.red}Correct answer:{S.reset} {S.bold}{letter} — {picture}")
    time.sleep(1.0 if ok else 2.0)  # a beat to absorb word + image


def run_quiz(mode_name, ask, round_label, show_status=True):
    clear()
    banner()
    trainer = Trainer()
    print(f"{S.bold}{S.blue}── {round_label} ──{S.reset}   {highscore_line(mode_name)}")
    print(f"{S.dim}Each letter needs {MASTERED_AT} correct in a row to be mastered, "
          f"then it rests until you've covered them all.{S.reset}")
    input(f"{S.dim}Press Enter to start…{S.reset}")
    clear()
    banner()

    while True:
        if show_status:
            print(status_line(trainer))
        letter = trainer.pick_letter()
        result = ask(letter)
        if result is None:  # user quit
            break
        ok, answer = result
        just_mastered = trainer.record(letter, ok)
        feedback(ok, letter, answer, just_mastered=just_mastered)
        if trainer.all_mastered() and not trainer.celebrated:
            trainer.celebrated = True
            print(f"\n{S.yellow}{S.bold}🎉 FULL ALPHABET MASTERED! 🛫 Cleared for takeoff!{S.reset}\n")
            time.sleep(1.5)

    finish(trainer, mode_name)


def run_timed():
    clear()
    banner()
    trainer = Trainer()
    duration = 60
    print(f"{S.bold}{S.blue}── Time attack ──{S.reset}   {highscore_line('Time attack')}")
    print(f"How many correct answers can you get in {duration} seconds?")
    input(f"{S.dim}Press Enter to start…{S.reset}")
    clear()
    banner()
    start = time.time()
    last_letter = None

    while True:
        remaining = duration - (time.time() - start)
        if remaining <= 0:
            break
        letter = trainer.pick_letter()
        if letter == last_letter:
            letter = trainer.pick_letter()  # avoid immediate repeats
        last_letter = letter
        print(status_line(trainer))
        word = NATO_ALPHABET[letter]
        answer = input(f"{S.cyan}[{int(remaining):>2}s]{S.reset} Word for {S.magenta}{letter}{S.reset}? ")
        ok = is_correct(letter, answer)
        just_mastered = trainer.record(letter, ok)
        if ok:
            mark = f"{S.green}✔ {letter} — {word} {EMOJI[letter]}{S.reset}"
            if just_mastered:
                mark += f"  {S.yellow}🎯 mastered!{S.reset}"
        else:
            mark = f"{S.red}✘ {letter} — {word} {EMOJI[letter]}{S.reset}"
        print(f"   {mark}")

    finish(trainer, "Time attack")


# ---------------------------------------------------------------- flashcards & table

def show_flashcards():
    clear()
    banner()
    print(f"{S.bold}{S.blue}── Picture flashcards ──{S.reset}")
    print(f"{S.dim}Link each word to its picture — it's how controllers' brains do it.{S.reset}")
    order = input(f"\nOrder — (a)lphabetical or (s)huffled? [{S.bold}a{S.reset}{S.dim}]:{S.reset} ").strip().lower()
    cards = list(NATO_ALPHABET.items())
    if order == "s":
        random.shuffle(cards)
    else:
        cards.sort()

    i = 0
    while i < len(cards):
        letter, word = cards[i]
        clear()
        banner()
        print(f"  {S.dim}── card {i + 1}/{len(cards)} ──{S.reset}\n")
        print(f"        {S.cyan}{S.bold}{letter}{S.reset}   →   {S.bold}{word}{S.reset}\n")
        print(f"        {EMOJI[letter] * 3}\n")
        print(f"        {S.dim}“{MNEMONIC[letter]}”{S.reset}\n")
        cmd = input(f"  {S.dim}[Enter = next card · b = back one · q = stop]{S.reset} ").strip().lower()
        if cmd == "q":
            break
        if cmd == "b" and i > 0:
            i -= 1  # review the previous card again
        elif cmd != "b":
            i += 1  # anything else (Enter) advances; 'b' on card 1 stays put

    print(f"\n{S.cyan}Now try quiz mode 1 and watch the pictures do the work. ✈{S.reset}")
    input(f"{S.dim}Press Enter to return to the menu…{S.reset}")


def show_table():
    clear()
    banner()
    print(f"{S.bold}{S.blue}── The ICAO/NATO phonetic alphabet ──{S.reset}\n")
    letters = sorted(NATO_ALPHABET)
    rows = (len(letters) + 1) // 2
    for i in range(rows):
        line = ""
        for letter in (letters[i], letters[i + rows] if i + rows < len(letters) else None):
            if letter:
                line += (f"   {S.cyan}{S.bold}{letter}{S.reset} {NATO_ALPHABET[letter]:<10}"
                         f"{EMOJI[letter]:<3}  ")
        print(line)
    print(f"""
{S.dim}Pronunciation tips (ICAO style):
  Alfa = AL-FA   Juliett = JU-LEE-ETT   Uniform = YOU-NEE-FORM
  Victor = VIK-TAH   X-ray = ECKS-RAY   Quebec = KEH-BECK{S.reset}""")
    input(f"\n{S.dim}Press Enter to return to the menu…{S.reset}")


# ---------------------------------------------------------------- summary & menu

def finish(trainer, mode_name):
    if trainer.asked == 0:
        print(f"\n{S.dim}No questions answered.{S.reset}")
        return
    pct = 100 * trainer.right / trainer.asked
    print(f"\n{S.bold}{S.blue}── Session summary ──{S.reset}")
    print(f"  Score:        {S.bold}{trainer.score}{S.reset}")
    if save_highscore(mode_name, trainer.score):
        print(f"  {S.yellow}★ New personal best!{S.reset}")
    print(f"  Answered:     {trainer.asked}")
    print(f"  Correct:      {trainer.right} ({pct:.0f}%)")
    print(f"  Best streak:  {trainer.best_streak}")
    print(f"  Mastered:     {trainer.mastered_count()}/{len(trainer.focus)} letters")

    if trainer.all_mastered():
        print(f"\n  {S.yellow}🏆 Every letter mastered this session — flawless radio work!{S.reset}")
    else:
        weak = [l for l, s in trainer.stats.items() if s["asked"] and s["right"] < s["asked"]]
        if weak:
            names = ", ".join(f"{l} ({NATO_ALPHABET[l]} {EMOJI[l]})" for l in weak[:6])
            print(f"\n  {S.yellow}Worth reviewing:{S.reset} {names}")

    input(f"\n{S.dim}Press Enter to return to the menu…{S.reset}")


MENU = """
  1) Letter → Word        (A → "Alfa")              typing, the classic drill
  2) Word → Letter        ("Alfa" 👏 → A)           typing, reverse direction
  3) Multiple choice      (pick the right letter)   easy warm-up
  4) Time attack          (60 seconds)              speed under pressure
  5) Picture flashcards   (🅰️ 👏 🍫 mnemonics)      learn the associations
  6) Study the table      (full alphabet + tips)
  q) Quit

  {dim}Letters need 2 correct in a row to be mastered; mastered letters
  rest until you've been through the whole alphabet.{reset}"""


def main():
    while True:
        clear()
        banner()
        print(MENU.format(dim=S.dim, reset=S.reset))
        choice = input(f"{S.dim}Choose a mode:{S.reset} ").strip().lower()

        if choice == "1":
            run_quiz("Letter → Word", ask_letter_to_word, "Letter → Word  (type the word)")
        elif choice == "2":
            run_quiz("Word → Letter", ask_word_to_letter, "Word → Letter  (type the letter)")
        elif choice == "3":
            run_quiz("Multiple choice", ask_multiple_choice, "Multiple choice  (pick the letter)")
        elif choice == "4":
            run_timed()
        elif choice == "5":
            show_flashcards()
        elif choice == "6":
            show_table()
        elif choice in ("q", "quit", "exit"):
            print(f"\n{S.cyan}Good luck, and happy landings! ✈{S.reset}\n")
            break
        else:
            print(f"{S.yellow}Pick 1–6 or q.{S.reset}")
            time.sleep(0.8)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print(f"\n{S.cyan}Cleared to depart. See you next session! ✈{S.reset}")
        sys.exit(0)
