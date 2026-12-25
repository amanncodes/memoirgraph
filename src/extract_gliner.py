"""GLiNER baseline: entities for each gold page -> data/pred/gliner_SPLIT.json

usage: python src/extract_gliner.py [tune|test]
"""

import json
import logging
import sys
from pathlib import Path

from gliner import GLiNER

import log as logsetup
from gold import GOLD, TYPES
from ingest import chunk, sentences

MODEL = "urchade/gliner_small-v2.1"
THRESHOLD = 0.5  # tune this on the tune pages only
log = logging.getLogger("gliner")


def main(split):
    model = GLiNER.from_pretrained(MODEL)
    out = {}
    for path in sorted((GOLD / split).glob("*.txt")):
        found = set()
        # GLiNER truncates long input, so feed it one chunk at a time
        for part in chunk(sentences(path.read_text(encoding="utf-8"))):
            for e in model.predict_entities(part, sorted(TYPES), threshold=THRESHOLD):
                found.add((e["text"], e["label"]))
        out[path.stem] = sorted(found)
        log.info("%s: %d entities", path.stem, len(found))
    target = Path("data/pred") / f"gliner_{split}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("saved %s", target)


if __name__ == "__main__":
    logsetup.setup()
    main(sys.argv[1] if len(sys.argv) > 1 else "tune")
