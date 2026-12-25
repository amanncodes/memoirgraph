"""Page text with drop caps joined back onto their word."""

from statistics import median


def page_text(page):
    lines = [
        line["spans"]
        for block in page.get_text("dict")["blocks"]
        if block["type"] == 0
        for line in block["lines"]
    ]
    spans = [s for line in lines for s in line if s["text"].strip()]
    if not spans:
        return ""
    body = median(s["size"] for s in spans)
    caps = [
        s
        for s in spans
        if len(s["text"].strip()) == 1 and s["text"].strip().isupper() and s["size"] > 1.8 * body
    ]
    used = []
    for cap in caps:
        x0, y0, x1, y1 = cap["bbox"]
        # spans to the right of the cap, level with it; the topmost one continues it
        beside = [
            s
            for s in spans
            if s not in caps
            and s["bbox"][0] > x0 + (x1 - x0) / 2
            and y0 < (s["bbox"][1] + s["bbox"][3]) / 2 < y1
        ]
        if beside:
            first = min(beside, key=lambda s: (s["bbox"][1], s["bbox"][0]))
            first["text"] = cap["text"].strip() + first["text"]
            used.append(cap)
    rows = []
    for line in lines:
        keep = [s for s in line if s not in used]
        text = "".join(s["text"] for s in keep).strip()
        if text:
            rows.append((round(keep[0]["bbox"][1]), keep[0]["bbox"][0], text))
    return "\n".join(text for _, _, text in sorted(rows))
