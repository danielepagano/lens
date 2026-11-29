from __future__ import annotations

import asyncio
from typing import Any

import typer

from lens.cli.async_cancel import run_with_cancel
from lens.cli.help_strings import (
    ARG_PROMPT_CHAT,
    OP_CHAT,
    OPT_AS_CHAT,
    OPT_PLAYER,
    OPT_VOICE,
    OPT_WITH,
    OPT_PIN,
    OPT_UNPIN,
    OPT_LLM,
    OPT_REASONING,
    OPT_RETRY,
    OPT_END_CHAT,
    OPT_SLUG_CHAT,
    OPT_NARRATE,
    OPT_WAIT,
    HELP_OPTS,
)
from lens.cli.options import (
    include_option,
    mention_option,
    pin_option,
    unpin_option,
)
from lens.core.chat_roles import PLAYER_KB_ID, VOICE_KB_ID
from lens.core.exceptions import OperatorError, LensException
from lens.core.knowledge import validate_ids_exist
from lens.core.operator_params import chat_invocation_uses_session, prepare_chat_invocation
from lens.core.operators.chat import ChatOperator
from lens.core.project import ProjectSession

app = typer.Typer(
    invoke_without_command=True,
    add_completion=False,
    help=OP_CHAT,
    context_settings={"help_option_names": HELP_OPTS},
)


async def _print_token(chunk: str) -> None:
    print(chunk, end="", flush=True)


def _role_flag(
    value: str | None, flag: str, legacy_value: str | None, legacy_flag: str
) -> str | None:
    """One chat role from its flag or its deprecated spelling (warns on stderr)."""
    if legacy_value is None:
        return value
    if value is not None:
        raise typer.BadParameter(
            f"{legacy_flag} is the deprecated spelling of {flag}; pass only {flag}"
        )
    typer.echo(f"lens chat: {legacy_flag} is deprecated; use {flag}", err=True)
    return legacy_value


@app.callback()
def chat(
    prompt: str = typer.Argument(
        None,
        help=ARG_PROMPT_CHAT,
    ),
    voice: str | None = typer.Option(None, "--voice", help=OPT_VOICE),
    player: str | None = typer.Option(None, "--player", help=OPT_PLAYER),
    # Deprecated spellings (#198): same meaning, warn, removed in a later release.
    legacy_as: str | None = typer.Option(
        None, "--as", "-as", help=OPT_AS_CHAT, hidden=True
    ),
    legacy_with: str | None = typer.Option(
        None, "--with", "-w", help=OPT_WITH, hidden=True
    ),
    pin: list[str] = pin_option(OPT_PIN),
    unpin: list[str] = unpin_option(OPT_UNPIN),
    mention: list[str] = mention_option(),
    include: list[str] = include_option(),
    llm: str | None = typer.Option(None, "--llm", "-l", help=OPT_LLM),
    reasoning: str | None = typer.Option(
        None, "--reasoning", help=OPT_REASONING
    ),
    retry: bool = typer.Option(False, "--retry", "-r", help=OPT_RETRY),
    end: bool = typer.Option(False, "--end", help=OPT_END_CHAT),
    slug: str | None = typer.Option(
        None,
        "--slug",
        "-s",
        help=OPT_SLUG_CHAT,
    ),
    narrate: bool = typer.Option(
        False,
        "--narrate",
        help=OPT_NARRATE,
    ),
    wait: bool = typer.Option(
        False,
        "--wait",
        help=OPT_WAIT,
    ),
) -> None:
    """Have the AI speak as a specific character in the current scene.

    Use --voice <kb.id> to specify which character the AI voices.  Without
    --player, this is a one-shot inline response written directly into the
    current node.

    With --player <kb.id> (the character you play), opens a session sub-node for
    a back-and-forth conversation.  Inside the session, typing text sends it as
    the player character and the AI responds as the voiced character.
    Subsequent calls without --player inside an open session continue that
    session automatically.

    In-session only: --narrate formats the line as a plain blockquote (no
    [Character] prefix).  --wait appends without calling the LLM (several waits
    stay one blockquote run in the transcript).

    Use --end to close the session with a prose summary.
    """
    try:
        session = ProjectSession.from_cwd()
    except RuntimeError as e:
        typer.echo(f"lens chat: {e}", err=True)
        raise typer.Exit(1)

    narrative = session.active_narrative
    if narrative is None:
        typer.echo(
            "lens chat: no active narrative (run 'lens use <slug>' first)", err=True
        )
        raise typer.Exit(1)

    try:
        voice_kb_id = _role_flag(voice, "--voice", legacy_as, "--as")
        player_kb_id = _role_flag(player, "--player", legacy_with, "--with")
    except typer.BadParameter as e:
        typer.echo(f"lens chat: {e}", err=True)
        raise typer.Exit(1)

    extra_params: dict[str, Any] = {}
    if voice_kb_id:
        extra_params[VOICE_KB_ID] = voice_kb_id
    if player_kb_id:
        extra_params[PLAYER_KB_ID] = player_kb_id
    if narrate:
        extra_params["narrate"] = True
    if wait:
        extra_params["wait"] = True

    llm, reasoning, extra_params = prepare_chat_invocation(
        session,
        narrative,
        llm_id=llm,
        reasoning=reasoning,
        extra_params=extra_params,
    )

    if not end and not retry and not extra_params.get(VOICE_KB_ID) and not prompt:
        typer.echo(
            "lens chat: prompt or --voice is required (unless using --end or --retry)",
            err=True,
        )
        raise typer.Exit(1)

    # --voice / --player are passed as session params; crawl adds their KB
    # objects to context without duplicating them in kb_pin.
    all_pins = list(pin)

    try:
        ids_check = list(all_pins) + list(unpin) + list(mention) + list(include)
        ak = extra_params.get(VOICE_KB_ID)
        wk = extra_params.get(PLAYER_KB_ID)
        if isinstance(ak, str):
            ids_check.append(ak)
        if isinstance(wk, str):
            ids_check.append(wk)
        validate_ids_exist(session.project_root, ids_check)
    except LensException as e:
        typer.echo(f"lens chat: {e}", err=True)
        raise typer.Exit(1)

    def _on_status(m: str) -> None:
        typer.echo(f"\nlens: {m}", err=True)

    async def _run(cancel: asyncio.Event) -> None:
        on_status = _on_status
        if chat_invocation_uses_session(end=end, extra_params=extra_params):
            await ChatOperator.run_session(
                session=session,
                narrative=narrative,
                prompt=prompt,
                module_ids=None,
                pins=all_pins,
                unpins=list(unpin),
                mentions=list(mention),
                includes=list(include),
                llm_id=llm,
                reasoning=reasoning,
                retry=retry,
                end=end,
                slug=slug if not end and not retry else None,
                on_token=_print_token,
                on_stream_target=None,
                cancel_event=cancel,
                on_status=on_status,
                extra_params=extra_params,
            )
            return
        session_node, _ = ChatOperator.find_active_session(narrative)
        if session_node is not None:
            await ChatOperator.run_session(
                session=session,
                narrative=narrative,
                prompt=prompt,
                module_ids=None,
                pins=all_pins,
                unpins=list(unpin),
                mentions=list(mention),
                includes=list(include),
                llm_id=llm,
                reasoning=reasoning,
                retry=retry,
                end=False,
                slug=None,
                on_token=_print_token,
                on_stream_target=None,
                cancel_event=cancel,
                on_status=on_status,
                extra_params=extra_params,
            )
            return
        await ChatOperator.run_inline(
            session=session,
            narrative=narrative,
            prompt=prompt,
            pins=all_pins,
            unpins=list(unpin),
            mentions=list(mention),
            includes=list(include),
            llm_id=llm,
            reasoning=reasoning,
            retry=retry,
            on_token=_print_token,
            cancel_event=cancel,
            on_status=on_status,
            extra_params=extra_params,
        )

    try:
        _, cancelled = run_with_cancel(_run)
        print()  # ensure final newline
        if cancelled:
            raise typer.Exit(1)
    except OperatorError as e:
        typer.echo(f"lens chat: {e}", err=True)
        raise typer.Exit(1)
    except LensException as e:
        typer.echo(f"lens chat: {e}", err=True)
        raise typer.Exit(1)
