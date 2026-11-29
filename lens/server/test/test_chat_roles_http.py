"""HTTP chat role names (#198): new ``voice/player`` fields, legacy ``as/with`` still accepted."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from lens.core.test.llm_run_mock import mock_run_llm
from lens.server.routes.narrative_mutations import UseNarrativeRequest
from lens.server.routes.operators import ChatBody


def _git(project: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=project, capture_output=True, check=True)


@pytest.fixture
def chat_client(tmp_path: Path) -> Generator[TestClient, None, None]:
    from lens.core.project import ProjectSession
    from lens.server.main import create_app

    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "t@t.com")
    _git(tmp_path, "config", "user.name", "T")
    (tmp_path / "lens.toml").write_text(
        '[project]\nnarrative = "story"\n'
        '[[llm]]\nbase_url = "https://example.invalid/v1"\nmodel = "test"\n'
    )
    narrative_dir = tmp_path / "narrative" / "story"
    narrative_dir.mkdir(parents=True)
    (narrative_dir / "_node.md").write_text("# test\n")
    for kind, key, body in (("npc", "bob", "Bob the innkeeper.\n"), ("pc", "amy", "Amy the bard.\n")):
        d = tmp_path / "knowledge" / kind
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{key}.md").write_text(body)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-m", "project")

    app = create_app({"test": ProjectSession(tmp_path, tmp_path)})
    with TestClient(app) as client:
        yield client


def _post_chat(client: TestClient, body: dict[str, Any]) -> list[dict[str, Any]]:
    async def _reply(*_a: Any, **_k: Any) -> str:
        return "> [Bob] Evening.\n"

    events: list[dict[str, Any]] = []
    with patch("lens.core.operators.chat.run_llm", mock_run_llm(_reply)):
        with client.stream("POST", "/test/operator/chat", json=body) as response:
            assert response.status_code == 200, response.text
            for line in response.iter_lines():
                if line.startswith("data: "):
                    events.append(json.loads(line.removeprefix("data: ")))
    return events


@pytest.mark.parametrize(
    "roles",
    [
        {"voice_kb_id": "npc.bob", "player_kb_id": "pc.amy"},
        {"as_kb_id": "npc.bob", "with_kb_id": "pc.amy"},
    ],
    ids=["new", "legacy"],
)
def test_chat_session_from_either_spelling_writes_new_keys(
    chat_client: TestClient, tmp_path: Path, roles: dict[str, str]
) -> None:
    events = _post_chat(chat_client, {"prompt": "hello", **roles})
    assert any(e.get("type") == "done" for e in events), events
    parent = (tmp_path / "narrative" / "story" / "_node.md").read_text(encoding="utf-8")
    assert "voice_kb_id: npc.bob" in parent
    assert "player_kb_id: pc.amy" in parent
    assert "as_kb_id" not in parent
    assert "with_kb_id" not in parent


def test_chat_body_accepts_both_spellings() -> None:
    new = ChatBody.model_validate({"voice_kb_id": "npc.a", "player_kb_id": "pc.b"})
    legacy = ChatBody.model_validate({"as_kb_id": "npc.a", "with_kb_id": "pc.b"})
    for body in (new, legacy):
        assert body.voice_kb_id == "npc.a"
        assert body.player_kb_id == "pc.b"


def test_use_narrative_request_accepts_both_spellings() -> None:
    for prefix_voice, prefix_player in (
        ("companion_voice_kb_id", "companion_player_kb_id"),
        ("companion_as_kb_id", "companion_with_kb_id"),
    ):
        req = UseNarrativeRequest.model_validate(
            {
                "narrative": "social",
                "narrative_kind": "companion_chat",
                prefix_voice: "companion.mara",
                prefix_player: "human.adam",
            }
        )
        assert req.companion_voice_kb_id == "companion.mara"
        assert req.companion_player_kb_id == "human.adam"
