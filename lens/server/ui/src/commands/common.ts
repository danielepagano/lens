// ---- CLI Payload Type System ----
import type { Stats } from '../services/api'

export type CliPayloadType = 'flag' | 'string' | 'slug' | 'kb-id' | 'address' | 'line' | 'int' | 'prompt' | 'file-path'

// Commands like write always append at cursor, edit never does, pin does by default but can be overriden, etc. 
export type CliCommandCursorTarget = 'always' | 'never' | 'can-override'

export type OptionGuardClause =
  | { statEq: { key: keyof Stats; value: string | boolean | null } }
  | { statNeq: { key: keyof Stats; value: string | boolean | null } }
  | { optionTrue: string }
  | { allOptionsTrue: string[] }
  | { anyOptionsTrue: string[] }

export type OptionGuard = {
  allOf?: OptionGuardClause[]
  anyOf?: OptionGuardClause[]
}

export interface CliOptionAvailability {
  require?: OptionGuard
  hideWhen?: OptionGuard
  /** When true and the active slot is prompt/string: skip only `hideWhen` (peer flags), not `require` (stats). */
  skipWhenPromptOrStringSlot?: boolean
}

export interface CliPayload {
  name: string
  hint?: string
  valueType?: CliPayloadType  // default: 'flag'
  slugSource?: string         // comma-separated static list OR data from stats (e.g. '[stats.available_llms])')
  repeatable?: boolean
  required?: boolean
  default?: string            // if set, pre-fill the selection with a value
  exclude?: string[]          // kb-id values to exclude from suggestions (e.g. auto-pinned modules)
  availability?: CliOptionAvailability
  /** Deprecated spelling kept for parity with the CLI: accepted, never suggested. Value says what to use instead. */
  deprecated?: string
}

// ---- Operator slugs ----

/** Operators always available (module names under `lens/core/operators/`). */
export const CORE_OPERATOR_SLUGS = [
  'write',
  'edit',
  'section',
  'collate',
  'compress',
  'design',
  'chat',
] as const

/** Operators unlocked by a dataset: slug → the dataset that provides it. */
export const DATASET_OPERATOR_SLUGS: Record<string, string> = {
  play: 'rpg',
  advance: 'rpg',
}

/** Operator slugs selectable in the current project, core first. */
export function availableOperatorSlugs(stats: Stats | null): string[] {
  const datasets = stats?.current_datasets ?? []
  const gated = Object.entries(DATASET_OPERATOR_SLUGS)
    .filter(([, dataset]) => datasets.includes(dataset))
    .map(([slug]) => slug)
  return [...CORE_OPERATOR_SLUGS, ...gated]
}

// ---- Parsed arguments ----

export interface ParsedArgs {
  positional: Record<string, string | string[]>
  options: Record<string, string | boolean | string[]>
}

// ---- Command definition ----

export interface CommandDefinition {
  trigger: string
  group: string
  cursorTargeting: CliCommandCursorTarget
  hint?: string
  positional?: CliPayload[]
  options?: CliPayload[]
  requiresDataset?: string
  deferOptionChipsUntilRequiredMet?: boolean
  mutuallyExclusiveOptions?: string[][]
}

// ---- Handler types ----

export interface CommandContext {
  setBusyMessage(message: string | null): void
  onDone?: () => Promise<void>
  navigate?: (addr: string) => Promise<void>
  /** Update URL (and exit inline edit) without fetching — used during SSE target so stale GETs cannot overwrite post-op refresh. */
  syncLocation?: (addr: string) => void
  args: ParsedArgs
  /**
   * A trigger this one submission fires (set by the offer button, consumed by
   * the next submit). The operator still runs from the typed line; the slug
   * only names the session `<trigger>-tr`, exactly as the CLI's offer prompt does.
   */
  trigger?: string
}

export interface CommandResult {
  clearInput: boolean
}

export type CommandHandler = (
  command: string,
  payload: string,
  ctx: CommandContext
) => Promise<CommandResult>

export interface CommandModule {
  commands: (stats: Stats) => CommandDefinition[]
  handler: CommandHandler
}

const FRIENDLY_NODE_SLICE_MENTION_RE =
  /(^|\s)@((?:\/[a-zA-Z0-9_-]+(?:\/[a-zA-Z0-9_-]+)*|[a-zA-Z0-9_-]+\/[a-zA-Z0-9_-]+(?:\/[a-zA-Z0-9_-]+)*)\s+(\d+)\s+(\d+))(?=\s|$)/g

/**
 * Normalize a narrative address for CLI/API: trim trailing slashes.
 * - Nav form (`story/chapter`) — first segment is the narrative slug — is passed through unchanged.
 * - Bare segment (`chapter`) becomes `/chapter` (display form: path under active narrative).
 */
export function normalizeAddress(addr: string | undefined): string | undefined {
  if (!addr) return undefined
  const normalized = addr.replace(/\/+$/, '')
  if (!normalized) return '/'
  if (normalized.startsWith('/')) return normalized
  if (normalized.includes('/')) return normalized
  return '/' + normalized
}

/**
 * Convert a normalized address to the nav string used by `currentAddress` / `getNode` (e.g. `story/chapter-1`).
 * Display-relative paths (`/scene`) are prefixed with the active narrative root slug.
 */
export function addressToNavAddress(normalized: string, narrativeRoot: string): string {
  if (normalized.includes('/') && !normalized.startsWith('/')) {
    return normalized
  }
  if (normalized === '/' || normalized === '') {
    return narrativeRoot
  }
  if (normalized.startsWith('/')) {
    return narrativeRoot + normalized
  }
  return narrativeRoot + '/' + normalized
}

export function normalizePromptNodeSliceMentions(prompt: string | undefined): string | undefined {
  if (!prompt) return prompt
  return prompt.replace(FRIENDLY_NODE_SLICE_MENTION_RE, (_match, prefix: string, whole: string, start: string, end: string) => {
    const segments = whole.trim().split(/\s+/)
    const address = segments[0]
    if (!address) return _match
    return `${prefix}@${address}@${start}:${end}`
  })
}

/**
 * Repeated `--module` values as bare keys — `module_keys` in `lens/cli/options.py`.
 *
 * Accepts the key (`encounter`) or the canonical id (`design.encounter`), drops
 * blanks and collapses duplicates, so a line typed for the CLI means the same
 * thing here.
 */
export function moduleKeys(raw: unknown, prefix: string): string[] {
  const values = Array.isArray(raw) ? raw : typeof raw === 'string' ? [raw] : []
  const keys: string[] = []
  for (const value of values) {
    if (typeof value !== 'string') continue
    let key = value.trim()
    if (key.startsWith(prefix)) key = key.slice(prefix.length)
    if (key && !keys.includes(key)) keys.push(key)
  }
  return keys
}
