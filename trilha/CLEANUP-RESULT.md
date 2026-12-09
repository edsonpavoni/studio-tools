# CLEANUP-RESULT · CLEANUP-PLAN applied in staging (2026-11-04, 08:43–09:25)

`studio/trilha-stage4` is an APFS clone (`cp -c -R`) of live `studio/trilha` made at 08:43, after the three merges (A+B, envelope, search). Every change below was made in this copy only.

**Not touched:**
- live `studio/trilha` and port 8481 (no edit, no restart, no request);
- `studio/cravado`, `studio/oraculo`, every board folder;
- the docs session's README / FILES / CHANGELOG / BACKLOG (and their `.html` twins);
- the other studio folders (`trilha-stage2/3/5`, `trilha-envelope`, `trilha-pre-AB`).

**Servers:**
- My only server ran on 8493, on a temp copy of the sandbox gambiarra. It was stopped.
- The test servers now use free ephemeral ports.
- At the end, `pgrep -f trilha-stage4` and `lsof :8493` are both empty.

**Pycache:** `studio/oraculo/__pycache__` gained nothing. `both.cpython-314.pyc` was already there, and the venv is 3.14 too.

**Live drift since the clone:** only `library/pd-trigger/figures/{.key,index.json}`, rewritten by live itself. None of my files is affected.

## Steps

| # | step | result |
|---|---|---|
| 1 | Bring the merge records in | **done.** `docs/merges/` was created.<br>`docs/MERGE-ENVELOPE.md` (already copied into live at 08:28) moved to `docs/merges/`.<br>`MERGE-SEARCH.md` copied from `trilha-stage3` (sha256 identical, mtime 08:38).<br>`docs/place_hook.md` was already in live and stays in `docs/`.<br>**For your stage3 delete:** a byte-compare shows `MERGE-SEARCH.md` is stage3's only file live lacks (sandbox excluded), and `server.py`, `ui.html`, `search.py`, `placelib.mjs`, `geom.mjs` and `envelope.py` are identical to live. |
| 2 | Move the staging leftover | **done.** `LIVE-AT-CLONE.sha256` → `archive/merge-20261104/`. The path in MERGE-AB's swap step 1 was updated, with a note giving the old path. |
| 2b | Coupon generators to `scripts/coupons/` | **skipped.** It is optional, it is the Trilha session's call, and it needs edits to README and BACKLOG (docs session). |
| 3 | MERGE-AB + UI review into `docs/` | **done:** `docs/merges/MERGE-AB.md` and `docs/reviews/UI-REVIEW-2026-10-22.{md,html}`. The review page's stylesheet link was changed to `../../studio.css` so it still styles. Nothing in code, in the sibling tools or in memory cites these paths (grep). **The docs session must fix stale mentions** (listed below). |
| 4 | `.gitignore` the caches | **done.** The `**` patterns also match `research/smd-3d/smd-test/dist/index/parts.glb` (a cache no test reads), not only `sandbox/`. I added the plan's block **plus one exception**, `!sandbox/ss-gambiarra/dist/index/parts.glb`, because `tests/test_search.py:220` copies that glb in as a test input; ignoring it would break a fresh checkout. Nothing was untracked (`git rm --cached` is the Trilha session's call). The only git command I ran was a read-only `git check-ignore` to verify the patterns. |
| 5a | Free ports | **done.** `common.free_port()` is used in `test_server`, `test_server3d`, `test_fast.HttpPlace` **and `test_search.HttpSearch`**. The plan predates stage3: `test_search` reused 8496, the same port as `test_server3d`, a collision inside the suite itself. |
| 5b | `SERVER_PY` = the venv python | **done.** `common.SERVER_PY` is now `~/.venvs/trilha/bin/python`, the production interpreter, so the envelope runs in-process. **Every** scratch server uses it, `HttpPlace` included.<br>The plan's "keep one Homebrew run" is now on demand: `TRILHA_TEST_SERVER_PY=/opt/homebrew/bin/python3`. I ran `test_fast.HttpPlace` that way: OK in 15.7 s, so the subprocess-envelope fallback still works. |
| 5c | `TRILHA_POOL=2` | **done.** `os.environ.setdefault` at the top of `common.py`. It must be there and not in `setUpModule`, because `POOL_SIZE` is read when `server` is imported. The scratch servers inherit it. |
| 5d | S3 + S4 | **S3 done:** `test_module3d.Compose` builds the PD once in `setUpClass`. Each test restores a pristine copy of that build at the same path, since the meta holds absolute paths.<br>**S4 partly done:** `cands` went from 3 to 2. **`tries` stays 3**, because `place_endpoint` ghosts every candidate with `tries=3` (`server.py:729`), so the test's `make_ghost(tries=3)` must match it. |
| 5e | Parallel runner | **done:** `tests/run_all.sh`.<br>It runs the Python modules 6 at a time, slowest first. `test_fast` and `test_search` are split class by class, so neither one sets the wall time.<br>`node --test tests/js/` runs alongside.<br>It sums the `Ran N` lines, and exits non-zero on any FAILED or error.<br>`VERBOSE=1` adds per-module times; `JOBS=N` sets how many modules run at once.<br>The old `discover` command works unchanged and gives the same counts. |
| 5f | Fix the two test READMEs | **not edited** (a README; the docs session owns it). The text to change is below. |
| 6 / 6b / 7 | Delete the forks / pre-AB | **skipped**, as instructed: you delete them. Step 7 is excluded. |
| 8 | TLS via `studio/oraculo/both.py` | **done.** The copied `_tls_context` / `_BothMixin` / `BothServer` (about 35 lines) and the `ssl`/`pathlib` imports are replaced by `sys.path.append(HERE/../oraculo)` (append, never insert) + `try: from both import BothServer` / `except ImportError:` a plain `ThreadingHTTPServer` subclass (`daemon_threads`, `tls = None`). `import socket` stays (`lan_ip`).<br>The only behaviour difference is `allow_reuse_address`, which `HTTPServer` already sets.<br>Proved on 8493 against a temp board:<br>- plain http `/current` 200 and `/` 200 text/html;<br>- https `/current` 200, and with `edsons-macbook-pro.local` the cert verifies (`ssl_verify_result=0`);<br>- with `both` forced to fail to import, the server comes up on plain http (200), and https is refused, as expected.<br>The pointer files were unchanged. |
| 9 | Split off the gambiarra bench | **skipped.** It is rated medium, not low, and the plan gates it on "no trilha fork open" (stage3 and stage5 exist). The gain is about 35 lines. `server.py` otherwise stays whole, so the `server.parts_glb` / `server.envelope_check` monkeypatches are untouched. |
| 10 | Remove the dormant schematic view | **skipped, it cannot be proven unreachable.** No button reaches it: `setView("schem")` is called only from `probe()` (`ui.html:2674`). But `probe()` is a documented **external** door: `ui.html:2646-2647` says "probe() (called from chat) is its only door", and `ui.html:2663-2666` says "Claude Code … calls probe([...])" from the console. grep cannot rule out a session calling it, and the plan also requires Edson's word. |
| 11 | Full `server.py` split | not in scope (risky). |

## Tests (gates)

Every gate gave **161 OK** and **38 pass**, the same as the start. No count changed.

| gate | discover (serial) | node | load avg (1 min) |
|---|---|---|---|
| start (unchanged copy) | 161 OK · 114 s | 38 · 4 s | 11 → 20 |
| after 1 | 161 OK · 116 s | 38 · 3 s | 10 |
| after 2 | 161 OK · 117 s | 38 · 4 s | 6 |
| after 3 | 161 OK · 115 s | 38 · 4 s | 19 |
| after 4 | 161 OK · 124 s | 38 · 6 s | 14 |
| after 5 | 161 OK · 169 s | 38 · 11 s | **84** |
| after 8 | 161 OK · 205 s | 38 · 10 s | **81** |
| `run_all.sh` after 5 / after 8 | 161 OK + 38 pass · **26 s** / 49 s | (included) | 30 / 80 |
| **final** (`HttpPlace` on the venv) | 161 OK · 112 s | 38 · 3 s | 12 |
| **final** `run_all.sh` | 161 OK + 38 pass · **25 s** | (included) | 12 |

**The timings from step 5 on are not comparable on their own.** From about 09:00 another session's search (`studio/trilha-stage5`, many `fastroute` processes) held the load at 50-85.

**A/B under the same load (09:10-09:19), one run after the other:**

| run | result | wall | load |
|---|---|---|---|
| original tests (`trilha/tests`, cloned in temporarily, then removed), `discover` | 161 OK | 188 s | 66 |
| new tests, `discover` | 161 OK | 171 s | 56 |
| new `tests/run_all.sh` (both suites) | 161 OK + 38 pass | **45 s** | 51 |

On a quieter Mac (final run, load 12), `run_all.sh` took **25 s for both suites**, against 114 + 4 s at baseline. That meets the ~35 s target. Under load 50-80 it is about 45-49 s, against about 190 s for the old serial run. `test_search.HttpSearch` (about 20 s) and `test_fast.HttpPlace` (about 16 s) now set the wall time.

## FILE LIST (paths relative to `studio/trilha`)

Apply with plain `cp`/`mv`, no git. Each source is the same path under `studio/trilha-stage4`.

**Changed**
- `server.py`: the TLS swap (step 8). **Needs a restart** through Oraculo (MERGE-AB "How to swap"). Then check http **and** https://edsons-macbook-pro.local:8481 on the iPad.
- `.gitignore`: step 4.
- `tests/common.py`, `tests/test_server.py`, `tests/test_server3d.py`, `tests/test_fast.py`, `tests/test_search.py`, `tests/test_module3d.py`: step 5 (tests only, no restart).

**New**
- `tests/run_all.sh` (executable, `chmod +x`)
- `docs/merges/MERGE-SEARCH.md`: a copy of `trilha-stage3/MERGE-SEARCH.md`
- `CLEANUP-RESULT.md` (this file)

**Moved** (deleted at the old path, new at the new one)
- `docs/MERGE-ENVELOPE.md` → `docs/merges/MERGE-ENVELOPE.md` (unchanged)
- `MERGE-AB.md` → `docs/merges/MERGE-AB.md` (**edited**: the path in swap step 1)
- `UI-REVIEW-2026-10-22.md` → `docs/reviews/UI-REVIEW-2026-10-22.md` (unchanged)
- `UI-REVIEW-2026-10-22.html` → `docs/reviews/UI-REVIEW-2026-10-22.html` (**edited**: `href="../../studio.css"`)
- `LIVE-AT-CLONE.sha256` → `archive/merge-20261104/LIVE-AT-CLONE.sha256` (unchanged)

**Also changed in the copy:** `CLEANUP-PLAN.md` (a result note appended at the end). Copying it is optional.

**No restart needed** for anything except `server.py`. None of the moved files is served (the allowlist does not name them).

## For the docs session (not edited here)

**Stale after step 3:**
- `README.md:24` and `:78`: `MERGE-AB.md` → `docs/merges/MERGE-AB.md`.
- `README.md:154`: `UI-REVIEW-2026-10-22.md` → `docs/reviews/…`.
- `CHANGELOG.md:7`: `MERGE-AB.md` → `docs/merges/MERGE-AB.md`.
- The same lines in `README.html` and `CHANGELOG.html`.
- BACKLOG's "from MERGE-AB" mentions name no path, so they can stay.

**`tests/README.md`:**
- line 12: "about 15 s" → "about 115 s serial (`discover`); `tests/run_all.sh` runs both suites in parallel in about 26-45 s";
- line 24: "port 8498" → "a free port";
- line 27: "port 8496" → "a free port".
- Add: the servers run on the venv python (`common.SERVER_PY`), and `TRILHA_TEST_SERVER_PY=/opt/homebrew/bin/python3` runs the subprocess-envelope fallback; `TRILHA_POOL=2` in tests; table rows for `test_fast`, `test_fastghost`, `test_envelope`, `test_envelope_hook` and `test_search`.

**`tests/js/README.md`:** add rows for `worker`, `incremental`, `envelope` and `search`.

**README "What is here":** add `docs/merges/`, `docs/reviews/` and `tests/run_all.sh`.

**`docs/merges/MERGE-ENVELOPE.md`'s "Where shapely runs"** still says live runs on Homebrew python3. It is a dated record, so I left it as it is.

**Heads-up for your folder deletes.** `geom.mjs:55`, `tests/test_envelope_hook.py:1` and `tests/js/envelope.test.mjs:1` cite `studio/trilha-envelope/place_hook.md`. These are comments only. After the delete, the record lives at `docs/place_hook.md`.
