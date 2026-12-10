"""Turn raw bank descriptions into stable merchant keys.

Rule-based on purpose: it is transparent, fast and needs no API key. Stage A leaves
one hook for an LLM pass (``llm_normalize``) on descriptions the rules cannot
resolve; it is not wired in yet.

Examples:
    "POS DEBIT BAZAARLY MKTPL*C6833L"         -> "BAZAARLY MKTPL"
    "RIDEHOP *DRIVER PAYOUT X1Y2Z3"           -> "RIDEHOP DRIVER PAYOUT"
    "ACME STAFFING PAYROLL PPD ID: 4821937"   -> "ACME STAFFING PAYROLL"
    "REELHAVEN.COM 866-579"                   -> "REELHAVEN.COM"
    "QD *CORNER TACO TRUCK"                   -> "CORNER TACO TRUCK"
    "Card Purchase POS DEBIT THRIFTLEAF 29693" -> "THRIFTLEAF"   (payment-app layout, below)

Every merchant name here and in the generator is invented (CO-A6, finding 1).

The payment-app layout (``L6``) has no description column: the importer rebuilds one
from the transaction type, the notes and the sender or receiver, so every description
starts with the type. ``_APP_TYPE`` takes it off first, so the same purchase gives the
same merchant in every layout (Stage A, step 6).
"""
from __future__ import annotations

import re

import pandas as pd

_APP_TYPE = re.compile(r"^(CARD PURCHASE|DEPOSIT RECEIVED|PAYMENT SENT|PAYMENT RECEIVED|"
                       r"TRANSFER SENT|TRANSFER RECEIVED|P2P SENT|P2P RECEIVED)\s+")
_PREFIXES = re.compile(r"^(POS DEBIT|DEBIT CARD PURCHASE|ACH DEBIT|CHECKCARD|PURCHASE AUTHORIZED ON)\s+")
# A card reader's prefix before the seller's name: QD *CORNER TACO TRUCK.
_CARD_READER = re.compile(r"^QD\s*\*\s*")
_ACH_ID = re.compile(r"\s+(PPD|CCD|WEB)\s+ID:?\s*\S+.*$")
# A reference code glued to a star: one with a digit anywhere (BAZAARLY MKTPL*C6833L,
# PLATEDROP*AB12C), or any code that ends the description (BAZAARLY MKTPL*ZZQQXX).
# A word after a star in mid-description (RIDEHOP *DRIVER PAYOUT) is kept.
_STAR_REF = re.compile(r"\*\s*((?=[A-Z0-9]*\d)[A-Z0-9]{4,}\b|[A-Z0-9]{4,}$)")
_STAR = re.compile(r"\s*\*\s*")
_STORE_NO = re.compile(r"\s*(#\s*\d+|\b[FT]-?\d{3,}\b|\bST-[A-Z0-9]+\b)")
_PHONE = re.compile(r"\b\d{3}-\d{3}(-\d{4})?\b")
_REF_TOKEN = re.compile(r"\b(?=[A-Z0-9]*\d)[A-Z0-9]{4,}\b")  # tokens with digits: 57442, X1Y2Z3
_SPACES = re.compile(r"\s+")

# Known aliases after rule cleanup, for chains whose names vary.
ALIASES = {
    "GRANARY SUPERCENTER": "GRANARY",
    "HEARTWOOD/PHARMACY": "HEARTWOOD",
}


def normalize(description: str) -> str:
    s = (description or "").upper().strip()
    s = _APP_TYPE.sub("", s)
    s = _PREFIXES.sub("", s)
    s = _CARD_READER.sub("", s)
    s = _ACH_ID.sub("", s)
    s = _STAR_REF.sub("", s)
    s = _STAR.sub(" ", s)
    s = _STORE_NO.sub("", s)
    s = _PHONE.sub("", s)
    s = _REF_TOKEN.sub("", s)
    s = _SPACES.sub(" ", s).strip(" -#")
    return ALIASES.get(s, s) or "UNKNOWN"


def add_merchant(txns: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with a ``merchant`` column derived from ``description``."""
    out = txns.copy()
    unique = out["description"].unique()
    mapping = {d: normalize(d) for d in unique}
    out["merchant"] = out["description"].map(mapping)
    return out


def llm_normalize(descriptions: list[str]) -> dict[str, str]:  # pragma: no cover - placeholder
    """Hook for an LLM pass on descriptions the rules leave ambiguous (later stage)."""
    raise NotImplementedError("LLM normalization is not part of Stage A")
