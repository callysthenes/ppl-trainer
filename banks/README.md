# Question banks (local only — never commit)

This folder holds question banks played by the **EASA Question Banks**
pack. Files here are gitignored on purpose: they are extracted from
copyrighted books and are for **your personal study only**.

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

Structure is validated on load — broken entries are skipped silently.

## Generating banks from your own PDFs

```bash
python3 tools/extract_banks.py "<path/to/question-bank-book.pdf>" <key> "<Title>"
```

Works on the Pooleys *"Questions, Answers & Explanations"* series layout.
The extractor is heuristic (the PDFs are scanned with imperfect OCR), so
treat the output as a **draft**: check `answer` fields against the book
before trusting a question, and delete anything that looks mangled.
You can also just write bank files by hand in the format above.
