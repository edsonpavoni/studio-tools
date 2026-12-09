globalThis.fetch = async (u) => { console.log("FETCH BLOCKED", String(u)); throw new Error("offline") }
await import("./togl.mjs")
