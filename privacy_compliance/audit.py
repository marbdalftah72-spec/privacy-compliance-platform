"""Append-only, hash-chained audit log."""

from __future__ import annotations

import hashlib
import json

from .models import AuditEntry
from .utils import utc_now_iso
from .validation import require_nonempty_str

GENESIS_HASH = "0" * 64


def _entry_hash(entry: dict) -> str:
    payload = {k: entry[k] for k in (
        "sequence", "actor", "action", "entity_type", "entity_id",
        "details", "timestamp", "previous_hash")}
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class AuditLog:
    def __init__(self):
        self._entries: list[dict] = []

    def record(self, actor, action, entity_type, entity_id,
               details="") -> dict:
        previous = (self._entries[-1]["entry_hash"]
                    if self._entries else GENESIS_HASH)
        entry = AuditEntry(
            sequence=len(self._entries) + 1,
            actor=require_nonempty_str(actor, "actor"),
            action=require_nonempty_str(action, "action"),
            entity_type=require_nonempty_str(entity_type, "entity_type"),
            entity_id=require_nonempty_str(entity_id, "entity_id"),
            details=details or "",
            timestamp=utc_now_iso(),
            previous_hash=previous,
        ).to_dict()
        entry["entry_hash"] = _entry_hash(entry)
        self._entries.append(entry)
        return dict(entry)

    def entries(self) -> list[dict]:
        return [dict(e) for e in self._entries]

    def query(self, actor=None, action=None, entity_type=None,
              entity_id=None) -> list[dict]:
        results = self._entries
        for field_name, wanted in (
                ("actor", actor), ("action", action),
                ("entity_type", entity_type), ("entity_id", entity_id)):
            if wanted is not None:
                results = [e for e in results if e[field_name] == wanted]
        return [dict(e) for e in results]

    def verify_chain(self) -> bool:
        previous = GENESIS_HASH
        for index, entry in enumerate(self._entries, start=1):
            if entry["sequence"] != index:
                return False
            if entry["previous_hash"] != previous:
                return False
            if entry["entry_hash"] != _entry_hash(entry):
                return False
            previous = entry["entry_hash"]
        return True

    def __len__(self) -> int:
        return len(self._entries)

    def export_state(self) -> list[dict]:
        return self.entries()

    def import_state(self, entries) -> None:
        self._entries = [dict(e) for e in entries]
