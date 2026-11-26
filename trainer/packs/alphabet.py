"""Pack: Aviation Alphabet — ICAO/NATO phonetic alphabet, Alpha to Zulu."""

import random

from trainer.engine import S, header, input_pause

NATO_ALPHABET = {
    "A": "Alfa",    "B": "Bravo",   "C": "Charlie", "D": "Delta",   "E": "Echo",
    "F": "Foxtrot", "G": "Golf",    "H": "Hotel",   "I": "India",   "J": "Juliett",
    "K": "Kilo",    "L": "Lima",    "M": "Mike",    "N": "November","O": "Oscar",
    "P": "Papa",    "Q": "Quebec",  "R": "Romeo",   "S": "Sierra",  "T": "Tango",
    "U": "Uniform", "V": "Victor",  "W": "Whiskey", "X": "X-ray",   "Y": "Yankee",
    "Z": "Zulu",
}

EMOJI = {
    "A": "🅰️",  "B": "👏",  "C": "🍫",  "D": "🔺",  "E": "📣",  "F": "🦊",
    "G": "⛳",  "H": "🏨",  "I": "🇮🇳",  "J": "💔",  "K": "⚖️",  "L": "🦙",
    "M": "🎤",  "N": "🍂",  "O": "🏆",  "P": "👨",  "Q": "🍁",  "R": "🌹",
    "S": "⛰️",  "T": "💃",  "U": "🎖️",  "V": "✌️",  "W": "🥃",  "X": "🦴",
    "Y": "🧢",  "Z": "🛡️",
}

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
    "A": ["alpha"],
    "J": ["juliet"],
}

LETTERS = sorted(NATO_ALPHABET)


def _reveal(letter):
    return (f"{letter} — {NATO_ALPHABET[letter]} {EMOJI[letter]}  "
            f"{S.dim}({MNEMONIC[letter]}){S.reset}")


def _answers_for(letter):
    return [NATO_ALPHABET[letter]] + ALIASES.get(letter, [])


def _q_letter_to_word(letter):
    # No picture shown here: recall the word yourself, then see the image.
    return {
        "text": f"What is the phonetic word for “{letter}”?",
        "inline": f"Word for “{letter}”?",
        "answers": _answers_for(letter),
        "reveal": _reveal(letter),
    }


def _q_word_to_letter(letter):
    # The picture appears with the word — pure reinforcement, no spoiler.
    return {
        "text": f"Which letter is “{NATO_ALPHABET[letter]}” {EMOJI[letter]}?",
        "inline": f"Letter for “{NATO_ALPHABET[letter]}” {EMOJI[letter]}?",
        "answers": [letter],
        "reveal": _reveal(letter),
    }


def _q_multiple_choice(letter):
    options = [letter]
    while len(options) < 4:
        pick = random.choice(LETTERS)
        if pick not in options:
            options.append(pick)
    random.shuffle(options)
    return {
        "text": f"Which letter does “{NATO_ALPHABET[letter]}” {EMOJI[letter]} stand for?",
        "choices": options,
        "answers": [letter],
        "reveal": _reveal(letter),
    }


def study_table():
    header("🅰️ The ICAO/NATO phonetic alphabet")
    rows = (len(LETTERS) + 1) // 2
    for i in range(rows):
        line = ""
        for letter in (LETTERS[i], LETTERS[i + rows] if i + rows < len(LETTERS) else None):
            if letter:
                line += (f"   {S.cyan}{S.bold}{letter}{S.reset} "
                         f"{NATO_ALPHABET[letter]:<10}{EMOJI[letter]:<3}  ")
        print(line)
    print(f"""
{S.dim}Pronunciation tips (ICAO style):
  Alfa = AL-FA   Juliett = JU-LEE-ETT   Uniform = YOU-NEE-FORM
  Victor = VIK-TAH   X-ray = ECKS-RAY   Quebec = KEH-BECK{S.reset}""")
    input_pause()


def _label(letter):
    return f"{letter} ({NATO_ALPHABET[letter]} {EMOJI[letter]})"


PACK = {
    "key": "alphabet",
    "title": "Aviation Alphabet",
    "icon": "🅰️",
    "tagline": "ICAO/NATO phonetic alphabet — Alpha to Zulu",
    "study": study_table,
    "games": [
        {
            "type": "quiz", "key": "alphabet-letter-word",
            "name": "Letter → Word", "desc": "A → “Alfa” — the classic drill",
            "ids": LETTERS, "make_question": _q_letter_to_word, "label": _label,
        },
        {
            "type": "quiz", "key": "alphabet-word-letter",
            "name": "Word → Letter", "desc": "“Alfa” 👏 → A — reverse direction",
            "ids": LETTERS, "make_question": _q_word_to_letter, "label": _label,
        },
        {
            "type": "quiz", "key": "alphabet-mc",
            "name": "Multiple choice", "desc": "pick the right letter — easy warm-up",
            "ids": LETTERS, "make_question": _q_multiple_choice, "label": _label,
        },
        {
            "type": "timed", "key": "alphabet-timed",
            "name": "Time attack", "desc": "60 seconds of letter → word",
            "ids": LETTERS, "make_question": _q_letter_to_word, "label": _label,
        },
        {
            "type": "flashcards", "key": "alphabet-cards",
            "name": "Picture flashcards", "desc": "🅰️ 👏 🍫 mnemonics — learn the associations",
            "cards": lambda: [
                {"big": f"{l}   →   {NATO_ALPHABET[l]}", "emo": EMOJI[l],
                 "lines": [], "note": MNEMONIC[l]}
                for l in LETTERS
            ],
        },
    ],
}
