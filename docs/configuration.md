# Lens project configuration

A **Lens project** is a Git repository with a `lens.toml` at its root, plus `knowledge/` and `narrative/` trees. Lens reads configuration from `lens.toml` and from **narrative node front matter** (YAML between `---` markers in `_node.md` and leaf `.md` files). Credentials are never stored in the repo: each backend names an environment variable via `api_key_env`.

This guide covers every supported configuration surface, environment variables, and validation (`lens check`). For command syntax see the [CLI reference](../lens/cli/README.md); for architecture see [Design](design.md); for hosting the UI/API see [Deployment](../deploy/README.md).

## Table of contents

1. [Project layout](#project-layout)
2. [`lens.toml` overview](#lenstoml-overview)
3. [`[project]`](#project)
4. [`[[llm]]`](#llm)
5. [`[operator.<name>]`](#operatorname)
6. [`[[image]]`](#image)
7. [`[[speech]]`](#speech)
8. [`[modality.media_attach]`](#modalitymedia_attach)
9. [`[compress]`](#compress)
10. [`[params]`](#params)
11. [`[dataset]`](#dataset)
12. [`[release]` / `[[dataset_repo]]` / `[[dependent_project]]`](#release--dataset_repo--dependent_project)
13. [Narrative front matter](#narrative-front-matter)
14. [Prompt packs](#prompt-packs)
15. [Dataset bundles](#dataset-bundles)
16. [Environment variables](#environment-variables)
17. [Validation: `lens check`](#validation-lens-check)
18. [Precedence reference](#precedence-reference)

---

## Project layout

`lens init` (inside an existing Git repo) creates:

| Path | Purpose |
|------|---------|
| `lens.toml` | Project configuration |
| `knowledge/` | Project-local knowledge store (`{type}/{key}.md`, `tags.toml`) |
| `narrative/` | Narrative trees (`<slug>/_node.md`, child nodes as files or folders) |
| `.claude/skills/lens/SKILL.md` | Agent pointer to `lens skill` (skip with `lens init --no-skill`) |

Optional, created by hand: `prompts/prompts.toml` (project prompt overrides) and
`skill/skill.md` (house rules appended to `lens skill` output).

Select the active narrative with `lens use <slug>`, which sets `[project].narrative` and creates `narrative/<slug>/_node.md` if needed.

---

## `lens.toml` overview

| Section | Required | Purpose |
|---------|----------|---------|
| `[project]` | Implicit (created by `lens init`) | Active narrative, datasets, media mount, locale, prompt pack |
| `[[llm]]` | For AI operators | OpenAI-compatible chat backends |
| `[operator.<name>]` | No | Per-operator LLM defaults |
| `[[image]]` | For `lens media generate` | Image generation backends |
| `[[speech]]` | For `lens media tts` | Text-to-speech backends |
| `[modality.media_attach]` | No | `media_attach` modality: classify LLM, context window |
| `[compress]` | No | Auto-compress size thresholds |
| `[params]` | No | Default operator invocation parameters |
| `[dataset]` | No | Dataset-level flags (e.g. verbose LLM logging) |
| `[release]` | No | Cloud release tracking policy (absent = disabled) |
| `[[dataset_repo]]` | No | External dataset repos to clone on the server volume |
| `[config-<name>]` | No | Dataset-specific configuration overrides (one section per loaded dataset) |

Array sections (`[[llm]]`, `[[image]]`, `[[speech]]`) use the **first entry as the default** unless you pass `--llm`, `--model`, or an explicit `id` in the API.

---

## `[project]`

```toml
[project]
narrative    = "my-campaign"      # active narrative slug (also set by `lens use`)
datasets     = ["rpg", "companion"] # dataset names; later entries shadow earlier
mount_point  = "media"            # optional: local path or s3:// URI
verbose_llm  = true               # log the reasoning stream at INFO
llm_trace    = "stats"            # per-generation diagnostics: off | stats | full
prompt_pack  = "default"          # optional: override bundled prompt templates
locale       = "en-US"            # BCP-47 tag for formatting (default en-US)
```

### `narrative`

Slug of the tree under `narrative/<slug>/`. Must match `^[a-zA-Z0-9_-]+$`. Updated by `lens use`.

### `datasets`

List of dataset **names** to merge (e.g. `rpg`, `companion`). Lens resolves each name to a directory — bundled under `datasets/<name>/` in the install, a **sibling folder** next to the Lens repo (`../<name>/`), or an explicit path in the project’s `lens.local.toml` `[dataset_paths]`. See **[datasets/README.md](../datasets/README.md)**.

Later names **shadow** earlier ones for KB objects; project-local knowledge always wins on write (copy-on-write).

Dataset-gated commands and operators (e.g. `play`, `advance`) only appear when the required dataset name is listed and resolves. Datasets with `[dataset] extension` in their `lens.toml` may add CLI groups and LLM command tools when listed (see [datasets/README.md](../datasets/README.md)).

### `mount_point`

Enables `lens media attach`, `lens media generate`, `lens media tts`, and the web UI media browser.

| Form | Example | Backend |
|------|---------|---------|
| Relative path | `"media"` | Directory under project root |
| Absolute path | `"/mnt/assets"` | Directory at that path |
| S3 URI | `"s3://my-bucket"` or `"s3://bucket/prefix"` | S3-compatible object storage |

**Local mounts:** Lens does not manage layout inside the mount; only mount-relative paths can be attached.

**S3 mounts:** Credentials from standard AWS env vars (see [Environment variables](#environment-variables)). The URI uses the **bucket name**, not the endpoint hostname:

```toml
# Correct
mount_point = "s3://lens/assets"

# Wrong — endpoint belongs in AWS_ENDPOINT_URL, not the URI
# mount_point = "s3://acct.r2.cloudflarestorage.com/lens/assets"
```

`lens media attach photo.jpg` resolves `photo.jpg` relative to the mount root. Presigned URLs in the web UI require an `s3://` mount.

### `media_search_index_limit`

Caps how many mount files media search (the `media_search` LLM tool and `GET /{project}/mount/search`) keeps a precomputed search record for, in-memory, per project. Default `10000`.

The index is all-or-nothing on purpose: search is served entirely from it and never falls back to per-file reads against the mount, so a project over the cap makes search fail loudly (HTTP 507 / a tool error naming this setting) rather than silently return partial results or start paying per-file S3 reads. Raise the limit and restart to recover.

### `verbose_llm`

When `true`, each LLM call logs its reasoning stream at INFO. Providers that expose no reasoning log nothing. Prompts and responses are not logged — use `lens explain` for the assembled prompt, and [`llm_trace`](#llm_trace) for token counts.

### `llm_trace`

What to record about each generation, written as an `[llm-trace …]: #` comment inside the operator's block. It is a markdown comment, so it is never sent to a model, and a retry discards it along with the attempt it measures.

| Value | Effect |
|-------|--------|
| `"stats"` *(default)* | Model, host, elapsed time, rounds, temperature, thinking mode, tool calls, and the provider's token usage including `cached_tokens`. |
| `"full"` | Adds the thinking stream. |
| `"off"` | No block. |

Nothing is written when the provider reports neither usage nor reasoning.

```
[llm-trace
  model: z-ai/glm-5.3-flash
  host: openrouter.ai
  elapsed_ms: 4210
  temperature: 0.9
  thinking: false
  usage:
    prompt_tokens: 18422
    completion_tokens: 640
    total_tokens: 19062
    cached_tokens: 16100
    cached_pct: 87.4
]: #
```

### `prompt_pack`

Name of a TOML file under `lens/prompts/` (e.g. `default` → `lens/prompts/default.toml`). Override operator system/instruction templates. Select with `lens prompt use-pack <name>` or set in TOML. `lens check` warns if the file is missing.

### `locale`

BCP-47 locale for project formatting defaults (default `en-US`).

---

## `[[llm]]`

At least one `[[llm]]` entry is required for AI operators (`write`, `edit`, `play`, `chat`, `design`, `compress`, etc.).

```toml
[[llm]]
base_url         = "https://api.openai.com/v1"
model            = "gpt-4o"
api_key_env      = "OPENAI_API_KEY"
temperature      = 0.8
first_token_timeout_seconds = 10
timeout_seconds  = 120
reasoning        = true
reasoning_effort = "medium"

[[llm]]
id               = "fast"
base_url         = "https://api.openai.com/v1"
model            = "gpt-4o-mini"
api_key_env      = "OPENAI_API_KEY"
```

### Fields

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| `base_url` | Yes | — | OpenAI-compatible API root (e.g. `https://api.openai.com/v1`, Ollama, proxies) |
| `model` | No | `""` | Model id sent in the request body when non-empty |
| `api_key_env` | No | — | Env var name for the API key; if set, variable must be present at runtime |
| `id` | No | — | Select with `--llm <id>`; first entry uses its `id` or `[default]` in listings |
| `temperature` | No | `0.8` | Sampling temperature |
| `first_token_timeout_seconds` | No | `10` | Wall-clock until HTTP headers + first SSE data line |
| `timeout_seconds` | No | `120` | Max idle between stream lines after the first line |
| `reasoning` | No | `false` | Enable provider “thinking” / reasoning mode for this entry |
| `reasoning_effort` | No | `"medium"` | When reasoning is on: `"low"`, `"medium"`, or `"high"` |
| `reasoning_floor` | No | `"none"` | Lowest effort this endpoint accepts: `"none"`, `"low"`, `"medium"`, `"high"`. **Row-only** |

Any OpenAI-compatible `/chat/completions` endpoint works; set `base_url` to match the provider.

### `reasoning_floor`

Some endpoints refuse a request with reasoning disabled — OpenRouter answers `HTTP 400 Reasoning is mandatory for this endpoint and cannot be disabled` for `z-ai/glm-5.3-flash`. `reasoning` on the row is only a *default*: `--reasoning none`, a pinned `params.reasoning`, an annotation or an `[operator.<name>]` override all win over it, so one flag is enough to make such a model error out.

`reasoning_floor` states the endpoint's constraint instead, and **clamps rather than overrides**: the effort actually sent is `max(requested, floor)`.

```toml
[[llm]]
id = "glm-flash"
base_url = "https://openrouter.ai/api/v1"
model = "z-ai/glm-5.3-flash"
api_key_env = "OPEN_ROUTER_API_KEY"
reasoning_floor = "low"
```

With `reasoning_floor = "low"`: `--reasoning none` sends low, no `--reasoning` at all sends low, `--reasoning high` still sends high. When the floor forces a change it is logged once at INFO with the entry id.

Like `extra_headers` / `extra_payload`, it is **not** overridable by `[operator.<name>]` or by invocation params — it describes what the endpoint will accept, not how much thinking a task wants. Prefer it to the `[llm.extra_payload] reasoning = { effort = … }` escape hatch, which is a hard pin (it silently flattens `--reasoning high` to the pinned effort).

### Extra HTTP headers and body (`[llm.extra_headers]`, `[llm.extra_payload]`)

Vendor-specific extensions are passed through without Lens interpreting them. Attach subtables to the active `[[llm]]` row:

```toml
[[llm]]
base_url = "https://api.example.com/v1"
model = "my-model"
api_key_env = "MY_API_KEY"

[llm.extra_headers]
HTTP-Referer = "https://example.com"
X-Custom = "my-app"

[llm.extra_payload]
routing = { sort = "throughput", allow_fallbacks = false }
```

| Subtable | Semantics |
|----------|-----------|
| `[llm.extra_headers]` | String → string; merged into request headers |
| `[llm.extra_payload]` | Top-level JSON body fields; TOML values used as-is; **strings** parsed as JSON, then YAML |

String payload example:

```toml
[llm.extra_payload]
routing = '''
sort: throughput
order: [vendor-a, vendor-b]
'''
```

**Merge order at request time:** Lens builds the standard payload (`messages`, `temperature`, `stream`, `reasoning`, tools, …), then `payload.update(extra_payload)` so extras can override Lens fields (e.g. `temperature`). Headers: `Accept` + `extra_headers`, then `Authorization` from `api_key_env` (**always wins** over any `Authorization` in `extra_headers`).

Shallow merge only — nested objects are replaced as a whole.

---

## `[operator.<name>]`

Override LLM behaviour per operator. All keys optional.

```toml
[operator.write]
llm              = "fast"
temperature      = 0.9
reasoning        = true
reasoning_effort = "high"
timeout_seconds  = 60
first_token_timeout_seconds = 20

[operator.play]
llm = "creative"
timeout_seconds = 300
```

Supported operator names include: `write`, `edit`, `section`, `collate`, `design`, `play`, `advance`, `chat`, `compress`, `session`, `remember` (any slug that invokes the LLM).

**LLM id precedence:** explicit `--llm` / API `llm_id` > pinned `params.llm_id` > `[operator.<name>].llm` > first `[[llm]]` entry.

**Other fields:** for the resolved `[[llm]]` entry, `[operator.<name>]` overrides `temperature`, timeouts, `reasoning`, and `reasoning_effort` (operator wins over the `[[llm]]` row).

`extra_headers` / `extra_payload` / [`reasoning_floor`](#reasoning_floor) are **not** overridable per operator (only on `[[llm]]`). The floor is applied after every override, and only ever raises the effort.

---

## `[[image]]`

Required for `lens media generate`. Also requires `[project].mount_point`. The **first** `[[image]]` block is the default unless `--model <id>` is passed.

### A2E example

```toml
[[image]]
api              = "a2e"
model            = "a2e"
api_key_env      = "A2E_TOKEN"
base_url         = "https://video.a2e.ai"
aspect_ratios    = ["1:1", "16:9", "9:16", "4:3", "3:4"]
sizes            = ["1k", "2k"]
max_prompt_chars = 2000
max_batch        = 8
timeout_seconds  = 300
```

### Fields

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| `api` | Yes | — | Backend id; supported: `a2e` |
| `model` | Yes | — | Provider model type (A2E: `a2e` or `seedream`) |
| `api_key_env` | Yes | — | Env var for API token |
| `aspect_ratios` | Yes | — | Non-empty list of allowed aspect ratios |
| `sizes` | Yes | — | Non-empty list of size categories |
| `id` | No | `[default]` | Select with `--model` |
| `base_url` | No | `https://video.a2e.ai` | A2E API base |
| `max_prompt_chars` | No | `2000` | Max resolved prompt length |
| `max_batch` | No | `8` | Max images per request |
| `timeout_seconds` | No | `300` | Polling / request timeout |

Unknown keys are stored in the descriptor `extra` map for forward compatibility.

### Generate workflow

```bash
lens media generate "a moonlit cliff, oil painting style" \
    --aspect 16:9 --size 1k --batch 4 --slug forest-scene
```

- Output: `<mount>/generated/<slug>/b_<n>.yaml` sidecar + `b_<n>_r_*.png`
- Reusing `--slug` appends batches (`b_2_…`, `b_3_…`)
- Prompts may include `@` KB mentions and `@var:` (see [CLI — prompt syntax](../lens/cli/README.md#prompt-syntax))

---

## `[[speech]]`

Required for `lens media tts`. Requires `[project].mount_point`. Cache path: `<mount>/tts-cache/<narrative>/…`.

Each block selects a **backend** (`api`) and, for LLM generation with TTS tags, a **grammar** id that must match the provider’s transcript-tag format.

### xAI example

```toml
[[speech]]
api              = "xai"
api_key_env      = "XAI_API_KEY"
grammar          = "xai"
default_voice    = "rex"
base_url         = "https://api.x.ai/v1"
max_text_chars   = 15000
timeout_seconds  = 120
```

### OpenRouter example

Uses the OpenAI-compatible speech endpoint ([OpenRouter TTS](https://openrouter.ai/docs/guides/overview/multimodal/tts)).

```toml
[[speech]]
id               = "or-tts"
api              = "openrouter"
api_key_env      = "OPENROUTER_API_KEY"
model            = "openai/gpt-4o-mini-tts-2025-12-15"
grammar          = "gemini"
default_voice    = "alloy"
base_url         = "https://openrouter.ai/api/v1"
response_format  = "mp3"
max_text_chars   = 15000
timeout_seconds  = 120
```

### Fields

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| `api` | Yes | — | `xai` or `openrouter` |
| `api_key_env` | Yes | — | Env var for API key |
| `id` | No | `[default]` | Select with `lens media tts --model` |
| `grammar` | No* | `api`, if that names a registered grammar | TTS tag grammar: `xai` or `gemini` (required for `speech_markup` modality; invalid ids fail at load) |
| `refine_llm_id` | No | — | LLM id for `workflow_refine:speech_markup`; defaults to operator LLM when unset |
| `default_voice` | No | — | Voice when `--voice` omitted (xAI fallback: `eve`) |
| `base_url` | No | provider default | API root |
| `model` | Yes for `openrouter` | `""` | TTS model id (OpenRouter) |
| `max_text_chars` | No | `15000` | Text length cap |
| `timeout_seconds` | No | `120` | Request timeout |
| `response_format` | No | `mp3` | OpenRouter: `mp3` or `pcm` |
| `speed` | No | — | OpenRouter playback speed when supported |

\*`grammar` defaults to `api` when `api` itself names a registered grammar (e.g. `api = "xai"` needs no separate `grammar =`). Backends whose `api` doesn't double as a grammar id — `openrouter`, whatever model it fronts — still need `grammar` set explicitly. Either way, `speech_markup` itself stays opt-in via `modalities.speech_markup` on the node front matter; a resolvable grammar alone doesn't turn markup on.

### Speech markup modality (generation)

Opt in on a node (or ancestor) so inline operators add TTS control tags during `write` / `play` / `chat`:

```yaml
---
modalities:
  speech_markup: true
---
```

- Uses the **default** (first) `[[speech]]` block’s `grammar` for generation and refine. The grammar must match that block’s engine (e.g. `grammar = "gemini"` with an OpenRouter/Gemini TTS model). `lens media tts --model` selects which block is used for **playback** only; markup always follows the default block’s `grammar` today.
- Prompt text is in the project/pack (`speech.markup.generate`, `speech.markup.refine`, `speech.grammar.<id>.rules`) — not KB pins. Grammars registered in Python may optionally override the three markup template keys (`generate_prompt_key`, `refine_prompt_key`, `refine_system_prompt_key`); bundled `xai` and `gemini` use the defaults above.
- `speech_markup` is two asks, selectable separately via `modalities.speech_markup.mode`:

  ```yaml
  modalities:
    speech_markup:
      mode: generate   # add TTS tags while writing (no refine pass)
      # mode: refine   # post-generation cleanup pass only (no inline tags)
      # mode: both     # default: inline tags + cleanup pass
  ```

  `both` (or a bare `speech_markup: true`) is the default and matches legacy behavior. `generate` drops the `workflow_refine:speech_markup` step entirely — use it when the main model tags reliably and you want to skip the extra LLM round-trip. `refine` runs only the cleanup pass, e.g. over dialogue already written without tags.
- Independent from **`attributed_dialogue`** (blockquote formatting); both can be active.
- After generate, **`workflow_refine:speech_markup`** runs a separate minimal LLM call (refine prompt only — no KB or passage crawl) on eligible dialogue lines; speech markup uses JSON input/output. Each modality that wants a refine pass gets its own step under this `workflow_refine:<modality_id>` id and can be skipped on its own.
- The refine pass uses the `[[speech]]` block's **`refine_llm_id`** when set; otherwise it falls back to the operator's LLM (the default `[[llm]]` entry or `[operator.<name>] llm`). Because the refine call re-emits every dialogue line as JSON, its output scales with passage size — point `refine_llm_id` at a fast `[[llm]]` entry with `reasoning = false` (and no `[operator.<name>]` temperature/reasoning overrides) so the pass stays cheap; a fixed `max_tokens` cap is not sized to the passage and is the wrong tool here.

### TTS playback

```bash
lens media tts /@cursor --voice eve --language en
lens media tts /chapter-1@42
lens media tts my-story/act-2@16:80
```

- Node address + optional `@N` or `@N:M` line slice (same rules as other commands)
- `--silent` — skip `ffplay` playback
- xAI voices: `eve`, `ara`, `rex`, `sal`, `leo`; OpenRouter voices depend on the chosen `model`

---

## `[modality.media_attach]`

Picks images to attach to the narrative from what was just written — a small library of media tagged with **facets** (a `facets:` key in the sidecar), narrowed by a per-node **anchor** media search, with an undecided facet (pose, expression, …) resolved by a separate, small, fast classify LLM. See [design.md](design.md#modalities-cross-cutting-contracts-applied-consistently) for the modality contract and the full selection loop in issue #51.

Requires `[project].mount_point`. Configure the classify LLM as its own `[[llm]]` block, then point this section at its `id`:

```toml
[[llm]]
id          = "tiny"
base_url    = "https://api.example.com/v1"
api_key_env = "TINY_API_KEY"
model       = "qwen3-1.7b"
temperature = 0.2

[modality.media_attach]
llm           = "tiny"  # [[llm]] id for the classify pass; falls back to the operator LLM when unset
context_beats = 2       # preceding beats of prose sent as context to the classify pass
```

### Fields

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| `llm` | No | operator LLM | `[[llm]]` id used for `workflow_refine:media_attach` |
| `context_beats` | No | `2` | Preceding prose paragraphs sent to the classify pass for grounding |

### Enabling and anchoring (front matter)

Every modality's front matter lives under `modalities.<id>`, as an object: `enabled` (defaults to `true` — the object being present at all is enough to opt in) plus whatever config keys that modality defines. `media_attach` defines one: `anchor`, a media search string (`word!` required, `key:value` metadata match, `"quoted phrase"`; see `lens/core/media/search.py`) that narrows the library to a subject. Set it on a node (or ancestor — configs merge key-by-key root → cursor):

```yaml
---
modalities:
  media_attach:
    anchor: "image! foreground! amy! home! pajamas!"
---
```

A bare `modalities.<id>: true` / `false` is still shorthand for `{enabled: true/false}` on modalities (most of them) that take no other config.

- Whatever you write, the anchor always also filters by `facets!` — media with no `facets` sidecar metadata never matches, since there'd be nothing to decide between. No need to add it yourself.
- The anchor is mutable mid-session: rewrite it on the cursor node (e.g. `pajamas!` → `work!` after a costume change) and the new baseline applies to future beats only — earlier attachments are untouched, since resolution walks root → cursor and the deepest node wins per config key.
- Any sidecar facet with more than one distinct value across the anchor's matches (e.g. `pose`, `expression`) is undecided and offered to the classify LLM as a closed label set; a facet with only one value across the matches is already pinned by the anchor and needs no decision. If the anchor pins a single image outright, or several images that all agree on every facet, no classify call is made and no attach happens — treat that as a manual attach.
- The classify pass sees the current selection and is asked to match or beat it, which gives hysteresis (less flicker) between beats. When the pick comes back identical to the current selection, nothing is re-attached — re-emitting the same image and facets annotation would just be noise with no visual change.
- The winning image's chosen facet values are recorded immediately above its embed as a `[facets: emotion=happy pose=standing]: #` annotation — a markdown comment stripped from LLM context (unlike an HTML comment), so it never reaches the main model and cannot be mistaken for an operator tag or move the cursor.
- A `composite: foreground` winner reuses the most recent composite's background (`lens.core.commands.attach.build_layered_embed`); a plain image is attached on its own. Swapping backgrounds is a manual attach for now.
- If refine cannot select or attach safely (unparseable output, out-of-vocabulary values, a foreground winner with no prior background), Lens keeps the pre-refine text and surfaces a warning rather than failing the invocation — same failure discipline as `speech_markup`.
- Gate reasons (no mount, no anchor, anchor matches nothing, matches but nothing differs, …) surface via `lens stats`.

---

## `[compress]`

Controls **automatic compression** after successful `write`, `play`, or `chat` (CLI or HTTP). Lens measures **visible** UTF-8 bytes on the cursor node (markdown comment annotations stripped). When thresholds fire, an optional LLM `compress` pass may collate prose into a child section.

```toml
[compress]
auto_compress = true
sm   = 15000
m    = 40000
l    = 80000
xl   = 150000
unit = "bytes"
```

| Field | Default | Description |
|-------|---------|-------------|
| `auto_compress` | `true` | Enable auto-compress after inline ops |
| `sm` | `15000` | Min growth delta (~3k tokens) to trigger between compressions |
| `m` | `40000` | Below this size, never auto-trigger |
| `l` | `80000` | TOML key `l` — medium aggressiveness band upper bound |
| `xl` | `150000` | Above this, high aggressiveness (must act) |
| `unit` | `"bytes"` | Only `"bytes"` is valid today |

Per-node override in front matter (see [Narrative front matter](#narrative-front-matter)). `compress.last_size` is written by Lens after a successful collate — do not edit manually.

Manual: `lens compress` / `lens collate` / structure-compress in the UI. See [Design — compression](design.md) for workflow and rollback behaviour.

---

## `[params]`

Default **operator invocation** parameters when CLI/API omit them. Structure:

```toml
[params]
[params.global]
llm_id = "fast"
reasoning = true

[params.chat]
voice_kb_id = "npc.bob"
player_kb_id = "pc.amy"
narrate = true
wait = false
```

| Scope | Applies when |
|-------|----------------|
| `params.global` | Every operator |
| `params.<slug>` | Only that operator (`chat`, `write`, `play`, …) |

Use **canonical** keys (same as annotations / `extra_params`): `llm_id`, `reasoning`, `voice_kb_id`, `player_kb_id`, `narrate`, `wait`, `as_pc`, `pass`, etc.

**Legacy chat keys:** `as_kb_id` / `with_kb_id` (the chat voice / player before #198) are still read with that meaning, in `lens.toml`, front matter and `[chat:…]` annotations. They are renamed per source *before* inheritance, so a descendant's `player_kb_id` overrides an ancestor's `with_kb_id` (and the reverse). Within one source the canonical key wins. Existing files are not migrated. New writes use the canonical keys: `lens pin param` writes the canonical key and drops the legacy spelling from that node, and a chat `--retry` that regenerates a legacy block rewrites that block's tag.

**Inheritance:** `lens.toml` `[params]` first, then each narrative ancestor **root → cursor**; deeper nodes win. **Invocation always wins** over pins (CLI flags, API body, `extra_params`).

**Chat sessions:** if the cursor is inside an open chat session and the caller does not pass `voice_kb_id` / `player_kb_id`, pinned character ids are ignored so the session annotation defines speakers.

Edit via `lens pin param` / `lens pin var` (see CLI reference).

---

## `[dataset]`

Optional top-level section for dataset-scoped project flags:

```toml
[dataset]
verbose_llm = true
```

Currently used with the same effect as `[project].verbose_llm` for LLM logging (either can enable reasoning logging).

### `[[dataset.modules]]` (dataset `lens.toml` only)

Declared in a **dataset's own** `lens.toml`, not in a project's. Each entry registers a KB object as a **model-requestable module**: the model may pull it into scope mid-generation with the `load_module` tool when the scene turns into something the module covers.

```toml
[dataset]

[[dataset.modules]]
id = "rules.combat"
operators = ["play"]
```

| Field | Required | Meaning |
|-------|----------|---------|
| `id` | Yes | Canonical KB id (any type — `rules.*` is a convention, not a rule) |
| `operators` | Yes | Operators allowed to request it, e.g. `["play"]`. Only operators that accept module requests (`write`, `play` today) can be targeted; any other name is inert and logs a warning at load |

**The description is not configured here.** What the module covers and when it is needed — the only part the model decides on — is the KB object's own **first three lines** (see [first three lines](#first-three-lines)). A `description` key in the manifest is ignored with a warning: a second copy of that text, in another file, maintained by hand, drifts — and the drifting copy is the one the model reads. Write the trigger at the top of the rules file instead, where whoever edits the rules will see it.

Both the id and those three lines appear in the tool schema and at the tail of that operator's task. A module is offered only while it is **not already in scope** (front-matter pin, `--module`, `include`, `mention`, or `+` link expansion), so once loaded it disappears from the menu; when nothing is left to offer, no tool is added at all. Loading one writes an `[include: <id>]: #` annotation into the node, which is what keeps it in scope for the rest of that node — see [design.md](design.md) and [rpg-design.md](rpg-design.md).

Projects cannot add to or shadow these declarations: they are part of the mechanics you opt into by listing the dataset. Entries missing `id` or `operators` are skipped with a warning, as is an `id` that resolves to no KB object — or to one whose first three lines say nothing, since the model would be picking from a bare id.

---

## `[config-<name>]` (dataset configuration)

A project may override configuration values exposed by a loaded dataset.  Each dataset defines its own set of keys and defaults in Python; the project can selectively override them under a `[config-<name>]` section where `<name>` matches the dataset name in `[project] datasets`.

```toml
[project]
datasets = ["rpg"]

[config-rpg]
# keys depend on the dataset — see that dataset's README
```

Keys not listed in the dataset's defaults are silently ignored.  See individual dataset READMEs (e.g. [`datasets/rpg/README.md`](../datasets/rpg/README.md)) for available keys.

---

## `[release]` / `[[dataset_repo]]` / `[[dependent_project]]`

Controls the **cloud release system**: Lens version tracking, external dataset
repos cloned onto the server volume, and parent-hash-based CI deployment gate.

> **Two toolchains.** Projects without `[release] enabled` stay on the desktop
> path and use `lens deploy` (`init`, `add`, `remove`, `push`) for Fly app
> configuration and redeploys. When any project enables `[release]`, the
> deployment becomes release-managed — the CLI switches over to `lens release`
> (`init`, `add`, `remove`, `push`) and the web UI API writes to the leader's
> `lens.toml` plus `[[dependent_project]]`. `lens deploy` (all commands except
> `init`) refuse to run in that mode and explain the switch.

> **Two deployment systems.**  ``lens deploy push`` builds & deploys the Docker
> image from your **desktop** to Fly.io directly (secrets from your local
> shell).  ``lens release`` (this section) enables a **CI-triggered** path
> where a GitHub Actions / GitLab CI pipeline runs ``release.sh`` to deploy.
> ``lens release check``/``apply`` emit the CI contract; ``lens deploy init``
> is still needed for first-time Fly app/volume creation.  See
> ``deploy/README.md`` for the full distinction.

The release system is **disabled** when `[release]` is absent from `lens.toml` —
all release CLI commands and server routes return a clear "not enabled" message.
Add the section to opt in.

```toml
[release]
enabled               = true
lens_repo_url         = "https://github.com/danielepagano/lens.git"
requested_version     = ""
requested_from_commit = ""
app_leader            = false
```

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| `enabled` | No | `false` | Enable the release system for this project |
| `lens_repo_url` | Yes when enabled | `""` | SSH or HTTPS git URL of the Lens fork to track for version updates |
| `requested_version` | No | `""` | Explicit version to target (e.g. `"2.1.0"`); set by the UI's **Update** button and cleared via `POST /release/clear` or `lens release clear` |
| `requested_from_commit` | No | `""` | Full commit hash that was `HEAD` when `requested_version` was requested; CI deploys only the next commit whose parent is this hash |
| `app_leader` | No | `false` | Designate this project as the release leader in a multi-project Fly deployment |

### `app_leader` (multi-project deployments)

When a single Fly app serves **multiple** project repos, exactly one project
must be designated the release leader by setting `[release] app_leader =
true`. That project's `lens.toml` becomes the single source of truth for the
Lens version of the whole Fly app — its CI pipeline runs
`deploy/ci/release_secrets.py check-release`/`apply`, and every served
project's UI reads/writes the leader's state transparently. Setting `app_leader = true` also moves where `lens
deploy init` writes `fly.toml` — see [Multi-project
deployments](../deploy/README.md#multi-project-deployments) in
`deploy/README.md` for both supported directory layouts and how deploy/dev
commands locate them.

- **Single-project apps** trivially have one leader; `app_leader` is ignored.
- No automatic election or failover — if the leader project is ever removed
  from the deployment, an operator must re-flag a new leader by hand.
- A non-leader project **must not** enable `[release]` at all (validated by
  `lens deploy init`/`add`/`push`).

### `[[dependent_project]]`

Sibling projects served by the same Fly app in a multi-project deployment. The
release leader declares them here — CI discovers the full topology at deploy
time rather than assuming sibling directories on disk.

```toml
[[dependent_project]]
name    = "campaign-b"
git_url = "git@gitlab.com:org/campaign-b.git"
ref     = "main"
```

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| `name` | Yes | — | Project slug; used for secret naming (`GIT_REPO_DEPLOY_KEY_<NAME>`) and `LENS_PROJECT_SLUGS` |
| `git_url` | Yes | — | SSH or HTTPS git URL of the sibling project repository |
| `ref` | No | `"main"` | Git ref to clone at boot |

Only the release leader declares `[[dependent_project]]` entries — siblings
contain their own `lens.toml` with their own datasets and API keys but do not
duplicate `[release]` or `[[dependent_project]]`.

> **An entry here does not add a project.** The container derives the projects
> it serves from the `PROJECT_REPO_URL_<SLUG>` Fly secrets, which are written
> only by `lens release add` (alongside `LENS_PROJECT_SLUGS` in `fly.toml`).
> Adding the entry by hand registers the project with CI but deploys nothing —
> so `lens deploy init`/`add`/`push` reject a `[[dependent_project]]` whose
> `name` is not a deployed slug. Use `lens release add <slug> --deploy-key
> <path>`, where `<slug>` matches the project's directory name.

> **Deploy keys:** each project (leader + dependents) needs a
> `GIT_REPO_DEPLOY_KEY_<SLUG>` CI env var (where `<SLUG>` is the project name
> uppercased with hyphens→underscores) if the repo is private. CI pushes these
> to Fly via `release_secrets.py sync` during deploy. See
> [deploy/README.md](../deploy/README.md) for the full secrets table.

### `[[dataset_repo]]`

External dataset repos that are cloned onto the server volume (Fly) for
runtime use, not baked into the Docker image.  Each entry is fetched and
fast-forwarded independently during refresh.

```toml
[[dataset_repo]]
name    = "lens-dnd"
git_url = "git@gitlab.com:org/lens-dnd.git"
ref     = "main"

[[dataset_repo]]
name    = "custom-rules"
git_url = "https://github.com/org/custom-rules.git"
```

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| `name` | Yes | — | Matches an entry in `[project].datasets`; `lens check` warns if it does not |
| `git_url` | Yes | — | SSH or HTTPS git URL of the dataset repository |
| `ref` | No | `"main"` | Git ref (branch, tag, or commit) to track |

> **Deploy keys for private repos:** set the Fly secret `DATASET_REPO_DEPLOY_KEY_<NAME>`
> (where `<NAME>` is the repo name uppercased with hyphens→underscores; e.g.
> `lens-my-dataset` → `DATASET_REPO_DEPLOY_KEY_LENS_MY_DATASET`) if the
> dataset repo is private and needs SSH authentication. In the **desktop deploy**
> flow (`lens deploy push`), private datasets are bundled into the Docker image,
> so the deploy key is optional — it's only needed for runtime updates via
> `/refresh`. A **CI deploy** has no local checkout to copy from, making the
> deploy key **required** for any private `[[dataset_repo]]`. See
> [deploy/README.md](../deploy/README.md) for secret management.

`lens check` validates each repo's `git_url` format and warns when `name`
does not match any entry in `[project] datasets`.

---

## Narrative front matter

YAML at the top of node files (`---` … `---`). Not in `lens.toml` but central to behaviour.

### Knowledge pins

| Key | Purpose |
|-----|---------|
| `kb_pin` | KB ids included in crawl context (ancestor chain, root → cursor) |
| `kb_unpin` | Cancel an ancestor pin for this subtree |

Manage with `lens pin kb add|remove|block|unblock`. The `+` suffix on an id expands linked objects (shared dot-tags).

**Facet expansion (`-`).** Prep-side operators — currently `design` and `advance` — also pull the same-type **facets** of every root pin: a pinned `front.problem` brings `front.problem-prep`, `lore.world` brings `lore.world-plots`. This is implicit and never written as a suffix, and every other operator (`play` included) ignores it, which is what keeps prep material out of play space. It applies to **root pins only** — ancestor `kb_pin`, runtime `--pin`, `--module` (each an id someone named outright) — and never to ids reached through `+`, tags, mentions, or includes, so a linked `stat.guard` never drags in the unrelated `stat.guard-captain`. The root need not exist for its facets to resolve. `lens explain` reports these with a `facet` provenance; `lens kb get -f` applies the same rule at the command line. Rationale: [rpg-design.md](rpg-design.md#the-play-surface-and-the-prep-surface).

### First three lines

An object's **first three lines** are read as its self-description — by convention its name or title and what it is for. Most KB content already opens this way (a stat block names the creature, a rules file names the ruleset), so nothing needs converting.

Two mechanisms read exactly those lines:

- Every listing surface prints them under each match — `lens kb with-tag` and the `kb_with_tag` tool, `lens kb list`, and `lens kb search --headline` — so a search over dozens of candidates says what each one *is* without expanding any of them.
- [`[[dataset.modules]]`](#datasetmodules-dataset-lenstoml) uses them as the module's catalog entry — the text the model decides on when choosing whether to pull a ruleset into scope. **Only registered modules need to be written for this**; nothing else changes behaviour based on its opening lines.

Lens annotation blocks (`[ … ]: #`) are skipped before counting, so a template declaring default tags still gets its three lines. A line that is entirely one HTML comment is unwrapped, so a type template's `<!-- … -->` usage note reads as its description.

Nothing enforces this, and an object that opens some other way is only harder to skim in a search — except for a registered module, where empty opening lines mean the module is not offered at all.

### Reserved KB tags

An object's **type is a searchable tag**: `lens kb with-tag design` returns every `design.*` object, `with-tag rules` every `rules.*` one, with no tagging required and nothing to keep in sync. This is how `design` discovers which modules and rulesets a project has. Types also appear in `lens kb list-tags`, and work as `--tag` / `--type` filters on `lens kb search` and `lens kb list`. Explicit tags still work normally and combine with a type in the usual way (`with-tag rules combat-ready` ANDs them).

Two further tags change how an object renders rather than what it means. Both are engine-level and work regardless of which dataset the object comes from or how it entered scope.

| Tag | Effect |
|-----|--------|
| `inline` | An `@type.key` mention is replaced by the object's body in place, instead of contributing a reference block |
| `state` | The object renders at the **tail** of the prompt — after the last transcript turn, immediately before `[TASK]` — instead of inside `[RELEVANT KNOWLEDGE]` |

Tag an object you intend to **update as the session runs** with `state`: an initiative tracker, a live mood, a per-beat scratchpad. A mutable object in the cacheable prefix invalidates the whole prompt on every change; at the tail it costs only its own tokens per beat, and it sits next to the task it informs. See [design.md](design.md#live-state-mutable-objects-render-at-the-tail).

```bash
lens kb tag tracker.combat --add state
```

The divert is a render decision only — the object is still pinned, still deduped against other scopes, and `lens explain` still reports it (in the `live_state` block, marked volatile). Tagging an object that never changes just makes it uncacheable for no benefit.

### Reserved KB types

Four **names** change behaviour on their own — no tag, no config entry, nothing
to register. They are engine-level: they work in every Lens project whatever
datasets are active, they are matched by name and nothing else, and getting one
wrong fails *silently* — the object is simply never delivered.

| Name | Read by | Effect |
|------|---------|--------|
| `rules.<type>` | every crawl-based operator | Added to the crawl whenever any `<type>.*` object is in scope |
| `<type>._template` | object creation, `design`, session modules, remember | The shape of an object of that type; may declare default tags |
| `remember.<key>` | the remember pass at summarize boundaries | Instructions for updating objects tagged `remember.<key>` |
| `design.<key>` | `design --module <key>` | A Session Zero module, discovered by type-as-tag |

**`rules.<type>` — the type companion.** `<type>._template` says how to
*create* an object of a type; `rules.<type>` says how to *use* one. Ship
`knowledge/rules/<type>.md` and it activates: whenever any `<type>.*` object
reaches the prompt — as a pin, through a `+` expansion, as a session module, or
as an `@` mention / `include` mid-node — the companion is added alongside it.
`rules.*` objects never pull companions of their own, so nothing recurses, and
an object already in scope by another route is not added twice.

This is where per-type usage guidance belongs instead of being repeated in
every object of that type. It is also a **budget** decision: the booklet is
paid on every beat where one of its objects is in scope, so it is the expensive
place to add a paragraph. `lens explain` reports these rows with a
`rules_companion` provenance, and `lens kb refs <id>` names the route in both
directions.

One special case sits next to it rather than inside it: a session module
resolves `rules.<key>` off the module's **key**, not its type, so
`design --module stat` brings `rules.stat` (the booklet for the objects it is
about to author) rather than `rules.design`. Both paths dedupe against each
other.

**`<type>._template` — the shape of the type.** `_template` is a reserved key
in every type's namespace, never an object in its own right: it is excluded
from listings, from facet expansion, and from `+` results. It is read when an
object is created from a template (`lens kb add <id> -t`, the KB UI checkbox,
any `store_object(use_template=True)`), when a session module resolves
`<key>._template` alongside the module, when `design`'s `kb_get` fetches a
`design.<key>` module, and when the remember pass looks for format hints. Its
own front matter can declare default tags — see [Template default
tags](#template-default-tags) below.

**`remember.<key>` — memory instructions.** A `remember.<key>` **tag** on a
pinned object marks that object as a *target* of the remember pass at
summarize boundaries; the tag's own id names a KB object holding the
*instructions*, and `<key>._template` supplies format hints. Neither has to be
pinned — the pass fetches what it needs. Nothing is a target without the tag, and
a tag whose `remember.<key>` object does not exist degrades to using the key
itself as a loose guideline rather than failing.

**`design.<key>` — Session Zero modules.** The core `design` operator's
`--module <key>` resolves `design.<key>`; the model discovers what exists by
type-as-tag (`kb_with_tag design`), not from a hand-maintained list, so a new
`design.*` object is discoverable the moment it exists. Fetching one also
returns `<key>._template`, because a module and the template for the type it
produces are two halves of one instruction. Session operators from a dataset
may reserve a namespace of their own the same way — the RPG `play` operator's
`--module` resolves `rules.<key>` — but only `design.` ships with the engine.

**The other half is tags.** `state` and `inline` are the reserved *tags*; see
[Reserved KB tags](#reserved-kb-tags) above. Between them, that is everything
Lens itself treats specially. Every other convention you will meet belongs to a
dataset and is opt-in with it: `rules.system` and `rules.rpg` are auto-pinned by
`play` because the `rpg` dataset says so, and `meta.*`, `pc.*`, `front.*`,
`companion.*` and the rest are ordinary types reached by ordinary pins — the
engine has no idea what they mean.

### Template default tags

A type's `_template.md` can declare a default tag set in its own front matter, alongside `kb-details` if present:

```
[
    kb-details: true
    tags: state
]: #
```

Whenever an object is created from the template — `lens kb add <id> -t`, the KB UI's "use template" checkbox, or any code path that calls `store_object(..., use_template=True)` — the declared tags are applied to the new object via the normal tag index (`knowledge/tags.toml`).

- **Default, not enforcement.** Tags are applied once, at creation. Removing one afterward is not re-asserted, and the template does not update existing objects.
- The `tags:` key is consumed by creation and stripped from the new object's own body — it never appears in the created file, so it doesn't sit next to `knowledge/tags.toml` as a second source of truth.
- Existing objects are untouched; changing a template's `tags:` declaration is not backfilled.
- Objects created by an LLM via `design`'s `kb` fences (see [Prompt packs](#prompt-packs)) are **not** covered by this mechanism — the fence extractor only applies the `tags:` list present in the fence itself. The `design` system prompt instructs the model to copy a template's declared tags into its own block when creating a new id of that type.

### `vars`

String substitution in prompts (`@var:key`). **Node front matter only** — not in `lens.toml`.

```yaml
vars:
  mood: tense
  season: winter
```

Inherited root → cursor; deeper overrides.

### `params`

Same structure as `[params]` in TOML (`global` + per-operator slugs). Merged with `lens.toml` and ancestors.

### `compress`

```yaml
compress:
  auto_compress: false
```

Overrides project `[compress].auto_compress` for this node. `compress.last_size` is system-managed.

---

## Prompt packs

Bundled under `lens/prompts/*.toml`. Each file has a `[prompts]` table of template strings (keys like `write.system`, `play.instruction_continue`). Variables use `{name}` placeholders.

Set `[project].prompt_pack` or run `lens prompt use-pack <name>`. Operators resolve templates through `PromptStore` with dataset and pack overrides.

---

## Dataset bundles

Declared in `[project].datasets`. Full guide (authoring, sibling layout, `lens.local.toml`, CLI from a dataset folder): **[datasets/README.md](../datasets/README.md)**.

| Name | In this repo? | Purpose |
|------|----------------|---------|
| `rpg` | Yes (`datasets/rpg/`) | `play`, `advance`, rules, templates — [rpg/README.md](../datasets/rpg/README.md) |
| `companion` | Yes (`datasets/companion/`) | Companion chat, memory — [companion/README.md](../datasets/companion/README.md) |
| `testing` | Yes (tests only) | Minimal fixtures |
| *your name* | No — your repo | private sibling folder or `[dataset_paths]`; not distributed with Lens |

Project KB edits to a dataset object create a local copy. Import bulk markdown with `lens kb extract` where supported.

---

## Environment variables

### LLM / image / speech

| Variable | When |
|----------|------|
| Names in `api_key_env` | Required at runtime when the field is set on `[[llm]]`, `[[image]]`, or `[[speech]]` |

### S3 mount (`mount_point = "s3://…"`)

| Variable | Purpose |
|----------|---------|
| `AWS_ACCESS_KEY_ID` | Credentials |
| `AWS_SECRET_ACCESS_KEY` | Credentials |
| `AWS_ENDPOINT_URL` | S3-compatible endpoint (R2, MinIO, …) |
| `AWS_DEFAULT_REGION` | Region |

### Development / testing

| Variable | Purpose |
|----------|------|
| `LENS_DEV_SERVER_URL` | E2E / tests: target a running dev server instead of starting uvicorn |

### Deployment

Hosting (Fly.io, secrets, Caddy): see **[deploy/README.md](../deploy/README.md)** only. `lens deploy init` / `lens deploy push` read `api_key_env` values from your shell into Fly secrets when you deploy.

| Variable | Purpose |
|----------|---------|
| `LENS_CLOUD_DEPLOYED` | Set to `1` on Fly by `lens deploy init`; runtime requires `s3://` when `mount_point` is configured (local paths are rejected) |
| `LENS_PROJECT_DIR` | Clone root on the server volume |
| `LENS_PROJECT_SLUGS` | Comma-separated slugs for multi-project apps |
| `LENS_PORT` | API port behind Caddy |

---

## Validation: `lens check`

```bash
lens check
lens check --skip-network
```

| Check | Level |
|-------|-------|
| `lens.toml` exists | error |
| Each `[[llm]]` has `base_url` | error |
| LLM endpoint TCP reachable | error (skipped with `--skip-network`) |
| `api_key_env` set in environment | error when configured |
| `mount_point` local path exists | error |
| `mount_point` s3:// + AWS env vars | error / ok |
| `prompt_pack` file exists | warn if missing |
| Each `datasets` name has bundled dir | warn if missing |
| Active `narrative` folder exists | warn if missing |
| `[release]` configuration | ok / error | if present: `lens_repo_url` format, `[[dependent_project]]` entries |
| `[[dataset_repo]]` entries | error / warn | if present: valid `git_url`, `name` matches `[project] datasets` |
| `[[dependent_project]]` entries | error / warn | if present: valid `git_url`, duplicate name check |

Image and speech backends are not fully probed here; missing keys surface when you run `lens media`.

---

## Precedence reference

### LLM selection

1. CLI `--llm` / API `llm_id`
2. Pinned `params.*.llm_id` (merged params)
3. `[operator.<name>].llm`
4. First `[[llm]]` entry

### LLM tunables (temperature, timeouts, reasoning)

For the **resolved** `[[llm]]` row: `[operator.<name>]` > `[[llm]]` entry > built-in defaults.

Reasoning effort has one extra step after that: `[[llm]].reasoning_floor` clamps the result upward (`max(requested, floor)`). It is row-only and cannot be lowered by an operator override or an invocation param.

### HTTP extras

`[[llm]].extra_headers` / `extra_payload` only (no operator override). Payload extras applied after Lens fields; `Authorization` always from `api_key_env` last.

### Operator params (`params`)

1. Invocation (CLI/API/`extra_params`)
2. Merged pins: `lens.toml` → ancestors root→cursor (deeper wins); per-slug overrides `global`

### Knowledge crawl

Ancestor `kb_pin` / `kb_unpin` root→cursor; runtime `--pin` / `--unpin` and `@type.key` mentions add to the crawl for that call. On `design` and `advance`, each root pin also brings its `-` facets.

---

## Related documentation

- [CLI reference](../lens/cli/README.md) — commands and flags
- [Web UI & API](../lens/server/README.md) — HTTP routes and frontend
- [Deployment](../deploy/README.md) — hosting the UI/API
- [Testing](testing.md) — fake LLM, e2e, bench
