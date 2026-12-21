#!/usr/bin/env python3
"""Generate per-cut reference images for the 3-minute silent film.

Uses the normal ComfyUI (port 8188, Animagine XL 4.0). Outputs to
assets/cuts/<CUT>/ref_01.png and writes results/cut_assets_manifest.json.
"""
import argparse
import json
import os
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
OUT_ROOT = os.path.join(PROJECT, "assets", "cuts")
MANIFEST = os.path.join(PROJECT, "results", "cut_assets_manifest.json")
IMG_URL = os.environ.get("COMFY_IMG", "http://127.0.0.1:8188")
CKPT = os.environ.get("FILM_ASSET_CKPT", "animagine-xl-4.0-opt.safetensors")

BASE_POS = "masterpiece, best quality, traditional watercolor illustration, anime style, watercolor (medium), paper texture, summer daytime, modern fantasy, soft colors"
BASE_NEG = "lowres, bad anatomy, bad hands, text, error, missing fingers, extra digits, worst quality, low quality, signature, watermark, username, blurry, nsfw, photorealistic, 3d, cel shading, flat color, dark, night, border, frame, multiple panels, split image, red bandana, bandana, hat, cap, feather, headwear, extra accessories, glasses, backpack, yellow shorts, red shorts, adult, teenager, mature female, mature male, tall, long hair, extra people, multiple girls, multiple boys, crowd, background people, bystander, red ribbon, red bow, blue ribbon, blue bow, fairy wings, girl flying, chibi, overly cute, giant dragon, adult dragon, large dragon, realistic dragon, sharp spikes, many horns, long dragon, serpentine dragon, bird, bat, dolphin, fish, shark, eel, slender, thin, long body, multiple whales, extra fins, extra tails"

GIRL = "1girl, child, young girl, short brown hair, yellow hair ribbon, yellow dress, white socks, brown shoes"
BOY = "1boy, child, young boy, short black hair, blue t-shirt, beige shorts, sneakers"
DRAGON = "young dragon, small dragon, teal scales, big pale cyan wings, short horns, bright eyes, flying, simple design"
WHALE = "whale, pale rainbow colored body, blue and pastel rainbow gradient body, rounded body, single tail fluke, two pectoral fins, serene and majestic"

CUTS = [
    ("S1-C1", "whale, pastel rainbow colored body, multicolored, jumping out of a puddle, splash, rainbow, summer sky, street, watercolor, solo, no humans"),
    ("S1-C2", "1girl, child, 10 years old, elementary school student, short brown hair, yellow hair ribbon, yellow dress, white collar, small child body, side profile, standing, looking up, whale reflected in her eye, large rainbow whale, blue sky, puddle, watercolor, no other people"),
    ("S2-C1", f"{GIRL}, solo, squatting, crouching, reaching hand toward water surface, puddle, waterside path, watercolor, no other people"),
    ("S2-C2", "puddle, water reflection, blue sky, white clouds, ripples, water surface, summer, watercolor, no humans"),
    ("S3-C1", f"{GIRL}, {BOY}, standing, town street, looking up, sky, no other people"),
    ("S3-C2", f"{BOY}, arm raised, pointing up at sky, {GIRL}, bob cut, standing beside him, looking up, waterside town street, blue sky, watercolor, no other people"),
    ("S4-C1", f"{BOY}, {GIRL}, two children, running side by side, waterside town street, blue sky, clouds, watercolor, no other people"),
    ("S4-C2", "huge pale rainbow whale, rainbow colored body, flying across cumulonimbus clouds, low angle, blue sky, summer daytime, watercolor, solo, no humans"),
    ("S5-C1", "1boy, child, 10 years old, elementary school student, short black hair, blue t-shirt, beige shorts, small child body, 1girl, child, 10 years old, elementary school student, short brown hair, yellow dress, small child body, running, green field, blue sky, no other people, no accessories"),
    ("S5-C2", f"{BOY}, {GIRL}, standing, grassy hill, looking up, blue sky, cumulonimbus clouds, watercolor, no other people"),
    ("S6-C1", f"dragon, teal scales, wings, {GIRL}, {BOY}, standing on grassy hill, together, watercolor, clear sky, no other people"),
    ("S6-C2", "small young dragon, teal scales, mint green scales, big pale cyan wings, short horns, bright eyes, flying, rainbow-colored clouds, blue sky, watercolor, no humans"),
    ("S6-C3", f"{GIRL}, {BOY}, small young dragon, teal scales, mint green scales, short horns, standing together on grassy hill, watercolor, clear summer sky, no other people"),
    ("S7-C1", "full body dragon, small young dragon, teal scales, mint green scales, wings spread, short horns, pushing a white cloud, blue sky, watercolor, no humans"),
    ("S7-C2", "whale, rainbow colored, flying, sunbeam, sunlight, clouds, summer sky, watercolor, solo, no humans"),
    ("S8-C1", "whale, rainbow colored, flying, clouds, summer sky, watercolor, solo, no humans"),
    ("S8-C2", "close-up, hand, reaching, sky, no humans"),
    ("S9-C1", "whale, flying, rising, blue sky, green hill, low angle, rainbow, no humans"),
    ("S9-C2", f"{WHALE}, flying, long arc, rainbow trail, light particles, clouds, blue sky, full body, solo, no humans"),
    ("S9-C3", f"{WHALE}, small in the distance, wide shot, flying among clouds, blue sky, rainbow, watercolor, no humans"),
    ("S10-C1", f"{WHALE}, rainbow colored whale, pastel rainbow body, circling in the sky, rainbow ring, light trail, blue sky, cumulonimbus clouds, wide shot, watercolor, no humans, no people"),
    ("S10-C2", f"{BOY}, {GIRL}, standing side by side, waving hands, arms raised, smiling, facing the viewer, hilltop, blue sky, cumulonimbus clouds, watercolor, no other people"),
    ("S10-C3", "whale, pale rainbow body, rounded body, single tail fluke, close-up, head, blue sky, solo, no humans"),
    ("S11-C1", f"{GIRL}, {BOY}, standing on grassy hill, from behind, looking up, wide shot, watercolor, no other people"),
    ("S11-C2", "blue sky, white clouds, pale rainbow light, one glowing light particle falling, watercolor, no humans"),
    ("S12-C1", "hand, palm, holding a single rainbow water drop, teardrop, transparent, pale rainbow colors, blue sky, white clouds, watercolor, simple"),
    ("S12-C2", f"{GIRL}, holding a small rainbow water drop in her hand, smiling, {BOY}, standing beside her, looking at each other, hilltop, blue sky, watercolor, no other people"),
    ("S12-C3", "hand, holding a single rainbow water drop, teardrop, transparent, pale rainbow colors, water puddle reflecting blue sky and white clouds, watercolor, simple"),
]

EXTRA_NEG = {
    "S1-C1": "blue whale, plain blue, monochrome, rainbow only, no whale, dolphin, fish, multiple whales, cute, chibi",
    "S2-C1": "standing, flood, deep water, ocean, bag, backpack, holding bag",
    "S2-C2": "sphere, ball, glass, orb, object, dolphin, whale, fish, ocean, sea, waves, cloud only, abstract",
    "S3-C2": "walking, holding hands, girl pointing, extra people, crowd, adult, long hair",
    "S4-C1": "three children, three people, extra child, extra girl, extra boy, background people, crowd",
    "S4-C2": "dolphin, fish, two whales, children, people, bird, multiple whales, plain blue, long hair, blonde hair, teenager, tall, older, high school student, young adult, woman, man, mature proportions, large body, long legs",
    "S5-C1": "older, high school student, junior high student, young adult, woman, man, teenage girl, teenage boy, tall body, long legs, mature face, adult face, large body, mature proportions, long hair, adult, teenager",
    "S1-C2": "red ribbon, red bow, blue ribbon, blue collar, red collar, barefoot, adult, teenager, tall, long hair, older, high school student, young adult, woman, man, mature face, mature proportions, large body",
    "S10-C1": "adult, teenager, older boy, tall, long legs, large body, mature proportions, high school student, young adult, woman, man, long hair, extra people, crowd, people, children, girl, boy",
    "S6-C1": "flying, giant dragon, adult dragon, large dragon, serpentine, long body, girl flying, fairy wings, extra people, crowd, holding hands",
    "S6-C2": "white dragon, purple dragon, giant dragon, adult dragon, large dragon, serpentine, long pointed snout, two dragons, multiple dragons, bird, bat, dolphin, fish",
    "S6-C3": "flying, giant dragon, adult dragon, large dragon, blue dragon, purple dragon, serpentine, long body, whale, bird, bat, extra people, crowd, holding hands, fairy wings",
    "S7-C1": "dragon head only, close-up, portrait, two dragons, multiple dragons, giant dragon, adult dragon, large dragon, blue dragon, purple dragon, pokemon, creatures, bird, bat, phoenix",
    "S7-C2": "dragon, bird, bat, two whales, multiple whales, dolphin, fish, abstract object, glass, rainbow only",
    "S8-C1": "bird, two people, island, no whale, multiple whales, dolphin, fish, rainbow only",
    "S10-C2": "holding hands, walking away, from behind, back, sitting",
    "S11-C1": "walking, sitting, man, adult, barefoot, brown pants, long pants, dark pants, holding hands, running, flying children, fairy wings, giant dragon, adult dragon, large dragon, serpentine, extra people, crowd, whale",
    "S11-C2": "whale, dragon, people",
    "S12-C1": "face, head, hair, eyes, flower, blossom, petals, leaves, plant, sphere, ball, orb, glass ball, crystal ball, round ball, multiple droplets, water drops, splash, dripping, dripping water, melting, puddle, paintbrush, brushes, adult hand, large hand, white background",
    "S12-C2": "two girls, long hair, adult female, extra people",
    "S12-C3": "face, head, hair, eyes, sphere, ball, glass, orb, glass ball, crystal ball, round ball, flower, leaves, plant, multiple droplets, water drops, splash, drip, dripping water, melting, paintbrush, brushes, ocean, sea, waves, only sky",
}

# Additional per-cut assets (ref_02.png etc.). These complement ref_01 when a
# cut needs another character or action that could not be combined in one image.
EXTRA_CUTS = [
    ("S1-C1", "water splash, abstract water droplets, rainbow colored light particles, bright blue sky, summer, watercolor, no animal, no whale, no dolphin, no humans"),
    ("S1-C2", "macro close-up of one eye of a girl, short brown hair, yellow dress, iris reflecting a tiny rainbow whale flying in blue sky, clear reflection in the eye, watercolor, no other people"),
    ("S2-C1", "1girl, child, short brown hair, yellow dress, solo, squatting, crouching, reaching hand toward water surface, puddle, waterside path, close-up, watercolor, no other people, no accessories"),
    ("S2-C2", "whale tail, whale tail fluke, dark blue tail fin, two flukes, watercolor, plain white background, simple, no humans"),
    ("S3-C1", "1boy, child, short black hair, blue t-shirt, beige shorts, bare legs, mid-stride, running fast, 1girl, child, short brown hair, yellow dress, standing, looking up at sky, waterside town street, blue sky, watercolor, no other people"),
    ("S3-C2", "1boy, child, short black hair, blue t-shirt, beige shorts, solo, full body, pointing up at sky with right index finger, arm raised high, side view, blue sky, watercolor, no other people"),
    ("S4-C1", "1boy, child, short black hair, blue t-shirt, beige shorts, running, mid-stride, 1girl, child, short brown hair, yellow dress, running beside him, waterside town street, blue sky, watercolor, no other people"),
    ("S4-C2", "1girl, child, 10 years old, elementary school student, short brown hair, yellow hair ribbon, yellow dress, small child body, 1boy, child, 10 years old, elementary school student, short black hair, blue t-shirt, beige shorts, small child body, from behind, looking up at the sky, waterside path, cumulonimbus clouds, watercolor, no other people"),
    ("S5-C2", "1boy, child, short dark hair, blue t-shirt, beige shorts, standing on grassy hill, looking up at sky, 1girl, child, short brown hair, yellow hair ribbon, yellow dress, standing beside him, looking up at sky, blue sky, cumulonimbus clouds, watercolor, no other people"),
    ("S6-C1", "dragon, small young dragon, teal scales, mint green scales, dragon head peeking from behind a large rock, only head and wings visible, rock in front, not on top of rock, rounded compact body, short tail, short horns, bright eyes, watercolor, no humans, not chibi, normal proportions"),
    ("S6-C2", "full body dragon, small young dragon, teal scales, mint green scales, big pale cyan wings, short horns, flying, blue sky, watercolor, no humans"),
    ("S6-C3", "wide shot, 1girl, child, 10 years old, elementary school student, short brown hair, yellow hair ribbon, yellow dress, small child body, 1boy, child, 10 years old, elementary school student, short black hair, blue t-shirt, beige shorts, small child body, (child-sized dragon:1.4), (small teal dragon:1.4), same height as the children, rounded compact body, short tail, short legs, short horns, small pale cyan wings, teal scales, standing in a row on grassy hill, full body dragon, watercolor, clear sky, no other people"),
    ("S7-C2", "full body dragon, small young dragon, teal scales, mint green scales, wings spread, pushing white cloud, sunlight, blue sky, watercolor, no humans"),
    ("S8-C1", "wide shot, 1girl, child, 10 years old, elementary school student, short brown hair, yellow hair ribbon, yellow dress, small child body, 1boy, child, 10 years old, elementary school student, short black hair, blue t-shirt, beige shorts, small child body, (child-sized dragon:1.4), (small teal dragon:1.4), same height as the children, rounded compact body, short tail, short legs, short horns, small pale cyan wings, teal scales, standing in a row on hilltop, from behind, looking up, full body dragon, watercolor, no other people"),
    ("S8-C2", "1girl, child, short brown hair, yellow dress, raising one hand toward the sky, arm extended, stopping, 1boy, child, short dark hair, blue t-shirt, beige shorts, standing beside her, looking at her hand, standing on grassy hill, blue sky, watercolor, no other people"),
    ("S9-C2", "giant rainbow whale, flying in a long arc across the sky, rainbow trail and light particles, small teal dragon flying far behind, blue sky, cumulonimbus clouds, watercolor, no humans"),
    ("S9-C3", "full body dragon, small teal dragon, teal scales, mint green scales, dragon head, short horns, snout, no beak, big pale cyan wings, bright eyes, landing on grassy hill, wings spread, watercolor, no humans"),
    ("S10-C1", "1girl, child, short brown hair, yellow dress, 1boy, child, short dark hair, blue t-shirt, beige shorts, small teal dragon, standing on hilltop, waving, arms raised, wide shot, watercolor, no other people"),
    ("S10-C2", "1girl, child, short brown hair, yellow dress, waving hand, 1boy, child, short dark hair, blue t-shirt, beige shorts, waving hand, small teal dragon flying above them, grassy hilltop, blue sky, cumulonimbus clouds, watercolor, no other people"),
    ("S11-C1", "1girl, child, short brown hair, yellow dress, 1boy, child, short dark hair, blue t-shirt, beige shorts, standing on grassy hill, from behind, looking up, wide shot, watercolor, no other people"),
    ("S11-C2", "one small glowing rainbow light particle, falling from the sky, soft glow, pale rainbow colors, blue sky, white clouds, watercolor, simple, no humans"),
    ("S12-C1", "a single clear water drop, teardrop shape, transparent water, pale rainbow colored refraction inside, held in a small open child's palm, hand close-up, plain white background, watercolor paper texture, delicate brush strokes, no humans"),
    ("S12-C2", "1girl, child, short brown hair, yellow dress, cupped hands holding a single clear water drop, teardrop shape, transparent water, pale rainbow colored refraction inside, looking at the drop, smiling softly, grassy hill, blue sky, cumulonimbus clouds, watercolor, no other people, no hat"),
    ("S12-C3", "a shallow water puddle reflecting blue sky and white clouds, ripples, close-up, summer afternoon, watercolor, no humans, no hand"),
]

EXTRA_ONLY_NEG = {
    "S1-C1": "whale, dolphin, fish, animal, people, person, girl, boy, text, dark, night, ocean, sea, waves, rain, umbrella, dragon",
    "S1-C2": "full body, full face, multiple girls, adult, long hair, extra people, crowd, plain eye, no reflection, whale in background, whale outside eye, whale body, giant whale, hat, glasses",
    "S2-C1": "standing, walking, adult, long hair, extra people, crowd, holding bag, backpack, deep water, ocean, whale, dry floor",
    "S2-C2": "full whale, whale body, whale head, eye, mouth, droplet, water drop, sphere, ball, fish, dolphin, ocean, sea, sky, clouds, abstract, multiple tails, people",
    "S3-C1": "walking, standing still, sitting, long pants, jeans, trousers, holding hands, adult, long hair, extra people, crowd, girl running, both running, looking at each other",
    "S3-C2": "girl, female, woman, walking, holding hands, arms down, hands in pockets, standing, extra people, crowd, adult, long hair",
    "S4-C1": "walking, holding hands, standing still, sitting, long pants, jeans, trousers, adult, extra people, crowd, long hair, whale, dragon",
    "S4-C2": "adult, extra people, crowd, long hair, blonde hair, hats, giant dragon, whale, teenager, tall, older, high school student, young adult, woman, man, mature proportions, large body, long legs",
    "S5-C2": "walking, running, sitting, holding hands, adult, long hair, extra people, crowd, looking down, looking at viewer",
    "S6-C1": "chibi, big head, big eyes, full body only, flying, adult dragon, large dragon, giant dragon, serpentine, long body, bird, bat, wolf, cat, blue dragon, purple dragon, extra people, crowd, no dragon, empty rock, long tail, white dragon, white body, white scales, silver dragon, sitting on rock, standing on rock",
    "S6-C2": "bird, phoenix, eagle, bat, whale, large dragon, adult dragon, giant dragon, serpentine, long body, white dragon, purple dragon, two dragons, multiple dragons",
    "S6-C3": "flying, adult dragon, large dragon, giant dragon, ethereal dragon, towering dragon, huge dragon, massive dragon, big dragon, dragon bigger than children, sky dragon, serpentine, long body, long tail, blue dragon, purple dragon, whale, extra people, crowd, holding hands, hugging, embracing, fairy wings, adult, teenager, tall, long hair, older, high school student, young adult, woman, man, mature proportions",
    "S7-C2": "dragon head only, close-up, portrait, adult dragon, large dragon, giant dragon, blue dragon, purple dragon, two dragons, multiple dragons, bird, bat, phoenix, whale",
    "S8-C1": "extra people, adult, teenager, tall, flying children, fairy wings, girl wings, wings on children, giant dragon, adult dragon, large dragon, huge dragon, massive dragon, big dragon, dragon bigger than children, sky dragon, serpentine, long body, long tail, ethereal, towering, bird, bat, extra kids, long hair, older, high school student, young adult, woman, man, mature proportions, multiple dragons, hugging, holding hands",
    "S8-C2": "holding hands, touching, hand in hand, adult, long hair, extra people, crowd, walking, running, sitting, giant dragon, whale",
    "S9-C2": "adult dragon, large dragon, giant dragon, multiple whales, multiple dragons, bird, bat, fish, dolphin, people, crowd",
    "S9-C3": "flying high, adult dragon, large dragon, giant dragon, multiple dragons, bird, beak, feathers, feathered wings, crest, bat, fish, dolphin, people, crowd, city, white dragon, purple dragon, clouds only, no dragon",
    "S10-C2": "adult, long hair, extra people, crowd, standing still, sitting, holding hands, giant dragon, adult dragon, multiple dragons",
    "S11-C2": "multiple particles, stars, moon, sun, flower, sphere, glass ball, people, text, dark, night",
    "S10-C1": "adult, man, woman, couple, long hair, yellow shirt, holding hands, extra people, crowd, flying children, fairy wings, giant dragon, adult dragon, large dragon",
    "S11-C1": "adult, man, woman, couple, long hair, yellow shirt, red shirt, holding hands, walking, sitting, brown pants, long pants, extra people, crowd, flying children, fairy wings, giant dragon, adult dragon, large dragon, serpentine",
    "S12-C1": "face, head, hair, eyes, flower, blossom, petals, leaves, plant, sphere, ball, orb, glass ball, crystal ball, round ball, multiple droplets, water drops, splash, dripping, dripping water, melting, puddle, paintbrush, adult hand, large hand, background scenery, complex background",
    "S12-C2": "boy, hat, headwear, adult, long hair, extra people, crowd, multiple droplets, water drops, flower, blossom, sphere, glass ball, crystal ball, extra drop",
    "S12-C3": "hand, palm, fingers, face, head, hair, eyes, flower, blossom, petals, leaves, plant, sphere, ball, orb, glass ball, crystal ball, round ball, droplet, water drop, multiple droplets, splash, dripping, dripping water, ocean, sea, waves, paintbrush, background scenery, complex background",
}

def post(path, data=None):
    req = urllib.request.Request(
        IMG_URL + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req))


def make_graph(prompt, seed, width=1344, height=768, steps=28, cfg=6.5, negative=BASE_NEG):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CKPT}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["1", 1]}},
        "4": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
        "5": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0],
            "latent_image": ["4", 0], "seed": seed, "steps": steps, "cfg": cfg,
            "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": f"film_cuts/{prompt}"}},
    }


def generate(cid, scene_prompt, seed, skip_existing, variant=1, neg_override=None):
    filename = f"ref_{variant:02d}.png"
    target = os.path.join(OUT_ROOT, cid, filename)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.exists(target) and skip_existing:
        print(f"SKIP {cid} -> {target}", flush=True)
        return {"id": cid, "filename": filename, "status": "skipped", "path": target,
                "seed": seed, "width": 1344, "height": 768, "bytes": os.path.getsize(target)}
    prompt = f"{BASE_POS}, {scene_prompt}"
    neg_extra = neg_override if neg_override is not None else EXTRA_NEG.get(cid)
    negative = BASE_NEG + (", " + neg_extra if neg_extra else "")
    graph = make_graph(prompt, seed, negative=negative)
    graph["7"]["inputs"]["filename_prefix"] = f"film_cuts/{cid}"
    t0 = time.time()
    pid = post("/prompt", {"prompt": graph})["prompt_id"]
    while True:
        h = json.load(urllib.request.urlopen(IMG_URL + "/history/" + pid))
        if pid in h:
            break
        time.sleep(1)
    h = h[pid]
    status = h.get("status", {}).get("status_str", "error")
    wall = round(time.time() - t0, 1)
    rec = {"id": cid, "filename": filename, "status": status, "wall": wall,
           "seed": seed, "width": 1344, "height": 768, "path": target, "prompt": prompt,
           "negative": negative}
    if status != "success":
        rec["error"] = h.get("status")
        print(f"FAIL {cid} wall={wall}s status={status}", flush=True)
        return rec
    img = h["outputs"]["7"]["images"][0]
    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""), "type": img.get("type", "output")})
    data = urllib.request.urlopen(IMG_URL + "/view?" + q).read()
    with open(target, "wb") as f:
        f.write(data)
    rec["bytes"] = len(data)
    print(f"OK {cid} seed={seed} wall={wall}s -> {target} ({len(data)} bytes)", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--variant", type=int, default=None)
    ap.add_argument("--extras", action="store_true")
    args = ap.parse_args()
    wanted = {x.strip() for x in args.only.split(",") if x.strip()}
    manifest = {}
    if os.path.exists(MANIFEST):
        try:
            manifest = json.load(open(MANIFEST, encoding="utf-8"))
        except Exception:
            manifest = {}
    if args.extras:
        variant = args.variant or 2
        results = []
        for idx, (cid, scene_prompt) in enumerate(EXTRA_CUTS):
            if wanted and cid not in wanted:
                continue
            seed = int(os.environ.get("CUT_SEED_BASE", "18001")) + idx + (variant - 1) * 1000
            results.append(generate(cid, scene_prompt, seed, args.skip_existing, variant,
                                    neg_override=EXTRA_ONLY_NEG.get(cid)))
        extras = {(r["id"], r["filename"]): r for r in manifest.get("extra_assets", [])}
        for r in results:
            extras[(r["id"], r["filename"])] = r
        ordered_extras = []
        for cid, _ in EXTRA_CUTS:
            fn = f"ref_{variant:02d}.png"
            if (cid, fn) in extras:
                ordered_extras.append(extras.pop((cid, fn)))
        ordered_extras.extend(extras.values())
        manifest.setdefault("style", "st_water")
        manifest.setdefault("model", CKPT)
        manifest.setdefault("width", 1344)
        manifest.setdefault("height", 768)
        manifest["base_positive"] = manifest.get("base_positive", BASE_POS)
        manifest["base_negative"] = manifest.get("base_negative", BASE_NEG)
        manifest.setdefault("cuts", [])
        manifest["extra_assets"] = ordered_extras
        os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
        with open(MANIFEST, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        print(json.dumps({"manifest": MANIFEST, "mode": "extras", "count": len(results),
                          "total": len(ordered_extras),
                          "ok": sum(1 for r in results if r.get("status") in ("success", "skipped"))}))
        return
    variant = args.variant or 1
    results = []
    for idx, (cid, scene_prompt) in enumerate(CUTS):
        if wanted and cid not in wanted:
            continue
        seed = int(os.environ.get("CUT_SEED_BASE", "4001")) + idx + (variant - 1) * 1000
        results.append(generate(cid, scene_prompt, seed, args.skip_existing, variant))
    existing = {r["id"]: r for r in manifest.get("cuts", [])}
    for r in results:
        existing[r["id"]] = r
    ordered = [existing[cid] for cid, _ in CUTS if cid in existing]
    payload = {
        "style": "st_water",
        "model": CKPT,
        "width": 1344,
        "height": 768,
        "base_positive": BASE_POS,
        "base_negative": BASE_NEG,
        "cuts": ordered,
    }
    if "extra_assets" in manifest:
        payload["extra_assets"] = manifest["extra_assets"]
    if "review" in manifest:
        payload["review"] = manifest["review"]
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(json.dumps({"manifest": MANIFEST, "count": len(results), "total": len(ordered),
                      "ok": sum(1 for r in results if r.get("status") in ("success", "skipped"))}))


if __name__ == "__main__":
    main()
