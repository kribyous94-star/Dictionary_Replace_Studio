"""
Unicode normalisation helpers.
"""
import unicodedata
from typing import Literal

NormForm = Literal["NFC", "NFKC", "NFD", "NFKD"]


def normalize(text: str, form: NormForm = "NFC") -> str:
    """Return *text* normalised to *form* (NFC / NFKC / NFD / NFKD)."""
    return unicodedata.normalize(form, text)


def detect_encoding_issues(text: str) -> list[str]:
    """Return a list of suspicious character sequences that may indicate
    mis-encoded content (e.g. replacement character U+FFFD)."""
    issues = []
    if "\ufffd" in text:
        issues.append("Text contains Unicode replacement character (U+FFFD) — possible encoding error.")
    return issues
