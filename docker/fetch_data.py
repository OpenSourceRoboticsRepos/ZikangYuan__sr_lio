#!/usr/bin/env python3
"""Fetch complete public sequences of the paper, with the ground truth of the SR-LIO authors.

usage: python3 docker/fetch_data.py <data> [sequence ...]     (standard library, can be resumed)

Sequences: urban08 utbm_1 utbm_2 utbm_3 (9.6 GB together); default: utbm_3 (1.1 GB). For each one it
writes <data>/<sequence>.bag and <data>/<sequence>_gt.txt (TUM format: time x y z qx qy qz qw).

* urban08 is `kaist_1.bag` in the Google Drive folder of the README. In the paper it is "kaist 2":
  the bag lasts 308 s, as urban 08 in Table II.
* utbm_* are the bags without images of the UTBM robocar dataset, complete for LiDAR and IMU.
"""
import concurrent.futures
import http.client
import pathlib
import sys
import time
import urllib.request

DRIVE = "https://drive.usercontent.google.com/download?export=download&confirm=t&id="
UTBM = "https://drive.utbm.fr/s/{}/download"
SEQUENCES = {  # bag url, size in bytes, ground truth url
    "urban08": (DRIVE + "1Ev44zqKOerwfdKkhxztr6B5RgnqIErZo", 3765917138,
                DRIVE + "1odWVZPHuckUPuHleYstqAfUhPURt_6Ch"),
    "utbm_1": (UTBM.format("ErZSCrMiJEsdGGL"), 3101227009,
               DRIVE + "1NFM_tWWbtzxykLrAN9lmSubtfktdk4Ou"),
    "utbm_2": (UTBM.format("mG5stpoQ5ge79sc"), 1629358144,
               DRIVE + "17WMw8diqpBS5L2F6UiwjFfRqlugTkFUm"),
    "utbm_3": (UTBM.format("DcZkC9XLJEMcFWg"), 1135281324,
               DRIVE + "1yY6i70BtDUXafjPIWEc9l9_jyhD-VQD2"),
}
DEFAULT = ["utbm_3"]
BLOCK = 32_000_000  # bytes per request
THREADS = 4         # the UTBM server gives 0.3 to 2 MB/s per connection
TRIES = 30


def fetch_block(url, first, last, size):
    """Return bytes first..last of the url, with retries."""
    for attempt in range(TRIES):
        try:
            request = urllib.request.Request(url, headers={"Range": f"bytes={first}-{last}"})
            with urllib.request.urlopen(request, timeout=120) as answer:  # nosec B310 (fixed https URLs)
                found = answer.headers.get("Content-Range", "")
                if answer.status == 206 and found != f"bytes {first}-{last}/{size}":
                    raise SystemExit(f"[fetch] the remote file has changed: {found}")
                data = answer.read() if answer.status == 206 else b""
            if len(data) == last - first + 1:
                return data
            print(f"[fetch] short answer (HTTP {answer.status})", flush=True)
        except (OSError, http.client.HTTPException) as err:
            print(f"[fetch] {err}", flush=True)
        time.sleep(min(60, 5 * (attempt + 1)))
    raise SystemExit("[fetch] the server kept failing; run the script again to resume")


def fetch(url, path, size):
    """Download a file of known size in blocks; a list of finished blocks allows to resume."""
    if path.exists():
        return
    part, listed = path.with_suffix(".part"), path.with_suffix(".blocks")
    part.touch()
    done = {int(line) for line in listed.read_text().split()} if listed.exists() else set()
    starts = [first for first in range(0, size, BLOCK) if first not in done]
    with open(part, "r+b") as out, open(listed, "a", encoding="ascii") as log, \
            concurrent.futures.ThreadPoolExecutor(THREADS) as pool:
        jobs = {pool.submit(fetch_block, url, first, min(first + BLOCK, size) - 1, size): first
                for first in starts}
        for count, job in enumerate(concurrent.futures.as_completed(jobs), len(done) + 1):
            out.seek(jobs.pop(job))
            first = out.tell()
            out.write(job.result())
            out.flush()
            log.write(f"{first}\n")
            log.flush()
            if count % 5 == 0:
                print(f"[fetch] {path.name}: {count * BLOCK / size:.0%}", flush=True)
    if part.stat().st_size != size:
        raise SystemExit(f"[fetch] {part} has a wrong size; delete it and start again")
    part.rename(path)
    listed.unlink()


def main():
    """Download the bags and the ground truth."""
    if len(sys.argv) < 2 or not set(sys.argv[2:]) <= set(SEQUENCES):
        raise SystemExit(__doc__)
    data = pathlib.Path(sys.argv[1])
    data.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or DEFAULT:
        url, size, truth_url = SEQUENCES[name]
        truth = data / f"{name}_gt.txt"
        if not truth.exists():
            with urllib.request.urlopen(truth_url, timeout=120) as answer:  # nosec B310
                text = answer.read()
            if len(text.split(b"\n", 1)[0].split()) != 8:
                raise SystemExit(f"[fetch] unexpected ground truth for {name}")
            truth.write_bytes(text)
        fetch(url, data / f"{name}.bag", size)
        print(f"[fetch] {name}: complete", flush=True)


if __name__ == "__main__":
    main()
