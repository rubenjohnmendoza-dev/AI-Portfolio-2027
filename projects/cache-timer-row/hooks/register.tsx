import type { EngineInterface, Register } from 'claude-code'

import { ACTIVE, OFF } from './palette'

type Mode = 'off' | '2h' | '5h'

// One record per session in $.store. `ping` remembers the expiry Claude Code reported just
// before our last ping: while that figure has not moved, the ping's own time is the newer one.
type Saved = {
  mode: Mode
  until: number
  pings: number
  tokensRead: number
  ping: { at: number; reportedExpiry: number } | null
}

type Cache = { expiresAt: number; ttlMs: number; reported: number } | null

const MINUTE = 60_000
const HOUR = 60 * MINUTE
const HOURS: Record<Exclude<Mode, 'off'>, number> = { '2h': 2, '5h': 5 }
const TICK_MS = 15_000
const PING_LEAD_MS = 8 * MINUTE // 52 minutes into a one-hour cache
const PING_MARGIN_MS = MINUTE // never ping in the last minute: a cold cache costs a full re-write
const RETRY_MS = MINUTE
const PING_PROMPT = 'Reply with the single word: ok'
const COMMAND = 'cache-timer'
const KEY_PREFIX = 'session:'

const off = (): Saved => ({ mode: 'off', until: 0, pings: 0, tokensRead: 0, ping: null })

// The module's own variables start over on a reload; session.start reads them back from $.store.
const live = {
  sessionId: '',
  saved: off(),
  cache: null as Cache,
  now: 0,
  note: '',
  shown: '',
  retryAt: 0,
  isPinging: false,
}
let timer: { cancel: () => void } | undefined

const clockTime = (ms: number) => {
  const d = new Date(ms)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const duration = (ms: number) => {
  const total = Math.max(0, Math.floor(ms / MINUTE))
  if (total < 1) return 'under 1 min'
  return total < 60 ? `${total} min` : `${Math.floor(total / 60)} h ${total % 60} min`
}

const countdown = () => {
  if (!live.cache) return 'no cache yet'
  const left = live.cache.expiresAt - live.now
  return left > 0 ? `${duration(left)} left (${clockTime(live.cache.expiresAt)})` : 'expired'
}

const keepWarm = () => {
  const { mode, until, pings } = live.saved
  if (mode === 'off') return ''
  if (live.note) return live.note
  if (live.cache && live.cache.ttlMs < HOUR) return 'keep-warm needs a 1-hour cache'
  if (!live.cache || live.cache.expiresAt <= live.now) return 'keep-warm waits for your next message'
  return `warm until ${clockTime(until)}, ${pings} ping${pings === 1 ? '' : 's'}`
}

async function save($: EngineInterface) {
  const key = KEY_PREFIX + live.sessionId
  if (live.saved.mode === 'off') await $.store.delete(key)
  else await $.store.set(key, live.saved)
}

// Loads this session's record, and drops records of any session whose window has ended.
async function load($: EngineInterface, id: string) {
  live.sessionId = id
  live.saved = off()
  live.note = ''
  live.retryAt = 0
  const now = await $.clock.now()
  for (const key of await $.store.keys()) {
    if (!key.startsWith(KEY_PREFIX)) continue
    const saved = (await $.store.get(key)) as Saved | undefined
    if (!saved || !(saved.until > now)) await $.store.delete(key)
    else if (key === KEY_PREFIX + id) live.saved = saved
  }
}

async function readCache($: EngineInterface): Promise<Cache> {
  const { promptCache } = await $.session.usage()
  if (promptCache?.expiresAt === undefined) return null
  const reported = promptCache.expiresAt
  const ttlMs = promptCache.ttl === '1h' ? HOUR : 5 * MINUTE
  const { ping } = live.saved
  const isPingNewer = ping !== null && ping.reportedExpiry === reported
  return { reported, ttlMs, expiresAt: isPingNewer ? Math.max(reported, ping.at + ttlMs) : reported }
}

async function setMode($: EngineInterface, mode: Mode) {
  // The last ping is kept when the window changes: it still says when the cache expires.
  const { ping } = live.saved
  const until = mode === 'off' ? 0 : (await $.clock.now()) + HOURS[mode] * HOUR
  live.saved = { ...off(), mode, until, ping }
  live.note = ''
  live.retryAt = 0
  await save($)
}

// Re-sends this conversation's last request outside the chat, with one short question. That reads
// the cache, which restarts its hour. It never writes in the chat, and it counts as usage.
async function sendPing($: EngineInterface, cache: NonNullable<Cache>, at: number) {
  const reply = await $.model.fork({ prompt: PING_PROMPT })
  if (!reply.isAnswered && reply.reason === 'nothing-to-fork') {
    live.note = 'keep-warm waits for your next message'
    live.retryAt = at + RETRY_MS
    return
  }
  const { cache_read_input_tokens: read, cache_creation_input_tokens: written } = reply.usage
  if (read + written === 0) {
    live.note = 'last ping failed'
    live.retryAt = at + RETRY_MS
    return
  }
  live.note = ''
  // The window can be switched off or changed while the ping is out: count it on what stands now.
  live.saved = {
    ...live.saved,
    pings: live.saved.pings + 1,
    tokensRead: live.saved.tokensRead + read,
    ping: { at, reportedExpiry: cache.reported },
  }
  if (read < written && live.saved.mode !== 'off') {
    // The cache was already gone, so this ping paid for a re-write. Stop instead of repeating it.
    await setMode($, 'off')
    $.ui.toast('Keep-warm turned off: the cache had already expired when the ping arrived.')
    return
  }
  await save($)
}

async function tick($: EngineInterface) {
  const id = await $.session.id()
  if (id !== live.sessionId) await load($, id)
  live.now = await $.clock.now()
  live.cache = await readCache($)

  const { mode, until } = live.saved
  if (mode !== 'off' && live.now >= until) {
    await setMode($, 'off')
    $.ui.toast('Keep-warm window ended. The cache will now expire normally.')
  }

  const { cache } = live
  const left = cache ? cache.expiresAt - live.now : 0
  const isDue =
    live.saved.mode !== 'off' &&
    cache !== null &&
    cache.ttlMs >= HOUR &&
    left <= PING_LEAD_MS &&
    left > PING_MARGIN_MS &&
    cache.expiresAt < live.saved.until && // already warm to the end of the window: no ping needed
    live.now >= live.retryAt
  if (cache && left > PING_LEAD_MS) live.note = ''

  if (isDue && !live.isPinging) {
    live.isPinging = true
    try {
      await sendPing($, cache, live.now)
    } catch {
      live.note = 'last ping failed'
      live.retryAt = live.now + RETRY_MS
    } finally {
      live.isPinging = false
    }
    live.cache = await readCache($)
  }

  const shown = `${countdown()}|${keepWarm()}|${live.saved.mode}`
  if (shown !== live.shown) {
    live.shown = shown
    $.ui.invalidate('ui.render')
  }
}

async function choose($: EngineInterface, mode: Mode) {
  await setMode($, mode)
  await tick($)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: COMMAND,
      description: 'Prompt cache countdown and keep-warm: 2h, 5h, off, or status',
      argumentHint: '[2h | 5h | off | status]',
      immediate: true,
    })
    await tick($)
    timer?.cancel()
    timer = $.clock.every(TICK_MS, () => void tick($).catch(() => undefined))
    return next(e)
  })

  // Claude Code says when the cache's figures move, so the countdown restarts with each reply.
  on('session.measure', { changed: 'promptCache' }, async ($, e, next) => {
    await tick($)
    return next(e)
  })

  on('command.run', { command: COMMAND }, async ($, e) => {
    const word = e.args.trim().toLowerCase()
    if (word === 'off' || word === '2h' || word === '5h') await choose($, word)
    else if (word === 'on') await choose($, '2h')
    else if (word === '' || word === 'status') await tick($)
    else return { text: 'Use /cache-timer 2h, /cache-timer 5h, /cache-timer off or /cache-timer status.' }

    const { mode, pings, tokensRead } = live.saved
    const lines = [`Cache: ${countdown()}`, `Keep-warm: ${mode === 'off' ? 'off' : `${mode}, ${keepWarm()}`}`]
    if (pings > 0) lines.push(`Pings read ${Math.round(tokensRead / 1000)}k tokens from the cache. They count toward your usage.`)
    return { text: lines.join('\n') }
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const rest = await next(e)
    if (e.props.hasSurvey) return rest

    // Claude Code gives each mod its own row and stacks them, so `rest` is normally just its empty
    // placeholder, which must not be nested. Anything a mod drew beneath this one is kept.
    const below = rest && (rest as { type?: string }).type !== 'engine' ? rest : null
    const { Box, Button, Text } = $.ui.resolve(e)
    const { mode } = live.saved
    const look = mode === 'off' ? OFF : ACTIVE
    // Drawn as chips with their own fill: a surface's native button follows the theme, and could
    // lose its contrast on the tinted row.
    const button = (value: Mode, label: string) => {
      const isSelected = mode === value
      const colors = isSelected ? look.selected : look.chip
      return (
        <Button key={`keep-${value}`} label={label} plain onPress={() => choose($, value)}>
          <Box backgroundColor={colors.background} paddingX={1}>
            <Text color={colors.text} bold={isSelected}>{label}</Text>
          </Box>
        </Button>
      )
    }
    // One line always: the buttons keep their size, and a narrow window cuts the details instead.
    const row = (
      <Box flexDirection="row" flexWrap="nowrap" alignItems="center" columnGap={1} paddingX={1} backgroundColor={look.background}>
        <Box flexShrink={0}><Text>{look.icon}</Text></Box>
        <Box flexGrow={1} flexShrink={1} minWidth={0} overflow="hidden">
          <Text color={look.text} wrap="truncate-end">
            Cache: {countdown()}
            <Text color={look.detail}> · {keepWarm() || 'keep-warm off'}</Text>
          </Text>
        </Box>
        <Box flexShrink={0} flexWrap="nowrap" columnGap={1}>
          {button('off', 'Off')}
          {button('2h', '2 hours')}
          {button('5h', '5 hours')}
        </Box>
      </Box>
    )
    return below ? <Box flexDirection="column">{row}{below}</Box> : row
  })
}
