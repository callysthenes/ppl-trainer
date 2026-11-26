#!/usr/bin/env python3
"""Extract EASA question banks from 'Questions, Answers & Explanations' PDFs.

Reads a question-bank PDF (Pooleys EASA PPL revision papers series layout:
numbered questions with a-d options, followed by numbered '(Answer: X)'
explanations with FURTHER READING lines) and writes banks/<key>.json.

The output is a DRAFT for personal study — OCR is imperfect, so a report
lists skipped/broken questions for review.

IMPORTANT: the extracted banks are for your own private use only. Do not
commit or share them — the books are copyrighted.

Usage:
    python3 tools/extract_banks.py <pdf> <bank-key> <title>

Example:
    python3 tools/extract_banks.py \
        "/path/to/Questions... human performance....pdf" hpl "Human Performance & Limitations"
"""

import collections
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANKS = ROOT / "banks"

# ---------------------------------------------------------------- text helpers

def pdftotext(pdf):
    out = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"pdftotext failed: {out.stderr}")
    return out.stdout


def learn_noise_lines(lines):
    """Lines that repeat across pages are headers/margin junk, not content."""
    counts = collections.Counter(l.strip() for l in lines)

    def is_noise(line):
        s = line.strip()
        if not s:
            return True
        if re.fullmatch(r"[\s|_=$>#<.~\[\](){}`'*+\\/:;-]+", s):
            return True
        if re.fullmatch(r"(INTENTIONALLY\s+BLANK|CORRECT\s+ANSWERS:?|PERCENTAGES|EXPLANATIONS?)", s, re.I):
            return True
        stripped = re.sub(r"[^A-Za-z]", "", s)
        if stripped and len(s) >= 4 and stripped == stripped.upper() and counts[s] >= 5:
            return True                      # repeated ALL-CAPS page header
        if len(s) <= 3 and not re.search(r"\d", s) and counts[s] >= 3:
            return True                      # OCR margin fragments (N, os, sb, ...)
        return False

    return is_noise


OPTION_RE = re.compile(r"^\s*([a-dA-D])[.):\s]*\s*$")           # marker alone: "a." / "c"
OPTION_INLINE_RE = re.compile(r"^\s*([a-dA-D])[.)]\s*(\S.*)$")  # "b. — Text here"
NUM_RE = re.compile(r"^\s*(\d{1,3})\s*[.,):]?\s*$")             # "12." / "12," alone
NUM_INLINE_RE = re.compile(r"^\s*(\d{1,3})\s*[.,)]\s+(\S.*)$")  # "12. Question text"
ANSWER_RE = re.compile(r"\(Answer:\s*([A-Da-d])\)")
FURTHER_RE = re.compile(r"FURTHER READING:\s*(.*)", re.I)
FIGURE_RE = re.compile(
    r"\b(refer to|see)\b.*\b(figure|diagram|chart|graph|illustration|appendix)\b"
    r"|\b(?:the|this)\s+(?:figure|diagram|chart|graph|illustration)\s+(?:below|above|shows)", re.I)


def clean_fragment(text):
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^[_=\-—–:\s]+", "", text)   # OCR junk before option text
    return text.strip()


# ---------------------------------------------------------------- parsing

def strip_running_headers(text):
    """Drop running page headers/footers using pdftotext's form-feed page breaks.

    The first few and last few lines of each page are headers/footers; they are
    removed unless they look like question/option structure (markers, numbered
    questions) or carry real content (digits, sentence-length text).
    """
    marker = re.compile(r"^\s*(\d{1,3}\s*[.,):]?|[a-dA-D][.):])")
    pages = text.split("\f")
    out = []
    for page in pages:
        lines = page.splitlines()
        keep = [True] * len(lines)
        n = len(lines)
        for i in list(range(min(5, n))) + list(range(max(0, n - 2), n)):
            s = lines[i].strip()
            if not s:
                continue
            if marker.match(s):
                continue                       # structural line — keep
            if len(s) < 50 and not re.search(r"\d", s):
                keep[i] = False                # short text near page edge: header/footer
        out.extend(l for l, k in zip(lines, keep) if k)
    return "\n".join(out)


def parse(text):
    text = strip_running_headers(text)
    lines = text.splitlines()
    is_noise = learn_noise_lines(lines)

    questions = []      # {"num", "stem_lines", "options": [...]}
    explanations = []   # {"letter", "body", "source"}
    cur = None          # question being built
    cur_opt = None      # option index being filled
    pending_stem = None # stem seen right after a completed question (number lost to OCR)
    pending_bare = None # held bare number: real boundary or OCR junk — context decides
    last_bare_num = None# last bare number line — may label the next explanation
    exp = None          # explanation being built

    def complete():
        return (cur is not None and len(cur["options"]) == 4 and cur_opt == 3
                and bool(cur["options"][3]))

    def flush_question():
        nonlocal cur, cur_opt
        if cur and any(cur.get("stem_lines", [])) and len(cur.get("options", [])) >= 2:
            questions.append(cur)
        cur, cur_opt = None, None

    def start_question(num, stem_lines):
        nonlocal cur, cur_opt
        flush_question()
        cur = {"num": num, "stem_lines": list(stem_lines), "options": []}
        cur_opt = None

    for raw in lines:
        line = raw.rstrip()

        m = ANSWER_RE.search(line)
        if m:
            if exp:
                explanations.append(exp)
            body = line[m.end():].strip()
            num = None
            if last_bare_num is not None and 1 <= last_bare_num <= 40:
                num = last_bare_num
            exp = {"num": num, "letter": m.group(1).upper(), "body": [body], "source": ""}
            last_bare_num = None
            flush_question()
            pending_stem = None
            pending_bare = None
            continue

        if exp is not None:  # inside an explanation block
            fm = FURTHER_RE.search(line)
            if fm:
                exp["source"] = clean_fragment(fm.group(1))
                continue
            if NUM_RE.match(line):          # stray explanation number
                continue
            if is_noise(line):
                continue
            exp["body"].append(line.strip())
            continue

        m = NUM_INLINE_RE.match(line)
        if m:
            start_question(int(m.group(1)), [m.group(2)])
            pending_stem = None
            pending_bare = None
            continue

        m = NUM_RE.match(line)
        if m:
            num = int(m.group(1))
            last_bare_num = num
            if cur is None:
                start_question(num, [])
                continue
            if cur_opt is None and not cur["stem_lines"] and not cur["options"]:
                cur["num"] = num            # consecutive bare markers (answer-sheet grid)
                continue
            if complete():
                flush_question()
                start_question(num, [])
                pending_stem = None
                continue
            if cur_opt is not None and cur_opt >= 4:
                # cascade escape: option overflow means this "question" is OCR soup
                flush_question()
                start_question(num, [])
                pending_stem = None
                pending_bare = None
                continue
            # incomplete question: a bare number here is either the real next
            # question (in sequence) or margin junk — hold one, decide on context
            if num == cur["num"] + 1 or num == 1:
                if pending_bare is None:
                    pending_bare = num      # hold: real if content follows, junk if a number does
                else:
                    pending_bare = None     # two consecutive numbers while incomplete: junk
                continue
            pending_bare = None             # out-of-sequence number: junk
            continue

        m = OPTION_INLINE_RE.match(line)
        if m and cur is not None:
            cur_opt = len(cur["options"])
            cur["options"].append(clean_fragment(m.group(2)))
            pending_stem = None
            pending_bare = None
            continue

        m = OPTION_RE.match(line)
        if m and cur is not None:
            if pending_stem is not None:    # the stem arrived before its own options
                start_question(0, [pending_stem])
                pending_stem = None
            pending_bare = None
            cur_opt = len(cur["options"])
            cur["options"].append("")
            continue

        if cur is not None:
            if is_noise(line):
                continue
            if re.fullmatch(r"\d{1,3}", line.strip()):   # page number in stem context
                continue
            if pending_bare is not None:
                # the held number was a real question boundary: this line is its stem
                flush_question()
                start_question(pending_bare, [line.strip()])
                pending_bare = None
                continue
            if cur_opt is None:
                if cur["options"]:          # content after a finished question
                    flush_question()
                    pending_stem = line.strip()
                    continue
                cur["stem_lines"].append(line.strip())
            elif complete():
                # wrapped option text, or the next question's stem? Hold one line:
                # if an option marker follows, it was a stem; if more text follows,
                # it was a wrapped option after all.
                if pending_stem is None:
                    pending_stem = line.strip()
                else:
                    cur["options"][cur_opt] = clean_fragment(
                        cur["options"][cur_opt] + " " + pending_stem + " " + line.strip())
                    pending_stem = None
            elif cur_opt < len(cur["options"]):
                joined = clean_fragment(cur["options"][cur_opt] + " " + line.strip())
                cur["options"][cur_opt] = joined
    flush_question()
    if exp:
        explanations.append(exp)
    return questions, explanations


# ---------------------------------------------------------------- building banks

def build(questions, explanations, key, title):
    report, items, skipped = [], [], []

    if len(questions) != len(explanations):
        report.append(f"⚠ paired {len(questions)} questions with {len(explanations)} explanations")

    papers, prev_num = [], 99
    for q in questions:
        if q["num"] == 1 and prev_num >= 3:      # genuine paper restart
            papers.append([])
        if not papers:
            papers.append([])
        papers[-1].append(q)
        prev_num = max(prev_num, q["num"]) if q["num"] else prev_num
    paper_of = {id(q): n for n, paper in enumerate(papers, 1) for q in paper}

    seen_stems = set()
    items, skipped = [], []
    ei = 0                   # explanation pointer

    def pair(q, exp, pno, seq):
        stem = clean_fragment(" ".join(q["stem_lines"]))
        options = [clean_fragment(o) for o in q["options"][:4]]
        why = None
        if len(q["options"]) != 4:
            why = f"has {len(q['options'])} options"
        elif any(len(o) < 1 for o in options):
            why = "an option is empty"
        elif len(stem) < 12:
            why = "stem too short (OCR loss?)"
        elif len(set(o.lower() for o in options)) < 4:
            why = "duplicate options"
        elif FIGURE_RE.search(stem):
            why = "refers to a figure (not extractable)"
        elif len(clean_fragment(" ".join(exp["body"]))) < 15:
            why = "explanation too short"
        elif stem.lower() in seen_stems:
            why = "duplicate question"
        if why:
            skipped.append((pno, q["num"], why, stem[:60] or str(options[:2])))
            return None
        seen_stems.add(stem.lower())
        return {
            "id": f"{key}-{seq:03d}",
            "paper": pno,
            "q": stem,
            "choices": options,
            "answer": exp["letter"],
            "explanation": clean_fragment(" ".join(exp["body"])),
            "source": exp["source"],
        }

    seq = 0
    ei = 0                   # explanation pointer
    for q in questions:
        exp = None
        # Prefer pairing by the book's own numbering (survives OCR-lost
        # questions); fall back to positional pairing for numberless ones.
        if q["num"]:
            j = ei
            while j < len(explanations) and explanations[j].get("num") != q["num"]:
                j += 1
            if j < len(explanations):
                exp = explanations[j]
                ei = j + 1
        if exp is None and ei < len(explanations):
            exp = explanations[ei]
            ei += 1
        if exp is None:
            skipped.append((0, q["num"], "no explanation left to pair", ""))
            continue
        seq += 1
        item = pair(q, exp, paper_of.get(id(q), 1), seq)
        if item:
            items.append(item)

    dist = collections.Counter(i["answer"] for i in items)
    report.append(f"papers: {len(papers)}  questions: {len(questions)}  "
                  f"explanations: {len(explanations)}  kept: {len(items)}  skipped: {len(skipped)}")
    report.append("answer distribution: " + "  ".join(f"{k}:{dist.get(k, 0)}" for k in "ABCD"))
    for pno, num, why, frag in skipped[:15]:
        report.append(f"  skipped p{pno} q{num}: {why} — {frag}")
    if len(skipped) > 15:
        report.append(f"  … and {len(skipped) - 15} more skipped")
    return items, report


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    pdf, key, title = sys.argv[1], re.sub(r"[^a-z0-9-]", "-", sys.argv[2].lower()), sys.argv[3]
    text = pdftotext(pdf)

    # Explanations parse cleanly from the full text; questions are parsed in
    # sliding two-page windows so a page-boundary cascade can't poison the
    # whole document, while questions that span a page break still get both
    # halves. Duplicate stems (each question appears in two windows) are
    # deduplicated later.
    _, explanations = parse(text)
    pages = text.split("\f")
    questions = []
    for i in range(len(pages)):
        window = pages[i] + ("\f" + pages[i + 1] if i + 1 < len(pages) else "")
        qs, _ = parse(window)
        questions.extend(qs)

    # dedupe on normalized stem (keeps the first = earliest window)
    seen, unique = set(), []
    for q in questions:
        s = clean_fragment(" ".join(q["stem_lines"])).lower()
        if len(s) >= 12:
            if s in seen:
                continue
            seen.add(s)
        unique.append(q)

    items, report = build(unique, explanations, key, title)

    BANKS.mkdir(exist_ok=True)
    out = BANKS / f"{key}.json"
    data = {
        "title": title,
        "source": Path(pdf).name,
        "note": "Extracted draft for personal study only — review before relying on it. Do not distribute.",
        "questions": items,
    }
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\n=== {title} ===")
    for line in report:
        print(line)
    print(f"wrote {out} ({len(items)} questions)")


if __name__ == "__main__":
    main()
