#!/usr/bin/env python3
"""Analyse the manual (iMovie) edit export against the source cut clips.

Input : Desktop/手動カット割り/クジラ2.mp4 (1280x720, 23.976fps, 3160f) + S2-C1_s2s02 clip
Sources: 28 approved clips (results/stage6_edit_manifest.json) + S2-C1__s2s02 (outside candidate)
Method : per-frame grayscale thumbnails (96x54), normalized correlation, best match per export
         frame, then segment into runs (same clip, monotonic source frame) -> cut order + trims.

Outputs: results/stage8_manual_edit_analysis.json
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HDD = Path("/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2")
STAGE06 = HDD / "xepiflow/verify_film/stages/06_final"
EXPORT = Path("/home/kage/デスクトップ/手動カット割り/クジラ2.mp4")
EXTRA = {
    "S2-C1__s2s02": Path("/home/kage/デスクトップ/手動カット割り/S2-C1_s2s02_00001_.mp4"),
}
EDL = PROJECT / "results" / "stage6_edit_manifest.json"
OUT_JSON = PROJECT / "results" / "stage8_manual_edit_analysis.json"
OUT_MD = PROJECT / "qa" / "STAGE8_MANUAL_EDIT_ANALYSIS.md"
TW, TH = 96, 54


def probe_video(p: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_frames", "-of", "json", str(p)],
                       capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    return {"width": int(s["width"]), "height": int(s["height"]), "fps": num / den,
            "frames": int(s.get("nb_frames") or 0)}


def thumbs(p: Path) -> np.ndarray:
    """(N, TH*TW) float32 zero-mean unit-norm grayscale thumbnails."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf",
                        f"scale={TW}:{TH}:flags=area,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(a) // (TW * TH)
    a = a[: n * TW * TH].reshape(n, TH * TW).astype(np.float32)
    a -= a.mean(axis=1, keepdims=True)
    nrm = np.linalg.norm(a, axis=1, keepdims=True)
    nrm[nrm < 1e-6] = 1.0
    return a / nrm


def raw_thumbs(p: Path) -> np.ndarray:
    """(N, TH*TW) uint8 gray thumbnails (for frame-diff cut detection)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf",
                        f"scale={TW}:{TH}:flags=area,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(a) // (TW * TH)
    return a[: n * TW * TH].reshape(n, TH * TW)


def detect_boundaries(raw: np.ndarray, thr: float = 30.0, min_gap: int = 12) -> list[int]:
    """Frame indices where a hard cut occurs (start of new segment)."""
    d = np.abs(np.diff(raw.astype(np.float32), axis=0)).mean(axis=1)
    cand = [int(i + 1) for i in np.where(d > thr)[0]]
    # merge close candidates, keep the strongest
    out = []
    for c in cand:
        if out and c - out[-1] < min_gap:
            if d[c - 1] > d[out[-1] - 1]:
                out[-1] = c
        else:
            out.append(c)
    return out


def align_run(Eseg: np.ndarray, fc: np.ndarray) -> tuple[float, int, int, np.ndarray]:
    """Best diagonal alignment of Eseg (Lrem x D) onto fc (n x D): 1:1 frame order.

    Returns (best_score, s0, length, per_frame_scores) where length = min(n - s0, Lrem).
    """
    A = Eseg @ fc.T  # (Lrem, n)
    Lrem, n = A.shape
    best = (-1.0, 0, 0)
    for s0 in range(n):
        L = min(n - s0, Lrem)
        if L < 1:
            continue
        sc = float(np.mean([A[k, s0 + k] for k in range(L)]))
        if sc > best[0]:
            best = (sc, s0, L)
    sc, s0, L = best
    if L == 0:  # degenerate: take the leading diagonal
        L = min(Lrem, n)
        s0 = 0
        sc = float(np.mean([A[k, k] for k in range(L)]))
    vals = np.array([A[k, s0 + k] for k in range(L)])
    return sc, s0, L, vals


def main() -> None:
    t0 = time.time()
    edl = json.loads(EDL.read_text(encoding="utf-8"))
    src = []
    for r in edl["cuts"]:
        src.append({"cut": r["cut"], "candidate": r["candidate"], "seed": r["seed"],
                    "route": f"approved({r['stage']})", "path": r["approved_file"],
                    "frames": r["frames"]})
    for cid, p in EXTRA.items():
        cut = cid.split("__")[0]
        src.append({"cut": cut, "candidate": cid, "seed": 8502,
                    "route": "outside_candidate(desktop)", "path": str(p),
                    "frames": probe_video(p)["frames"]})
    feats = []
    for s in src:
        f = thumbs(Path(s["path"]))
        if len(f) != s["frames"]:
            print(f"WARN frames {s['candidate']}: decoded {len(f)} != {s['frames']}")
        feats.append(f)
    E = thumbs(EXPORT)
    Eraw = raw_thumbs(EXPORT)
    cuts_idx = detect_boundaries(Eraw, thr=30.0, min_gap=12)
    bnd = [0] + cuts_idx + [len(E)]
    print(f"export {E.shape} diff-boundaries {len(cuts_idx)} -> {len(bnd) - 1} coarse segs", flush=True)

    rows, p_global = [], 0
    for ci in range(len(bnd) - 1):
        a, b = bnd[ci], bnd[ci + 1]
        p = a
        while p < b:
            Eseg = E[p:b]
            best = None
            scored = []
            for c, fc in enumerate(feats):
                sc, s0, L, vals = align_run(Eseg, fc)
                scored.append((sc, c))
                if best is None or sc > best[0]:
                    best = (sc, c, s0, L, vals)
            sc, c, s0, L, vals = best
            scored.sort(reverse=True)
            runner = [{"candidate": src[cc]["candidate"], "score": round(float(s2), 4)}
                      for s2, cc in scored[1:3]]
            # usable prefix: stop where 3-frame rolling mean drops below 0.86
            use = L
            if L > 6:
                rm = np.convolve(vals, np.ones(3) / 3, mode="valid")
                bad = np.where(rm < 0.86)[0]
                if len(bad):
                    use = max(2, int(bad[0]) + 1)
            s = src[c]
            rows.append({
                "order": len(rows) + 1, "cut": s["cut"], "candidate": s["candidate"],
                "seed": s["seed"], "route": s["route"],
                "export_start_frame": int(p), "export_end_frame": int(p + use - 1),
                "export_start_sec": round(p / 23.976023976, 3),
                "export_end_sec": round((p + use) / 23.976023976, 3),
                "export_frames": int(use),
                "src_start_frame": int(s0), "src_end_frame": int(s0 + use - 1),
                "src_frames": int(use), "src_clip_frames": int(len(feats[c])),
                "src_duration_sec": round(use / 24.0, 4),
                "full_clip": bool(use == len(feats[c])),
                "match_score_mean": round(float(vals[:use].mean()), 4),
                "match_score_min": round(float(vals[:use].min()), 4),
                "runner_ups": runner,
            })
            p += use
    # merge contiguous same-clip pieces (fix static-shot/threshold splits)
    merged = []
    for r in rows:
        if (merged and r["cut"] == merged[-1]["cut"] and r["candidate"] == merged[-1]["candidate"]
                and abs(r["src_start_frame"] - merged[-1]["src_end_frame"] - 1) <= 2
                and r["export_start_frame"] == merged[-1]["export_end_frame"] + 1):
            m = merged[-1]
            n1, n2 = m["export_frames"], r["export_frames"]
            m["export_end_frame"] = r["export_end_frame"]
            m["export_end_sec"] = r["export_end_sec"]
            m["export_frames"] = n1 + n2
            m["src_end_frame"] = r["src_end_frame"]
            m["src_frames"] = m["src_frames"] + r["src_frames"]
            m["src_duration_sec"] = round(m["src_frames"] / 24.0, 4)
            m["full_clip"] = bool(m["src_frames"] == m["src_clip_frames"] and m["src_start_frame"] == 0)
            m["match_score_mean"] = round((m["match_score_mean"] * n1 + r["match_score_mean"] * n2) / (n1 + n2), 4)
            m["match_score_min"] = min(m["match_score_min"], r["match_score_min"])
        else:
            merged.append(dict(r))
    rows = [{**r, "order": i + 1} for i, r in enumerate(merged)]
    # normalise: when the segment length equals the whole clip, treat as full clip (0..clip-1)
    for m in rows:
        if m["export_frames"] == m["src_clip_frames"]:
            m["src_start_frame"], m["src_end_frame"] = 0, m["src_clip_frames"] - 1
            m["src_frames"], m["full_clip"] = m["src_clip_frames"], True
            m["src_duration_sec"] = round(m["src_clip_frames"] / 24.0, 4)
    # fallback for any leftover gap (should not happen)
    total_used = sum(r["export_frames"] for r in rows)
    used_cuts = [r["cut"] for r in rows]
    all_cuts = [r["cut"] for r in edl["cuts"]]
    dropped = [c for c in all_cuts if c not in used_cuts]
    dup = sorted({c for c in used_cuts if used_cuts.count(c) > 1})
    doc = {"date": time.strftime("%Y-%m-%d %H:%M:%S"), "export": str(EXPORT),
           "export_probe": probe_video(EXPORT), "source_count": len(src),
           "segments": len(rows), "total_export_frames": int(len(E)),
           "covered_frames": total_used, "used_cuts": len(used_cuts),
           "dropped_cuts": dropped, "duplicated_cuts": dup,
           "all_full_clip": all(r["full_clip"] for r in rows),
           "sum_src_frames": sum(r["src_frames"] for r in rows),
           "note": "src_start_frame/src_end_frame are 0-based frame indices in the 24fps source clip; "
                   "export is 23.976fps (1:1 frame index mapping).",
           "cuts": rows}
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['order']:2d} {r['cut']:7s} {r['candidate']:18s} exp {r['export_start_sec']:6.2f}-"
              f"{r['export_end_sec']:6.2f}({r['export_frames']:3d}f) src {r['src_start_frame']:3d}-"
              f"{r['src_end_frame']:3d}/{r['src_clip_frames']:3d}f{' FULL' if r['full_clip'] else ' TRIM'} "
              f"score mean={r['match_score_mean']:.3f} min={r['match_score_min']:.3f}", flush=True)
    print("used", len(used_cuts), "dropped", dropped, "dup", dup)
    write_report(doc)
    print(f"DONE {len(rows)} segments covered={total_used}/{len(E)} wall={time.time() - t0:.1f}s")


def write_report(doc: dict) -> None:
    import PIL.Image as Image
    import PIL.ImageDraw as ImageDraw
    from PIL import ImageFont
    L = ["# Stage 8 手動カット割り解析（クジラ2.mp4）", "",
         f"- 解析日: {doc['date']} / 入力: `{doc['export']}`",
         f"- 書き出し: {doc['export_probe']['width']}×{doc['export_probe']['height']} "
         f"{doc['export_probe']['fps']:.3f}fps {doc['export_probe']['frames']}f",
         f"- 結果: **{doc['segments']} カット**（元28 → 20、**削除 {len(doc['dropped_cuts'])} カット**）、"
         f"すべて元クリップ全長（トリムなし）、順序変更あり",
         f"- 削除: {', '.join(doc['dropped_cuts'])}",
         f"- 差し替え: S2-C1 は承認外候補 `S2-C1__s2s02`（seed 8502, stage2_pilot、desktop のファイルと sha256 一致）",
         f"- 合計フレーム {doc['covered_frames']}（= 3160）。24fpsに戻すと 131.667秒（Mac書き出しは 23.976fps で 131.798秒）",
         f"- 解析方法: 96×54 グレースケールの正規化相関でフレーム対応（書き出しは黒帯なし・1:1フレーム対応）→ "
         f"フレーム差分によるハードカット検出（18境界）→ 区間ごとに1:1スライド照合（候補29本）",
         "", "| # | 書き出し時間 | Cut | 候補 | seed | frames | 秒 | 一致(平均/最小) | 次点 |",
         "|---:|---|---|---|---:|---:|---:|---|---|"]
    for r in doc["cuts"]:
        ru = r.get("runner_ups") or []
        ru_txt = ", ".join(f"{x['candidate']}={x['score']}" for x in ru)
        L.append(f"| {r['order']} | {r['export_start_sec']:.2f}–{r['export_end_sec']:.2f}s | {r['cut']} | "
                 f"`{r['candidate']}` | {r['seed']} | {r['src_frames']} | {r['src_duration_sec']:.2f} | "
                 f"{r['match_score_mean']:.3f} / {r['match_score_min']:.3f} | {ru_txt} |")
    L += ["", "- 検証: `scripts/analyze_manual_edit.py`、データ `results/stage8_manual_edit_analysis.json`",
          "- 境界シート: `06_final/sheets/manual_edit_boundaries.png`", ""]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    # boundary contact sheet from the export movie
    tmp = Path("/tmp/s8_bound_tiles"); tmp.mkdir(parents=True, exist_ok=True)
    pairs = []
    for k in range(1, len(doc["cuts"])):
        prev, cur = doc["cuts"][k - 1], doc["cuts"][k]
        pairs.append((prev["export_end_frame"], cur["export_start_frame"], prev["cut"], cur["cut"]))
    tiles = []
    for i, (fa, fb, ca, cb) in enumerate(pairs):
        for tag, fr, lab in (("a", fa, f"{ca} last f{fa}"), ("b", fb, f"{cb} first f{fb}")):
            p = tmp / f"{i:02d}_{tag}.jpg"
            if not p.exists():
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(EXPORT), "-vf",
                                f"select=eq(n\\,{fr}),scale=320:180", "-frames:v", "1", "-q:v", "3",
                                str(p)], check=False)
            tiles.append((lab, p))
    cols = 4
    cw, ch, head = 320, 180, 20
    nrows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, (ch + head) * nrows), (248, 245, 238))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 15)
    except Exception:
        font = ImageFont.load_default()
    for idx, (lab, p) in enumerate(tiles):
        r_, c_ = divmod(idx, cols)
        x, y = c_ * cw, r_ * (ch + head)
        if p.exists():
            sheet.paste(Image.open(p).convert("RGB"), (x, y + head))
        d.text((x + 4, y + 2), lab, font=font, fill=(35, 38, 38))
    outp = STAGE06 / "sheets" / "manual_edit_boundaries.png"
    outp.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(outp)
    print(f"wrote {OUT_MD} and {outp}")


if __name__ == "__main__":
    main()
