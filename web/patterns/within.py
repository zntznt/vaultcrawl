"""Levels of scale: a note with parts is a room with parts."""
from __future__ import annotations

from web.patterns import Pattern


class Within(Pattern):
    name = "within"
