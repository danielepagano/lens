"""Shared help strings for CLI commands and options.

Externalized for consistency and to ease future localization.
All Typer ``help=`` strings for commands, sub-commands, options, and
arguments should be imported from this module so they are defined in
one place and can be translated without touching CLI logic.
"""

from __future__ import annotations

# ── Click context settings ──
# Enable -h as a shorthand for --help across every CLI entry point.
HELP_OPTS = ["-h", "--help"]

# ═══════════════════════════════════════════════════════════════════
#  App
# ═══════════════════════════════════════════════════════════════════
APP = (
    "Lens: narrative engine with fractal summarization.\n\n"
    "New to this project — human or agent? Run `lens skill`: it prints how a\n"
    "Lens project is put together, where this one's datasets live, and the\n"
    "conventions that break silently, generated now rather than committed and\n"
    "left to go stale. `lens stats` shows what the project holds."
)

# ═══════════════════════════════════════════════════════════════════
#  Top-level commands  (lens <command>)
# ═══════════════════════════════════════════════════════════════════
CMD_INIT = "Initialize a Lens project in the current git repo."
CMD_USE = "Choose which narrative tree to work on (creates the folder structure if needed)."
CMD_CHECK = "Verify lens.toml, API keys, mount, and paths."
CMD_STATS = (
    "Show what the project holds and where the cursor is: knowledge types and "
    "counts, model-requestable modules, datasets, narratives, pins at the cursor."
)
CMD_COMMIT = "Save pending work by staging all changes. Run 'lens checkpoint' to commit."
CMD_CHECKPOINT = (
    "Commit all staged changes with a message and push to the remote. "
    "Permanently saves your work."
)
CMD_REFRESH = "Fetch from remote and fast-forward the current branch."
CMD_REWIND = "Move the cursor backward in the narrative tree, discarding all content that comes after."
CMD_TRIGGER = "List the held-back parts offered at the cursor, or run one."
CMD_EXPLAIN = "Show what is in the prompt at a cursor: size and provenance, component by component."
CMD_SPINE = "Show the story so far: the narrative from the root down to the cursor."
CMD_ROLLBACK = "Undo the last AI operation and restore the narrative to its previous state."
CMD_KB = (
    "The knowledge store: the merge of this project's `knowledge/` tree with "
    "every active dataset's.\n\n"
    "Find what you cannot name: `search` (ids, types, tags, bodies), `list` "
    "(everything visible), `with-tag` / `list-tags`, `refs` (what links to an "
    "object, and by which route). Read: `get`. Change: `add`, `edit` (AI), "
    "`tag`, `template`, `copy`, `rename`, `delete`, `extract`.\n\n"
    "Datasets resolve outside this repository, so `grep` over the checkout is "
    "not a substitute; `SOURCE=` on every result says which store won."
)
CMD_PIN = (
    "Declare which knowledge objects, variables, and operator settings apply "
    "at a node. Pins tell the AI what facts are 'in frame' for a scene; "
    "they inherit from root to cursor."
)
CMD_PROMPT = (
    "Manage operator prompts and project-local prompt overrides.\n\n"
    "Prompt text layers like knowledge: bundled defaults, then each dataset's "
    "`prompts/prompts.toml`, then a selected pack, then this project's "
    "override, which `set` writes. `get` prints the winning layer. Guidance the whole "
    "system needs belongs in an operator prompt; guidance one task needs "
    "belongs in that task's module."
)
CMD_SKILL = (
    "Print what an agent needs to know about this project, generated now.\n\n"
    "Composed from bundled invariants, where this project's datasets live,\n"
    "each dataset's gist, and project house rules in `skill/skill.md`.\n"
    "`lens skill <dataset>` prints that dataset's full conventions. Use\n"
    "--install to commit a thin pointer that tells an agent to run this command."
)
ARG_SKILL_TOPIC = "A dataset whose full conventions to print (the main output names them)."
CMD_MEDIA = "Image generation, TTS, attachment, and related commands."
CMD_MEDIA_COMPOSITE = "Background-removal / layering tools for Visual Novel compositing."
CMD_RENAME = "Rename a narrative node."
CMD_SERVE = "Build the frontend and start the Lens API server."
CMD_DEV = "Start the Vite dev server and Lens API with hot reload."
CMD_DEPLOY = "Manage Fly.io deployment."
CMD_RELEASE = (
    "Manage release-managed deployments (when `[release] enabled`).\n\n"
    "`lens release init` installs the CI trigger files (and bootstraps\n"
    "the Fly app when needed). `lens release add` / `remove` keep the Fly\n"
    "secrets and `[[dependent_project]]` topology in sync, `lens release push`\n"
    "redeploys the shared image, and `check` / `apply` drive the parent-hash\n"
    "gate. Use `lens deploy` for desktop-only deployments that never enable\n"
    "the release system. See deploy/README.md and docs/configuration.md for\n"
    "the complete split between release and desktop flows."
)

# ═══════════════════════════════════════════════════════════════════
#  Operators  (lens <operator>)
# ═══════════════════════════════════════════════════════════════════
OP_WRITE = (
    "Generate narrative prose at the cursor. "
    "Provide an optional instruction or continue from where you left off."
)
OP_EDIT = (
    "Rewrite a line range in a narrative node using the LLM, "
    "or replace it directly."
)
OP_SECTION = (
    "Create a child node for deeper detail, or close one and "
    "summarize back to the parent. Sections structure the narrative tree."
)
OP_COLLATE = (
    "Extract a range of existing lines into a new child section, "
    "replacing them with an AI summary."
)
OP_COMPRESS = (
    "Use AI to find and extract a matching passage into a child section. "
    "Describe what to pull out, or use --aggressiveness for automatic "
    "range selection."
)
OP_CHAT = "Have the AI speak as a character in the current scene."
OP_PLAY = "Narrate a player-agency moment in GM voice."
OP_DESIGN = "Collaborative KB design session: think, look up, and propose changes."
OP_ADVANCE = "Advance time, update fronts, resolve consequences."
OP_TEST_PLAY = (
    "Review prepared content by reading and playing it as play would; "
    "reports typed findings, never rewrites."
)

# ═══════════════════════════════════════════════════════════════════
#  Shared option help strings  (used across multiple commands)
# ═══════════════════════════════════════════════════════════════════

# --pin / -p
OPT_PIN = "KB object ID (type.key) to include in AI context for this call (repeatable)"
OPT_PIN_SECTION = (
    "KB object ID to pin in the new section's front matter (repeatable)"
)
OPT_PIN_SUMMARY = "KB object ID to pin for summary context (repeatable)"
OPT_PIN_PLAY = (
    "KB object ID to pin (repeatable); at least one must be tagged 'pc'"
)

# --mention / -M, --include / -I
OPT_MENTION = (
    "KB object ID to mention here (repeatable); expands at this point for one "
    "AI turn, same as writing @type.key in the prompt"
)
OPT_INCLUDE = (
    "KB object ID to include here (repeatable); expands at this point and stays "
    "for the rest of this node"
)

# --unpin / -u
OPT_UNPIN = "KB object ID to exclude from inherited context for this call (repeatable)"
OPT_UNPIN_SECTION = (
    "KB object ID to unpin in the new section's front matter (repeatable)"
)
OPT_UNPIN_SUMMARY = "KB object ID to unpin for summary context (repeatable)"

# --llm / -l
OPT_LLM = "LLM ID to use (overrides project default)"
OPT_LLM_SUMMARY = (
    "LLM ID to use for summary (overrides project default)"
)

# --reasoning
OPT_REASONING = "Reasoning effort: none, low, medium, high (for models that support it)"

# --retry / -r
OPT_RETRY = "Discard generated text and regenerate"
OPT_RETRY_PROPOSE = "Re-propose with same or updated parameters"
OPT_RETRY_DESIGN = (
    "Retry (regenerate) the last design generation in the current session"
)

# --node / -n
OPT_NODE = (
    "Narrative node address, e.g. /chapter-1 or /chapter-1/scene-2 "
    "(default: current cursor position)"
)

# --end
OPT_END_SECTION = "Close the current section"
OPT_END_SESSION = "Close the current session"
OPT_END_CHAT = "Close the current chat session"
OPT_END_PLAY = "Close the current play session"
OPT_END_DESIGN = (
    "Close the current design session and extract KB entries"
)
OPT_END_ADVANCE = (
    "Apply KB/timeline updates and close the advance session"
)

# --slug / -s
OPT_SLUG = (
    "Sub-node id to use when starting a new session "
    "(default: auto-generated from prompt)"
)
OPT_SLUG_CHAT = (
    "Sub-node id for a new session "
    "(default: auto-generated from characters and prompt)"
)

# --module / -m
OPT_MODULE_PLAY = (
    "Rules module to activate (e.g. 'combat' => rules.combat); "
    "repeatable, and replaces the session's current set"
)
OPT_MODULE_DESIGN = (
    "Design module key to use "
    "(KB object under design.<key>, e.g. 'encounter'); "
    "repeatable to build several artifacts in one session, "
    "and replaces the session's current set"
)

# --summary-guide / -g
OPT_SUMMARY_GUIDE = (
    "Optional extra instructions for the summary LLM"
)

# --pass
OPT_PASS = "Have the GM respond now (call the LLM)"

# --voice
OPT_VOICE = (
    "KB id of the character the AI will voice "
    "(e.g. npc.bob, companion.mara)"
)

# --player
OPT_PLAYER = (
    "KB id of the counterpart character the user plays "
    "(e.g. pc.amy); triggers session mode"
)

# --as
OPT_AS_CHAT = "Deprecated: use --voice"
OPT_AS_PLAY = (
    "PC key to attribute the prompt to (e.g. alice => [Alice]); "
    "must be a pinned pc.*"
)

# --with / -w
OPT_WITH = "Deprecated: use --player"

# --narrate
OPT_NARRATE = (
    "In a session: append as blockquote prose only (no [Name] prefix)"
)

# --wait
OPT_WAIT = (
    "In a session: append the line only, do not request an AI reply"
)

# --replace
OPT_REPLACE = "Replace the selected text directly with PROMPT (no LLM)"

# --manual / -m  (write)
OPT_MANUAL_WRITE = (
    "Append text directly to the cursor node without AI"
)

# --aggressiveness / -a  (compress)
OPT_AGGRESSIVENESS = (
    "Without a prompt: low | medium | high "
    "(automated range selection)"
)

# --days / -d  (advance)
OPT_DAYS = "Number of days to advance (default: 1)"

# --skip-network  (check)
OPT_SKIP_NETWORK = (
    "Skip TCP reachability checks for LLM base_url "
    "(env and paths still verified)."
)

# --install / --check / --sources  (skill)
OPT_SKILL_INSTALL = (
    "Write .claude/skills/lens/SKILL.md: a thin, durable pointer telling an "
    "agent to run `lens skill` for the current guidance."
)
OPT_SKILL_CHECK = (
    "Exit non-zero when the installed pointer is missing or differs from what "
    "this Lens would write. For CI and session-start hooks."
)
OPT_SKILL_SOURCES = "List the layers that make up the output and where each came from."

# --no-push  (checkpoint)
OPT_NO_PUSH = "Do not push to remote after committing."

# --verbose / -v  (stats)
OPT_VERBOSE = (
    "Show pending transaction diff and staged (checkpoint) diff."
)

# --yes / -y  (rollback - not yet used but potential)
OPT_YES = "Skip confirmation prompt."

# --reset  (refresh)
OPT_RESET = (
    "Match the remote branch exactly: discard unpushed commits, "
    "uncommitted work, and untracked files."
)

OPT_JSON = "Output structured JSON on stdout; human summary on stderr."

OPT_KB_JSON = (
    "Emit the result as JSON instead of formatted text (id, type, tags, "
    "source, headline, and body)."
)

# ── lens explain ──────────────────────────────────────────────────
OPT_EXPLAIN_OPERATOR = (
    "Assemble the prompt as this operator instead of the one detected at the "
    "cursor (auto-pins and required modalities differ per operator)."
)
OPT_EXPLAIN_PROMPT = (
    "Prompt text to include, as if passed to the operator. Lands where that "
    "operator puts it: the task for most, the player's line in the passage "
    "for 'play'."
)
OPT_EXPLAIN_SORT = "Order components within each block: order, size, or id."
OPT_EXPLAIN_JSON = "Emit the full report as JSON instead of a table."
OPT_EXPLAIN_MESSAGES = (
    "Print the assembled messages verbatim, as the operator would send them, "
    "instead of the table.  With --json, adds them to the report."
)
OPT_EXPLAIN_VERBOSE = (
    "Show block framing and separator rows so the columns add up, list "
    "components that never reach the model, and print the cache-position note."
)
# Presentation text for the `cache` column. Deliberately CLI-side: the API
# returns only the machine values, so each surface writes (and localizes) its
# own explanation.
EXPLAIN_CACHE_NOTE = (
    "Cache positions are a heuristic: blocks that are stable while the cursor "
    "stays put are marked 'prefix', blocks that change on every call are "
    "'volatile'. Real prefix-cache boundaries arrive with prompt caching "
    "support; this column will report measured boundaries then."
)
OPT_EXPLAIN_CHARS_PER_TOKEN = (
    "Characters per token for the estimate (tokenization is model-dependent; "
    "byte counts are exact)."
)
ARG_EXPLAIN_ADDR = (
    "Node address to report on.  Defaults to the current cursor.  "
    "Use '/' for the narrative root or '.' (or '/@cursor') for the cursor."
)
ARG_EXPLAIN_LINE = (
    "Line number within the node (1-based).  Reports the prompt as it would "
    "be assembled with the node ending at that line, conversation turns "
    "included — pass the line above a beat's open tag to see the prompt that "
    "beat was generated from, against the knowledge store as it is now."
)

# ── lens spine ────────────────────────────────────────────────────
ARG_SPINE_ADDR = (
    "Node address to reconstruct the spine at.  Defaults to the current "
    "cursor.  Use '/' for the narrative root or '.' (or '/@cursor') for the cursor."
)
ARG_SPINE_LINE = (
    "Line number within the node (1-based).  Truncates the cursor node's own "
    "passage there, so the spine reads as of that point."
)
OPT_SPINE_OUTLINE = (
    "List the spine nodes with their sizes and opening line, without the prose."
)
OPT_SPINE_TEXT = (
    "Print only the prose, no headers \u2014 the story so far as one document, "
    "ready to pipe."
)
OPT_SPINE_JSON = "Emit the full report as JSON instead of a table."
OPT_SPINE_CHARS_PER_TOKEN = (
    "Characters per token for the estimate (tokenization is model-dependent; "
    "byte counts are exact)."
)
SPINE_EMPTY_NOTE = (
    "Nodes marked (empty) are on the spine but contribute nothing: no prose "
    "survives comment stripping, so the model reads straight past them."
)

# ═══════════════════════════════════════════════════════════════════
#  Shared argument help strings
# ═══════════════════════════════════════════════════════════════════

ARG_ID = "Object ID (type.key)"
ARG_ID_OR_NONE = "Object ID (type.key); omit to see usage"
ARG_ADDRESS = "Narrative node address (e.g. /chapter-1)"
ARG_LINE_1 = "1-based line number (inclusive)"
ARG_PROMPT = "Prompt text (may contain @type.key for KB, @var:key, @roll expr, @now)"
ARG_PROMPT_OPT = (
    "Prompt text (supports @type.key, @var:key, @roll). Omit if using --from."
)
ARG_PROMPT_WRITE = "Writing direction / instruction (omit to continue)"
ARG_PROMPT_EDIT = "Editing instruction or replacement text"
ARG_PROMPT_CHAT = (
    "Stage directions (one-shot or fresh session) "
    "or the character's dialog (inside session)"
)
ARG_PROMPT_PLAY = (
    "Scene direction or situation for the player-facing moment "
    "(e.g. what the player says or does)"
)
ARG_PROMPT_DESIGN = "Design task or question"
ARG_IDS_TEST_PLAY = (
    "KB ids to review (default inside a design session: every object it has "
    "proposals for)"
)
OPT_PROMPT_TEST_PLAY = (
    "Assumed circumstances, or an approach to try; overrides the story where "
    "they conflict (e.g. 'night, two days after the siege, assume level 5')"
)
OPT_NO_SPINE_TEST_PLAY = (
    "Review with no story context, for fully hypothetical content "
    "(--spine restores it over a pinned params.test_play.no_spine)"
)
OPT_VERBOSE_TEST_PLAY = "Stream the full review (cold read and playthroughs), not just the findings"
OPT_JSON_TEST_PLAY = "Print the result as JSON (targets, typed findings, full review, review node)"
OPT_TRIGGER_TEST_PLAY = (
    "Rehearse a trigger instead of reviewing: run real play beats at the cursor "
    "(in memory, nothing written) with --prompt as the player's line, the ids "
    "pinned + in memory, and --at as the scene; report whether play wrote its "
    "suggest marker"
)
OPT_AT_TEST_PLAY = (
    "With --trigger: the scene the beat starts in, rendered as the GM's last "
    "passage (e.g. 'Day 7, before first light, at the foot of the elder's "
    "street'), so play is at the moment rather than narrating its way there"
)
OPT_THEN_TEST_PLAY = (
    "With --trigger: a neutral player line ('I go on.' fits more stops than 'Yes.') for one more beat "
    "whenever a beat ends with no marker, so play stopping one step short of the "
    "moment reads apart from play going past it. Leave it off for near-misses"
)
OPT_PROMPT_FILE_TEST_PLAY = (
    "KEY=FILE: use FILE as prompt KEY for this run only (repeatable), e.g. "
    "play.held_back=old.txt. Unlike 'lens prompt set' it changes nothing shared, "
    "so an A/B arm cannot leak into another run or be left behind"
)
OPT_REPEAT_TEST_PLAY = "With --trigger: how many beats to run (1-10); one sample says little"
ARG_PROMPT_COMPRESS = (
    "What to extract into a child section "
    "(omit if using --aggressiveness)"
)
ARG_FEEDBACK = "Feedback for --retry (ignored otherwise)"
ARG_MESSAGE = "Commit message (default: lens checkpoint <timestamp>)"
ARG_SLUG_NARRATIVE = (
    "Narrative slug (alphanumeric, underscores, hyphens)"
)
ARG_NODE_ADDR = (
    "Node address to rewind to.  "
    "Use '/' for the narrative root or '/@cursor' for the current cursor."
)
ARG_LINE_NUM = (
    "Line number within the node (1-based, inclusive).  "
    "When omitted, the cursor is placed at the end of the node."
)
ARG_ADDRESS_EDIT = (
    "Narrative node address (e.g. /chapter-1, my-story/chapter-1)"
)
ARG_SOURCE_ID = "Source object ID (type.key)"
ARG_TARGET_ID = "Target object ID (must be valid and unused)"
ARG_OLD_ID = "Current object ID"
ARG_NEW_ID = "New object ID (must be valid and unused)"
ARG_PROMPT_KEY = "Prompt key (e.g. write.system)"
ARG_PROMPT_CONTENT = "Override prompt content"
ARG_INSTRUCTION = "AI instructions for what to write or change"
ARG_CONTENT_OPT = (
    "Object content (omit to create empty or no-op)"
)
ARG_TYPE_NAME = "Object type (e.g. person, location, stat)"
ARG_TYPE_FILTER = "Only tags on objects of this type"
ARG_TAG_PREFIX = "Only tags starting with this prefix"
ARG_TAGS = (
    "Tag(s) to query. AND across args; "
    "use (a b c) for OR within, e.g. type:undead (cr:1 cr:2)"
)
ARG_PATH = "Mount-relative file path (e.g. 'photo.jpg', not a filesystem path)"
ARG_MEDIA_ADDR = (
    "Narrative node address (default: /@cursor). "
    "Use e.g. '/' or '/chapter-1'."
)
ARG_MEDIA_LINE = (
    "1-based line to insert after "
    "(default: append after last line of the node)."
)
ARG_MEDIA_FG = (
    "Mount-relative path of a foreground image to layer over PATH "
    "(background), creating a composite attachment."
)
ARG_CHROMAKEY_PATH = (
    "Mount-relative path of the chroma-keyed source image "
    "(e.g. 'chars/hero.png')."
)
ARG_TTS_ADDR = (
    "Narrative node address (e.g. /@cursor, /chapter-1). "
    "Optional line slice @N or @N:M (physical lines in the node file)."
)
ARG_MEDIA_SOURCE = (
    "Markdown file or folder containing ```kb blocks"
)
ARG_APP_NAME = "Fly app name"
ARG_REGION = "Fly region (e.g. lax, ams)"
ARG_USERNAME = "Basic Auth username"
ARG_PASSWORD = "Basic Auth password"
ARG_DEPLOY_KEY = "Path to SSH deploy key for the project repo"
ARG_PROJECT_SLUG = "Project directory name (slug)"
ARG_RELEASE_TAG = "Target version (MAJOR.MINOR.PATCH); omit to auto-resolve latest from remote"
ARG_RENAME_ADDR = (
    "Address of the node to rename (e.g. /chapter-1/design-old)"
)
ARG_NEW_SLUG = "New slug (alphanumeric, underscores, hyphens only)"
ARG_PACK_NAME = (
    "Pack name from lens/prompts/packs/<name>.toml"
)
ARG_SCOPE = "'global' for all operators, or an operator slug (e.g. write, chat) for one"
ARG_PARAM_KEY = "Canonical param name (e.g. llm_id)"
ARG_VAR_KEY = "Var key"
ARG_VAR_VALUE = "Value (multiple words join with spaces)"
ARG_PARAM_VALUE = (
    "Value (booleans/numbers coerced; multiple words join with spaces)"
)

# ═══════════════════════════════════════════════════════════════════
#  Sub-command help  (shown as "Usage: lens <group> <subcmd> ...")
# ═══════════════════════════════════════════════════════════════════

# kb subcommands
KB_ADD = "Upsert a single knowledge object."
KB_TEMPLATE = "Get or set the type template (_template.md)."
KB_TAG = "Add or remove tags on an object."
KB_DELETE = "Delete an object and its tag references."
KB_COPY = "Copy an object to a new ID. Target type may differ."
KB_RENAME = "Rename an object to a new ID. New type may differ."
KB_EDIT = "Edit or create a knowledge object using AI."
KB_GET = "Fetch and print knowledge objects."
KB_LIST_TAGS = (
    "List unique tag values, optionally filtered by type or prefix."
)
KB_WITH_TAG = (
    "List object IDs matching tag groups; "
    "optionally expand or recurse by dot-tags."
)
KB_EXTRACT = (
    "Extract and upsert KB objects from structured markdown "
    "(single transaction)."
)

# pin sub-commands
PIN_KB = (
    "Add or remove knowledge objects from a node's prompt context. "
    "Pinned objects are automatically included when AI operators run "
    "at or below this node."
)
PIN_VAR = (
    "Set or unset key-value variables that prompts can reference as "
    "@var:key. Useful for dynamic values like character mood, "
    "season, or scene location."
)
PIN_PARAM = (
    "Override operator defaults (LLM choice, reasoning level, "
    "temperature, etc.) at a specific node. Use global scope for "
    "all operators or an operator slug (e.g. write, chat) for one."
)
PIN_KB_ADD = "Pin a KB object to a node so the AI includes it in prompt context."
PIN_KB_REMOVE = "Unpin a KB object so it no longer appears in context at this node."
PIN_KB_BLOCK = (
    "Suppress a pin inherited from an ancestor node. "
    "Useful when a globally-relevant fact should be ignored for "
    "a specific scene."
)
PIN_KB_UNBLOCK = "Restore an ancestor pin that was previously suppressed at this node."
PIN_VAR_SET = "Set a @var:key value at the target node."
PIN_VAR_UNSET = "Remove a @var:key value from the target node."
PIN_PARAM_SET = "Set an operator parameter (e.g. llm_id, reasoning) for a scope at the target node."
PIN_PARAM_UNSET = "Remove an operator parameter from a scope at the target node."

# prompt sub-commands
PROMPT_LIST = "List available prompt keys."
PROMPT_GET = "Print the effective prompt and its source layer."
PROMPT_SET = "Set or update a project-local prompt override."
PROMPT_CLEAR = "Remove a project-local prompt override."
PROMPT_PATH = (
    "Print prompt file path for project or builtin prompts."
)
PROMPT_PACKS = "List available prompt packs and current selection."
PROMPT_USE_PACK = "Select a prompt pack in lens.toml."
PROMPT_CLEAR_PACK = "Clear the selected prompt pack in lens.toml."

# media sub-commands
MEDIA_GENERATE = (
    "Generate images via the configured backend "
    "and save them to the mount."
)
MEDIA_TTS = (
    "Synthesize a narrative node line-by-line; "
    "MP3s live under tts-cache/ on the mount."
)
MEDIA_ATTACH = (
    "Attach a media embed after the given line in the given node "
    "(defaults: cursor, end of file)."
)
MEDIA_DELETE = (
    "Delete a media file from the mount, cleaning up any "
    "references in narrative and knowledge files."
)
MEDIA_DELETE_YES = "Skip confirmation prompt and proceed with deletion."

# media composite sub-commands
MEDIA_COMPOSITE_CHROMAKEY = (
    "Remove a chroma-keyed background from an image and save a "
    "foreground PNG with alpha (tagged composite: foreground)."
)
MEDIA_COMPOSITE_KEY = (
    "Hex background color to key out, e.g. FF00FF (auto-detected from "
    "the image corners if omitted)."
)
MEDIA_COMPOSITE_CORE_TOL = (
    "Color-distance tolerance for the confident background core "
    "(auto-calibrated if omitted; the one worth hand-tuning)."
)
MEDIA_COMPOSITE_RESIDUAL_THRESH = (
    "Edge alpha-blend fit tolerance; rarely needs changing."
)
MEDIA_COMPOSITE_DILATE_PX = (
    "Edge zone width in pixels around the background core "
    "(auto-scaled to resolution if omitted)."
)
MEDIA_COMPOSITE_OUT = (
    "Mount-relative destination .png path for the saved foreground "
    "(default: '<input-stem>_fg.png' next to the source). Re-running with "
    "the same destination overwrites it."
)

# deploy sub-commands
DEPLOY_INIT = (
    "Create Fly app, volume, set secrets, and generate fly.toml."
)
DEPLOY_PUSH = (
    "Deploy (or redeploy) the Lens application image to Fly.io."
)
DEPLOY_ADD = (
    "Add a project to an existing multi-project deployment."
)
DEPLOY_REMOVE = (
    "Remove a project from an existing multi-project deployment."
)

# release sub-commands
RELEASE_INIT = (
    "Install CI trigger files and activate the release system.\n\n"
    "Copies the correct CI template (GitHub Actions or GitLab CI) and\n"
    "shared scripts (``release.sh``, ``release_secrets.py``) from\n"
    "Lens's golden templates into the project. Enables the ``[release]``\n"
    "section in lens.toml with the specified ``lens_repo_url``. Scans\n"
    "for sibling projects (``[[dependent_project]]``) and non-bundled\n"
    "datasets (``[[dataset_repo]]``), validating that each has an SSH\n"
    "git remote for CI cloning.\n\n"
    "When no ``fly.toml`` exists yet, this command can also bootstrap the\n"
    "Fly app (same flags as ``lens deploy init``) before installing the\n"
    "CI files. Use ``--leader`` to designate this project as the release\n"
    "leader for a multi-project Fly app. Run ``lens release check``\n"
    "afterwards to verify the setup.\n\n"
    "Requires an ``origin`` remote on the leader project and a local\n"
    "Lens checkout (golden templates are only available in-development;\n"
    "PyPI users should copy from the Lens repo manually)."
)
OPT_RELEASE_INIT_LENS_REPO_URL = (
    "Lens repository URL (e.g. https://github.com/danielepagano/lens.git). "
    "Auto-detected from the Lens checkout or leader's origin if omitted."
)
OPT_RELEASE_INIT_LEADER = (
    "Designate this project as the release leader "
    "([release] app_leader = true). Required for multi-project deployments. "
    "From a parent deploy directory, use --as-leader <slug> instead."
)
OPT_RELEASE_INIT_AS_LEADER = (
    "When running from a parent deploy directory (fly.toml parent), "
    "specify which project slug becomes the release leader. "
    "Implies --leader -- no need to pass both."
)
RELEASE_CHECK = (
    "Show release status and check whether CI should trigger a deploy.\n\n"
    "Without arguments, displays the current release status: whether\n"
    "[release] is enabled, the installed version, the latest available\n"
    "version from the upstream Lens repo, whether an update is pending,\n"
    "and any outstanding release request. This mirrors what ``lens\n"
    "stats`` and the web UI release modal show."
)
RELEASE_APPLY = (
    "Set the target version for deployment (UI Apply button equivalent).\n\n"
    "Without --target, auto-resolves to the latest available tag on the\n"
    "upstream Lens repo — exactly what ``lens release check`` reports\n"
    "as latest_available. With an explicit ``--target <tag>``, uses\n"
    "the given tag instead.\n\n"
    "Writes ``requested_version`` and ``requested_from_commit`` (current\n"
    "HEAD) into ``lens.toml`` — one uncommitted write, symmetric with\n"
    "``lens release clear``."
)
RELEASE_CLEAR = (
    "Cancel a pending release request (UI Clear button equivalent).\n\n"
    "Sets ``requested_version`` and ``requested_from_commit`` to empty\n"
    "strings in ``lens.toml`` (uncommitted) — the inverse of\n"
    "``lens release apply`` and the UI's Update action."
)

# ═══════════════════════════════════════════════════════════════════
#  Extended description texts  (shown in --help body, multi-line)
# ═══════════════════════════════════════════════════════════════════

DESC_USE = "Select narrative and create folder / _node.md if needed."

DESC_CHECK = (
    "Verify lens.toml, API keys, optional mount, "
    "and related paths for this project."
)

DESC_COMMIT = (
    "Save all pending work by staging every change in the project. "
    "Run 'lens checkpoint' to create a permanent commit and push."
)

DESC_CHECKPOINT = (
    "Stage all changes, create a git commit, and push to the remote "
    "if one is configured."
)

DESC_REFRESH = (
    "Fetch from the remote and fast-forward the current branch "
    "(no merge commits).\n\n"
    "Fails if the remote is ahead and there are uncommitted changes "
    "(unless --reset is given). When already up to date with the remote, "
    "refresh is a no-op even with local pending work.\n"
    "Use --reset to recover when checkpoint or a normal refresh "
    "cannot proceed."
)

DESC_EXPLAIN = (
    "Assemble the prompt for a cursor exactly as the operator would, then "
    "report it instead of sending it.\n\n"
    "Every component is listed with the block it lands in "
    "(RELEVANT KNOWLEDGE / PREVIOUS EVENTS SUMMARY / CURRENT PASSAGE / TASK), "
    "its size in bytes and estimated tokens, its share of the total, and why "
    "it is there — a pin on a specific ancestor node, a '+' expansion, an "
    "'@' mention, a rules companion, a session module, or a modality.\n\n"
    "Pass --operator: auto-pins differ, so the same cursor resolves a "
    "different set for 'write' than for 'play'. Not shown: the tool "
    "definitions, which travel beside the messages, and any module the model "
    "loads mid-reply — that becomes visible afterwards, as the "
    "'[include: …]' annotation Lens persists for it.\n\n"
    "Read-only: nothing is written, no transaction is opened, and no model is "
    "called, so it works with no LLM configured.\n\n"
    "Token counts are an estimate (bytes divided by a fixed divisor); byte "
    "counts are exact."
)

DESC_SPINE = (
    "Reconstruct the narrative spine at a cursor and print it: the chain of "
    "nodes from the narrative root down to the cursor, which is the story a "
    "model is given.\n\n"
    "Every ancestor contributes its own prose \u2014 in a collated tree, its "
    "summary \u2014 and the cursor node contributes the live passage. Operator "
    "annotations and comments are stripped, and mentions and includes are "
    "expanded, exactly as the prompt does it, so what prints is what the next "
    "generation reads.\n\n"
    "Pass an address to read the spine somewhere else in the tree, and a line "
    "number to cut the cursor node's passage short.\n\n"
    "Read-only: nothing is written, no transaction is opened, and no model is "
    "called. For what else is in the prompt \u2014 knowledge, task framing, "
    "sizes per component \u2014 use 'lens explain'."
)

DESC_TRIGGER = (
    "Run a trigger: a prep-declared suggestion to build or play a held-back "
    "part when its moment arrives.\n\n"
    "With no SLUG, list the open offers at the cursor \u2014 triggers the play "
    "model (or a closing design session) suggested in the current passage that "
    "have not run yet.  --all lists every open trigger declared in the KB.\n\n"
    "With a SLUG, run that trigger's stored command, opening a fresh "
    "'<slug>-tr' session at the cursor.  --edit opens the command in $EDITOR "
    "first; the edit applies to this run only.  A trigger is done once its "
    "'<slug>-tr' node exists in the narrative; rewind it and the trigger "
    "reopens.\n\n"
    "Writing one by hand: a 'triggers:' map in the front matter of a KB object "
    "in scope where the moment is played (pinned there or above, or reached "
    "through a '+' pin).  The [ ... ]: # block must be the very first thing in "
    "the file, before the body and any other comment.  A 'design' session "
    "writes the same thing with kb_set_trigger:\n\n"
    "\b\n"
    "    [\n"
    "        triggers:\n"
    "          design-cellar:\n"
    "            when: Enso opens the store cellar hatch\n"
    "            run: design --module encounter --pin prep.store \"build the cellar\"\n"
    "    ]: #\n\n"
    "The slug starts with the operator its run uses (play or design) and never "
    "ends in '-tr'.  'when' is one observable event.  'run' takes --module, "
    "--pin, --unpin, --mention, --include, --llm, --reasoning, a prompt, and "
    "--pass for play.  A broken entry is skipped by play, so check what you "
    "wrote: 'lens trigger --all' and 'lens check' report it."
)

DESC_REWIND = (
    "Rewind the cursor to a node or line, deleting everything after.\n\n"
    "Without a line number, the cursor is placed at the end of the given "
    "node (its last closed section).  Everything after that point "
    "\u2014 later siblings, their summaries, close tags, and their child "
    "nodes \u2014 is deleted.\n\n"
    "With a line number, the node\u2019s file is truncated at that line "
    "with structural adjustments:\n"
    "\n"
    "\b\n"
    "- Line in front matter        \u2192 node is cleared entirely.\n"
    "- Line inside an annotation   \u2192 annotation and everything "
    "after is deleted.\n"
    "- Line inside a section body  \u2192 the entire section block "
    "and child node are deleted (partial summaries are invalid).\n"
    "- Line inside a write body    \u2192 body is truncated there "
    "and the close tag is moved to that position.\n"
    "- Otherwise (free text)       \u2192 simple truncation.\n\n"
    "Side effects such as knowledge-base objects created by design "
    "operators are never modified."
)

DESC_ROLLBACK = (
    "Undo the last AI operation and restore the narrative to its previous state.\n\n"
    "Inline operators (write, play, chat): unstaged changes are discarded.\n"
    "Mutation operators (edit, kb edit): a compensating transaction "
    "removes claim tags and restores the original text."
)

DESC_SERVE = (
    "Build the frontend and serve the bundle from FastAPI "
    "(no hot-reload)."
)

DESC_DEV = (
    "Start the Vite dev server (HMR) and Lens API "
    "for the current project."
)

DESC_INIT = "Initialize a Lens project in the current git repo."

OPT_INIT_SKILL = "Install the agent skill pointer (.claude/skills/lens/SKILL.md)."

DESC_WRITE = (
    "Stream generated narrative text into the cursor node.\n\n"
    "Call without arguments to continue writing. Use --retry to "
    "discard the current output and regenerate.  "
    "Pin knowledge objects with -p or use @type.key in the prompt."
)

DESC_EDIT = (
    "Rewrite a line range in a narrative node.\n\n"
    "In LLM mode (default), the selected lines are claim-wrapped, "
    "the AI proposes a replacement, and the result appears as an "
    "unstaged diff.  Use --replace to swap text directly without "
    "the LLM.  Run lens rollback to cancel or lens commit to accept."
)

DESC_SECTION = (
    "Create a child node at the cursor and open a section tag.\n\n"
    "With --end, close the current section: appends a summary and "
    "the closing tag, then moves the cursor back up."
)

DESC_COLLATE = (
    "Carve a section out of already-written prose at an arbitrary "
    "node by specifying a line range.\n\n"
    "The selected lines are moved into a new child node, an LLM "
    "summary is generated, and the range in the parent is replaced "
    "with the section annotation block."
)

DESC_COMPRESS = (
    "Use the LLM to pick a contiguous line range matching your "
    "description and collate it into a child section.\n\n"
    "Provide a PROMPT describing what to extract, or use "
    "--aggressiveness for automated range selection.  "
    "If the model does not call the compress_collate tool, "
    "its explanation is printed instead."
)

DESC_CHAT = (
    "Have the AI speak as a specific character in the current scene.\n\n"
    "Use --voice <kb.id> to specify which character the AI voices.  "
    "Without --player, this is a one-shot inline response written "
    "directly into the current node.\n\n"
    "With --player <kb.id> (the character you play), opens a session "
    "sub-node for a back-and-forth conversation.  Inside the session, "
    "typing text sends it as the player character and the AI responds "
    "as the voiced character.  Subsequent calls without --player "
    "inside an open session continue that session automatically.\n\n"
    "In-session only: --narrate formats the line as a plain "
    "blockquote (no [Character] prefix).  --wait appends without "
    "calling the LLM.\n\n"
    "Use --end to close the session with a prose summary."
)

DESC_PLAY = (
    "Narrate a player-agency moment in GM voice, "
    "then pause for player response.\n\n"
    "Opens a play session sub-node the first time, or continues "
    "the current session.  Use --module to activate a rules "
    "module (e.g. combat, downtime).  Use --end to close.\n\n"
    "By default, play appends only what the player says "
    "(no GM / LLM). Use --pass when you want the GM to respond.\n\n"
    "Requires at least one player character (KB object tagged 'pc') "
    "to be pinned.  Use -as <key> to attribute the prompt to a "
    "specific pinned PC."
)

DESC_DESIGN = (
    "Collaborative KB design workspace.\n\n"
    "The first call opens a new design sub-node.  Subsequent calls "
    "continue the current session.  Use --module to activate a "
    "design module.  Use --end to close the session and extract all "
    "kb blocks from the sub-node into the knowledge store."
)

DESC_ADVANCE = (
    "Advance time, update fronts, and resolve consequences.\n\n"
    "Creates an advance session sub-node tracking the time jump.  "
    "Use --days to set how many days pass.  --end applies KB and "
    "timeline updates."
)

DESC_DEPLOY_INIT = (
    "Create Fly app, volume, set secrets, and generate fly.toml.\n\n"
    "Run from a project directory (lens.toml present) for "
    "single-project mode, or from a parent directory for "
    "multi-project mode (use slug=path for each --deploy-key "
    "to select which projects to deploy)."
)

DESC_DEPLOY_PUSH = (
    "Deploy (or redeploy) the Lens application image to Fly.io.\n\n"
    "Run from the directory containing fly.toml (the project "
    "directory for single-project mode, or the parent directory "
    "for multi-project mode)."
)

DESC_DEPLOY_ADD = (
    "Add a project to an existing multi-project deployment.\n\n"
    "Run from the parent directory that contains fly.toml and "
    "the project subdirectory.  Updates fly.toml and sets the "
    "project's secrets on the Fly app.  Run 'lens deploy push' "
    "afterwards to apply."
)

DESC_DEPLOY_REMOVE = (
    "Remove a project from an existing multi-project deployment.\n\n"
    "Run from the parent directory that contains fly.toml.  "
    "Updates fly.toml and removes the project's secrets from "
    "the Fly app.  Run 'lens deploy push' afterwards to apply."
)

# ═══════════════════════════════════════════════════════════════════
#  Media-generate / media-tts option help strings
# ═══════════════════════════════════════════════════════════════════

MEDIA_MODEL = (
    "[[image]] id from lens.toml "
    "(default: first block, shown as [default] when id is omitted)."
)
MEDIA_ASPECT = (
    "Aspect ratio; must be one of the backend's aspect_ratios "
    "in lens.toml (default: first listed value, "
    "or sidecar when using --from)."
)
MEDIA_SIZE = (
    "Resolution tier; must be one of the backend's sizes "
    "in lens.toml (default: first listed value, "
    "or sidecar when using --from)."
)
MEDIA_BATCH = (
    "How many images (default: 1; capped by the backend's max_batch, "
    "or sidecar batch_size when using --from)."
)
MEDIA_SLUG = (
    "Folder name under generated/ "
    "(default: slug derived from the resolved prompt, "
    "or sidecar folder when using --from)."
)
MEDIA_NEGATIVE = (
    "Optional negative prompt "
    "(default: none, or sidecar when using --from)."
)
MEDIA_FROM = (
    "Batch sidecar YAML: mount-relative "
    "(e.g. generated/<slug>/b_1.yaml) "
    "or absolute path inside mount_point.  "
    "Pre-fills prompt and flags; CLI args override."
)
MEDIA_REF = (
    "Mount-relative reference image path if supported (repeatable).  "
    "Requires s3:// mount_point."
)

TTS_MODEL = (
    "[[speech]] id from lens.toml "
    "(default: first block, shown as [default] when id is omitted)."
)
TTS_VOICE = (
    "Voice id (xAI: eve, ara, rex, sal, leo).  "
    "Default: [[speech]] default_voice if set, else eve."
)
TTS_LANG = "BCP-47 language code (e.g. en, auto)."
TTS_SILENT = (
    "Do not auto-play with ffplay after each chunk."
)

# Image / speech shared
MEDIA_SERVER_HOST = "Bind host"
MEDIA_SERVER_PORT = "Bind port"

# ═══════════════════════════════════════════════════════════════════
#  Deploy option help strings
# ═══════════════════════════════════════════════════════════════════

DEPLOY_MODE = (
    "fly: Fly remote builder without Depot (--depot=false).  "
    "depot: Depot remote builder (--depot=true).  "
    "local: build on this machine (--local-only)."
)
DEPLOY_KEY_HELP = (
    "SSH deploy key.  "
    "Single-project: path to key file (slug derived from directory name).  "
    "Multi-project: slug=path, repeated for each project "
    "(e.g. --deploy-key proj-a=~/.ssh/key_a "
    "--deploy-key proj-b=~/.ssh/key_b).  "
    "The slugs determine which projects are included."
)

# ═══════════════════════════════════════════════════════════════════
#  Pin sub-command argument & option help
# ═══════════════════════════════════════════════════════════════════

PIN_KB_ID = "Knowledge object ID (type.key)"
PIN_KB_ID_OPT = "Knowledge object ID (type.key); omit to see usage"
PIN_NODE = "Target node address (default: cursor)"
PIN_EXTRA_IDS = "Additional ID(s) (repeatable)"
PIN_NODE_OPT = "Target node address (use the positional argument instead)"

# ── lens kb search / list / refs ──────────────────────────────────
OPT_KB_SEARCH_PATTERN = (
    "Regex (or fixed string with -F) to match. One pattern: 'twin blade grave' "
    "is a phrase on one line, not three keywords."
)
OPT_KB_SEARCH_REGEXP = (
    "A pattern; repeatable. Every pattern must match somewhere in the same "
    "object (AND); for OR, use one regex with an alternation ('twin|grave')."
)
OPT_KB_SEARCH_IGNORE_CASE = "Ignore case, even in a pattern with uppercase letters."
OPT_KB_SEARCH_CASE_SENSITIVE = (
    "Match case exactly. Default is smart case: a pattern is case-insensitive "
    "unless it has an uppercase letter."
)
OPT_KB_SEARCH_TYPE = "Only objects of this type (e.g. --type rules)."
OPT_KB_SEARCH_TAG = (
    "Only objects carrying this tag; repeatable and ANDed. A bare type name "
    "works as a tag."
)
OPT_KB_SEARCH_SOURCE = (
    "Which store an object must resolve from: project, dataset, "
    "dataset:<name> for one named dataset, pending for objects the open "
    "session has proposed but not written, or all (default)."
)
OPT_KB_SEARCH_CONTEXT = "Print N lines of context either side of each body match."
OPT_KB_IDS_ONLY = "Print matching object IDs only, one per line."
OPT_KB_HEADLINE = (
    "Print each object's first three lines — by convention what it is and when "
    "it applies."
)
OPT_KB_INCLUDE_TEMPLATES = "Include '_template' objects, which are skipped by default."
OPT_KB_SHADOWED = (
    "Only objects whose resolution overrides a copy in another store (a "
    "project fork of a dataset object, or a dataset overriding an earlier one)."
)
OPT_KB_REFS_OUT = "Only outgoing links: what this object pulls in with it."
OPT_KB_REFS_IN = "Only incoming links: who pays if this object is rewritten."
