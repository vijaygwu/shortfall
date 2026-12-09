"""Made-up display names for demo customers.

First and last names are drawn from two small built-in lists and paired at random
(deterministic for a given seed). The pairs are invented; they are not meant to name
anyone real.
"""
from __future__ import annotations

import random
from itertools import product

FIRST_NAMES = [
    "Maya", "Jordan", "Priya", "Luis", "Aisha", "Tomas", "Grace", "Devon", "Lena", "Marcus",
    "Nia", "Owen", "Rosa", "Samir", "Tessa", "Andre", "Bea", "Caleb", "Dana", "Elif",
    "Felix", "Gloria", "Hugo", "Imani", "Jonah", "Keiko", "Leon", "Mira", "Nolan", "Paloma",
]

LAST_NAMES = [
    "Okafor", "Lindqvist", "Moreno", "Haddad", "Brennan", "Tanaka", "Novak", "Castillo",
    "Whitfield", "Dube", "Rinaldi", "Kowalski", "Abara", "Petrov", "Delgado", "Osei",
    "Varga", "Mendez", "Holloway", "Fischer", "Quinlan", "Sato", "Nakamura", "Adeyemi",
    "Bianchi", "Ferreira", "Lund", "Marsh", "Ibarra", "Ostrowski",
]


def make_names(n: int, seed: int = 0) -> list[str]:
    """``n`` distinct "First Last" names, the same for the same ``seed``."""
    pairs = [f"{f} {l}" for f, l in product(FIRST_NAMES, LAST_NAMES)]
    rng = random.Random(seed)
    if n <= len(pairs):
        return rng.sample(pairs, n)
    # More customers than pairs: reuse pairs with a middle initial so names stay unique.
    out = rng.sample(pairs, len(pairs))
    letters = "ABCDEFGHJKLMNPRSTW"
    i = 0
    while len(out) < n:
        first, last = pairs[i % len(pairs)].split(" ")
        out.append(f"{first} {letters[(i // len(pairs)) % len(letters)]}. {last}")
        i += 1
    return out[:n]
