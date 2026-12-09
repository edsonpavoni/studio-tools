# trilha · tools

Outside programs that trilha runs as separate processes. None of their code is linked into trilha. Copied in on 2026-11-04 from the forks' private folders, so trilha no longer depends on those folders.

## fastroute 0.1.14: the default ghost engine

- **File.** `fastroute-0.1.14/fastroute` (macOS arm64, 4.5 MB).
- **Who runs it.** `fastghost.py` runs it as a subprocess: a `.dsn` goes in and a `.ses` comes out.
- **Source.** The source tarball of release v0.1.14 (tag of 2026-10-13) from `github.com/parisxmas/fastroute`.
  - Tarball sha256: `32e4ccb08329b2dfce35f95bd1b8d28f0804bd73b59409887fd74a6ccf5c28d0`.
- **Build.** Built on this Mac by the trilha-fastroute fork, with `cargo build --release -p fastroute --locked` (Rust 1.99.1, `~/.rustup` stable).
  - The source tarball and build log were deleted in the 2026-11-04 cleanup. To rebuild, fetch tag v0.1.14 of github.com/parisxmas/fastroute (tarball sha256 in the fork notes: 32e4ccb0…) and build as above. The binary only runs as a subprocess; nothing of it is linked into trilha.
- **Binary sha256.** `f83633feee2fa112f43a78a5a6c2eba51c0e980305cb41b759e2df4a173bdbe6`.
  - Checked when it was copied in. `fastroute --version` prints `fastroute 0.1.14`.
- **Licence.** fastroute is **GPL-3.0**. It is a derivative of Freerouting, and its `LICENSE` and `NOTICE` are beside the binary.
  - trilha only runs it as a separate program and never links or copies its code.
  - If this folder is ever shared outside the studio, the source tarball above must go with it, as the GPL requires.
- **Moving it.** `TRILHA_FASTROUTE_TOOLS=<dir>` points `fastghost.py` at another tools folder.

## Freerouting 2.5.0: not copied

- The `freerouting` and `freerouting-j` engines need `freerouting-2.5.0.jar` (64 MB, GPL-3.0) and Homebrew's OpenJDK.
  - The jar's sha256 is `f6f51bb02245e8e717f9359bd260cc9c5c0b1bc0acc8b7cb2cd5b8ffeb5de3c7`, from the official v2.5.0 release.
- The jar was left out of Dropbox because it lost to fastroute on every board measured: gambiarra 28/31 and rev3 105/134.
- Without the jar, those two engines refuse with a clear message.
- To use them:
  - The jar was deleted in the 2026-11-04 cleanup (only the fastroute engine is installed). To use Freerouting again, download freerouting-2.5.0.jar from the official release and set `TRILHA_FREEROUTING_JAR=<path>`.
  - Or copy the jar to `tools/freerouting-2.5.0/freerouting-2.5.0.jar`.
- The native Freerouting CLI crashes on every board here, so it is not used.

## krt-wasm 0.1.9, patched: the `krt` engine and /place

- `@tscircuit/krt-wasm` 0.1.9 (MIT) is rebuilt with `krt-wasm-0.1.9-dedupe/dedupe.patch`, 8 lines in `rust_router/src/wasm.rs`.
  - The patch skips a route strategy whose plan equals one already tried.
  - The traces are identical, and a failing pair costs about a quarter of the time.
- **Where it lives.** It is installed in `node_modules/@tscircuit/krt-wasm/pkg-node/`.
  - The original npm build is beside it in `pkg-node.orig/`.
  - To undo: `rm -rf pkg-node && mv pkg-node.orig pkg-node`.
- **Caution.** A fresh `npm i` puts back the unpatched build.
  - That costs speed only, never correctness.
  - The patched build lives in trilha's own `node_modules/@tscircuit/krt-wasm/pkg-node/` (the original beside it as `pkg-node.orig`); `dedupe.patch` here is the source change. A fresh `npm i` drops the patch.
