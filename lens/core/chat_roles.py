"""Canonical names for the two chat roles, and the legacy names still read.

``chat`` has two characters: the **voice** (the character the AI speaks as) and
the **player** (the counterpart the user plays). They are stored as
``voice_kb_id`` / ``player_kb_id``.

Before #198 they were ``as_kb_id`` / ``with_kb_id`` (CLI ``--as`` / ``--with``),
which collided with ``play --as`` (the character the *user* plays). Those keys
stay readable forever with their original meaning, and existing files are never
rewritten. Dropping them would be a major-version migration (#88).

The mapping must run **as each source is read**: each front-matter / ``lens.toml``
params bucket, each ``[chat:…]`` annotation, each caller's ``extra_params``.
Pinned params merge by key name root → cursor, so renaming after the merge
would leave both spellings present and let key spelling, not depth, decide.

Only chat sources go through this. ``play``'s ``as_pc`` is a different key and is
never touched.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, cast

VOICE_KB_ID = "voice_kb_id"
PLAYER_KB_ID = "player_kb_id"

LEGACY_CHAT_ROLE_KEYS: dict[str, str] = {
    "as_kb_id": VOICE_KB_ID,
    "with_kb_id": PLAYER_KB_ID,
}
"""Legacy key → canonical key."""


def canonical_chat_role_key(key: str) -> str:
    """Canonical name for *key* (unchanged when it is not a legacy chat role key)."""
    return LEGACY_CHAT_ROLE_KEYS.get(key, key)


def rename_legacy_keys(params: Mapping[str, Any], aliases: Mapping[str, str]) -> dict[str, Any]:
    """Copy of *params* (one source) with each legacy key in *aliases* renamed.

    When one source holds both spellings, the canonical key wins.
    """
    out: dict[str, Any] = {}
    for k, v in params.items():
        key = str(k)
        canonical = aliases.get(key)
        if canonical is None:
            out[key] = v
        elif canonical not in params:
            out[canonical] = v
    return out


def canonicalize_chat_role_keys(params: Mapping[str, Any]) -> dict[str, Any]:
    """Copy of *params* (one source) with legacy chat role keys renamed."""
    return rename_legacy_keys(params, LEGACY_CHAT_ROLE_KEYS)


def canonicalize_role_fields(data: Any, aliases: Mapping[str, str]) -> Any:
    """``mode="before"`` validator body for HTTP DTOs (non-mapping input passes through)."""
    if not isinstance(data, Mapping):
        return data
    return rename_legacy_keys(cast(Mapping[str, Any], data), aliases)
