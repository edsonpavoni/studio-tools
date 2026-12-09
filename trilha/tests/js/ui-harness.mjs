// ui-harness.mjs · pulls named pure functions out of ui.html's one <script> and runs them in a vm
// context, so they are tested as the page has them, with no copy and no DOM. The page loads
// nothing new (server.py serves an allowlist of files, a geom2d.js beside the page would 404).
//
//   const ui = loadUi(['rdp', 'smooth', 'applyMoves'], { B, moves })   // ui.rdp(...), ui.ctx.B
//
// A function is found as `function NAME(` at the start of a line, or `const NAME = ` for a
// one-line arrow; its body is brace-matched with strings, template literals and comments skipped.

import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import { fileURLToPath } from 'node:url'

export const TRILHA = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')

export function pageScript(file = path.join(TRILHA, 'ui.html')) {
  const html = fs.readFileSync(file, 'utf8')
  const blocks = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1])
  if (!blocks.length) throw new Error('no inline <script> in ' + file)
  return blocks.join('\n')
}

// index just past the brace that closes the one opened at `open` (s[open] === '{')
function closeBrace(s, open) {
  let depth = 0
  const tmpl = []                       // brace depth at which each open template literal resumes
  for (let i = open; i < s.length; i++) {
    const ch = s[i], nx = s[i + 1]
    if (ch === '/' && nx === '/') { i = s.indexOf('\n', i); if (i < 0) break; continue }
    if (ch === '/' && nx === '*') { i = s.indexOf('*/', i + 2) + 1; continue }
    if (ch === '"' || ch === "'") { for (i++; i < s.length && s[i] !== ch; i++) if (s[i] === '\\') i++; continue }
    if (ch === '`' || (ch === '}' && tmpl.length && tmpl[tmpl.length - 1] === depth)) {
      if (ch === '}') tmpl.pop()
      for (i++; i < s.length; i++) {      // inside a template literal
        if (s[i] === '\\') { i++; continue }
        if (s[i] === '`') break
        if (s[i] === '$' && s[i + 1] === '{') { tmpl.push(depth); i++; break }
      }
      continue
    }
    if (ch === '{') depth++
    else if (ch === '}') { depth--; if (depth === 0) return i + 1 }
  }
  throw new Error('unbalanced braces from ' + open)
}

export function extract(src, name) {
  const fn = new RegExp(`^function ${name}\\s*\\(`, 'm').exec(src)
  if (fn) return src.slice(fn.index, closeBrace(src, src.indexOf('{', src.indexOf(')', fn.index))))
  const k = new RegExp(`^const ${name}\\s*=.*$`, 'm').exec(src)
  if (k) return k[0]
  throw new Error(`ui.html has no function ${name}`)
}

export function loadUi(names, globals = {}) {
  const src = pageScript()
  const code = names.map((n) => extract(src, n)).join('\n\n') +
    '\n;(' + JSON.stringify(names) + ').forEach(n => { try { __out[n] = eval(n) } catch (e) {} });'
  const ctx = vm.createContext({ Math, JSON, Object, Array, Number, String, Set, Map, __out: {}, ...globals })
  vm.runInContext(code, ctx, { filename: 'ui.html (extracted)' })
  return { ...ctx.__out, ctx }
}
