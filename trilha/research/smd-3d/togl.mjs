import { convertCircuitJsonToGltf } from "circuit-json-to-gltf"
import fs from "node:fs"
const [inp, out, models] = process.argv.slice(2)
const cj = JSON.parse(fs.readFileSync(inp, "utf8"))
const t = Date.now()
const glb = await convertCircuitJsonToGltf(cj, { format: "glb", includeModels: models !== "0", boardTextureResolution: 1024 })
fs.writeFileSync(out, Buffer.from(glb))
console.log("wrote", out, glb.byteLength, "bytes in", Date.now() - t, "ms")
