"""Atomic JSON persistence."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .errors import NotFoundError, ValidationError


class JsonStore:
    """Save and load JSON documents atomically (write-then-rename)."""

    def save(self, path, data) -> str:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(data, indent=2, sort_keys=True)
        fd, temp_name = tempfile.mkstemp(
            dir=str(target.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
                handle.write("\n")
            os.replace(temp_name, target)
        except BaseException:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
            raise
        return str(target)

    def load(self, path):
        target = Path(path)
        if not target.exists():
            raise NotFoundError(f"file not found: {path}")
        try:
            return json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValidationError(f"invalid JSON in {path}: {exc}") from exc

    def exists(self, path) -> bool:
        return Path(path).exists()
