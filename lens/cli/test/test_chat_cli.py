"""``lens chat --voice/--player`` and the deprecated ``--as/--with`` (#198).

Run as subprocesses against the fake LLM, like the other CLI tests here.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lens.testing.fake_llm import FakeLLMServer

_LENS_CMD = [sys.executable, "-W", "ignore::SyntaxWarning:pysbd", "-m", "lens.cli.main"]


def _strip_ansi(text: str) -> str:
    # CI forces Rich colour even through a pipe, which splits ``--voice`` into
    # ``-`` + ``-voice`` spans; compare plain text.
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def _lens(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [*_LENS_CMD, *args], cwd=project, capture_output=True, text=True, stdin=subprocess.DEVNULL
    )


class TestChatRoleFlags(unittest.TestCase):
    server: FakeLLMServer

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = FakeLLMServer()
        cls.server.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.stop()

    def setUp(self) -> None:
        from lens.testing.project import setup_test_project

        self.project = Path(tempfile.mkdtemp(prefix="lens_chat_cli_"))
        setup_test_project(self.project, self.server.base_url, opening_write=False)
        self.root_md = self.project / "narrative" / "story" / "_node.md"

    def tearDown(self) -> None:
        shutil.rmtree(str(self.project), ignore_errors=True)

    def _assert_session_written_with_new_keys(self, out: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(out.returncode, 0, out.stderr)
        text = self.root_md.read_text(encoding="utf-8")
        self.assertIn("voice_kb_id: person.hero", text)
        self.assertIn("player_kb_id: person.elena", text)
        self.assertNotIn("as_kb_id", text)
        self.assertNotIn("with_kb_id", text)

    def test_voice_and_player_open_a_session_without_warning(self) -> None:
        out = _lens(self.project, "chat", "--voice", "person.hero", "--player", "person.elena", "hello")
        self._assert_session_written_with_new_keys(out)
        self.assertNotIn("deprecated", out.stderr)

    def test_legacy_as_and_with_still_work_and_warn(self) -> None:
        out = _lens(self.project, "chat", "--as", "person.hero", "--with", "person.elena", "hello")
        self._assert_session_written_with_new_keys(out)
        self.assertIn("--as is deprecated; use --voice", out.stderr)
        self.assertIn("--with is deprecated; use --player", out.stderr)

    def test_legacy_short_flags_still_work(self) -> None:
        out = _lens(self.project, "chat", "-as", "person.hero", "-w", "person.elena", "hello")
        self._assert_session_written_with_new_keys(out)
        self.assertIn("--as is deprecated; use --voice", out.stderr)
        self.assertIn("--with is deprecated; use --player", out.stderr)

    def test_both_spellings_of_one_role_is_an_error(self) -> None:
        out = _lens(self.project, "chat", "--as", "person.hero", "--voice", "person.hero", "hello")
        self.assertEqual(out.returncode, 1)
        self.assertIn("pass only --voice", out.stderr)
        self.assertNotIn("Traceback", out.stderr)

    def test_help_lists_new_flags_only(self) -> None:
        out = _lens(self.project, "chat", "--help")
        self.assertEqual(out.returncode, 0, out.stderr)
        text = _strip_ansi(out.stdout)
        self.assertIn("--voice", text)
        self.assertIn("--player", text)
        self.assertNotIn("--with", text)

    def test_legacy_pins_make_a_bare_chat_work(self) -> None:
        text = self.root_md.read_text(encoding="utf-8")
        self.root_md.write_text(
            "[\n  params:\n    chat:\n      as_kb_id: person.hero\n"
            "      with_kb_id: person.elena\n]: #\n\n" + text,
            encoding="utf-8",
        )
        out = _lens(self.project, "chat", "hello")
        self.assertEqual(out.returncode, 0, out.stderr)
        after = self.root_md.read_text(encoding="utf-8")
        # Session opened from legacy pins, recorded under the new keys.
        self.assertIn("[chat:chat-hero-elena", after)
        self.assertIn("voice_kb_id: person.hero", after)
        self.assertIn("player_kb_id: person.elena", after)


if __name__ == "__main__":
    unittest.main()
