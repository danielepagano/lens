from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from lens.core.commands.pin import (
    coerce_param_pin_value,
    modality_config_set,
    modality_config_unset,
    param_set,
    param_unset,
    validate_ids,
    validate_modality_id,
    validate_modality_key,
    validate_param_scope,
    var_set,
    var_value_to_parts,
)
from lens.core.exceptions import LensException
from lens.core.project import ProjectSession
from lens.core.test.test_pinning import init_git_repo, make_pin_test_project


class TestPinCommandValidateIds(unittest.TestCase):
    def test_allows_linked_suffix_plus(self) -> None:
        validate_ids(["person.amy+"])

    def test_allows_linked_suffix_double_plus(self) -> None:
        validate_ids(["place.market++"])

    def test_rejects_triple_plus_suffix(self) -> None:
        with self.assertRaises(LensException):
            validate_ids(["person.amy+++"])


class TestPinCommandParamScope(unittest.TestCase):
    def test_global_scope(self) -> None:
        self.assertEqual(validate_param_scope("global"), "global")

    def test_operator_slug(self) -> None:
        self.assertEqual(validate_param_scope("write"), "write")

    def test_rejects_invalid_scope(self) -> None:
        with self.assertRaises(LensException):
            validate_param_scope("bad scope")


class TestVarValueToParts(unittest.TestCase):
    def test_bool_to_lowercase_words(self) -> None:
        self.assertEqual(var_value_to_parts(True), ["true"])
        self.assertEqual(var_value_to_parts(False), ["false"])


class TestCoerceParamPinValue(unittest.TestCase):
    def test_bool_and_number(self) -> None:
        self.assertIs(coerce_param_pin_value("true"), True)
        self.assertIs(coerce_param_pin_value("FALSE"), False)
        self.assertEqual(coerce_param_pin_value("42"), 42)
        self.assertEqual(coerce_param_pin_value("1.5"), 1.5)


class TestVarParamCommandIntegration(unittest.TestCase):
    def test_var_set_writes_front_matter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            _, _path = var_set(session, "mood", ["dark", "and", "stormy"], None, None)
            text = node.md_path().read_text()
            self.assertIn("dark and stormy", text)

    def test_param_set_coerces_bool(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            _, _path = param_set(
                session, "write", "reasoning", ["true"], None, None
            )
            text = node.md_path().read_text()
            self.assertIn("reasoning: true", text)


class TestParamChatRoleKeys(unittest.TestCase):
    """#198: chat role params are written under their canonical names."""

    def test_legacy_key_is_written_canonical(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            param_set(session, "chat", "as_kb_id", ["npc.bob"], None, None)
            text = node.md_path().read_text()
            self.assertIn("voice_kb_id: npc.bob", text)
            self.assertNotIn("as_kb_id", text)

    def test_canonical_set_drops_sibling_legacy_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            from lens.core.pinning import set_param

            set_param(node, "chat", "with_kb_id", "pc.old", session.new_storage())
            param_set(session, "chat", "player_kb_id", ["pc.new"], None, None)
            text = node.md_path().read_text()
            self.assertIn("player_kb_id: pc.new", text)
            self.assertNotIn("with_kb_id", text)

    def test_unset_removes_both_spellings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            from lens.core.pinning import set_param

            storage = session.new_storage()
            set_param(node, "chat", "as_kb_id", "npc.old", storage)
            set_param(node, "chat", "voice_kb_id", "npc.new", storage)
            param_unset(session, "chat", "voice_kb_id", None, None)
            text = node.md_path().read_text()
            self.assertNotIn("as_kb_id", text)
            self.assertNotIn("voice_kb_id", text)

    def test_other_scopes_are_written_as_given(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            param_set(session, "play", "as_pc", ["alice"], None, None)
            param_set(session, "play", "as_kb_id", ["odd"], None, None)
            text = node.md_path().read_text()
            self.assertIn("as_pc: alice", text)
            self.assertIn("as_kb_id: odd", text)


class TestModalityConfigValidation(unittest.TestCase):
    def test_rejects_empty_modality_id(self) -> None:
        with self.assertRaises(LensException):
            validate_modality_id("   ")

    def test_rejects_empty_key(self) -> None:
        with self.assertRaises(LensException):
            validate_modality_key("")


class TestModalityConfigCommandIntegration(unittest.TestCase):
    def test_set_enabled_writes_front_matter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            _, _path = modality_config_set(session, "speech_markup", "enabled", True, None, None)
            text = node.md_path().read_text()
            self.assertIn("speech_markup", text)
            self.assertIn("enabled: true", text)

    def test_set_modality_specific_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            _, _path = modality_config_set(
                session, "media_attach", "anchor", "amy!", None, None
            )
            text = node.md_path().read_text()
            self.assertIn("anchor: amy!", text)

    def test_set_merges_with_existing_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            modality_config_set(session, "media_attach", "anchor", "amy!", None, None)
            modality_config_set(session, "media_attach", "enabled", False, None, None)
            text = node.md_path().read_text()
            self.assertIn("anchor: amy!", text)
            self.assertIn("enabled: false", text)

    def test_unset_clears_only_that_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            modality_config_set(session, "media_attach", "anchor", "amy!", None, None)
            modality_config_set(session, "media_attach", "enabled", True, None, None)
            modality_config_unset(session, "media_attach", "anchor", None, None)
            text = node.md_path().read_text()
            self.assertNotIn("anchor", text)
            self.assertIn("enabled: true", text)

    def test_unset_last_key_drops_modality_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, node = make_pin_test_project(init_git_repo(Path(tmp)))
            session = ProjectSession(root, root)
            modality_config_set(session, "media_attach", "anchor", "amy!", None, None)
            modality_config_unset(session, "media_attach", "anchor", None, None)
            text = node.md_path().read_text()
            self.assertNotIn("media_attach", text)
            self.assertNotIn("modalities", text)

