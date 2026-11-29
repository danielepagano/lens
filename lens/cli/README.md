# CLI reference

Full reference for Lens commands, the knowledge store, pins, sections, and AI operators. Project configuration (`lens.toml`, backends, mounts): **[docs/configuration.md](../../docs/configuration.md)**.

## Usage

1. Create a git repo for your project and `cd` into it.
2. Initialize the Lens project (creates `lens.toml`, `knowledge/`, `narrative/`, etc.):

   ```bash
   lens init
   ```

3. Select a narrative (creates the folder and root `_node.md` if needed):

   ```bash
   lens use my-campaign
   ```

4. Run lens commands:

   ```bash
   lens skill      # what an agent needs to know about this project, generated now
   lens stats      # count objects and list narratives (-v for transaction diffs)
   lens explain    # what is in the prompt at the cursor: size and provenance per component
   lens spine      # the story so far: the narrative from the root down to the cursor
   lens check      # verify lens.toml, API keys, mount, and paths (--skip-network optional)
   lens kb         # knowledge store (see lens kb --help)
   lens section    # start or end a section at cursor
   lens collate    # crete a section after the fact from completed prose
   lens compress   # AI: collate a range at the cursor from a natural-language prompt
   lens pin        # kb / var / param at nodes (see lens pin --help)
   lens write      # AI: generate narrative text at the cursor
   lens edit       # AI or manual: rewrite/replace a selected line range in narrative
   lens chat       # AI: in-character speech (--voice / optional --player session)
   lens rewind     # move the cursor back to a node or line, deleting what comes after
   lens rollback   # discard or compensate a pending operator transaction
   lens commit     # stage all changes (git add -A)
   lens checkpoint # stage, commit, and push; optional message and --no-push
   lens refresh    # fetch and fast-forward from remote; --reset to match remote exactly
   lens media      # attach files or generate images (`lens media --help`)
   ```

Dataset-gated commands (from dataset extensions, e.g. `lens dnd` when `lens-dnd` is listed) and operators (`play`, `advance` when `rpg` is listed) appear only when the dataset is in `[project] datasets` and resolves. `lens --help` groups everything into panels — **Project**, **Operators**, **Knowledge**, **Media**, **Dataset commands**, **Serving & deploy** — in that reading order; a command module opts into one with a module-level `help_panel` string, and `LensGroup` in `lens/cli/main.py` fixes the order the panels print in (Rich would otherwise order them by registration accident). See [RPG](../rpg/README.md) and [datasets/README.md](../../datasets/README.md#dataset-extensions-optional-python).

## Project commands

### `lens init`

Initialize a Lens project in the current git repo. Creates `lens.toml` (with a comment pointing to `lens use`), `knowledge/`, `narrative/`, and `.claude/skills/lens/SKILL.md` (see [`lens skill`](#agent-onboarding-lens-skill)). Does not set the active narrative or add LLM configuration. Requires an existing git repository.

- `--no-skill` — Skip the agent skill pointer.

### `lens use <slug>`

Select the active narrative in `lens.toml`. *slug* must be alphanumeric with optional underscores and hyphens. Creates the narrative folder and root `_node.md` if they do not exist.

For the **companion** dataset, bootstrap a companion chat narrative (KB stubs from templates, pins, chat params):

```bash
lens use my-chat --companion companion.mara --human human.adam
```

Requires `datasets = ["companion"]` in `lens.toml`. See [datasets/companion/README.md](../../datasets/companion/README.md).

### `lens check`

Validate configuration and environment for the current project: each `[[llm]]` entry’s `base_url` is probed over TCP (unless `--skip-network`), `api_key_env` variables are present when set, optional `mount_point` is checked (local directory exists, or S3 URI with required `AWS_*` variables), bundled `datasets` entries exist, `prompt_pack` file is present when set, and the configured `narrative` folder exists when set. Exits with status 1 if any **error**-level check fails; **warn**-level issues are printed but do not fail the command.

- `--skip-network` — Skip LLM host/port reachability; still validates URL shape, keys, and paths.

Also reports whether the committed agent skill pointer matches what this Lens would write (`warn` only — a lagging pointer is a stale document, not a broken project).

### `lens stats`

Count knowledge objects by type (and how many live in this repository), list the model-requestable modules the active datasets register, and list narrative trees with node counts. Shows the active narrative cursor, the pins in effect there, and whether an open transaction exists (and its owner). This is the inventory `lens skill` deliberately leaves out.

- `-v` / `--verbose` — Print pending transaction diff (unstaged) and staged (checkpoint) diff.

### `lens explain`

Assemble the prompt for a cursor exactly as the operator would, then report it instead of sending it. Read-only: nothing is written, no transaction is opened, and no model is called — it works with no LLM configured.

```bash
lens explain                        # the current cursor, operator detected from the tree
lens explain /chapter-1             # a different node
lens explain /chapter-1 42          # as of line 42 of that node
lens explain --operator play        # assemble as play (auto-pins and modalities differ)
lens explain --sort size            # biggest components first, within each block
lens explain --json                 # the full report, for tooling
lens explain --messages             # the prompt text itself, one header per message
```

Arguments: `[ADDRESS] [LINE]`

- `ADDRESS` — node to report on (e.g. `/chapter-1`, `/@cursor`). Defaults to the cursor.
- `LINE` — optional 1-based line; the current passage is reported as ending there.

**A leading `/` means the active narrative**, and every segment after it is a node key; a bare first segment names the narrative instead. With `Act-1` active and a `Walstein` node inside it:

| Address | Resolves to |
|---|---|
| `/` | root of the active narrative (`Act-1`) |
| `/Walstein` | `Walstein` inside the active narrative |
| `Act-1/Walstein` | the same node, spelled explicitly |
| `Design` | root of the `Design` narrative |
| `/Act-1/Walstein` | ✗ a node named `Act-1` *inside* `Act-1` — does not exist |

The last row is the common slip. When an address does not resolve, Lens suggests one that does (verified against disk) or lists the node keys that exist at the nearest ancestor. A trailing slash — what shell tab-completion gives you — is accepted.

Options:

- `-o` / `--operator <name>` — assemble as this operator instead of the one detected at the cursor. Auto-pins, required modalities, system prompt, and instruction all differ per operator, so the report does too.
- `-p` / `--prompt <text>` — include a prompt, as if passed to the operator.
- `-s` / `--sort order|size|id` — order components within each block (default `order`).
- `--json` — emit the full report instead of the table.
- `--messages` — print the assembled `[system, user]` messages verbatim instead of the table: the exact text the operator would send, with every expansion, companion, in-place mention and state divert already applied. Each message is headed `===== <role> =====`; the context line and warnings go to stderr, so stdout is only the prompt. With `--json`, adds a `messages` array to the report.
- `-v` / `--verbose` — show block-framing and message-separator rows so the columns visibly add up, list components that never reach the model (warnings, participants), and print the cache-position note.
- `--chars-per-token <n>` — divisor for the token estimate (default 4).

Each row reports the component id (`kb:pc.alice`, `rules-companion:rules.encounter`, `mention:spell.aid`, `narrative:/chapter-1:narrative_summary`, `render-system`, `render-task`), the block it lands in, its bytes and estimated tokens with a share of the total, and **why it is there**:

| Provenance | Meaning |
|---|---|
| `node_pin` | `kb_pin` on a named ancestor node |
| `expansion` | pulled in by a `+` suffix on another pin |
| `facet` | a `-` facet of a root pin (`front.problem-prep`), expanded only for `design` and `advance` |
| `mention` | an `@` mention in the narrative or prompt |
| `rules_companion` | `rules.<type>` auto-added for any object of that type in scope, on every operator |
| `module` | the active session module (or its template) |
| `modality` | pinned by an active modality |
| `operator_pin` / `operator` | the operator's own pins, system prompt, or instruction |
| `narrative` | ancestor summaries, the current passage, or parsed conversation turns |

Totals are reported per block and overall, so "my next call costs about 33k tokens" and "43% of my knowledge block is always-on rules text" are one command away.

Every level reconciles: a block equals its components plus its framing (the `--- begin/end <title> ---` wrapper and separators), and the total equals the blocks plus the message separators — in both bytes and tokens. The framing and separator rows are hidden by default because they are the same handful of bytes on every run; `-v` shows them.

Token counts are an estimate (characters divided by a fixed divisor) because tokenization is model-dependent and Lens ships no tokenizer; byte counts are exact. Each part is estimated on its own and aggregates are sums of their parts, so the grand total runs a few tokens above a single estimate of the whole prompt. The `cache` column is currently a heuristic (stable blocks vs per-call blocks) and will report measured prefix-cache boundaries once prompt caching lands.

### `lens spine`

Reconstruct the narrative spine at a cursor and print it — the chain of nodes from the narrative root down to the cursor, which is the story a model is given. Every ancestor contributes its own prose (in a collated tree, its summary); the cursor node contributes the live passage.

It runs the same `crawl()` an operator would and prints the narrative components instead of assembling them into a prompt, so annotations are stripped and mentions and includes are expanded exactly as the prompt does it. A `[include: person.amy]` already covered by a pin further up is suppressed here for the same reason it is suppressed there. Read-only: nothing is written, no transaction is opened, and no model is called.

```bash
lens spine                          # the story so far, at the current cursor
lens spine --outline                # the shape and per-node sizes, no prose
lens spine --text                   # prose only, no headers — ready to pipe
lens spine /chapter-1               # the spine somewhere else in the tree
lens spine /chapter-1/scene-2 42    # with the cursor passage cut at line 42
lens spine --json                   # the full report, for tooling
```

Arguments: `[ADDRESS] [LINE]` — the same address grammar as `lens explain` (see the table above).

- `ADDRESS` — node to reconstruct the spine at. Defaults to the cursor.
- `LINE` — optional 1-based line; truncates the cursor node's own passage there, so the spine reads as of that point. Ancestors are untouched.

Options:

- `--outline` — list the spine nodes with their sizes and opening line, without the prose. (No `-o` short flag: that is `--operator` on `lens explain`.)
- `-t` / `--text` — print only the prose, no headers. Mutually exclusive with `--outline`.
- `--json` — emit the full report instead of the table.
- `--chars-per-token <n>` — divisor for the token estimate (default 4).

A node marked `(empty)` is on the spine but contributes nothing — no prose survives comment stripping, so the model reads straight past it. That is usually the answer to "why does the model not know that".

`lens spine` answers *what has the story said*; `lens explain` answers *what is in the prompt, and what does each part of it cost*. The two share their cursor resolution (`core/commands/cursor_target.py`) so they cannot disagree about where the cursor is.

### `lens commit`

Stage all changes in the project (`git add -A`). Use this to “commit” the current transaction so it becomes part of the next checkpoint.

### `lens checkpoint [MESSAGE]`

Stage all changes, create a git commit (with *MESSAGE* or a default timestamped message), and push to the remote if one is configured.

- `--no-push` — Create the commit but do not push.

### `lens refresh`

Fetch from the remote and fast-forward the current branch to its upstream (no merge commits). Requires a clean working tree unless you use the destructive option.

- `--reset` — After fetch, reset the branch to match the upstream exactly. Discards unpushed commits, uncommitted changes, and untracked files. Use when a normal refresh or checkpoint cannot proceed (for example, the remote moved forward and you need to align with it).

### `lens rewind`

Move the cursor to an earlier point in the narrative, deleting everything after it.

```bash
lens rewind /chapter-1          # rewind to the end of chapter-1 (cursor moves there)
lens rewind /                   # rewind to the narrative root
lens rewind /@cursor            # clean up open tail at the current cursor (no-op if clean)
lens rewind /chapter-1 42       # rewind to line 42 within chapter-1
```

Arguments: `ADDRESS [LINE]`

Rewind never touches side effects — KB objects a discarded session already wrote stay exactly as they are — but it no longer stays quiet about it. Every region it discards is scanned for `[kb-op …]: #` blocks first, so it reports proposals it is throwing away (nothing was written) and, separately and loudly, the ids a removed session had already committed. Nothing else in the repo would tell you.

- `ADDRESS` — narrative node to rewind to (e.g. `/chapter-1`, `my-story/chapter-1`).
- `LINE` — optional 1-based line number within the node.

**Node-level rewind (no line number):** The cursor is placed at the end of `ADDRESS`, deleting everything that comes after — later sibling sections (their summaries, close tags, and child nodes), and any unclosed section at the tail of `ADDRESS` itself. If the target is already the cursor position and its tail is clean, this is a no-op.

**Line-level rewind:** The node's file is truncated at `LINE` with structural adjustments:

| Line position | Behaviour |
|---|---|
| Front matter | Node is cleared entirely (empty file) |
| Inside an opening annotation tag | Annotation and everything after is deleted |
| On or in a closing annotation tag | Everything after the tag is deleted; tag is kept |
| Inside a section's summary body | Entire section block + its child node are deleted |
| Inside a write/edit body | Body truncated there; close tag moved to that position |
| Free text | Simple truncation |

In all cases, child nodes whose section annotations are no longer present are recursively deleted. Side effects such as KB objects created by `design` are never modified. The changes are left as a pending transaction; use `lens commit` or `lens checkpoint` to keep them.

### `lens test-play`

Reviews prepared content by reading and playing it as `play` would. One call, invoked when you judge a draft worth testing — never automatic, never a gate.

```bash
lens test-play encounter.plaza-chase                 # review one object; print the findings
lens test-play encounter.plaza-chase -v              # stream the full review
lens test-play encounter.ambush --prompt "night, two days after the siege, Rowan out of bolts"
lens test-play encounter.ambush --prompt "they try stealth first"
lens test-play encounter.ambush --no-spine           # fully hypothetical content
lens test-play encounter.ambush --json               # findings as data, for an agent
lens test-play                                       # inside a design session: its proposals
```

Arguments: `[ID]...` — KB ids to review. Inside an open `design` session the default is every object the session has proposals for, read **as proposed** (the pending layer, not disk). A session that has only discussed an object has nothing to test, and says so. Outside a session an id is required.

Options:

- `--prompt` — assumed circumstances, or an approach to try. The reviewer is told stated circumstances override the story where they conflict, which is what makes a review of content prepared for a later point in the story trustworthy.
- `--no-spine` / `--spine` — drop the narrative entirely, or keep it over a pinned `params.test_play.no_spine`. Pinned `params.test_play` (`targets`, `prompt`, `no_spine`) fill whatever the call leaves out, for both the run and `lens explain -o test_play`.
- `--verbose` / `-v` — stream the full review (cold read and playthroughs) instead of printing only the findings.
- `--json` — print targets, typed findings, the full review and the review node as JSON.
- `--llm`, `--reasoning` — as for any operator. The default profile is `[operator.play]`, because play's model is the reader under test; an `[operator.test_play]` section, if present, wins over it. Reasoning is always on.

**What it reads:** exactly the play context with the targets pinned `+` — `rules.system`, `rules.rpg`, each target's linked objects, the `rules.<type>` companions, and the `pc.*` pins in scope — plus play's `load_module` catalog. No `-` facets, no KB writes. The story is the spine `play` would read: up to the design session's parent inside a session (the session's own text is prep talk and never reaches the reviewer), up to the cursor elsewhere. `lens explain -o test_play` shows the assembled prompt.

**What it returns:** a cold read (what the GM would establish at the opening beat: positions, distances, light, cover, stakes), one or two playthroughs aimed at the line most likely to break, and at most five findings, worst first, each quoting the line it is about, typed as `contradiction`, `impossible` (cannot happen, or never matters), `decided` (settled before the player chooses), `ambiguous` (two readings that play out differently), `gap` (a missing fact, mostly physical, the GM cannot make up consistently), or `rules-error` (a quoted or relied-on rule stated wrong; a scene's deliberate own value is not one). A finding has to clear one bar — two reasonable GMs would rule it oppositely, and it changes who wins or what it costs — so a branch the GM can rule on is never one, and `No findings.` is the expected result for prep that is ready. It reviews mechanism only and never proposes rewrites.

**How to use the findings:** run it once. Fix contradictions; for anything else, cut the line or leave it to the GM. Adding a rule per finding turns prep into a flowchart that is harder to run and gives the next review more to find. Inside a design session the findings carry that instruction for the next `design` turn.

**Where it goes:** inside a design session, a child of the session, **closed in the same call**: the full review lands in the child, and the session node gets the canonical summary block whose body is the findings list. The next `lens design` turn reads those findings as part of its passage; each run is a sibling, so before-and-after reviews sit side by side, and an unwanted run is rewound like any node. Anywhere else nothing is written — not to the narrative, not to the KB — because the review is full of what the player must not read.

**Rehearsing a trigger:** `lens test-play [ID]... --trigger <slug> [--at "scene"] [--prompt "player line"] [--then "I go on."] [--prompt-file KEY=FILE] [-n 3] [-v]`. A review only shows that a reader recognises a held-back moment. A rehearsal runs real play beats at the cursor (play's prompt, model and tools) and reports whether play wrote `<!-- suggest:<slug> -->`, per run and as a rate. Nothing is written.
- **Ids** are pinned `+` in memory, as in a review, so prep can be rehearsed before the scene is pinned in the narrative.
- **`--at`** is the scene, rendered as the GM's last passage, so the beat starts at the moment. Without it, a miss can mean play never got there.
- **`--prompt`** is the player's line. Without it the line is the trigger's own `when`, which only checks that play writes the marker at all.
- **`--then "I go on."`**: when a beat ends with no marker, play one more beat with that neutral line ("I go on." fits more stops than "Yes."). A marker there means play had stopped one step short, offering the moment as the player's choice, which is correct. Only a miss on both beats counts as a miss. Leave it off for near-misses, which are judged on their first beat.
- **`--prompt-file play.held_back=b.txt`** uses that file as the prompt for this run only. It's repeatable, and the placeholders are checked before the run. Unlike `lens prompt set`, it changes nothing shared, so an A/B arm can't leak into a parallel run or the UI, or be left behind.

How to read the result:
- A hit doesn't show that play *stopped* at the threshold: read the beats with `-v`.
- A high rate doesn't rule out spurious offers: pair each rehearsal with a near-miss line, which should score zero.
- A miss on both beats is either play never getting there, or play playing past the moment without the marker, which is the one that matters. Always read those with `-v`.
- Read a stopped-short ✓ with `-v` too: the first beat should end one step before the moment, and the follow-up should stop at the threshold.

The persisted operator name is `test_play` (the annotation grammar has no `-`). Requires the `rpg` dataset.

### `lens trigger`

Lists or runs **triggers**: suggestions that prep declared, to build or play a held-back part when its moment arrives. See "Held-back parts: triggers" in [docs/rpg-design.md](../../docs/rpg-design.md).

```bash
lens trigger                         # open offers at the cursor
lens trigger --all                   # every open trigger declared in the KB
lens trigger design-cellar           # run its stored command: opens design-cellar-tr at the cursor
lens trigger design-cellar --edit    # edit the command in $EDITOR first (this run only)
```

After any `play`, `design` or `advance` call that leaves an open offer at the cursor, Lens asks `Run <slug>? [Y/n/e]`; `e` edits the stored `run` for that one firing. Off a terminal it prints the `lens trigger <slug>` command instead, so scripts never block. A trigger always opens a fresh `<slug>-tr` session at the cursor, and is done once that node exists. Node names ending in `-tr` are reserved, so `--slug` rejects them.

**Writing one by hand:** `lens trigger --help` shows the front-matter shape. Play skips a malformed entry silently, so check with `lens trigger --all` (or `lens check`), which reports every entry that won't work.

### `lens rollback`

Discard the pending transaction. For inline operators (e.g. `write`), reverts unstaged changes. For mutation operators (`edit`), applies a compensating transaction (removes claim tags and restores original text). Prompts for confirmation unless `-y` / `--yes` is given.

## Knowledge store (`lens kb`)

| Command    | Purpose                          |
|-----------|----------------------------------|
| `add`     | Create or update objects         |
| `edit`    | AI: edit or create objects      |
| `extract` | Bulk-import objects from a structured markdown file |
| `get`     | Fetch objects (append `+` for directly linked, `++` for full tree traversal) |
| `search`  | Regex over ids, types, tags and bodies of the merged store |
| `list`    | Enumerate the merged store (project + datasets, shadowing applied) |
| `refs`    | What an object links to, and what links to it |
| `list-tags` | List unique tag values, optionally by type or prefix |
| `with-tag`| List/expand objects by tag; optionally recurse via dot-tags |
| `template`| Manage type templates            |
| `tag`     | Add/remove tags on objects       |
| `delete`  | Delete object and its references |
| `copy`    | Copy object to a new ID (any type) |
| `rename`  | Rename object to a new ID (any type) |

Run `lens kb <command> --help` for details. All KB IDs and tags normalize to lowercase.

### `lens kb add`

Create or update a single knowledge object.

```bash
lens kb add person.hero "A seasoned adventurer."
lens kb add location.inn -t   # create empty or from type template
```

Arguments: `ID [CONTENT]`

- `ID` — object ID (e.g. `person.hero`). Required.
- `CONTENT` — object body. Omit for an empty object or to no-op if unchanged.

Options: `-t` / `--use-template` — use the type’s template content (from `_template.md`) when creating.

If the template's own front matter declares a `tags:` key, those tags are applied to the new object on creation (once — not re-asserted later, and not copied verbatim into the new object's body). See [Template default tags](../../docs/configuration.md#template-default-tags) in the configuration docs.

You can create links to KB items by using the relative `/kb` address, e.g. `[Bandit](kb/stat.bandit)`. This opens to a new KB page in the UI. If a KB document with the link has a front matter entry for `kb-details: true`, the links will be opened in a detail panel _under_ the main content instead.

KB items can also include interactive inline controls if rendered in the UI in preview mode; these are triggered by the following conventions in the raw markdown source:

| Markdown | Rendered as |
|----------|-------------|
| `` `[ ]` `[x]` `` | Unchecked or checked checkbox |
| `` `#5` `` | Number input (0–∞) |
| `` `#3/10` `` | Number input (0–max, clamped) |
| `> [slug] text` | Attributed-blockquote pill (chevron at column 0, a bracketed slug with no whitespace, then free text to end of line). Tap the line to edit in a dialog — always one line, no fenced block, so it nests safely inside a ` ```kb ` fence. On save, a single space is kept after the closing `]`. Needs a blank line before it if preceded by a list or another non-blockquote block — otherwise, inside an HTML block like `<details>`, it stays raw text and never becomes a blockquote at all. Consecutive `> [slug] …` lines don't need a blank line between them; they share one blockquote and each still renders and edits as its own pill. |


### `lens kb get`

Fetch and print knowledge objects. Append `+` to an ID to include directly linked objects (via dot-tags); append `++` for full breadth-first traversal of linked objects.

```bash
lens kb get person.hero
lens kb get person.hero+ place.tavern++
lens kb get front.problem -f                    # also its '-' facets (front.problem-prep, …)
lens kb get person.hero --no-include-comments   # strip markdown comments
lens kb get person.hero --json                  # structured output for tooling
```

Each object prints as `KB['<id>']  SOURCE=<where>  TAGS=<tags>` followed by its body. See [Where an object comes from](#where-an-object-comes-from).

**An id that resolves to nothing is an error.** It is named on stderr, classified (bad shape, unknown type, or a known type with no such key), pointed at the command that would find it, and the exit code is `1`. Objects that *did* resolve are still printed, so a partial fetch is never lost:

```
$ lens kb get person.amy person.nobdy wizard.gandalf
KB['person.amy']  SOURCE=project  TAGS=protagonist
…
Error: not found: person.nobdy, wizard.gandalf          # stderr, exit 1
  person.nobdy: type 'person' exists but has no such key — try: lens kb list --type person
  wizard.gandalf: no objects of type 'wizard' — try: lens kb search gandalf
```

Options:

- `--include-comments` (default: true) — keep markdown comments in the output.
- `-f` / `--facet-expand` — also fetch each requested id's `-` facets: the prep-side material `design` and `advance` pull automatically and `play` never sees. Only the ids you asked for gain facets, so a `stat.guard` reached through `+` never drags in `stat.guard-captain`. See [configuration.md](../../docs/configuration.md#knowledge-pins).
- `--json` — emit `{ids, items, missing}` instead of formatted text; each item carries `id`, `type`, `tags`, `source`, `headline`, and `content`. `missing` is always present (empty on a clean fetch) and carries `{id, reason, type}` per miss, with `reason` one of `malformed`, `unknown_type`, `unknown_key`.

### `lens kb pending`

KB changes the open session has proposed but not written. `design` and `advance` write the knowledge store through tool calls (`kb_add`, `kb_patch`, `kb_tag`, `kb_remove`), and each call is persisted into the cursor node as a markdown comment — invisible in the rendered node, and invisible to the model. This is where you read them back.

```bash
lens kb pending           # ops, their line in the node, and what each one does
lens kb pending --json    # + base/proposed text per object, for a diff
```

A proposal that no longer resolves — a patch whose anchor you edited away by hand — is marked `!` with the reason. The blocks are plain text at a known line, so correcting one is an ordinary edit of the node; the fold re-reads it. `lens stats` reports the count at the cursor.

### Finding things (`search`, `list`, `refs`)

`grep -r` over a checkout is not a search of the knowledge store, and the gap is not small:

- **Dataset objects live outside the repo.** Nothing in the project tree points at a bundled dataset, a sibling checkout, or a `lens.local.toml` override, so a recursive grep silently misses every `rules.*`, every `design.*` module, and every template.
- **The merge is a computation, not a directory.** Project beats dataset; among datasets, later entries in `[project] datasets` beat earlier ones. Grepping three trees yields three hits and no way to tell which one an operator would read.
- **The index is not in the files.** Tags live in `knowledge/tags.toml`; add type-as-tag, dot-tag links, `-` facets and `rules.` companions, and the relationships between objects are unreachable from the text on disk.

These three commands close it. All are read-only, need no `[[llm]]` configured, and are pure Python — no `rg` on `PATH` required.

### `lens kb search`

Regex over the ids, types, tags and bodies of the **merged** store, shadowing applied — one hit per id, from the file that wins.

```bash
lens kb search 'grappl'                     # id:line:matched-text
lens kb search -e twin -e grave             # objects mentioning both, anywhere
lens kb search -l -e graysteps -e inn | xargs lens kb get   # fact-check: find, then read
lens kb search 'advantage' -t rules -C 2    # type filter, context lines
lens kb search 'exhaust' --tag state -l     # tag-filtered, ids only
lens kb search 'front' --source dataset:rpg # project | dataset | dataset:<name> | pending | all
lens kb search '^## Limits' --headline      # each hit's first three lines
lens kb search 'grappl' -l | xargs lens kb get
```

Output is `id:line:text`, so it pipes into the tools you already use. **Results are in id order, then line order** — predictable grep order, no ranking.

**PATTERN is one regex, not keywords.** `'twin blade grave'` matches only that phrase on one line. Pass each term with `-e` (repeatable) and every pattern must match somewhere in the *same object* — its id, a tag, or any line, not necessarily one line — with every line any of them matched printed. For OR, use one alternation (`'twin|grave'`). A positional PATTERN and `-e` patterns combine.

**Case is smart**, as `rg --smart-case`: a pattern is case-insensitive unless it has an uppercase letter (an escape like `\S` does not count), decided per pattern. `-i` always ignores case, `-s` always matches it.

**A miss is never silent.** No match exits `1`, like grep, and prints the query as it ran to stderr — `/i` marks a case-insensitive pattern:

```
0 matches for /Salt blade grave/ (regex; 412 objects searched)
hint: the pattern is one regex, matched as that whole phrase on one line; to find objects that mention every term, pass each with -e: lens kb search -e Salt -e blade -e grave
hint: a pattern with an uppercase letter is case-sensitive (/Salt blade grave/); -i ignores case
```

The object count separates "nothing says this" from "the filters excluded everything". `--json` still prints its payload (`count: 0`) on a miss.

A match on what an object *is* rather than what it says has no line of its own, so it reports line `0` and names the field:

```
person.rowan:0:[id] person.rowan
person.rowan:0:[tag] pc
person.rowan:4:She grapples the guard.
```

An id match subsumes the type match (the type is the id's prefix), so `kb search person` reports each object once. With `-C`, context lines use grep's `-` separator (`id-3-text`) and `--` marks a gap between groups.

Options:

- `-e` / `--regexp` — a pattern; repeatable, ANDed per object.
- `-i` / `--ignore-case`, `-s` / `--case-sensitive` (default: smart case), `-F` / `--fixed-string` (literal, not regex), `-w` / `--word` (whole words only).
- `-t` / `--type` — one object type.
- `--tag` — repeatable and ANDed. A bare type name works as a tag, as everywhere else.
- `-C` / `--context N` — lines either side of each body match.
- `-l` / `--ids-only` — bare ids, one per line.
- `--source project|dataset|dataset:<name>|all` — which store the object must resolve *from*. Name a dataset (`--source dataset:lens-dnd`) to ask what that one contributes; bare `dataset` says little once several are stacked, since almost everything is in *some* dataset. A name no selected dataset answers to is an error, not an empty result.
- `--headline` — print a `id  [tags]  SOURCE=…` header plus the object's [first three lines](../../docs/configuration.md#first-three-lines) above its hits.
- `--include-templates` — `_template` objects, skipped by default.
- `--json` — `{pattern, scanned, count, items}`; each item carries `id`, `type`, `tags`, `source`, `headline`, and its `matches` with per-match context.

**Performance.** No index is built or written. Body scanning fans out across processes once the store is large enough to be worth it (a project-sized tree stays serial), and falls back to a serial scan wherever a process pool cannot start. Set `LENS_KB_SEARCH_WORKERS` to pin the worker count; `1` forces the serial path.

### `lens kb list`

Enumerate the merged store — every id the project can see, from project and datasets together.

```bash
lens kb list                                # id, tags, source, headline
lens kb list -t front --ids-only
lens kb list --source dataset:lens-dnd      # what one named dataset contributes
lens kb list --source dataset --shadowed    # dataset objects overriding an earlier dataset
lens kb list --source project --shadowed    # project copies overriding a dataset
```

Each object prints in the same listing shape `kb with-tag` uses:

```
stat.ghoul  [cr:1 type:undead]  SOURCE=dataset:lens-dnd
    **Ghoul** · Medium Undead, Chaotic Evil
    **AC** 12 · **HP** 22 · **Speed** 30 ft.
```

Options: `-t` / `--type`, `--tag` (repeatable, ANDed), `-l` / `--ids-only` (skips reading bodies), `--source`, `--include-templates`, `--json`.

`--shadowed` keeps only the ids where one store overrides another — the copy-on-write forks and the dataset-over-dataset overrides. `--source` filters on the store that *won*, so pair it with `--source project` to find forks that have quietly diverged from their dataset, and note that `--source dataset:<name>` therefore omits ids that dataset holds but lost. See [Where an object comes from](#where-an-object-comes-from).

### `lens kb refs`

The relationships around an object, without paying for the bodies.

```bash
lens kb refs front.problem            # both directions
lens kb refs rules.grappling --out    # what it pulls in with it
lens kb refs rules.grappling --in     # who pays if I rewrite this
```

```
front.problem  [place.tavern]  SOURCE=project

OUT
  tag-link        place.tavern
  facet           front.problem-prep
  rules-companion rules.front  (every front.* in scope pulls it)
  hop++           region.north  (reached by ++ only)

IN
  tag-link        plot.act-one
  module          dataset:rpg  (loadable by design)
  narrative       story/chapter-1@1  (kb_pin via person.hero+)
  narrative       story/chapter-1@12  (mention)
```

**`--out`** is the shape around an object: its dot-tags (with dangling ones called out), its `-` facets, the `rules.<type>` companion and type template that travel with it, and what a `++` hop reaches beyond one level. `kb get id++` answers this too — by dumping every linked body, which is expensive and hard to read when the question is structural.

**`--in`** is where an object is *used*: other objects that dot-tag it, `kb_pin` / `kb_unpin` front matters across every narrative tree, `[mention:]` / `[include:]` annotations, session `module:` params, and `[[dataset.modules]]` registrations in manifests that live outside the repository. Crucially it reports the **route** for references that never name the id — a pin written `person.hero+`, a `-` facet of a pinned object, or the `rules.<type>` companion an object's type drags in — which is exactly what a plain grep for the id cannot find.

An id that resolves to nothing still reports its inbound references, since a pin or dot-tag pointing at a deleted object is the thing an audit is looking for. `--json` emits `{id, exists, source, tags, refs}` with a `direction`, `kind`, `target` and `detail` per edge.

### `lens kb template`

Get or set the template content for an object type (stored as `knowledge/<type>/_template.md`). Omit *CONTENT* to print the existing template.

```bash
lens kb template person          # print current template
lens kb template person "Name, role, description."
```

Arguments: `TYPE [CONTENT]`

### `lens kb tag`

Add or remove tags on an object.

```bash
lens kb tag person.hero --add featured --add faction.rebels
lens kb tag person.hero --remove featured
```

Options: `-a` / `--add` (repeatable), `-r` / `--remove` (repeatable). Dot-tags must reference an existing object; invalid references are reported as a warning.

### `lens kb delete`

Delete an object: removes its file, its tag entries, and references from other objects. For dataset-only objects, this is a no-op (dataset items are immutable).

```bash
lens kb delete person.old-npc
```

### `lens kb copy`

Copy an object to a new ID. The source may be in a dataset (copy is created in the project). Target type may differ; the target directory is created if needed.

```bash
lens kb copy person.hero person.custom-hero
```

Arguments: `SOURCE_ID TARGET_ID`

### `lens kb rename`

Rename an object to a new ID. New type may differ; the target directory is created if needed.

```bash
lens kb rename person.old-key person.new-key
```

Arguments: `OLD_ID NEW_ID`

### `lens kb extract`

Bulk-import KB objects from a structured markdown file in a **single git transaction**. Useful for seeding reference data, importing AI-generated batches, or bootstrapping a campaign from notes.

````bash
lens kb extract objects.md
lens kb extract ./my-notes/   # folder: all .md files processed depth-first
````

The path may be a file or a folder; for a folder, all `.md` files under it (and subfolders) are processed in depth-first lexicographical order. The file(s) may contain any text. KB objects are defined in fenced blocks tagged with `kb`. Each block must have a YAML front matter section (delimited by `---`) with an `id` field and an optional `tags` list. Everything after the closing `---` is the object content. Content between blocks is ignored.

````markdown
# My campaign notes (ignored)

```kb
---
id: person.alice
tags:
  - character
  - faction.rebels
---
Alice is a rebel fighter who joined the cause at age 17.
<!-- ai:secret: She is a double agent. -->
```

Some thinking (ignored)...

```kb
---
id: location.hq
---
The rebel headquarters, hidden in an abandoned warehouse.
```
````

- **Inserts** create new objects; **updates** overwrite existing object content.
- Tags are **additive**: new tags are added to any already on the object.
- Blocks with missing `id` or parse errors are skipped and reported as warnings.
- All writes use a single `Storage` instance — they land as one pending transaction reviewable with `git diff`.

### `lens kb edit`

Edit or create a knowledge object using AI. Uses the same mutation pattern as `lens edit`: a fresh call wraps the KB file in staged claim tags (`[kb_edit:ke]: #` / `[/kb_edit:ke]: #`), runs the LLM, and proposes the replacement as an unstaged diff. `lens rollback` removes the claim tags and restores the original; `lens commit` / `lens checkpoint` accepts the proposed changes.

Works on existing objects (including dataset items — copy-on-write applies) or creates new ones from scratch. When creating a new object, the type template is included in the prompt by default (unless `--include-template` is omitted).

```bash
lens kb edit person.hero "add a dark secret"
lens kb edit person.hero "make them more mysterious" -p place.castle
lens kb edit person.new-npc "describe a weary traveler" -t
lens kb edit person.hero "revise backstory" -c "/chapter-1 10 30"
lens kb edit person.hero "tighten description" --reasoning medium
```

Arguments: `ID INSTRUCTION`

- `ID` — object ID (e.g. `person.hero`). Creates the object if it does not exist.
- `INSTRUCTION` — AI instructions for what to write or change.

Options:

| Option | Short | Purpose |
|--------|-------|---------|
| `--pin ID` | `-p` | Pin a KB object for this call (repeatable) |
| `--unpin ID` | `-u` | Suppress an inherited pin (repeatable) |
| `--context ADDRESS [START [END]]` | `-c` | Narrative context: just an address (e.g. `/chapter-1`) for full crawl with ancestor pin resolution; with line bounds (e.g. `/chapter-1 10` or `/chapter-1 10 30`) injects as a `REF[…]` slice with no ancestor pins. Not available in dataset mode. |
| `--include-template` | `-t` | Include the type template (`_template.md`) in the LLM prompt. Enabled by default when creating a new object. |
| `--llm ID` | `-l` | Override the default LLM |
| `--reasoning LEVEL` | — | Reasoning override: `none`, `low`, `medium`, `high` |
| `--retry` | `-r` | Discard the current claim, rollback, and re-propose. The original content is extracted from between the claim tags and the LLM regenerates. |

**Mutation flow:**

1. **Fresh call:** If the object exists, its current content is read. The file is written wrapped in `[kb_edit:ke]: #` (open tag) and `[/kb_edit:ke]: #` (close tag) with the original content between them. This is staged (`git add`).
2. **LLM generates** new content based on the instruction, pinned KB objects, template, and context (full narrative crawl or `--context` slice refs).
3. **Propose:** The claim block is replaced with just the new content, written as an unstaged diff — the staged claim tags remain as a record.
4. **Rollback:** `lens rollback` stages the claim tags (restoring the original content) then unstages them, leaving the file unchanged.
5. **Commit:** `lens commit` / `lens checkpoint` stages the unstaged diff, committing both the tags (now in git history) and the new content.

**Retry:** `lens kb edit ... --retry` detects the pending `[kb_edit:ke]` annotation, rolls back to the original claim-wrapped state, re-extracts the original content, and re-runs the LLM with the same (or updated) parameters. The new proposal replaces the old one.

### `lens kb list-tags`

List unique tag values from the knowledge store, optionally filtered by object type or tag prefix.

```bash
lens kb list-tags                           # All tags
lens kb list-tags --type stat               # Tags on stat objects only (-t)
lens kb list-tags --start-with cr:          # Tags starting with cr: (e.g. cr:1, cr:2) (-s)
lens kb list-tags -t stat -s cr:            # CR tags on stat objects
```

Options: `-t` / `--type` (object type), `-s` / `--start-with` (tag prefix), `--json` (emit `{tags: [...]}`).

### `lens kb with-tag`

Back-traverse the tag index to see which objects have a given tag, and optionally walk "up" a location/map hierarchy.

```bash
lens kb with-tag location.kingdom                # IDs of objects tagged with location.kingdom
lens kb with-tag location.kingdom -e             # Print full objects instead of IDs
lens kb with-tag location.kingdom -r             # Breadth-first over dot-tags (e.g. kingdom → cities → taverns)
lens kb with-tag location.kingdom -r -e          # Same as above, but print objects layer by layer
lens kb with-tag location.kingdom -r -e -s       # Only follow/print IDs whose type matches the starting tag (location.*)

# A type is a tag — no tagging required:
lens kb with-tag design                          # Every design.* module, with what each is for
lens kb with-tag rules                           # Every rules.* object

# OR groups: use (a b c) for tags that match any of a, b, or c. Quote for shell:
lens kb with-tag "(cr:1-2 cr:1-4)" "(type:undead type:humanoid)" size:large
```

- Base form prints object IDs with their tags, then each object's **first three lines** indented beneath — by convention its name and what it is for, so a wide search is readable without expanding it:

  ```
  stat.ghoul  [cr:1 type:undead]  SOURCE=dataset:lens-dnd
      **Ghoul** · Medium Undead, Chaotic Evil
      **AC** 12 · **HP** 22 · **Speed** 30 ft.
  ```

  See [first three lines](../../docs/configuration.md#first-three-lines). `-e/--expand` prints whole bodies instead, where the headline is already the top of each one.
- **A bare object type is a valid tag**: `with-tag design` matches every `design.*` object whether or not it carries tags. Types also show up in `lens kb list-tags`.
- **OR groups**: Tags in `(a b c)` match objects that have *any* of those tags. Groups are ANDed; quote parenthesized args for the shell.
- `-e/--expand` prints objects in the same `KB['id']` format as `lens kb get`.
- `-r/--recurse` follows dot-tags from objects (and object IDs used as tags, e.g. for Up-style location maps) breadth-first, avoiding cycles. Optional numeric argument limits depth (e.g. `-r 2`); `0` means full traversal.
- `-s/--same-type` filters by object type when the starting tag is a dot-tag: root IDs and recursive layers include only IDs whose type matches. For non-dot tags, `-s` is ignored.
- `--json` emits `{ids, layers, items}`. Every item carries `id`, `type`, `tags`, `source`, and `headline`; with `-e/--expand` it carries `content` too.

## KB Datasets

Datasets are read-only knowledge stores bundled with the Lens tool. They let you share common knowledge — rules, templates, world-building lore — across many projects without copying files into each one.

### Importing a dataset

Add a `datasets` list to the `[project]` section of your `lens.toml`:

```toml
[project]
narrative = "my-campaign"
datasets  = ["testing"]          # one or more dataset names
```

Datasets are resolved in order: **later entries shadow earlier ones**, and **project-local items always win** over any dataset. So you can import a dataset and safely override individual objects by creating a project-local copy.

### Where an object comes from

That merge is invisible on disk. A dataset lives outside your repo — bundled with Lens, cloned beside it, or pointed at from `lens.local.toml` — so no amount of looking around the project tells you whether `rules.system` is yours, and editing it by hand may be editing a *shared* dataset rather than forking a copy. Every retrieval says which store won:

```
$ lens kb get rules.system
KB['rules.system']  SOURCE=dataset:rpg (shadows dataset:testing)
…

$ lens kb get pc.alice
KB['pc.alice']  SOURCE=project
```

| Label | Meaning |
|---|---|
| `project` | Stored in this repo's `knowledge/`. Yours to edit in place. |
| `dataset:<name>` | Read-only, from that dataset. Changing it through Lens writes a project-local copy (copy-on-write); changing the file directly edits the dataset for every project using it. |
| `… (shadows dataset:<name>, …)` | Something else holds the same id and lost — the copy-on-write fork already happened, or a later dataset overrode an earlier one. |

The same information reaches `lens kb with-tag` listings, the `--json` output of both (as a `source` object with `kind`, `dataset`, `shadows`, and `label`), the `kb_get` command tool a model calls mid-session, and the KB browser in the web UI. It is deliberately **absent from assembled prompts**: during generation a KB object is world truth, and which tree it was stored in is not part of that. Use `lens explain` to see what actually reaches the model.

### Lookup and copy-on-write

When Lens looks up a KB object it searches the project first, then each dataset in the order listed (last wins for conflicts). This means you can `lens kb get`, `lens pin kb add`, or reference any dataset object exactly as if it were a project-local object — no explicit import step required.

Mutating a dataset object (`lens kb tag`, `lens kb add`, `lens kb edit`, etc.) automatically creates a **project-local copy** first and applies the change there. The original dataset file is never modified.

```bash
# Dataset item "person.hero" becomes visible automatically:
lens kb get person.hero

# Tagging it creates a local copy in knowledge/person/hero.md:
lens kb tag person.hero --add featured

# Explicitly copy a dataset item into the project under a new ID:
lens kb copy person.hero person.custom-hero
```

Deleting a dataset-only object is a **no-op** — dataset items are immutable from the project's perspective. If you previously created a project-local copy of a dataset object, deleting that local copy is allowed (and will reveal the original dataset version again).

### Available datasets

| Name | Description |
|------|-------------|
| `testing` | Minimal dataset used by the Lens integration test suite. |
| `rpg` | RPG play operators (`play`, `advance`); see [RPG](../rpg/README.md). |

External datasets (e.g. private `lens-dnd` with `lens dnd` / `balance_encounter`) are documented in [datasets/README.md](../../datasets/README.md).

## Agent onboarding (`lens skill`)

Print what an agent needs to know about *this* project, generated now.

An agent that checks out a Lens project sees `lens.toml`, `knowledge/`, `narrative/`
and a CLI it has to discover — and the parts most likely to bite it (the store is a
merge, tags live outside the files, a dataset file is shared) are exactly the parts
no `--help` mentions. Anything descriptive committed into a content repo goes stale
the moment Lens moves, silently. So the repo gets a **pointer**, and the guidance is
generated by the installed Lens on demand.

```bash
lens skill              # print the current guidance
lens skill rpg          # print one active dataset's full conventions
lens skill --sources    # list the layers and where each came from
lens skill --install    # write .claude/skills/lens/SKILL.md (the pointer)
lens skill --check      # exit 1 if the installed pointer has drifted
```

Unlike every other command, `lens skill` runs outside the preflight: no project, a
dataset checkout, or no active narrative all still print — those are exactly the
moments it is asked.

The output composes four layers, later ones appended rather than shadowing:

| Layer | Owns | Where |
|---|---|---|
| Bundled | Invariants true in every Lens project | `lens/skill/guidance.md` |
| Generated | Where the cursor is (and any session open there); which datasets merge in, and from where | — |
| Dataset | Its gist, up to a `<!-- more -->` line | `<dataset>/skill/skill.md` |
| Project | House rules, last so they win | `skill/skill.md` |

It is read once, before work starts, and often through a tool that truncates long
output, so it leaves out anything another command answers. The command surface is
`lens --help` (dataset gating applied). Types, counts, narratives and
model-requestable modules are `lens stats`. Tags are `lens kb list-tags`, design
modules `lens kb list --type design`, and local forks
`lens kb list --shadowed --source project`. How to drive a single command is that
command's `--help`.

A dataset's full conventions are a topic: `lens skill <dataset>` prints the whole
file, gist included. A dataset file without the marker is emitted whole in the main
output. In a dataset checkout the dataset's own file is the layer being edited, so
it is emitted whole there too.

`--install` writes only the pointer: frontmatter so a host discovers it unprompted,
"run `lens skill`", and the two or three invariants worth stating even when `lens`
cannot be run at all. It carries no project facts, so `--check` compares it byte for
byte and drift means "Lens changed what it says", never "somebody added an object".
`lens init` installs it by default; `lens check` reports drift as a warning.

## Prompt store (`lens prompt`)

Operator and shared prompt text is resolved with copy-on-write precedence:

1. built-in Lens prompts (`lens/prompts/default.toml`)
2. optional selected prompt pack (`[project] prompt_pack = "<name>"`)
3. project-local overrides (`prompts/prompts.toml`) — always wins

Editing an inherited prompt via `lens prompt set` creates/updates the project-local
override. Built-in and pack files are never modified by project commands.

| Command | Purpose |
|---|---|
| `list` | List prompt keys (optionally by operator/group) |
| `get` | Print effective prompt text and source layer |
| `set` | Set/update project-local override for a key |
| `clear` | Remove project-local override for a key |
| `path` | Print the project override file path (`--builtin` for default file) |
| `packs` | List available prompt packs (`*` marks selected pack) |
| `use-pack` | Select a single prompt pack in `lens.toml` |
| `clear-pack` | Clear selected prompt pack |

Examples:

```bash
lens prompt list --operator write
lens prompt get write.system
lens prompt set write.system "You are concise and vivid."
lens prompt clear write.system
lens prompt packs
lens prompt use-pack it
```

## Pins (`lens pin`)

Subcommands: **`kb`** (knowledge in prompts), **`var`** (narrative `vars` for `@var:`), **`param`** (operator defaults under `params`). Run `lens pin --help`.

### Knowledge (`lens pin kb`)

Pins attach knowledge objects to a node's front matter so they are automatically included in AI operator prompts. Unpins cancel pins inherited from ancestor nodes.

| Command    | Purpose                                         |
|------------|-------------------------------------------------|
| `add`      | Add to `kb_pin` (include in prompts)            |
| `remove`   | Remove from `kb_pin`                            |
| `block`    | Add to `kb_unpin` (cancel an ancestor pin)      |
| `unblock`  | Remove from `kb_unpin`                          |
| `mention`  | In context **from this point**, for one AI turn |
| `include`  | In context **from this point**, rest of the node|

All `kb` commands take one positional ID and an optional positional node address (default: cursor). Use `-i`/`--id` (repeatable) for multiple IDs, and `--node`/`-n` when combining with `-i`.

```bash
lens pin kb add person.amy                            # pin at cursor
lens pin kb add person.amy /amy-story                 # pin at specific node
lens pin kb add person.amy test-narrative/amy-story   # full address
lens pin kb add -i person.amy -i place.city --node /amy-story  # multiple IDs

lens pin kb block person.amy /amy-story   # suppress an ancestor pin here
lens pin kb remove person.amy             # undo a pin
lens pin kb unblock person.amy            # undo a block

lens pin kb mention spell.aid             # one AI turn, from here on
lens pin kb include rules.grappling       # rest of this node, from here on
lens pin kb mention spell.aid /chapter-1  # only applies once the cursor is there
```

Node addresses follow the format `[<narrative>/]<key>[/<key>...]` or `/@cursor`. Run `lens pin kb <command> --help` for details.

#### Mentions and includes are a different scope

`add` / `remove` / `block` / `unblock` edit front matter: they apply to the whole node and are inherited by children. `mention` and `include` instead append an annotation at the node's tail, and the object is rendered **there** — inside the passage, at the point you asked for it — rather than in `[RELEVANT KNOWLEDGE]`. They are never inherited — not by sub-nodes, and not upward from an ancestor.

A **mention** stops expanding after one AI turn; an **include** lasts for the rest of the node. Nothing counts down and nothing is deleted: expiry is computed from how far the annotation is from the cursor, so retrying does not consume a mention and rewinding past an expiry brings it back. To refresh an expired mention, mention it again.

They take effect **only in the node they were written into, and only while that node is the cursor**. That is the opposite of `add`, where targeting an ancestor is the whole point because pins inherit downward. Passing a node address is therefore only useful to pre-stage a node you are about to move into, and the command says so when the target is not the cursor.

The same thing is available per invocation as `--mention` / `--include` on `write`, `play`, `chat`, and `design` — repeatable, and combinable with `--pin`. Writing `@type.key` in a prompt is the shortcut for `--mention`: each distinct object named gets one annotation, in the order they appear.

```bash
lens play "I cast @spell.aid on @pc.rowan"          # two one-turn mentions
lens write "Describe the fight" --include rules.combat --pin loc.arena
```

### Vars (`lens pin var`)

Set or unset `vars` in node front matter. Default target is the cursor; use `--node` / `-n` for another address. Value tokens are joined with spaces (quote phrases as needed).

```bash
lens pin var set mood "ominous and quiet"
lens pin var unset mood
lens pin var set color blue --node /chapter-1
```

### Operator params (`lens pin param`)

Set or unset keys under `params.global` or `params.<operator>` (e.g. `write`, `chat`). The first positional after `set` / `unset` is the scope (`global` or a slug). Values are coerced like YAML literals where obvious (`true` / `false`, integers, floats); otherwise stored as strings. Use `--node` / `-n` to target a node other than the cursor.

```bash
lens pin param set global llm_id fast
lens pin param set write reasoning true
lens pin param unset write reasoning
lens pin param set global temperature 0.9 --node /chapter-1
```

## Sections (`lens section`)

Sections structure the narrative tree by creating child nodes under the cursor.

```bash
lens section intro          # create child node "intro" and open section tag at cursor
lens section intro -p location.tavern
lens section --end         # close the current section (appends summary to parent)
lens section --end -l fast
lens section --end "call out the clue on the napkin"   # optional text: extra instructions for the summary LLM
```

A section creates a `[section:id]: #` annotation in the parent node and moves the cursor into the new child. `lens section --end` appends a summary and the closing tag, then moves the cursor back up.

- **Start:** `lens section <id>` — optional `-p` / `--pin`, `-u` / `--unpin` (repeatable). Add `+` to pin IDs to include linked objects, or `++` for full traversal.
- **End:** `lens section --end` — optional `-l` / `--llm` for the summary LLM. With `--end`, the optional positional argument (same slot as `<id>` when starting) is **not** a section id; it is optional free-text guidance merged into the summary request.

## Collate (`lens collate`)

Carve a section out of already-written prose at an arbitrary node by specifying a line range:

```bash
lens collate intro /chapter-1 10 30
lens collate intro /chapter-1 10 30 -p place.tavern -l fast
lens collate intro /chapter-1 10 30 --summary-guide "emphasize the foreshadowing in dialogue"
```

Arguments: `ID ADDRESS START_LINE END_LINE`

- `ID` — key for the new child node (must not already exist).
- `ADDRESS` — narrative node address (e.g. `/chapter-1`, `my-story/chapter-1`).
- `START_LINE` / `END_LINE` — 1-based, inclusive line range to extract.

Options: `-p` / `--pin`, `-u` / `--unpin` (for summary context), `-l` / `--llm`, `--summary-guide` / `-g` (optional extra instructions for the collate summary LLM).

The selected lines are moved into a new child node, an LLM summary is generated, and the range in the parent is replaced with the section annotation block. Any sub-nodes whose annotations fall entirely within the range are moved into the new section as its own children. The operation is one-shot and fully reversible with `lens rollback`.

The range may include complete annotation blocks, but cannot split one — selecting only the opening or closing tag of an annotation (or only part of its content) is an error.

If any **pinned** KB object in the collate summary crawl carries a `remember.*` tag, the same **Remember** pass described under `lens chat` may run after the summary (see pins on that command).

## Compress (`lens compress`)

The LLM reads the **target** node (the narrative **cursor** by default, or the node given with `--node` / `-n`, same addressing rules as `lens pin kb`), decides whether your description matches a contiguous range, and either calls an internal `compress_collate` tool (verbatim line anchors on the AI-visible body, same idea as `kb_patch`) or answers in plain text without collating. On success it runs the same structural work as `lens collate` at that node’s address (summary, optional Remember pass with pins — see **Collate** above).

```bash
lens compress "the dinner conversation before they leave"
lens compress "opening skirmish" -p place.cave -l fast
lens compress "aside with the merchant" --summary-guide "keep the joke about the scales"
lens compress "tighten this beat" --node /chapter-3/scene-two
```

Arguments: a single **PROMPT** string (required) — what to pull into its own child section.

Options: `-n` / `--node` (narrative address; default cursor), `-p` / `--pin`, `-u` / `--unpin`, `-l` / `--llm`, `--reasoning`, `--summary-guide` / `-g` (passed through to the collate summary step when a range is chosen).

If the model does not call the tool, the CLI prints its explanation (e.g. nothing matched or the span would split a section summary block). Use `lens collate` with explicit line numbers when you need full control.

## AI Operators

AI operators call the configured LLM and write the output into narrative nodes. All operators share these options:

| Option | Short | Purpose |
|--------|-------|---------|
| `--pin ID` | `-p` | Pin a KB object for this call (repeatable) |
| `--unpin ID` | `-u` | Suppress an inherited pin for this call (repeatable) |
| `--llm ID` | `-l` | Override the default LLM |
| `--retry` | `-r` | Discard current output and regenerate |
| `--reasoning` | - | `none`,`low`,`medium`,`high` overrides reasoning amount |

You can also pin KB objects inline by mentioning them as `@type.key` in your prompt — `lens write "describe @person.amy arriving at @place.market"` is equivalent to passing `-p person.amy -p place.market`. Only IDs that exist in the knowledge store are resolved; unknown mentions are ignored.

### Prompt syntax

Prompts for AI operators (`write`, `play`, `edit`, `chat`, `design`, `lens media generate`, etc.) support inline modifiers. These are resolved **before** the LLM (or image API) sees the text.

#### `@` mentions

| Form | Effect |
|------|--------|
| `@type.key` | Pin a KB object for this call (same as `--pin type.key`) |
| `@/path@start:end` or `@narrative/path@start:end` | Quote a line slice from a narrative node into context (`REF['…']` block) |
| `@var:key` | Substitute a string from inherited node `vars` (front matter; see `lens pin var`) |
| `@now` | Current timestamp (project `locale`) |

In the web UI prompt field, node slices can be entered as `@/path start end` or `@narrative/path start end`; the client normalizes them to `@path@start:end` before calling the API.

#### Dice (`@roll`)

Inline dice expressions are evaluated locally ([python-dice](https://github.com/borntyping/python-dice)); the model only sees the rolled result.

| Form | Example |
|------|---------|
| `@roll <expr>` | `@roll d20+5` (no spaces in the expression) |
| `@roll (<expr>)` | `@roll (2d6 + 3)` (spaces allowed inside parentheses) |

A space after `roll` is required. Notation includes `d20`, `2d6`, `4d6h3`, `2d20h1` (advantage), and arithmetic.

```
lens play "I try to sneak past the guard — @roll d20+3 stealth check"
```

Invalid expressions abort the command with an error; the narrative is never written with an unresolved roll.

For tabletop pacing: **`lens play`** with a prompt appends only the player line; use **`lens play --pass`** when you want the GM response in the same invocation. See [RPG / play](../rpg/README.md).

### `lens write`

Streams generated text into the cursor node, appending it inline.

```bash
lens write                          # continue writing (no instruction)
lens write "focus on the weather"   # write with a specific instruction
lens write --retry                  # discard and regenerate with the same config
lens write "new direction"          # discard and regenerate with updated instruction
lens write -p person.amy            # pin a knowledge object for this call
```

`write` records a `[write ... ]: #` annotation in the node file. Calling it again while that annotation is pending continues or retries the same transaction. Provide a new prompt or pins with `--retry` to update the configuration.

### `lens edit`

Proposes an LLM rewrite of a specific line range in a node, or performs a manual in-place replace, staging a claim annotation.

```bash
lens edit /chapter-1 10 20 "make it more tense"
lens edit /chapter-1 10 20 --retry            # regenerate with same instruction
lens edit /chapter-1 10 20 "shorter"          # regenerate with new instruction
lens edit /chapter-1 10 20 "fix it" -p place.inn
lens edit /chapter-1 10 20 "New text" --replace   # replace lines 10–20 directly (no LLM)
```

Arguments: `ADDRESS START_LINE END_LINE [PROMPT]`

- `ADDRESS` — narrative node address (e.g. `/chapter-1`, `my-story/chapter-1`).
- `START_LINE` / `END_LINE` — 1-based, inclusive line range to rewrite.
- `PROMPT` — editing instruction (LLM mode) or replacement text (`--replace` mode). Required for a fresh edit; optional on retry to reuse the previous instruction in LLM mode.

`edit` wraps the selected lines in a claim annotation (`[edit:eSTART_END]: #`) that is staged, then either streams the proposed replacement as an unstaged diff (LLM mode) or applies the provided replacement text directly (`--replace` mode). Use `lens rollback` to cancel, or `lens commit` to accept.

### `lens chat`

Streams dialogue as a specific knowledge-base character (`--voice`). The voice and player objects reach the model through the crawl, in relevant knowledge, without being added to `kb_pin`. Requires an active narrative (`lens use`).

**Character framing:** `--voice` picks the KB character the AI speaks as, together with the chat system prompt (in-character voice and boundaries); `--player` is the character **you** play. After the session is open, when `--voice` / `--player` match the pair recorded in the session’s parent annotation, your `PROMPT` is appended as your character’s line and the bundled instructions bias narration toward **first** person and **second** person toward that counterpart (`chat.with_line_instruction`). Change `--voice` or `--player` and the same text is read as **third-person** stage direction for a one-off beat (e.g. a waiter interrupting a date), not as the other character speaking.

**One-shot (no `--player`):** With `--voice <kb.id>` and optional stage directions, the AI speaks once in the **current** node (inline), like a single in-character beat (descriptions in third person).

**Session (`--player`):** With `--voice` and `--player` (the KB id of the character **you** play), Lens creates a **chat** sub-node under the cursor. Your prompt is treated as stage directions for the opening exchange. Inside that session, later invocations can omit `--player`; plain text is appended as your character’s line (blockquote), then the AI responds as the voiced character. You can pass a new `--voice` on a later call to switch which character the AI voices for a one-off beat.

The `--player` id is merged into crawl context the same way as `--voice` (not written to `kb_pin` unless you add it with `-p`).

**Deprecated `--as` / `--with`:** before #198, chat used `--as` (`-as`) for the voice and `--with` (`-w`) for the player, the opposite of `play --as`. They still work with that meaning, print a deprecation warning, and will be removed in a later release; `--as` then belongs to `play` alone. Stored keys are `voice_kb_id` / `player_kb_id`; legacy keys in existing files keep working (see [configuration](../../docs/configuration.md#params)).

**Remember (durable KB updates when prose is summarized):** When Lens summarizes a block of prose, it can run a short **remember** pass that may call `kb_patch` on specific KB objects you designate.

What you do:

1. **Mark patch targets** — On any KB object you want the remember step to be allowed to edit, add a dot-tag `remember.<name>` (for example `remember.core-memories` on `lore.alice`). Only objects that are **pinned** into the crawl at summarize time count (same pin rules as elsewhere).

2. **Provide optional instructions** — Create a KB object whose id is exactly that tag, e.g. `remember.core-memories`, with the guidance the remember model should follow. If you are trying to update a specific/structured object, stay `remember.<type>` and the system will also give the AI its template.For example to update `location.home` tag it with `remember.location` and the template will be used, plus you can actually create `remember.location` to specific when and what to remember inside a location.

3. **Trigger** — The remember step runs when Lens summarizes session content on close (**`lens chat --end`**, **`lens play --end`**) or when you summarize a section using **`lens section --end`** or  **`lens collate`**. It reads the passage that is about to be compressed, not the whole node. If nothing needs changing, the model leaves objects alone. (operators that use `kb extract` like `design` and `advance` does not use this path since they already manipulate KB items another way)

Only ids that carry a `remember.*` tag are patch targets; `kb_patch` is restricted to that set for that call.

```bash
lens chat --voice npc.innkeeper "warn them about the curfew"
lens chat --voice npc.bob --player pc.amy "Amy corners Bob behind the stables"
lens chat "I never saw the letter."              # inside session: your line, then the voiced character replies
lens chat --voice npc.guard "freeze!"            # mid-session: switch AI voice to the guard
lens chat --retry                                # discard last generation and regenerate
lens chat --end                                  # close session with a short prose summary
lens chat --voice npc.bob --player pc.amy -s alley "opening beat"   # optional sub-node id (--slug / -s)
```

Arguments: `[PROMPT]`

- `PROMPT` — Stage directions for a new or guided exchange (especially with `--player`), your character’s line inside an open session, or the beat for a one-shot. Can be omitted when using only `--end` or `--retry` (see `lens chat --help`).

Options:

- `--voice` — KB id the AI embodies (e.g. `npc.bob`, `companion.mara`). Required for new inline or session calls; inside an open session it can override the voiced character.
- `--player` — KB id of your character; starts (or re-enters explicit) session mode when set together with session handling. After the session exists, you may omit it and Lens continues the active chat session.
- `--as` / `-as`, `--with` / `-w` — deprecated spellings of `--voice` / `--player` (same meaning; warn; hidden from `--help`). Passing both spellings of one role is an error.
- `--slug` / `-s` — Sub-node key for a **new** session (default: auto-generated from characters and prompt). If you pass a bare name, Lens prefixes it with `chat-` when needed. Not used with `--end` or `--retry`.
- `-p` / `--pin`, `-u` / `--unpin`, `-l` / `--llm`, `--reasoning`, `-r` / `--retry` — same ideas as other AI operators.
- With `--end`, an optional `PROMPT` is treated as extra instructions for the session summary LLM (same narrative templates as usual, plus your guidance).

**Flow:** Opening a session writes an unclosed ``[`chat:<id>`]: #`` annotation on the parent and creates the child in one pending transaction (rollback drops the whole session). Inside the child, your lines are stored as Markdown blockquotes with a ``[Name]`` speaker tag (derived from the KB id). One-shot inline uses the chat operator without a sub-node. This command is not dataset-gated.

### `lens play`

Opens a play session sub-node for GM-voice narrative. Each call streams narrative into the session. Use `--end` to close the session.

```bash
lens play "I search the room"               # first call: auto-creates a play sub-node
lens play "I talk to the innkeeper"         # inside session: appends another block
lens play "engage the goblins" --module combat  # activate a rules module
lens play --retry                            # regenerate the last block
lens play --end                              # close the play session
lens play "I roll @roll d20+5"              # append player line only; GM on a later play
lens play --pass                            # GM responds (no new player line)
lens play "I attack" --pass                 # append player line, then GM responds
```

Arguments: `[PROMPT]`

- `PROMPT` — what the player says or does. Required unless using `--end`, `--retry`, or `--pass`. With `--end` only, an optional `PROMPT` is extra instructions for the play-session summary LLM.

Options:

- `--module` / `-m` — rules module key (a KB object under `rules.<key>`, e.g. `combat`, `downtime`). The module is recorded on the session's open annotation. **Repeatable**, and passing it again *replaces* the active set rather than appending. `rules.system` and `rules.rpg` are always auto-pinned.
- `--as` / `-as` — PC key to attribute the prompt to (e.g. `-as alice` → `[ALICE]`); must be a pinned `pc.*`.
- `--retry` — discard the last block and regenerate it.
- `--end` — close the play session and return to the parent node.
- `--pass` — call the GM / LLM to respond. With no `PROMPT`, it generates a GM response based on the current passage. With a `PROMPT`, it first appends the player line, then generates the GM response.

**Flow:** The first call outside a play sub-node auto-generates an ID (e.g. `play-combat-engage-the-goblins`) and creates the sub-node, auto-pinning `rules.system` and `rules.rpg`. Subsequent calls detect that the cursor is already inside a play sub-node and append new inline blocks. Module and pin changes update the front matter in place.

Requires the `rpg` dataset, at least one pinned `pc.*` object (at any ancestor level), and is dataset-gated. Use `lens section` within a play session to nest scope (e.g. a focused combat), then start another `play` call after.

### `lens design`

Opens a KB design workspace. Each call streams an inline response block into a design sub-node. When you are done, `--end` extracts all `kb` blocks from the sub-node into the knowledge store.

```bash
lens design "design a tavern"               # first call: auto-creates a sub-node
lens design "add a secret basement"         # inside design node: appends another block
lens design --module encounter "the ambush" # pin a design module for this session
lens design --retry                         # regenerate the last block
lens design --end                           # extract KB objects and close the session
```

Arguments: `[PROMPT]`

- `PROMPT` — design task. Omit to let the module guide the session.

Options:

- `--module` / `-m` — design module key (a KB object under `design.<key>`, e.g. `encounter`). The module is recorded on the session's open annotation so it resolves into every subsequent call's context, along with its `+` links and its `<key>._template`. **Repeatable:** `--module encounter --module tracker` runs one session against both. Passing `--module` again on a later call *replaces* the active set rather than appending, so the flag always means "these are the modules now"; keys are validated before anything is written.
- `--retry` — discard the last inline block and regenerate it.
- `--end` — close the design session: runs `kb extract` on the full sub-node content, writes inserted/updated KB objects, and appends the closing tag to the parent node.

**Flow:** Both `design` and `play` share the same session pattern (see `SessionOperator`). The first call outside a design sub-node auto-generates an ID (e.g. `design-encounter-the-ambush`) and creates the sub-node with its front matter. Subsequent calls detect that the cursor is already inside a design sub-node and append a new inline block instead of creating another sub-node. Module and pin changes on subsequent calls update the front matter in place.

After `--end` completes, newly inserted and updated KB objects are printed. Use `lens rollback` to undo both the narrative annotation and any KB changes.

### `lens rollback`

Discards the pending operator transaction. The behaviour differs by operator type:

- **Inline operators** (`write`): unstaged changes are discarded (`git checkout -- .`).
- **Mutation operators** (`edit`, `kb edit`): a *compensating transaction* is applied — the staged claim tags are removed and the original text is restored, leaving no trace of the operator in the history.

```bash
lens rollback
```

## Media (`lens media`)

The `lens media` group is only registered when `mount_point` is set in `lens.toml`.

### `lens media attach`

Attach a media file at the narrative cursor. The file must live inside the project's configured `mount_point` directory (see below). The server proxies these files so the web UI can display them.

```bash
lens media attach hero.jpg                 # embed image at cursor
lens media attach sub/clip.mp4             # embed video from a subdirectory
lens media attach docs/brief.pdf           # embed document link
lens media attach hero.jpg --preview       # validate only — print type without writing
lens media attach bg.jpg --fg amy.png      # embed a background+foreground composite (see below)
```

Arguments: `PATH`

- `PATH` — path relative to `mount_point`. Subdirectories are allowed (e.g. `photos/hero.jpg`).

Options:

- `--preview` — validate the file exists and report its type without inserting anything.
- `--fg PATH` — path (relative to `mount_point`) of a foreground image to layer over `PATH` (the background), creating a composite attachment. Both files must be images; not compatible with `--preview`.

Supported file types:

| Type     | Extensions                          | Embed format        |
|----------|-------------------------------------|---------------------|
| image    | `.jpg` `.jpeg` `.png` `.webp` `.gif` | `![name](url)`      |
| video    | `.mp4` `.webm` `.mov` `.avi`        | `<video>` tag       |
| document | `.pdf` `.txt` `.md`                 | `[name](url)` link  |

**Compositing (Visual Novel mode):** tag a media file's sidecar metadata with a top-level `composite: background` or `composite: foreground` key (see the web UI's media metadata panel, or `lens media` metadata routes) to mark it as one layer of a scene. `lens media attach BG --fg FG` embeds both as a single composite attachment (`<div class="lens-vn-composite">…</div>`, containing both images) — VN playback renders the background full-bleed with the foreground centered on top; plain reading mode renders the same pair stacked via CSS. In the web UI, attaching a composite-tagged image from the media carousel prompts you to pick its complementary layer before attaching. CLI direct selection (as above) never prompts — pass `--fg` explicitly or it attaches a single plain file.

### `lens media generate`

Generate images with the configured **`[[image]]`** backend (see your `lens.toml`) and save results under `generated/<slug>/` on the mount.

```bash
lens media generate "a moonlit cliff, oil painting"
lens media generate "portrait" --model flux-pro --aspect 16:9 --size 1k --batch 2 --slug portraits
lens media generate --from generated/my-run/b_1.yaml    # replay params from a batch sidecar; CLI flags override
```

**Positional:** `PROMPT` — required unless `--from` supplies a sidecar with a stored prompt. May include `@` KB mentions like other commands.

**Common options:** `--model` / `-m`, `--aspect` / `-a`, `--size` / `-s`, `--batch` / `-b`, `--slug`, `--negative` / `-n`, `--from` — batch sidecar YAML under the mount (mount-relative or absolute path inside `mount_point`).

**Reference images (`--ref`):** Repeatable. Each value is a **mount-relative** path to an image that already exists on the mount (e.g. a previous output like `generated/my-slug/b_1_r_1.png`). Those files are sent to the image provider as **input** where supported.

- **S3-only:** Reference images work only when `mount_point` is an **`s3://...`** URI (S3-compatible object storage). Lens creates **short-lived presigned HTTPS URLs** so the provider can `GET` the bytes directly from storage. A **local directory** mount cannot be used for `--ref` (there is no URL the provider can fetch).
- **Backend:** Reference images are allowed only when the resolved `[[image]]` API declares support (see `API_CAPABILITIES` on that implementation, e.g. A2E sets `supports_reference_images`). Other APIs omit the feature until implemented.

In the web UI, `--ref` is offered when stats report a cloud mount and `reference_images_supported` (at least one configured backend accepts reference images).

### `lens media tts`

Synthesize speech with the configured **`[[speech]]`** backend for a **narrative node**. Eligible lines become chunks; audio is stored under **`tts-cache/`** on the configured **`mount_point`** (local or S3) and reused when the text for a chunk is unchanged.

```bash
lens media tts /@cursor
lens media tts /chapter-1 --model alt --voice ara --language en
lens media tts /scene-3@12
lens media tts campaign/act-1@5:40
```

**Positional:** `ADDRESS` — narrative node address (required). Append **`@line`** or **`@start:end`** for a physical line slice of that node’s file (see `lens/core/address.py`).

**Options:** `--model` / `-m` (`[[speech]]` id), `--voice` / `-v` (default `eve`), `--language` / `-l` (default `en`), `--silent` — skip `ffplay` after each chunk.

After each chunk is ready, if `ffplay` is on your `PATH` and `--silent` was not passed, Lens runs `ffplay -nodisp -autoexit -i -` (audio piped on stdin).

Requires **`[project] mount_point`** and at least one `[[speech]]` block in `lens.toml` (see **[docs/configuration.md](../../docs/configuration.md)**).

### `lens media composite chromakey`

Removes a chroma-keyed background from an illustration (bordered characters like anime — not photos or semi-transparent subjects) and saves a foreground PNG with an alpha channel, tagged `composite: foreground` (see the `composite` sidecar key documented under [`lens media attach`](#lens-media-attach)). Works best with a flat magenta (`#FF00FF`) background.

The keying math auto-detects the background color and tolerance from the image's corners, but tolerance is the one parameter worth hand-tuning per image. Since the CLI writes straight to the mount, the flow is: run it, look at the saved file, and if the cut isn't clean, re-run with `--core-tol` (each run prints the resolved key/tolerance/dilate values so you know what to override). Re-running against the same destination overwrites it — there's no separate preview step to manage.

```bash
lens media composite chromakey chars/hero.png                             # save chars/hero_fg.png, tag composite: foreground
lens media composite chromakey chars/hero.png --core-tol 30               # not clean? retune and re-run — overwrites hero_fg.png
lens media composite chromakey chars/hero.png --out chars/hero_cut.png    # custom destination
lens media composite chromakey chars/hero.png --key FF00FF --core-tol 30  # skip auto-detection entirely
```

**Positional:** `PATH` — mount-relative path of the chroma-keyed source image.

Options:

- `--key` / `-k` — hex background color to key out (e.g. `FF00FF`); auto-detected from the image corners if omitted.
- `--core-tol` — color-distance tolerance for the confident background core; auto-calibrated if omitted. The one worth hand-tuning on a noisy or unusual input.
- `--residual-thresh` — edge alpha-blend fit tolerance (default `10.0`); rarely needs changing.
- `--dilate-px` — edge zone width in pixels around the background core; auto-scaled to resolution if omitted.
- `--out PATH` — mount-relative destination `.png` path for the saved foreground (default: `<input-stem>_fg.png` next to the source). Re-running with the same destination overwrites it.

**Web UI:** the in-app command bar's `/media-composite chromakey <path>` (with `--key`/`--core-tol`/`--residual-thresh`/`--dilate-px` options, same meanings as above) opens a preview panel instead of saving immediately — it renders the keyed-out image, lets you retune tolerance and re-preview live, and only writes to the mount (tagging `composite: foreground`) when you click Save. Omit `<path>` (or give a folder) to browse the mount and pick a source image instead. The CLI skips that extra step since you can just open the saved file directly.

### Configuring `mount_point`

See **[Configuration — `[project].mount_point`](../../docs/configuration.md#project)** (local vs `s3://`, env vars, attach paths, `--ref` on S3). Use `lens check` to validate.

