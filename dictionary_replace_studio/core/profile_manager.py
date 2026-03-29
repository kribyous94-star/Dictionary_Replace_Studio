"""
Profile Manager — loads, saves, and manages Profile objects on disk.

Profiles are stored as individual JSON files in ``data/profiles/``.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from models.profile import Profile
from utils.logger import get_logger

log = get_logger(__name__)

_PROFILES_DIR = Path(__file__).resolve().parent.parent / "data" / "profiles"
_PROFILES_DIR.mkdir(parents=True, exist_ok=True)


class ProfileManager:
    """Manages a directory of JSON profile files.

    Profiles are cached in memory after first load.
    """

    def __init__(self, profiles_dir: Path = _PROFILES_DIR) -> None:
        self._dir = profiles_dir
        self._dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, Profile] = {}
        self._load_all()

    # ------------------------------------------------------------------ #
    # Public API                                                           #
    # ------------------------------------------------------------------ #

    def all_profiles(self) -> list[Profile]:
        return list(self._cache.values())

    def get(self, profile_id: str) -> Profile | None:
        return self._cache.get(profile_id)

    def get_by_name(self, name: str) -> Profile | None:
        for p in self._cache.values():
            if p.name == name:
                return p
        return None

    def save(self, profile: Profile) -> None:
        """Persist *profile* to disk."""
        path = self._profile_path(profile)
        path.write_text(
            json.dumps(profile.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._cache[profile.id] = profile
        log.debug("Saved profile '%s' → %s", profile.name, path)

    def delete(self, profile_id: str) -> bool:
        """Delete a profile by id. Returns True if deleted."""
        profile = self._cache.pop(profile_id, None)
        if profile is None:
            return False
        path = self._profile_path(profile)
        if path.exists():
            path.unlink()
        log.info("Deleted profile '%s'", profile.name)
        return True

    def duplicate(self, profile_id: str) -> Profile | None:
        """Duplicate a profile and persist the clone."""
        original = self._cache.get(profile_id)
        if original is None:
            return None
        clone = original.duplicate()
        self.save(clone)
        return clone

    def import_from_file(self, path: Path) -> Profile:
        """Load a profile from an external JSON file and persist it."""
        data = json.loads(path.read_text(encoding="utf-8"))
        profile = Profile.from_dict(data)
        self.save(profile)
        log.info("Imported profile '%s' from %s", profile.name, path)
        return profile

    def export_to_file(self, profile_id: str, dest: Path) -> None:
        """Write a profile's JSON to *dest*."""
        profile = self._cache[profile_id]
        dest.write_text(
            json.dumps(profile.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        log.info("Exported profile '%s' → %s", profile.name, dest)

    # ------------------------------------------------------------------ #
    # Private helpers                                                      #
    # ------------------------------------------------------------------ #

    def _profile_path(self, profile: Profile) -> Path:
        return self._dir / f"{profile.id}.json"

    def _load_all(self) -> None:
        for json_file in self._dir.glob("*.json"):
            try:
                data = json.loads(json_file.read_text(encoding="utf-8"))
                profile = Profile.from_dict(data)
                self._cache[profile.id] = profile
            except Exception as exc:
                log.error("Failed to load profile '%s': %s", json_file.name, exc)
        log.info("Loaded %d profile(s) from disk.", len(self._cache))
