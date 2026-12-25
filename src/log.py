"""Shared logging: console and logs/pipeline.log. Never log book text."""

import logging
from pathlib import Path


def setup():
    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler("logs/pipeline.log", encoding="utf-8"),
        ],
    )
