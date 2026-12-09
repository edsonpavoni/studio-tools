// offline: serve model URLs from a local cache dir keyed by URL path basename
import fs from "node:fs"; import path from "node:path"
const CACHE = process.env.MODEL_CACHE
const realFetch = globalThis.fetch
globalThis.fetch = async (u, o) => {
  const f = path.join(CACHE, new URL(String(u)).pathname.split("/").pop())
  if (fs.existsSync(f)) return new Response(fs.readFileSync(f))
  if (process.env.OFFLINE) throw new Error("offline miss " + u)
  const r = await realFetch(u, o); const b = Buffer.from(await r.arrayBuffer()); fs.writeFileSync(f, b); return new Response(b)
}
await import("./togl.mjs")
