"""Draft labels with a local Ollama model. You still review every page.

usage: python src/autolabel.py MODEL   (tune pages only, never test pages)
"""

import json
import logging
import sys
import urllib.request

import log as logsetup
from gold import GOLD, RELATIONS, TYPES

URL = "http://localhost:11434/api/chat"
log = logging.getLogger("autolabel")


def obj(**props):
    return {"type": "object", "properties": props, "required": list(props)}


def arr(items):
    return {"type": "array", "items": items}


TEXT = {"type": "string"}
SCHEMA = obj(
    entities=arr(
        obj(name=TEXT, type={"type": "string", "enum": sorted(TYPES)}, mentions=arr(TEXT))
    ),
    relations=arr(
        obj(source=TEXT, target=TEXT, relation={"type": "string", "enum": sorted(RELATIONS)})
    ),
)
PROMPT = """Label the page below. Use only what the page says.
List named people, places and events. "name" is the fullest form of the name.
"mentions" are the exact strings used on this page, never pronouns.
Relations must connect two listed names.

PAGE:
"""


def ask(model, text):
    for temperature, penalty in ((0, 1.1), (0.4, 1.3)):
        body = {
            "model": model,
            "stream": False,
            "think": False,
            "format": SCHEMA,
            "options": {
                "temperature": temperature,
                "repeat_penalty": penalty,
                "num_ctx": 8192,
                "num_predict": 2048,
            },
            "messages": [{"role": "user", "content": PROMPT + text}],
        }
        req = urllib.request.Request(
            URL, json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=600) as res:
            reply = json.load(res)["message"]["content"]
        try:
            return json.loads(reply)
        except ValueError as err:
            error = err
            log.warning("unreadable reply at temperature %s", temperature)
    raise error


def clean(draft, text):
    """Drop bad mentions and relations, and capitalise lowercase names."""

    def fix(name):
        return name.title() if name.islower() else name

    entities = []
    for e in draft["entities"]:
        e["name"] = fix(e["name"])
        e["mentions"] = [m for m in dict.fromkeys(e["mentions"]) if m and m in text]
        if e["mentions"]:
            entities.append(e)
    names = {e["name"] for e in entities}
    relations = [
        {**r, "source": fix(r["source"]), "target": fix(r["target"])} for r in draft["relations"]
    ]
    relations = [r for r in relations if r["source"] in names and r["target"] in names]
    return entities, relations


def main(model):
    for path in sorted((GOLD / "tune").glob("*.json")):
        label = json.loads(path.read_text(encoding="utf-8-sig"))
        if label["done"] or label["entities"]:
            continue  # never overwrite your work
        text = path.with_suffix(".txt").read_text(encoding="utf-8")
        try:
            label["entities"], label["relations"] = clean(ask(model, text), text)
        except (ValueError, KeyError) as err:
            log.error("%s: bad reply, skipped (%s)", path.name, type(err).__name__)
            continue
        path.write_text(json.dumps(label, indent=2, ensure_ascii=False), encoding="utf-8")
        log.info("%s: %d entities drafted", path.name, len(label["entities"]))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    logsetup.setup()
    main(sys.argv[1])
