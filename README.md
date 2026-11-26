# PPL Trainer 🎓✈️

Terminal games to memorize pilot theory (PPL(A)), built around three ideas:

1. **Mastery loop** — each item needs 2 correct in a row to be *mastered*;
   mastered items rest until you've covered everything, misses come back often.
2. **Picture mnemonics** — every fact has an emoji + one-line memory hook.
3. **Forgiving answers** — case/punctuation/spacing don't matter (`"3,500 ft"` == `"3500ft"`).

## Run

```bash
python3 ppl_trainer.py          # the suite
python3 aviation_alphabet.py    # the original standalone alphabet game
```

## Subjects

| Pack | Contents |
|---|---|
| 🅰️ Aviation Alphabet | ICAO/NATO phonetic alphabet, 4 game modes |
| 🚦 Air Law Essentials | light gun signals, squawk codes, semi-circular rule, VMC minima |
| 🌡️ Conversions: Spain ↔ USA | ft/m, NM/km, °C/°F, hPa/inHg, kt/km/h, kg/lb, L/gal — endless generated drills with tolerance for mental-math shortcuts |

High scores are saved to `ppl_trainer_scores.json` (keyed per game).

## Adding a pack

1. Create `trainer/packs/<your_pack>.py` defining a `PACK` dict — see the docstring
   in `trainer/engine.py` for the full spec (packs → games → questions).
2. A game is either **bank-based** (`ids` + `make_question(id)`) or **dynamic**
   (`generate()` returning endless fresh problems, e.g. math drills).
3. Register it in `trainer/packs/__init__.py`.
