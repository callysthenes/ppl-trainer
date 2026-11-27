# Question banks

This folder holds the question banks played by the **EASA Question Banks**
pack. Each `*.json` file is one bank with two games in the suite: a
mastery drill and an exam-style run.

The banks are **adapted from practice questions in the Air Pilot's Manuals
EASA PPL revision series** (originally extracted from scanned PDFs), then
rephrased and reviewed: stems and options were cleaned of OCR damage,
answers were verified against standard references, and a number of marked
answers were corrected — mispairings from the damaged source are marked
with a `"review"` field inside each file.

## Format

Each `*.json` file:

```json
{
  "title": "Human Performance & Limitations",
  "source": "where the questions came from",
  "questions": [
    {
      "id": "hpl-001",
      "paper": 1,
      "q": "The question text?",
      "choices": ["option A", "option B", "option C", "option D"],
      "answer": "B",
      "explanation": "why this is the answer",
      "source": "further reading reference"
    }
  ]
}
```

**Bilingual banks**: add optional Spanish fields — `q_es`, `choices_es`
(4 items, same order as `choices`) and `explanation_es`. When every
question in a bank carries them, the pack automatically creates a
Spanish set of games alongside the English ones (see `banks/agk.json`).

Structure is validated on load — broken entries are skipped silently.

## Generating more banks from your own PDFs

```bash
python3 tools/extract_banks.py "<path/to/question-bank-book.pdf>" <key> "<Title>"
```

Works on the Pooleys *"Questions, Answers & Explanations"* series layout.
The extractor is heuristic (the PDFs are scanned with imperfect OCR), so
its output is a **draft**: review stems, options and answers against the
book before committing anything, and keep raw extracts of copyrighted
material out of the repo — the committed banks above have been rephrased.
