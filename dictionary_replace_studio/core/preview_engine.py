"""
Preview Engine — generate side-by-side / diff previews for the UI.
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass

from core.replacement_engine import apply_profile, EngineResult
from models.profile import Profile
from utils.logger import get_logger

log = get_logger(__name__)


@dataclass
class PreviewResult:
    original: str
    modified: str
    diff_html: str
    total_replacements: int
    rule_stats: list[dict]  # [{pattern, count, error}]


def generate_preview(text: str, profile: Profile, **engine_kwargs) -> PreviewResult:
    """Run the engine on *text* and return structured preview data."""
    result: EngineResult = apply_profile(text, profile, **engine_kwargs)

    diff_html = _diff_to_html(result.original, result.modified)

    rule_stats = [
        {
            "pattern": rr.rule.pattern,
            "replacement": rr.rule.replacement,
            "count": rr.count,
            "error": rr.error,
        }
        for rr in result.rule_results
    ]

    return PreviewResult(
        original=result.original,
        modified=result.modified,
        diff_html=diff_html,
        total_replacements=result.total_replacements,
        rule_stats=rule_stats,
    )


# --------------------------------------------------------------------------- #
# HTML diff helper                                                             #
# --------------------------------------------------------------------------- #

def _diff_to_html(original: str, modified: str) -> str:
    """Produce a basic HTML representation of the diff."""
    differ = difflib.HtmlDiff(wrapcolumn=80)
    return differ.make_table(
        original.splitlines(),
        modified.splitlines(),
        fromdesc="Original",
        todesc="Modified",
        context=True,
        numlines=3,
    )
