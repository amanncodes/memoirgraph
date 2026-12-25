"""Precision, recall and F1 on pages marked done.

usage: python src/score.py data/pred/gliner_tune.json
A hit is the same mention text (ignoring case) and type on the same page.
"""

import json
import logging
import sys
from collections import Counter
from pathlib import Path

import log as logsetup
from gold import GOLD

log = logging.getLogger("score")


def pairs(items):
    return {(" ".join(text.lower().split()), kind) for text, kind in items}


def main(pred_file):
    pred_file = Path(pred_file)
    pred = json.loads(pred_file.read_text(encoding="utf-8"))
    split = pred_file.stem.rsplit("_", 1)[1]
    hit, guessed, actual = Counter(), Counter(), Counter()
    pages = 0
    for path in sorted((GOLD / split).glob("*.json")):
        label = json.loads(path.read_text(encoding="utf-8-sig"))
        if not label["done"] or path.stem not in pred:
            continue
        pages += 1
        gold = pairs((m, e["type"]) for e in label["entities"] for m in e["mentions"])
        found = pairs(pred[path.stem])
        for counter, items in ((hit, gold & found), (guessed, found), (actual, gold)):
            for _, kind in items:
                counter[kind] += 1
                counter["all"] += 1
    if not pages:
        sys.exit(f"No {split} pages are marked done yet.")
    log.info("%s: %d pages", split, pages)
    log.info("type     precision  recall  F1     gold")
    for kind in sorted(k for k in actual | guessed if k != "all") + ["all"]:
        p = hit[kind] / guessed[kind] if guessed[kind] else 0
        r = hit[kind] / actual[kind] if actual[kind] else 0
        f = 2 * p * r / (p + r) if p + r else 0
        log.info("%-8s %9.2f  %6.2f  %.2f  %5d", kind, p, r, f, actual[kind])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    logsetup.setup()
    main(sys.argv[1])
