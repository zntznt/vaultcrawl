"""The shared court: a note that belongs to two worlds is a room that belongs to two worlds."""
from __future__ import annotations

from web.patterns import Pattern


class Court(Pattern):
    name = "court"
