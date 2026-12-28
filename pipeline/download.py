"""Download the public source files. Safe to stop and re-run: finished pieces are kept.

Large files are fetched in parallel pieces because the host limits speed per connection.
Files with a known Git blob hash are verified against it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "build" / "manifest.json"
PIECE = 512 * 1024
AGENT = {"User-Agent": "paardarshi-pipeline"}


def hashes(path: Path) -> tuple[str, str]:
    sha256, blob = hashlib.sha256(), hashlib.sha1(b"blob %d\0" % path.stat().st_size)
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            sha256.update(chunk)
            blob.update(chunk)
    return sha256.hexdigest(), blob.hexdigest()


def fetch_piece(url: str, start: int, end: int, target: Path) -> int:
    want = end - start + 1
    if target.exists() and target.stat().st_size == want:
        return want
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={**AGENT, "Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status != 206:
                    raise OSError(f"server ignored the range request (HTTP {r.status})")
                data = r.read()
            if len(data) != want:
                raise OSError(f"short piece: {len(data)} of {want}")
            tmp = target.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(target)
            return want
        except OSError as e:
            if attempt == 7:
                raise
            print(f"  retry {target.name}: {e}", flush=True)
            time.sleep(min(2 ** attempt, 20))
    return 0


def fetch_in_pieces(url: str, size: int, out: Path, workers: int) -> None:
    # Kept outside the project: sync tools such as OneDrive lock folders that change quickly.
    parts = Path(tempfile.gettempdir()) / "paardarshi-download" / out.name
    parts.mkdir(parents=True, exist_ok=True)
    spans = [(s, min(s + PIECE, size) - 1) for s in range(0, size, PIECE)]
    done, t0, shown = 0, time.time(), 0.0
    with ThreadPoolExecutor(workers) as pool:
        jobs = [pool.submit(fetch_piece, url, s, e, parts / f"{i:05d}") for i, (s, e) in enumerate(spans)]
        for job in as_completed(jobs):
            done += job.result()
            if time.time() - shown > 15:
                shown = time.time()
                print(f"  {out.name}: {done / size:.0%} after {shown - t0:.0f}s", flush=True)
    with out.with_suffix(".joining").open("wb") as f:
        for i in range(len(spans)):
            f.write((parts / f"{i:05d}").read_bytes())
    out.with_suffix(".joining").replace(out)
    shutil.rmtree(parts, ignore_errors=True)


def is_good(src: dict, path: Path) -> bool:
    if not path.exists() or ("size" in src and path.stat().st_size != src["size"]):
        return False
    return "git_blob_sha1" not in src or hashes(path)[1] == src["git_blob_sha1"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--only", nargs="*", help="source keys from config/sources.json")
    args = ap.parse_args()
    sources = json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    for key, src in sources.items():
        if args.only and key not in args.only:
            continue
        out = RAW / src["path"]
        out.parent.mkdir(parents=True, exist_ok=True)
        if not is_good(src, out):
            print(f"{key}: downloading", flush=True)
            if "size" in src:
                fetch_in_pieces(src["url"], src["size"], out, args.workers)
            else:
                req = urllib.request.Request(src["url"], headers=AGENT)
                with urllib.request.urlopen(req, timeout=120) as r:
                    out.write_bytes(r.read())
            if not is_good(src, out):
                print(f"{key}: FAILED the integrity check", flush=True)
                return 1
        stamp = datetime.fromtimestamp(out.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
        manifest[key] = {"file": src["path"], "bytes": out.stat().st_size, "sha256": hashes(out)[0],
                         "verified_against_git": "git_blob_sha1" in src, "downloaded_at": stamp}
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"{key}: ok, {out.stat().st_size:,} bytes", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
