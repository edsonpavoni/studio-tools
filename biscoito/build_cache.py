#!/usr/bin/env python3
"""Build thumbnails (480 px) + large previews (1600 px) for every indexed photo.

Incremental: only photos whose cache key (path + mtime) is missing get built.
Safe to run while the server runs; the server can also start it (POST /api/build).
Progress goes to .cache/progress.json. Originals are only read, never written.

    python3 build_cache.py            # build what is missing
    python3 build_cache.py --workers 6
"""
import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server as S  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()

    S.ensure_cache_dirs()
    photos = S.scan()
    meta = S.read_json(S.META_PATH, {})

    def needs(p):
        m = meta.get(p["id"])
        if not m or m.get("key") != p["key"] or not m.get("w"):
            return True
        return not (os.path.exists(os.path.join(S.THUMB_DIR, p["key"] + ".jpg"))
                    and os.path.exists(os.path.join(S.LARGE_DIR, p["key"] + ".jpg")))

    todo = [p for p in photos if needs(p)]
    prog = {"pid": os.getpid(), "running": True, "total": len(photos), "todo": len(todo),
            "done": 0, "failed": 0, "failed_paths": [], "started_at": S.now_iso(),
            "updated_at": S.now_iso()}
    S.atomic_write_json(S.PROGRESS_PATH, prog)
    print(f"{len(photos)} photos indexed, {len(todo)} to build", flush=True)

    new_meta = {}
    last_flush = time.time()

    def flush():
        cur = S.read_json(S.META_PATH, {})  # merge with what the server may have added
        cur.update(new_meta)
        S.atomic_write_json(S.META_PATH, cur)
        prog["updated_at"] = S.now_iso()
        S.atomic_write_json(S.PROGRESS_PATH, prog)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(S.build_one, p): p for p in todo}
        for fut in as_completed(futs):
            p = futs[fut]
            try:
                m = fut.result()
            except Exception as e:  # keep going
                m = None
                print("error", p["path"], e, flush=True)
            if m:
                new_meta[p["id"]] = m
                prog["done"] += 1
            else:
                prog["failed"] += 1
                prog["failed_paths"].append(p["path"])
                print("failed", p["path"], flush=True)
            if time.time() - last_flush > 2:
                flush()
                last_flush = time.time()
                print(f"{prog['done'] + prog['failed']}/{len(todo)}", flush=True)

    prog["running"] = False
    prog["finished_at"] = S.now_iso()
    flush()
    print(f"done: {prog['done']} built, {prog['failed']} failed", flush=True)


if __name__ == "__main__":
    main()
