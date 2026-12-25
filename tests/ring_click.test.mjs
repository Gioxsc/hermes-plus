// Tests the ring click (ghUPressSignin) against a mock of the Providers page.
// Signed-out providers only show up after "Other providers" is pressed, as in the app.
// Run: node tests/ring_click.test.mjs
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'

const pluginPath = process.argv[2] || fileURLToPath(new URL('../desktop/plugin.js', import.meta.url))
const src = readFileSync(pluginPath, 'utf8')
const a = src.indexOf('const ghUText = ')
const b = src.indexOf('\n}', src.indexOf('async function ghUPressSignin')) + 2
assert.ok(a > 0 && b > a, 'ghUText/ghUPressSignin not found in plugin.js')
const code = src.slice(a, b)

function el(cls, text, { button = true, onClick } = {}) {
  const btn = button ? { disabled: false, clicked: 0, matches: () => false, click() { this.clicked++; onClick?.() } } : null
  return {
    cls, textContent: text, btn,
    matches: () => false,
    querySelector: sel => (sel === 'button' ? btn : null),
  }
}

function page(scene) {
  let expanded = false
  const featured = el('row', 'Nous Portal Free tier')
  const claude = el('row', 'Claude Code (subscription) Connected')
  const others = [
    el('row', 'ChatGPT or Codex Subscription Sign in with your ChatGPT plan'),
    el('row', 'Sign in with Google (AI Ultra) Browser sign-in'),
    el('row', 'Anthropic Account Browser sign-in'),
  ]
  const more = el('row action', 'Other providers', { onClick: () => { expanded = !expanded } })
  const document = {
    querySelectorAll(sel) {
      if (scene === 'empty') return []
      assert.ok(sel.startsWith('.portal-provider-row:not'))
      return [featured, claude, ...(expanded ? others : [])]
    },
    querySelector(sel) { return sel === '.portal-provider-row-action button' && scene !== 'empty' ? more.btn : null },
  }
  return { document, others, claude, more }
}

async function run(scene, words) {
  const pg = page(scene)
  // setTimeout shim: polls every 1 ms instead of 250 ms, so the test runs fast.
  const fn = new Function('document', 'setTimeout', `${code}; return ghUPressSignin`)(pg.document, (f) => setTimeout(f, 1))
  const ok = await fn(words, () => true)
  return { ok, ...pg }
}

let green = 0
const clicks = r => r.others.map(o => o.btn.clicked).concat(r.claude.btn.clicked)

// 1. Gemini: behind "Other providers", found by the sign-in label
let r = await run('portal', ['Sign in with Google (AI Ultra)', 'Google AI Ultra plan', 'Google AI Ultra', 'Gemini'])
assert.equal(r.ok, true); assert.equal(r.more.btn.clicked, 1); assert.deepEqual(clicks(r), [0, 1, 0, 0]); green++

// 2. ChatGPT: name from the backend
r = await run('portal', ['ChatGPT or Codex Subscription', 'ChatGPT', 'Codex'])
assert.equal(r.ok, true); assert.deepEqual(clicks(r), [1, 0, 0, 0]); green++

// 3. No account info: keywords only ("Google AI Ultra" has to match "Google (AI Ultra)")
r = await run('portal', ['Google AI Ultra', 'Gemini'])
assert.equal(r.ok, true); assert.deepEqual(clicks(r), [0, 1, 0, 0]); green++

// 4. Page without provider rows (an app update changed the DOM): no click, false after ~8 s of polling
r = await run('empty', ['ChatGPT'])
assert.equal(r.ok, false); assert.equal(r.more.btn.clicked, 0); assert.deepEqual(clicks(r), [0, 0, 0, 0]); green++

console.log(`ring_click: ${green}/4 OK`)
