"""
Replacement Engine — the heart of Dictionary Replace Studio.

Responsibilities:
  * Accept a text string + a Profile
  * Apply each enabled rule in priority order
  * Return modified text, per-rule stats, and a unified diff
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from typing import Optional

from models.profile import Profile
from models.rule import Rule
from utils.logger import get_logger
from utils.unicode_utils import normalize, NormForm

log = get_logger(__name__)


@dataclass
class RuleResult:
    """Statistics for a single applied rule."""
    rule: Rule
    count: int = 0
    error: Optional[str] = None


@dataclass
class EngineResult:
    """Full result returned by :func:`apply_profile`."""
    original: str
    modified: str
    rule_results: list[RuleResult] = field(default_factory=list)
    total_replacements: int = 0
    diff: str = ""

    @property
    def changed(self) -> bool:
        return self.original != self.modified


# --------------------------------------------------------------------------- #
# Public API                                                                   #
# --------------------------------------------------------------------------- #

def apply_profile(
    text: str,
    profile: Profile,
    *,
    normalize_unicode: bool = False,
    unicode_form: NormForm = "NFC",
    prevent_retrigger: bool = True,
) -> EngineResult:
    """Apply *profile* rules to *text* and return an :class:`EngineResult`.

    Args:
        text: Source text to transform.
        profile: The :class:`~models.Profile` whose enabled rules are applied.
        normalize_unicode: If True, normalise text before processing.
        unicode_form: Normalisation form (NFC/NFKC/NFD/NFKD).
        prevent_retrigger: If True, replaced text is protected from further
            matches by encoding it into a placeholder during the run.
    """
    if normalize_unicode:
        text = normalize(text, unicode_form)

    original = text
    rules = profile.enabled_rules_sorted()
    rule_results: list[RuleResult] = []

    if prevent_retrigger:
        text, rule_results = _apply_with_placeholders(text, rules)
    else:
        text, rule_results = _apply_sequential(text, rules)

    total = sum(r.count for r in rule_results)
    diff = _make_diff(original, text)

    return EngineResult(
        original=original,
        modified=text,
        rule_results=rule_results,
        total_replacements=total,
        diff=diff,
    )


# --------------------------------------------------------------------------- #
# Internal helpers                                                             #
# --------------------------------------------------------------------------- #

def _apply_sequential(
    text: str, rules: list[Rule]
) -> tuple[str, list[RuleResult]]:
    """Apply rules one-by-one; later rules can match text added by earlier ones."""
    results = []
    for rule in rules:
        rr = RuleResult(rule=rule)
        try:
            compiled = rule.build_regex()
            new_text, n = compiled.subn(rule.replacement, text)
            rr.count = n
            text = new_text
        except re.error as exc:
            rr.error = str(exc)
            log.warning("Rule '%s' produced a regex error: %s", rule.pattern, exc)
        results.append(rr)
    return text, results


def _apply_with_placeholders(
    text: str, rules: list[Rule]
) -> tuple[str, list[RuleResult]]:
    """Apply rules while protecting already-replaced spans.

    Strategy:
      1. Replace matched spans with numbered tokens ``\x00SLOT_N\x00``.
      2. Store the target replacement for each token.
      3. After all rules run, expand tokens back to replacements.

    This ensures that a replacement value cannot be re-matched by a later rule.
    """
    # slot_map: token_string -> replacement_text
    slot_map: dict[str, str] = []  # list of (token, replacement) in order
    results = []

    for idx, rule in enumerate(rules):
        rr = RuleResult(rule=rule)
        try:
            compiled = rule.build_regex()

            def _replacer(m: re.Match, _idx: int = idx, _repl: str = rule.replacement) -> str:
                # Expand back-references in regex mode
                if rule.mode == "regex":
                    expanded = m.expand(_repl)
                else:
                    expanded = _repl
                token = f"\x00SLOT_{len(slot_map)}\x00"
                slot_map.append((token, expanded))
                return token

            new_text, n = compiled.subn(_replacer, text)
            rr.count = n
            text = new_text
        except re.error as exc:
            rr.error = str(exc)
            log.warning("Rule '%s' produced a regex error: %s", rule.pattern, exc)

        results.append(rr)

    # Expand placeholders (in reverse to handle nested edge-cases)
    for token, replacement in slot_map:
        text = text.replace(token, replacement)

    return text, results


def _make_diff(original: str, modified: str) -> str:
    """Return a unified-diff string (empty string if no changes)."""
    if original == modified:
        return ""
    original_lines = original.splitlines(keepends=True)
    modified_lines = modified.splitlines(keepends=True)
    diff_lines = difflib.unified_diff(
        original_lines,
        modified_lines,
        fromfile="original",
        tofile="modified",
        lineterm="",
    )
    return "".join(diff_lines)
