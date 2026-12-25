"""PDF -> data/chunks.jsonl, each chunk tagged with chapter and PDF page."""

import json
import logging
import random
import re
import sys
from pathlib import Path

import pymupdf

import log as logsetup
from pdftext import page_text

PDF = Path("data/book.pdf")
OUT = Path("data/chunks.jsonl")
MAX_CHARS = 1200
OVERLAP = 2  # sentences repeated between neighbouring chunks
log = logging.getLogger("ingest")
ABBREV = re.compile(r"\b(Mr|Mrs|Ms|Dr|Prof|Shri|Smt|St|Gen|Col|Lt|[A-Z])\.$")


def sentences(text):
    out = []
    for part in re.split(r'(?<=[.!?])\s+|(?<=[.!?]["”’])\s+', text):
        if out and ABBREV.search(out[-1]):
            out[-1] += " " + part  # don't split after "Dr." or an initial
        elif part:
            out.append(part)
    return out


def chunk(sents):
    cur, fresh = [], 0
    for s in sents:
        if fresh and len(" ".join(cur + [s])) > MAX_CHARS:
            yield " ".join(cur)
            cur, fresh = cur[-OVERLAP:], 0
        cur.append(s)
        fresh += 1
    if fresh:
        yield " ".join(cur)


def chapter_for(toc, page):
    title = None
    for level, name, start in toc:
        if level == 1 and start <= page:
            title = name
    return title


def ingest():
    doc = pymupdf.open(PDF)
    toc = doc.get_toc()
    if not toc:
        log.warning("No table of contents in this PDF: chapter will be empty.")
    n = 0
    with OUT.open("w", encoding="utf-8") as f:
        for page_no, page in enumerate(doc, start=1):
            text = page_text(page)
            text = re.sub(r"(\w)-\n([a-z])", r"\1\2", text)  # rejoin hyphenated words
            text = " ".join(text.split())
            for body in chunk(sentences(text)):
                n += 1
                row = {"id": n, "page": page_no, "chapter": chapter_for(toc, page_no), "text": body}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    log.info("%d chunks from %d pages -> %s", n, len(doc), OUT)


def sample(k=20):
    rows = [json.loads(line) for line in OUT.open(encoding="utf-8")]
    for r in random.sample(rows, min(k, len(rows))):
        # printed, not logged: book text must stay out of the log file
        print(f"\n[{r['id']}] page {r['page']} | {r['chapter']}\n{r['text'][:300]}")  # noqa: T201


if __name__ == "__main__":
    logsetup.setup()
    if "--sample" in sys.argv:
        sample()
    else:
        ingest()
