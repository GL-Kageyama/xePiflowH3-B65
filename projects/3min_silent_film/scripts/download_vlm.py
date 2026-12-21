#!/usr/bin/env python3
"""Download a Hugging Face model to a local SSD directory with parallel Range requests.

Usage:
  download_vlm.py Qwen/Qwen3-VL-4B-Instruct /home/kage/models/Qwen3-VL-4B-Instruct --workers 8 --chunk-mb 32

Designed for slow single-connection links: large weight shards are split into
chunks and fetched concurrently with HTTP Range requests, then assembled.
"""
import argparse
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

DONE_LOCK = threading.Lock()


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fetch_small(url, path, timeout=120, retries=6):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            with open(path, "wb") as f:
                f.write(data)
            return len(data)
        except Exception as e:
            print(f"retry small {os.path.basename(path)} {attempt+1}/{retries}: {e}", flush=True)
            time.sleep(2 + attempt * 2)
    raise RuntimeError(f"failed small file: {path}")


def fetch_chunk(url, path, start, end, done_path=None, chunk_index=None, timeout=180, retries=8):
    n = end - start + 1
    fd = os.open(path, os.O_RDWR)
    try:
        for attempt in range(retries):
            try:
                req = urllib.request.Request(
                    url,
                    headers={"Range": f"bytes={start}-{end}", "User-Agent": "Mozilla/5.0"},
                )
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    data = r.read()
                if len(data) != n:
                    raise RuntimeError(f"short range: {len(data)} != {n}")
                os.pwrite(fd, data, start)
                if done_path is not None and chunk_index is not None:
                    with DONE_LOCK:
                        with open(done_path, "a") as f:
                            f.write(f"{chunk_index}\n")
                return n
            except Exception as e:
                print(f"retry chunk {os.path.basename(path)} [{start}-{end}] {attempt+1}/{retries}: {e}", flush=True)
                time.sleep(2 + attempt * 2)
        raise RuntimeError(f"failed chunk: {path} [{start}-{end}]")
    finally:
        os.close(fd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("dest")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--chunk-mb", type=int, default=32)
    args = ap.parse_args()

    api = f"https://huggingface.co/api/models/{args.repo}?blobs=true"
    info = get_json(api)
    files = [(f["rfilename"], int(f.get("size") or 0)) for f in info.get("siblings", [])]
    base = f"https://huggingface.co/{args.repo}/resolve/main/"
    os.makedirs(args.dest, exist_ok=True)
    print(f"repo={args.repo} files={len(files)} dest={args.dest}", flush=True)

    small = []
    big = []
    for name, size in files:
        path = os.path.join(args.dest, name)
        if os.path.exists(path) and os.path.getsize(path) == size:
            print(f"skip {name} ({size} bytes)", flush=True)
            continue
        if size <= args.chunk_mb * 1024 * 1024:
            small.append((name, size, path))
        else:
            big.append((name, size, path))

    for name, size, path in small:
        n = fetch_small(base + name, path)
        print(f"small {name} {n} bytes", flush=True)

    tasks = []
    chunk_meta = {}
    for name, size, path in big:
        part = path + ".part"
        done_path = part + ".chunks.done"
        if not os.path.exists(part) or os.path.getsize(part) != size:
            with open(part, "wb") as f:
                f.truncate(size)
        done = set()
        if os.path.exists(done_path):
            with open(done_path) as f:
                done = {int(x.strip()) for x in f if x.strip().isdigit()}
        step = args.chunk_mb * 1024 * 1024
        chunks = [(start, min(size - 1, start + step - 1)) for start in range(0, size, step)]
        chunk_meta[name] = (size, path, part, done_path, chunks)
        for ci, (start, end) in enumerate(chunks):
            if ci in done:
                continue
            tasks.append((base + name, part, start, end, done_path, ci))
        print(f"big {name} {size} bytes -> {len(chunks)} chunks (resume_done={len(done)})", flush=True)

    t0 = time.time()
    done_bytes = 0
    total_tasks = len(tasks)
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(fetch_chunk, u, p, s, e, dp, ci) for (u, p, s, e, dp, ci) in tasks]
        for i, fut in enumerate(as_completed(futs), 1):
            done_bytes += fut.result()
            if i % 16 == 0 or i == total_tasks:
                dt = max(1e-6, time.time() - t0)
                print(f"progress {i}/{total_tasks} chunks {done_bytes/1024**3:.2f} GiB {done_bytes/dt/1024**2:.2f} MiB/s", flush=True)

    for name, size, path in big:
        size, path, part, done_path, chunks = chunk_meta[name]
        with open(done_path) as f:
            done = {int(x.strip()) for x in f if x.strip().isdigit()}
        missing = [i for i in range(len(chunks)) if i not in done]
        if missing:
            raise RuntimeError(f"missing chunks {name}: {missing[:10]}...")
        actual = os.path.getsize(part)
        if actual != size:
            raise RuntimeError(f"size mismatch {name}: {actual} != {size}")
        os.replace(part, path)
        print(f"assembled {name} {actual} bytes", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
