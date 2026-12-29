"""Listening. It does not see you. It goes for whatever moved or made a noise last."""
from __future__ import annotations

from web.heavy import Burden


class Deaf(Burden):
    name, word = "deaf", "Listening"
    rule = "It does not see you. It goes for whatever moved or made a noise last."
    sign = "Somebody has laid felt over the threshold."
