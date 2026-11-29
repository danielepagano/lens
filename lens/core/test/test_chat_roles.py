"""Tests for :mod:`lens.core.chat_roles` and its read points (#198)."""

from __future__ import annotations

import unittest

from lens.core.annotations import parse_annotations
from lens.core.chat_roles import canonical_chat_role_key, canonicalize_chat_role_keys


class TestCanonicalizeChatRoleKeys(unittest.TestCase):
    def test_renames_legacy_keys(self) -> None:
        self.assertEqual(
            canonicalize_chat_role_keys({"as_kb_id": "npc.a", "with_kb_id": "pc.b", "wait": True}),
            {"voice_kb_id": "npc.a", "player_kb_id": "pc.b", "wait": True},
        )

    def test_new_keys_pass_through(self) -> None:
        params = {"voice_kb_id": "npc.a", "player_kb_id": "pc.b"}
        self.assertEqual(canonicalize_chat_role_keys(params), params)

    def test_canonical_wins_within_one_source_in_either_order(self) -> None:
        for params in (
            {"as_kb_id": "npc.old", "voice_kb_id": "npc.new"},
            {"voice_kb_id": "npc.new", "as_kb_id": "npc.old"},
        ):
            self.assertEqual(canonicalize_chat_role_keys(params), {"voice_kb_id": "npc.new"})

    def test_play_key_untouched(self) -> None:
        self.assertEqual(canonicalize_chat_role_keys({"as_pc": "alice"}), {"as_pc": "alice"})
        self.assertEqual(canonical_chat_role_key("as_pc"), "as_pc")


class TestChatAnnotationParse(unittest.TestCase):
    def test_chat_annotation_reads_legacy_keys_as_canonical(self) -> None:
        text = "[chat:chat-x\n  as_kb_id: npc.a\n  with_kb_id: pc.b\n]: #\n"
        (ann,) = parse_annotations(text)
        self.assertEqual(ann.params, {"voice_kb_id": "npc.a", "player_kb_id": "pc.b"})

    def test_other_operators_are_not_renamed(self) -> None:
        text = "[play:play-x\n  as_kb_id: npc.a\n  as_pc: alice\n]: #\n"
        (ann,) = parse_annotations(text)
        self.assertEqual(ann.params, {"as_kb_id": "npc.a", "as_pc": "alice"})


if __name__ == "__main__":
    unittest.main()
