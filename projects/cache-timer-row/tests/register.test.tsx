import { expect, mock, test } from 'claude-code/testing'

import { ACTIVE, OFF } from '../hooks/palette'

const MIN = 60_000
const START = 1_800_000_000_000
const BAND = {
  plugin: 'cache-timer-row',
  component: 'AbovePrompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 10,
    bodyColumns: 100,
    scroll: { offset: 0, bodyRows: 10 },
    view: {},
  },
} as const

// Stands in for Claude Code: a one-hour cache written at START, and a clock the test moves.
function world(on: any, options: { ttl?: '5m' | '1h'; reply?: any; store?: Record<string, unknown>; session?: string } = {}) {
  const clock = mock.clock(on, { now: START })
  mock.store(on, options.store)
  const ttl = options.ttl ?? '1h'
  const w = {
    clock,
    ttl,
    forks: [] as number[],
    prompts: [] as string[],
    toasts: [] as string[],
    submits: 0,
    expiresAt: (START + (ttl === '1h' ? 60 : 5) * MIN) as number | undefined,
    reply: options.reply ?? { isAnswered: true, text: 'ok', usage: usage(100_000, 50) },
  }
  on('session.id', () => ({ value: options.session ?? 's1' }))
  on('session.usage', () => ({
    value: {
      startedAt: START,
      context: { window: 200_000 },
      rateLimits: [],
      ...(w.expiresAt === undefined ? {} : { promptCache: { isWarm: true, expiresAt: w.expiresAt, ttl } }),
    },
  }))
  on('model.fork', (_: unknown, e: { prompt: string }) => {
    w.forks.push(Math.round((clock.now() - START) / MIN))
    w.prompts.push(e.prompt)
    return { value: w.reply }
  })
  on('prompt.submit', () => { w.submits++; return { value: {} } })
  on('command.register', () => ({ value: { command: 'cache-timer' } }))
  on('ui.toast', (_: unknown, e: { text: string }) => { w.toasts.push(e.text); return { value: undefined } })
  on('session.start', (_: unknown, e: { cwd: string }) => ({ cwd: e.cwd }))
  return w
}

const usage = (read: number, written: number) => ({
  input_tokens: 1,
  output_tokens: 1,
  cache_read_input_tokens: read,
  cache_creation_input_tokens: written,
})
const start = ($: any) => $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
const run = ($: any, args: string) => $.command.run({ command: 'cache-timer', args })
// Moves in steps, as a real clock would, so each 15-second check sees its own time.
async function pass(w: { clock: { advance: (ms: number) => Promise<void> } }, minutes: number) {
  for (let i = 0; i < minutes * 2; i++) await w.clock.advance(MIN / 2)
}

test('off by default: never pings', async ($, on) => {
  const w = world(on)
  await start($)
  await pass(w, 70)
  expect(w.forks.length).toBe(0)
  expect((await run($, 'status')).text).toContain('Keep-warm: off')
})

test('2h: pings at 52 and 104 minutes, then turns itself off', async ($, on) => {
  const w = world(on)
  await start($)
  await run($, '2h')
  await pass(w, 240)
  expect(w.forks).toEqual([52, 104])
  expect(w.toasts.length).toBe(1)
  expect(w.submits).toBe(0)
  expect((await run($, '')).text).toContain('Keep-warm: off')
})

test('5h: five pings keep the cache warm to the end of the window', async ($, on) => {
  const w = world(on)
  await start($)
  await run($, '5h')
  await pass(w, 400)
  expect(w.forks).toEqual([52, 104, 156, 208, 260])
})

test('off stops the pings', async ($, on) => {
  const w = world(on)
  await start($)
  await run($, '5h')
  await pass(w, 60)
  await run($, 'off')
  await pass(w, 120)
  expect(w.forks).toEqual([52])
})

test('a reply from you restarts the countdown and delays the ping', async ($, on) => {
  const w = world(on)
  await start($)
  await run($, '2h')
  await pass(w, 40)
  w.expiresAt = START + 100 * MIN
  await pass(w, 45)
  expect(w.forks.length).toBe(0)
  await pass(w, 10)
  expect(w.forks).toEqual([92])
})

test('never pings a cache that expired while the PC slept', async ($, on) => {
  const w = world(on)
  await start($)
  await run($, '5h')
  await w.clock.advance(70 * MIN)
  w.forks.length = 0 // a jump replays the timers that came due on the way; judge from here on
  w.expiresAt = START + 60 * MIN - 1
  await pass(w, 30)
  expect(w.forks.length).toBe(0)
  expect((await run($, '')).text).toContain('expired')
})

test('a five-minute cache is never pinged', async ($, on) => {
  const w = world(on, { ttl: '5m' })
  await start($)
  expect((await run($, '2h')).text).toContain('needs a 1-hour cache')
  await pass(w, 10)
  expect(w.forks.length).toBe(0)
})

test('nothing to fork: waits, and never writes in the chat', async ($, on) => {
  const w = world(on, { reply: { isAnswered: false, reason: 'nothing-to-fork' } })
  await start($)
  await run($, '2h')
  await pass(w, 55)
  expect((await run($, '')).text).toContain('waits for your next message')
  expect(w.submits).toBe(0)
})

test('a failing ping retries at most once a minute, and stops when the cache is cold', async ($, on) => {
  const w = world(on, { reply: { isAnswered: false, reason: 'api-error', status: 529, usage: usage(0, 0) } })
  await start($)
  await run($, '2h')
  await pass(w, 90)
  expect(w.forks.length > 1 && w.forks.length <= 7).toBe(true)
  expect(Math.max(...w.forks) < 60).toBe(true)
})

test('a ping that finds the cache cold turns keep-warm off', async ($, on) => {
  const w = world(on, { reply: { isAnswered: true, text: 'ok', usage: usage(0, 100_000) } })
  await start($)
  await run($, '5h')
  await pass(w, 200)
  expect(w.forks.length).toBe(1)
  expect(w.toasts[0]).toContain('already expired')
})

test('the choice is restored from the store; ended windows are cleared', async ($, on) => {
  const saved = (until: number) => ({ mode: '5h', until, pings: 1, tokensRead: 5, ping: null })
  world(on, { store: { 'session:s1': saved(START + 200 * MIN), 'session:old': saved(START - 1) } })
  await start($)
  expect((await run($, '')).text).toContain('Keep-warm: 5h')
})

test('another session\'s window is not picked up', async ($, on) => {
  world(on, { session: 's2', store: { 'session:s1': { mode: '5h', until: START + 200 * MIN, pings: 0, tokensRead: 0, ping: null } } })
  await start($)
  expect((await run($, '')).text).toContain('Keep-warm: off')
})

test('unknown words change nothing', async ($, on) => {
  world(on)
  await start($)
  expect((await run($, '9h')).text).toContain('Use /cache-timer')
  expect((await run($, '')).text).toContain('Keep-warm: off')
})

test('the row shows the countdown and three working buttons on every surface', async ($, on) => {
  world(on)
  await start($)
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...BAND, surface } as any)
    expect(await ui.find({ type: 'Text', text: /60|1 h 0 min left/ })).toBeDefined()
    expect((await ui.findAll({ type: 'Button' })).length).toBe(3)
    await ui.press({ key: 'keep-5h' } as any)
    expect((await run($, '')).text).toContain('Keep-warm: 5h')
    await ui.press({ key: 'keep-off' } as any)
    expect((await run($, '')).text).toContain('Keep-warm: off')
    await ui.unmount()
  }
})

const improveRow = ($: any, e: any) => {
  const { Button } = $.ui.resolve(e)
  return <Button key="improve" label="✨ Improve prompt" onPress={() => undefined} />
}

test('another mod\'s own row is stacked with this one by Claude Code', async ($, on) => {
  world(on)
  on('ui.render', { component: 'AbovePrompt' }, improveRow)
  await start($)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' } as any)
  expect((await ui.findAll({ type: 'Button' })).length).toBe(4)
  await ui.unmount()
})

test('content a mod draws into this row, beneath it, is kept', async ($, on) => {
  world(on)
  on('ui.render', { component: 'AbovePrompt', plugin: 'cache-timer-row' }, improveRow)
  await start($)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' } as any)
  expect((await ui.findAll({ type: 'Button' })).length).toBe(4)
  await ui.unmount()
})

test('yields the row to a survey', async ($, on) => {
  world(on)
  await start($)
  const ui = await $.ui.mount({ ...BAND, props: { ...BAND.props, hasSurvey: true }, surface: 'desktop' } as any)
  expect((await ui.findAll({ type: 'Button' })).length).toBe(0)
  await ui.unmount()
})

test('the icon and background follow the mode', async ($, on) => {
  world(on)
  await start($)
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...BAND, surface } as any)
    const expectLook = async (look: typeof ACTIVE, other: typeof ACTIVE) => {
      expect(await ui.find({ type: 'Text', text: look.icon })).toBeDefined()
      expect(await ui.find({ type: 'Text', text: other.icon })).toBeUndefined()
      const fills = (await ui.findAll({ type: 'Box' })).map((b: any) => b.props?.backgroundColor)
      expect(fills.includes(look.background)).toBe(true)
      expect(fills.includes(other.background)).toBe(false)
      // Exactly one button is drawn as the selected one.
      expect(fills.filter((f: string) => f === look.selected.background).length).toBe(1)
    }
    await expectLook(OFF, ACTIVE)
    for (const key of ['keep-2h', 'keep-5h']) {
      await ui.press({ key } as any)
      await expectLook(ACTIVE, OFF)
    }
    await ui.press({ key: 'keep-off' } as any)
    await expectLook(OFF, ACTIVE)
    await ui.unmount()
  }
})

test('the row stays on one line', async ($, on) => {
  world(on)
  await start($)
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' } as any)
  const boxes = (await ui.findAll({ type: 'Box' })).map((b: any) => b.props ?? {})
  expect(boxes.some((p: any) => p.backgroundColor === OFF.background && p.flexWrap === 'nowrap')).toBe(true)
  expect(boxes.some((p: any) => p.flexWrap === 'wrap' || p.flexDirection === 'column')).toBe(false)
  expect((await ui.find({ type: 'Text', text: /Cache:/ }) as any)?.props?.wrap).toBe('truncate-end')
  await ui.unmount()
})

// WCAG 2 contrast ratio of two six-digit hex colors.
function contrast(a: string, b: string) {
  const luminance = (hex: string) => {
    const [r, g, bl] = [1, 3, 5].map(i => {
      const c = parseInt(hex.slice(i, i + 2), 16) / 255
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
    }) as [number, number, number]
    return 0.2126 * r + 0.7152 * g + 0.0722 * bl
  }
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number]
  return (hi + 0.05) / (lo + 0.05)
}

test('all text and button labels are readable on their background', () => {
  for (const look of [ACTIVE, OFF]) {
    for (const [text, background] of [
      [look.text, look.background],
      [look.detail, look.background],
      [look.chip.text, look.chip.background],
      [look.selected.text, look.selected.background],
    ] as const) {
      expect(contrast(text, background) >= 4.5).toBe(true)
    }
  }
})
