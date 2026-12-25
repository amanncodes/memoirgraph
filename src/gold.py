"""Make blank label files (make FIRST LAST), re-extract text (refresh), validate (check)."""

import json
import logging
import random
import sys
from pathlib import Path

import pymupdf

import log as logsetup
from pdftext import page_text as raw_text

PDF = Path("data/book.pdf")
GOLD = Path("data/gold")
TYPES = {"person", "place", "event"}
RELATIONS = {
    "family_of",
    "worked_with",
    "met",
    "born_in",
    "lived_in",
    "visited",
    "participated_in",
    "happened_in",
}

log = logging.getLogger("gold")


def page_text(page):
    return " ".join(raw_text(page).split())


def make(first, last, n_tune=30, n_test=20):
    if GOLD.exists():
        sys.exit("data/gold already exists; not overwriting your labels.")
    doc = pymupdf.open(PDF)
    usable = [p for p in range(first, last + 1) if len(page_text(doc[p - 1])) > 800]
    random.seed(42)
    picked = random.sample(usable, n_tune + n_test)
    for split, pages in (("tune", picked[:n_tune]), ("test", picked[n_tune:])):
        folder = GOLD / split
        folder.mkdir(parents=True)
        for p in sorted(pages):
            (folder / f"page_{p:03}.txt").write_text(page_text(doc[p - 1]), encoding="utf-8")
            blank = {"page": p, "done": False, "entities": [], "relations": []}
            (folder / f"page_{p:03}.json").write_text(json.dumps(blank, indent=2), encoding="utf-8")
    log.info("%d tune and %d test pages in %s", n_tune, n_test, GOLD)


def refresh():
    """Re-extract the .txt files. Labels are left alone."""
    doc = pymupdf.open(PDF)
    for path in sorted(GOLD.glob("*/*.txt")):
        new = page_text(doc[int(path.stem.split("_")[1]) - 1])
        if new != path.read_text(encoding="utf-8"):
            path.write_text(new, encoding="utf-8")
            log.info("changed: %s", path)


def check():
    done = errors = 0
    for path in sorted(GOLD.glob("*/*.json")):
        try:
            d = json.loads(path.read_text(encoding="utf-8-sig"))
            text = path.with_suffix(".txt").read_text(encoding="utf-8")
            names, bad = set(), []
            for e in d["entities"]:
                names.add(e["name"])
                if e["type"] not in TYPES:
                    bad.append(f"unknown type {e['type']}")
                if not e["mentions"]:
                    bad.append(f"no mentions for {e['name']}")
                bad += [f"'{m}' not on page" for m in e["mentions"] if m not in text]
            for r in d["relations"]:
                if r["relation"] not in RELATIONS:
                    bad.append(f"unknown relation {r['relation']}")
                bad += [
                    f"'{r[k]}' is not a listed entity"
                    for k in ("source", "target")
                    if r[k] not in names
                ]
            done += bool(d["done"])
        except (ValueError, KeyError, TypeError) as err:
            bad = [f"broken file: {err!r}"]
        for b in bad:
            # printed only: problems can quote names from the book
            print(f"{path}: {b}")  # noqa: T201
        errors += len(bad)
    log.info("%d pages marked done, %d problems", done, errors)


if __name__ == "__main__":
    logsetup.setup()
    if sys.argv[1:2] == ["make"] and len(sys.argv) == 4:
        make(int(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1:] == ["refresh"]:
        refresh()
    elif sys.argv[1:] == ["check"]:
        check()
    else:
        sys.exit("usage: gold.py make FIRST_PAGE LAST_PAGE | gold.py refresh | gold.py check")
