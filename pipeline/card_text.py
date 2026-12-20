#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
card_text.py -- the short description and the date that the catalog cards show.

The long description of a plugin stays on its own page. A card has room for three lines of about 40 characters, so
no card text passes CARD_MAX. When the long description or its Spanish translation is longer than that,
card_pitches.json holds a hand written sentence in both languages; the unit tests require it, because the automatic
cut below can stop in the middle of a sentence. The cut is only the last resort and never adds an ellipsis.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

CARD_MAX = 100
PITCHES_FILE = Path(__file__).resolve().parent / "card_pitches.json"
_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:$|T)")
_table = None


def table() -> dict:
    global _table
    if _table is None:
        _table = json.loads(PITCHES_FILE.read_text(encoding="utf-8"))
    return _table


def source_hash(pitch) -> str:
    return hashlib.sha1(str(pitch or "").encode("utf-8")).hexdigest()[:10]


def shorten(text: str, limit: int = CARD_MAX) -> str:
    """text if it fits; otherwise its whole sentences that fit, or its longest clause, or its whole words."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= limit:
        return text
    head = text[:limit]
    for pattern in (r"[.!?](?= )", r"(?=[:;,] )", r"(?= \()", r"(?= )"):
        ends = [m.end() if pattern.startswith("[") else m.start() for m in re.finditer(pattern, head)]
        ends = [e for e in ends if e >= limit // 3]
        if ends:
            cut = text[:ends[-1]].rstrip(" ,;:(-")
            return cut if cut[-1] in ".!?" else cut + "."
    return head[:limit - 1] + "."


def card_pitch(platform: str, repo: str, plain_pitch: str) -> str:
    """The English text of one card. plain_pitch: the long description without markdown."""
    entry = table().get("%s:%s" % (platform, repo))
    return entry["en"] if entry else shorten(plain_pitch)


def iso_date(value) -> str | None:
    """YYYY-MM-DD from a date or a timestamp; None for anything else."""
    m = _DATE.match(value) if isinstance(value, str) else None
    if not m:
        return None
    year, month, day = (int(part) for part in m.group(1).split("-"))
    try:
        __import__("datetime").date(year, month, day)
    except ValueError:
        return None
    return m.group(1)
