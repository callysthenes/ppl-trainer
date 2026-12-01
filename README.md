# PPL Trainer 🎓✈️

Terminal games to memorize pilot theory (PPL(A)), built around three ideas:

1. **Mastery loop** — each item needs 2 correct in a row to be *mastered*;
   mastered items rest until you've covered everything, misses come back often.
2. **Picture mnemonics** — every fact has an emoji + one-line memory hook.
3. **Forgiving answers** — case/punctuation/spacing don't matter (`"3,500 ft"` == `"3500ft"`).

## Run

```bash
python3 ppl_trainer.py
```

## Subjects

| Pack | Contents |
|---|---|
| 🅰️ Aviation Alphabet | ICAO/NATO phonetic alphabet — typing drill, time attack, flashcards |
| 🚦 Air Law Essentials | light gun signals, squawk codes, semi-circular rule, VMC minima |
| 🌡️ Conversions: Spain ↔ USA | ft/m, NM/km, °C/°F, hPa/inHg, kt/km/h, kg/lb, L/gal — endless generated drills with tolerance for mental-math shortcuts |
| 📚 EASA Question Banks | exam-style questions by subject with explanations — AGK available in English and Spanish — see [banks/README.md](banks/README.md) |
| 🎮 Aerodynamics Visual Lab | 2D retro simulator — the four forces, AoA & stall with a live CL curve, P-factor & left-turning tendencies |
| ✈️ Controls & Axes | interactive plane lab (top/front/side views along the three axes) + drill: surfaces → ailerons/elevator/rudder → roll/pitch/yaw → axes → stability |
| 🎛️ Primary & Secondary Controls | what the pilot commands vs what is built in — flaps, slats, spoilers, trim vs winglets, dihedral, slots — with real aircraft examples (Cub, PA-28, C172, Bf 109, 737, Concorde) |

## Question banks from your own books

The 📚 pack plays question banks found in `banks/*.json` (gitignored —
copyrighted content stays on your machine). Two games per bank: a mastery
drill and an exam-style run through every question in book order, both
showing the book's explanation after each answer.

Extract draft banks from the Pooleys *"Questions, Answers & Explanations"*
series:

```bash
python3 tools/extract_banks.py "<book.pdf>" <key> "<Title>"
```

Extraction is heuristic (the PDFs are scanned with imperfect OCR), so
review the drafts before relying on them — or write bank files by hand
in the format documented in [banks/README.md](banks/README.md).

High scores are saved to `ppl_trainer_scores.json` (keyed per game).

## Adding a pack

1. Create `trainer/packs/<your_pack>.py` defining a `PACK` dict — see the docstring
   in `trainer/engine.py` for the full spec (packs → games → questions).
2. A game is either **bank-based** (`ids` + `make_question(id)`) or **dynamic**
   (`generate()` returning endless fresh problems, e.g. math drills).
3. Register it in `trainer/packs/__init__.py`.
