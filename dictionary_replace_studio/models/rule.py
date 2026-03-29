"""
Rule model — represents a single text replacement rule.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal


RuleMode = Literal["literal", "regex"]


@dataclass
class Rule:
    """A single replacement rule inside a profile."""

    pattern: str
    replacement: str
    mode: RuleMode = "literal"
    case_sensitive: bool = True
    whole_word: bool = False
    enabled: bool = True
    priority: int = 1

    # ------------------------------------------------------------------ #
    # Serialisation                                                        #
    # ------------------------------------------------------------------ #

    def to_dict(self) -> dict:
        return {
            "pattern": self.pattern,
            "replacement": self.replacement,
            "mode": self.mode,
            "case_sensitive": self.case_sensitive,
            "whole_word": self.whole_word,
            "enabled": self.enabled,
            "priority": self.priority,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Rule":
        return cls(
            pattern=data["pattern"],
            replacement=data["replacement"],
            mode=data.get("mode", "literal"),
            case_sensitive=data.get("case_sensitive", True),
            whole_word=data.get("whole_word", False),
            enabled=data.get("enabled", True),
            priority=data.get("priority", 1),
        )

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    def build_regex(self) -> re.Pattern:
        """Compile the rule into a :class:`re.Pattern`.

        Raises :class:`re.error` if the pattern is an invalid regex.
        """
        flags = 0 if self.case_sensitive else re.IGNORECASE

        if self.mode == "literal":
            pat = re.escape(self.pattern)
        else:
            pat = self.pattern  # user-supplied regex

        if self.whole_word:
            pat = rf"\b{pat}\b"

        return re.compile(pat, flags)

    def validate(self) -> list[str]:
        """Return a list of validation error strings (empty = valid)."""
        errors: list[str] = []
        if not self.pattern:
            errors.append("Pattern must not be empty.")
        if self.mode == "regex":
            try:
                re.compile(self.pattern)
            except re.error as exc:
                errors.append(f"Invalid regex pattern: {exc}")
        return errors
