"""Tests for :mod:`lens.core.operator_params`."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from lens.core.narrative import NarrativeNode
from lens.core.operator_params import (
    apply_pinned_invocation,
    chat_invocation_uses_session,
    collect_merged_raw,
    load_params_toml,
    normalize_pinned_values,
    prepare_chat_invocation,
)
from lens.core.operators.chat import ChatOperator
from lens.core.project import ProjectSession


def _init_repo(root: Path) -> None:
    subprocess.run(["git", "init"], cwd=root, capture_output=True, check=True)
    subprocess.run(
        ["git", "config", "user.email", "t@t.t"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "t"],
        cwd=root,
        capture_output=True,
        check=True,
    )


def _make_narrative(root: Path, slug: str) -> NarrativeNode:
    nroot = root / "narrative" / slug
    nroot.mkdir(parents=True)
    (nroot / "_node.md").write_text("# root\n", encoding="utf-8")
    return NarrativeNode(narrative_root=nroot, key_path=())


class TestOperatorParams(unittest.TestCase):
    def test_load_params_toml_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(load_params_toml(root), {})

    def test_precedence_toml_then_node_child_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            slug = "story"
            (root / "lens.toml").write_text(
                '[project]\nnarrative = "story"\n\n'
                '[params.global]\nllm_id = "from-global"\n\n'
                '[params.write]\nllm_id = "from-toml-write"\n',
                encoding="utf-8",
            )
            node = _make_narrative(root, slug)
            (node.narrative_root / "ch").mkdir()
            (node.narrative_root / "ch" / "_node.md").write_text(
                "[\n  params:\n    global:\n      llm_id: parent-llm\n"
                "    write:\n      reasoning: medium\n]: #\n\n# ch\n",
                encoding="utf-8",
            )
            child = NarrativeNode(
                narrative_root=node.narrative_root, key_path=("ch",)
            )
            raw = collect_merged_raw(root, child, "write")
            self.assertEqual(raw.get("llm_id"), "parent-llm")
            self.assertEqual(raw.get("reasoning"), "medium")
            norm = normalize_pinned_values(raw)
            self.assertEqual(norm.get("llm_id"), "parent-llm")
            self.assertEqual(norm.get("reasoning"), "medium")

    def test_apply_overlay_caller_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            slug = "story"
            (root / "lens.toml").write_text(
                f'[project]\nnarrative = "{slug}"\n\n'
                '[params.write]\nllm_id = "pinned"\n',
                encoding="utf-8",
            )
            node = _make_narrative(root, slug)
            llm, reasoning, extra = apply_pinned_invocation(
                slug="write",
                project_root=root,
                focus_node=node,
                narrative=None,
                llm_id="cli",
                reasoning=None,
                extra_params=None,
            )
            self.assertEqual(llm, "cli")
            self.assertIsNone(reasoning)
            self.assertEqual(extra, {})

    def test_chat_strip_as_when_active_session_and_caller_omits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            slug = "story"
            (root / "lens.toml").write_text(
                f'[project]\nnarrative = "{slug}"\n', encoding="utf-8"
            )
            node = _make_narrative(root, slug)
            (node.narrative_root / "chat-sess").mkdir()
            (node.narrative_root / "chat-sess" / "_node.md").write_text(
                "# session\n", encoding="utf-8"
            )
            parent_md = node.narrative_root / "_node.md"
            parent_md.write_text(
                "[\n  params:\n    chat:\n      as_kb_id: npc.pinned\n"
                "      with_kb_id: pc.pinned\n]: #\n\n# root\n\n"
                "[chat:chat-sess\n  as_kb_id: npc.session\n  with_kb_id: pc.session\n]: #\n",
                encoding="utf-8",
            )
            narrative = NarrativeNode(
                narrative_root=node.narrative_root, key_path=()
            )
            focus = narrative.find_cursor()
            self.assertEqual(focus.key_path, ("chat-sess",))
            llm, reasoning, extra = apply_pinned_invocation(
                slug="chat",
                project_root=root,
                focus_node=focus,
                narrative=narrative,
                llm_id=None,
                reasoning=None,
                extra_params={},
            )
            self.assertIsNone(llm)
            self.assertIsNone(reasoning)
            # Legacy pins and legacy session annotation: pinned identity is
            # stripped under its canonical names, and no legacy key leaks.
            for key in ("voice_kb_id", "player_kb_id", "as_kb_id", "with_kb_id"):
                self.assertNotIn(key, extra)

            sn, _ = ChatOperator.find_active_session(narrative)
            self.assertIsNotNone(sn)

    def test_normalize_passes_canonical_keys(self) -> None:
        raw = {"voice_kb_id": "npc.direct", "llm_id": "m1"}
        norm = normalize_pinned_values(raw)
        self.assertEqual(norm.get("voice_kb_id"), "npc.direct")
        self.assertEqual(norm.get("llm_id"), "m1")

    def test_normalize_preserves_false_boolean(self) -> None:
        norm = normalize_pinned_values({"wait": False})
        self.assertIs(norm.get("wait"), False)

    def test_prepare_chat_invocation_merges_legacy_as_kb_id_as_voice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            slug = "story"
            (root / "lens.toml").write_text(
                f'[project]\nnarrative = "{slug}"\n', encoding="utf-8"
            )
            node = _make_narrative(root, slug)
            node.md_path().write_text(
                "[\n  params:\n    chat:\n      as_kb_id: npc.from-fm\n]: #\n\n# x\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True, check=True)
            subprocess.run(
                ["git", "commit", "-m", "m"],
                cwd=root,
                capture_output=True,
                check=True,
            )
            session = ProjectSession(root, root)
            narrative = session.active_narrative
            assert narrative is not None
            *_, extra = prepare_chat_invocation(
                session,
                narrative,
                llm_id=None,
                reasoning=None,
                extra_params={},
            )
            self.assertEqual(extra.get("voice_kb_id"), "npc.from-fm")
            self.assertNotIn("as_kb_id", extra)

    def test_chat_session_routing_uses_pinned_legacy_with_kb_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            slug = "story"
            (root / "lens.toml").write_text(
                f'[project]\nnarrative = "{slug}"\n', encoding="utf-8"
            )
            node = _make_narrative(root, slug)
            node.md_path().write_text(
                "[\n  params:\n    chat:\n"
                "      as_kb_id: companion.agent\n"
                "      with_kb_id: human.me\n]: #\n\n# x\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True, check=True)
            subprocess.run(
                ["git", "commit", "-m", "m"],
                cwd=root,
                capture_output=True,
                check=True,
            )
            session = ProjectSession(root, root)
            narrative = session.active_narrative
            assert narrative is not None
            *_, extra = prepare_chat_invocation(
                session,
                narrative,
                llm_id=None,
                reasoning=None,
                extra_params={},
            )
            self.assertEqual(extra.get("voice_kb_id"), "companion.agent")
            self.assertEqual(extra.get("player_kb_id"), "human.me")
            self.assertNotIn("as_kb_id", extra)
            self.assertNotIn("with_kb_id", extra)
            self.assertTrue(chat_invocation_uses_session(end=False, extra_params=extra))


def _chat_pins_at_child(root_params: str, child_params: str) -> dict[str, object]:
    """Merged chat extra at a child node, with *root_params* / *child_params* pinned."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _init_repo(root)
        (root / "lens.toml").write_text(
            '[project]\nnarrative = "story"\n', encoding="utf-8"
        )
        node = _make_narrative(root, "story")
        node.md_path().write_text(
            f"[\n  params:\n    chat:\n{root_params}]: #\n\n# root\n",
            encoding="utf-8",
        )
        (node.narrative_root / "ch").mkdir()
        (node.narrative_root / "ch" / "_node.md").write_text(
            f"[\n  params:\n    chat:\n{child_params}]: #\n\n# ch\n",
            encoding="utf-8",
        )
        child = NarrativeNode(narrative_root=node.narrative_root, key_path=("ch",))
        *_, extra = apply_pinned_invocation(
            slug="chat",
            project_root=root,
            focus_node=child,
            narrative=None,
            llm_id=None,
            reasoning=None,
            extra_params=None,
        )
        return extra


class TestChatRoleKeyInheritance(unittest.TestCase):
    """#198: legacy role keys map per layer, so depth (not spelling) decides."""

    def test_new_keys_only(self) -> None:
        extra = _chat_pins_at_child(
            "      voice_kb_id: companion.a\n",
            "      player_kb_id: human.b\n",
        )
        self.assertEqual(extra.get("voice_kb_id"), "companion.a")
        self.assertEqual(extra.get("player_kb_id"), "human.b")

    def test_descendant_new_key_overrides_ancestor_legacy_key(self) -> None:
        extra = _chat_pins_at_child(
            "      with_kb_id: human.a\n",
            "      player_kb_id: human.b\n",
        )
        self.assertEqual(extra.get("player_kb_id"), "human.b")
        self.assertNotIn("with_kb_id", extra)

    def test_descendant_legacy_key_overrides_ancestor_new_key(self) -> None:
        extra = _chat_pins_at_child(
            "      player_kb_id: human.a\n      voice_kb_id: companion.a\n",
            "      with_kb_id: human.b\n      as_kb_id: companion.b\n",
        )
        self.assertEqual(extra.get("player_kb_id"), "human.b")
        self.assertEqual(extra.get("voice_kb_id"), "companion.b")
        self.assertNotIn("with_kb_id", extra)
        self.assertNotIn("as_kb_id", extra)

    def test_same_layer_canonical_key_wins(self) -> None:
        extra = _chat_pins_at_child(
            "      as_kb_id: companion.old\n      voice_kb_id: companion.new\n",
            "      narrate: true\n",
        )
        self.assertEqual(extra.get("voice_kb_id"), "companion.new")
        self.assertNotIn("as_kb_id", extra)

    def test_legacy_global_bucket_reads_as_canonical_for_chat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            (root / "lens.toml").write_text(
                '[project]\nnarrative = "story"\n\n'
                '[params.global]\nwith_kb_id = "human.toml"\n',
                encoding="utf-8",
            )
            node = _make_narrative(root, "story")
            node.md_path().write_text(
                "[\n  params:\n    chat:\n      player_kb_id: human.fm\n]: #\n\n# root\n",
                encoding="utf-8",
            )
            *_, extra = apply_pinned_invocation(
                slug="chat",
                project_root=root,
                focus_node=node,
                narrative=None,
                llm_id=None,
                reasoning=None,
                extra_params=None,
            )
            self.assertEqual(extra.get("player_kb_id"), "human.fm")
            self.assertNotIn("with_kb_id", extra)

    def test_caller_legacy_extra_params_override_pins_as_canonical(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            (root / "lens.toml").write_text(
                '[project]\nnarrative = "story"\n\n'
                '[params.chat]\nvoice_kb_id = "npc.pinned"\n',
                encoding="utf-8",
            )
            node = _make_narrative(root, "story")
            *_, extra = apply_pinned_invocation(
                slug="chat",
                project_root=root,
                focus_node=node,
                narrative=None,
                llm_id=None,
                reasoning=None,
                extra_params={"as_kb_id": "npc.caller"},
            )
            self.assertEqual(extra, {"voice_kb_id": "npc.caller"})

    def test_open_legacy_session_ignores_pinned_new_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            (root / "lens.toml").write_text(
                '[project]\nnarrative = "story"\n', encoding="utf-8"
            )
            node = _make_narrative(root, "story")
            (node.narrative_root / "chat-sess").mkdir()
            (node.narrative_root / "chat-sess" / "_node.md").write_text(
                "# session\n", encoding="utf-8"
            )
            node.md_path().write_text(
                "[\n  params:\n    chat:\n      voice_kb_id: npc.pinned\n"
                "      player_kb_id: pc.pinned\n]: #\n\n# root\n\n"
                "[chat:chat-sess\n  as_kb_id: npc.session\n  with_kb_id: pc.session\n]: #\n",
                encoding="utf-8",
            )
            narrative = NarrativeNode(narrative_root=node.narrative_root, key_path=())
            *_, extra = apply_pinned_invocation(
                slug="chat",
                project_root=root,
                focus_node=narrative.find_cursor(),
                narrative=narrative,
                llm_id=None,
                reasoning=None,
                extra_params={},
            )
            self.assertNotIn("voice_kb_id", extra)
            self.assertNotIn("player_kb_id", extra)

    def test_stats_report_legacy_global_role_key_canonically(self) -> None:
        """A legacy key in ``params.global`` alone reports as ``global:voice_kb_id``."""
        from lens.core.operator_params import effective_param_bindings_at_cursor

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            (root / "lens.toml").write_text(
                '[project]\nnarrative = "story"\n', encoding="utf-8"
            )
            node = _make_narrative(root, "story")
            for buckets in (
                "    global:\n      as_kb_id: npc.g\n",
                "    global:\n      as_kb_id: npc.g\n    play:\n      as_pc: alice\n"
                "    chat:\n      narrate: true\n",
            ):
                node.md_path().write_text(
                    f"[\n  params:\n{buckets}]: #\n\n# root\n", encoding="utf-8"
                )
                bindings = effective_param_bindings_at_cursor(root, node, node)
                self.assertEqual(bindings.get("global:voice_kb_id"), "npc.g")
                self.assertNotIn("global:as_kb_id", bindings)

    def test_play_params_are_untouched(self) -> None:
        """Play keeps ``as_pc``; the chat role rename never reaches other operators."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _init_repo(root)
            (root / "lens.toml").write_text(
                '[project]\nnarrative = "story"\n\n'
                '[params.play]\nas_pc = "alice"\nas_kb_id = "odd.value"\n',
                encoding="utf-8",
            )
            node = _make_narrative(root, "story")
            *_, extra = apply_pinned_invocation(
                slug="play",
                project_root=root,
                focus_node=node,
                narrative=None,
                llm_id=None,
                reasoning=None,
                extra_params={"as_pc": "bob"},
            )
            self.assertEqual(extra, {"as_pc": "bob", "as_kb_id": "odd.value"})


if __name__ == "__main__":
    unittest.main()
