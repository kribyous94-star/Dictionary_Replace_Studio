"""
Profile model — a named collection of replacement rules.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import List

from .rule import Rule


@dataclass
class Profile:
    """Named container for :class:`Rule` objects."""

    name: str
    rules: List[Rule] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # ------------------------------------------------------------------ #
    # Serialisation                                                        #
    # ------------------------------------------------------------------ #

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "rules": [r.to_dict() for r in self.rules],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        rules = [Rule.from_dict(r) for r in data.get("rules", [])]
        return cls(
            name=data["name"],
            rules=rules,
            id=data.get("id", str(uuid.uuid4())),
        )

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    def enabled_rules_sorted(self) -> list[Rule]:
        """Return enabled rules sorted by priority (ascending — 1 = highest)."""
        return sorted(
            (r for r in self.rules if r.enabled),
            key=lambda r: r.priority,
        )

    def duplicate(self) -> "Profile":
        """Return a deep copy with a new id and name suffixed with ' (copy)'."""
        import copy
        clone = copy.deepcopy(self)
        clone.id = str(uuid.uuid4())
        clone.name = f"{self.name} (copy)"
        return clone
