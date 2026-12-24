import json
import sys
import time
from pathlib import Path

sys.path.insert(0, '/home/kage/xePiflowH3-B65/projects/3min_silent_film/scripts')
import mech_checks as mc
import vlm_audit as va
import vlm_frame_checks as vf
from PIL import Image

MODEL = '/home/kage/models/Qwen3-VL-32B-Instruct-SDNQ-uint4-svd-r32'
PROJECT = Path('/home/kage/xePiflowH3-B65/projects/3min_silent_film')
MANIFEST = mc.load_json(PROJECT / 'results/ref_variants_manifest.json')
BY_ID = {c['id']: c for c in MANIFEST['cuts']}
V8 = {c['id']: c for c in mc.load_json(PROJECT / 'results/ref_variants_frame_vlm_8b.json')['cuts']}
V4 = {c['id']: c for c in mc.load_json(PROJECT / 'results/ref_variants_frame_vlm.json')['cuts']}

# candidate -> qids to ask (frame 0 only, chosen to cover acting/hand/outfit/script)
TARGETS = {
    'S12-C3__s02': ['script_fidelity', 'ref_composition', 'character_identity:girl',
                    'character_identity:boy', 'outfit:girl', 'outfit:boy',
                    'hand_ownership', 'extra_character'],
    'S6-C2__s01': ['script_fidelity', 'character_identity:girl', 'character_identity:whale',
                   'outfit:whale', 'extra_character'],
    'S1-C1__s01': ['script_fidelity', 'outfit:whale', 'extra_character'],
}

t0 = time.time()
proc, model, dev = va.load_vlm(MODEL)
load_wall = round(time.time() - t0, 1)
print('LOADED', dev, 'wall', load_wall, flush=True)
out = {'model_id': MODEL, 'device': dev, 'load_wall': load_wall,
       'note': 'frame0 only; same questions/frames as 4B/8B runs', 'cuts': []}
for cid, qids in TARGETS.items():
    cut = BY_ID[cid]
    base = cut.get('base_cut') or cid
    cl = mc.load_json(PROJECT / 'results/script_checklists' / f'{base}.json')
    frames = mc.extract_frames(mc.ROOT / cut['hdd_output_rel'],
                               mc.ROOT / 'verify_film/stages/ref_variants/frames' / cid,
                               cut['frames'] / cut['fps'], 3)
    fr = frames[0]
    qs_by_id = {q['qid']: q for q in vf.build_questions(cl)}
    rec = {'id': cid, 'base_cut': base, 'frame': fr, 'items': {}}
    for qid in qids:
        q = qs_by_id.get(qid)
        if not q:
            continue
        t1 = time.time()
        r = vf.ask_item(proc, model, dev, q, Path(fr['file']), cl,
                        model_key=Path(MODEL).name, force=False)
        r = dict(r)
        r['total_wall'] = round(time.time() - t1, 1)
        rec['items'][qid] = r
        v8 = None
        for f8 in V8.get(cid, {}).get('frames', []):
            if f8['idx'] == fr['idx']:
                v8 = f8['items'].get(qid)
        v4 = None
        for f4 in V4.get(cid, {}).get('frames', []):
            if f4['idx'] == fr['idx']:
                v4 = f4['items'].get(qid)
        rec['items'][qid]['v8_answer'] = (v8 or {}).get('answer')
        rec['items'][qid]['v8_ok'] = (v8 or {}).get('ok')
        rec['items'][qid]['v4_answer'] = (v4 or {}).get('answer')
        print(f"{cid} {qid}: 32B={r.get('answer')} (ok={r.get('ok')}, {r.get('wall')}s) "
              f"| 8B={rec['items'][qid]['v8_answer']} ok={rec['items'][qid]['v8_ok']} "
              f"| {str(r.get('detail'))[:90]}", flush=True)
    out['cuts'].append(rec)
    (PROJECT / 'results/qwen32b_sdnq_compare.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('DONE', round(time.time() - t0, 1), flush=True)
