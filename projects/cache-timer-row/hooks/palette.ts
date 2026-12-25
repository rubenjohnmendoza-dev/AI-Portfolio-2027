// Fixed colors rather than theme keys: the row brings its own background, so its text must not
// follow a light or dark theme. The tests hold every pair to a contrast of at least 4.5:1.
export type Look = {
  icon: string
  background: string
  text: string
  detail: string
  chip: { background: string; text: string }
  selected: { background: string; text: string }
}

export const ACTIVE: Look = {
  icon: '🔥',
  background: '#5c2a0e',
  text: '#fff3e6',
  detail: '#f2c9a8',
  chip: { background: '#7d3c17', text: '#fff3e6' },
  selected: { background: '#ffb066', text: '#2b1204' },
}

// 💤 and not ❄️: the snowflake is two code points, which some terminals draw one cell too narrow.
export const OFF: Look = {
  icon: '💤',
  background: '#1f2733',
  text: '#e6ebf2',
  detail: '#aab6c6',
  chip: { background: '#334155', text: '#e6ebf2' },
  selected: { background: '#cbd5e1', text: '#111827' },
}
