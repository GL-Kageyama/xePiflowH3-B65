#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STEAM HEART（steampunk_parkour）のプロンプトと R2V spec を生成する。

usage:
    python3 scripts/make_sp_prompts.py            # すべて生成
    python3 scripts/make_sp_prompts.py --list     # 名前だけ表示

書き出し:
    prompts/steampunk_parkour/<name>.txt
    prompts/steampunk_parkour/specs/<name>.json   （images は ComfyUI input からの相対パス）
    prompts/steampunk_parkour/sp_manifest.json

演出要素（09/10 検証の語彙）:
    D1 2段カメラ / D2 新要素の出現 / D3 反応の演技 /
    D4 前景レイヤー / D5 insert・視線 / D6 前カットからの継続
"""
import argparse
import hashlib
import json
import os

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(PROJ, "prompts", "steampunk_parkour")
SPECS = os.path.join(P, "specs")
INPUT_SUB = "steamheart"
W, H, L = 864, 480, 124

CUTS = []

CUTS += [
    dict(name="sp01_j1", cut="1,14", elems="D1,D2,D4", dialogue=False,
         refs=["ref_zeff_full.png", "env_night_sky.png"],
         note="J1 大ジャンプ（シルエット・タイトル／#14 で再使用）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night. "
             "The camera starts wide on a deep navy sky with a big softened moon with a halo, drifting steam clouds, "
             "and verdigris-green copper rooftops below above the sea of white steam glowing amber. "
             "A tiny silhouette of a slim 17-year-old thief with a long crimson-red scarf stands at the roof edge and "
             "leaps across the gap from left to right; as he flies the framing tightens so his body fills a third of the "
             "frame, the glowing cyan orb at his chest and the scarf arcing behind him. "
             "A dark chimney silhouette drifts through the foreground once. "
             "Silhouette look, no face detail, single leap, no flip. Wind and distant steam only.")),
    dict(name="sp02_dr_angry", cut="2", elems="D1,D2,D3,D4", dialogue=True,
         refs=["ref_dr_full.png", "ref_dr_face.png", "env_roof_lab.png"],
         note="博士① 怒る（crash push-in・台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night, in front of a rooftop "
             "workshop with brass pipes, a copper boiler, glass globes of glowing amber vapor, and the sea of white steam "
             "below an iron railing. Start wide: the short round old inventor — big cloud-like white mustache, brass goggles "
             "on his forehead, burnt-brown leather apron, round copper boiler backpack with one short smokestack, "
             "wrench-shaped cane — stands small in the frame. The camera pushes in fast to a close-up of his angry face as he "
             "shakes the cane and shouts; spiky jets of white steam burst from the smokestack on his back; steam drifts once "
             "across the lower foreground. He shouts in a raspy, high-pitched old man's voice: "
             "\"泥棒め！わしの子を返せーっ！\" Hold the angry face for a second.")),
    dict(name="sp03_lyra_rise", cut="3", elems="D1,D2,D3", dialogue=True,
         refs=["ref_lyra_full.png", "ref_lyra_face.png", "env_night_sky.png"],
         note="リラ① 翼展開→上昇（縦追従ティルト・台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night sky with a big softened "
             "moon and steam clouds. Start on the porcelain-white android girl — short silver-white bob, white knee-length "
             "dress with gold trim, glowing cyan core on her chest, large brass wings with glowing cyan edges — standing "
             "small on a verdigris-green copper roof edge. Her brass wings unfold wide with a click and the cyan core "
             "brightens; she says quietly and calmly: \"発見。盗人サン、追跡します。\" She then lifts off and rises into "
             "the sky as white steam jets downward; the camera tilts up to follow her so her spread wings fill much of the "
             "frame. Wind and steam hiss.")),

    dict(name="sp04_zeff_run", cut="4", elems="D2,D3,D4", dialogue=True,
         refs=["ref_zeff_full.png", "ref_heart_full.png", "env_course_panorama.png"],
         note="ゼフ④ 盗品を抱えて走る（低角バックトラック・台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night, verdigris-green copper "
             "rooftops with the sea of white steam glowing amber far below. A low-angle camera tracks backward in front of "
             "the slim 17-year-old thief — messy chestnut-brown hair, amber eyes, cocky grin with a tiny fang, cropped "
             "deep-teal hooded jacket, thick long crimson-red scarf, cream gloves, cream-and-brown boots — as he runs left "
             "to right hugging a round brass orb with glowing cyan cores to his chest; the cyan glow lights his face and "
             "grin as he glances down and then ahead. A roof edge and a wisp of steam drift through the foreground once. "
             "He says brightly: \"悪いな、博士。借りるだけさ！\" The long scarf streams straight behind him.")),
    dict(name="sp05_zeff_sprint", cut="5", elems="D1,D4,D6", dialogue=False,
         refs=["ref_zeff_full.png", "env_course_panorama.png"],
         note="① スプリント（低角トラッキング）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night on verdigris-green "
             "copper roofs, the sea of white steam glowing amber below, a distant clock tower. Low tracking camera on the "
             "slim thief in a long crimson-red scarf sprinting from left to right along the roof ridge, scarf streaming "
             "straight behind him. The framing starts wide with a small figure and tightens toward the end so he is larger "
             "in frame. A puff of white steam crosses the foreground once as he passes a roof vent. "
             "Footfalls on copper, cloth flap, wind.")),
    dict(name="sp19_lyra_glide", cut="5b", elems="D1,D2,D5", dialogue=False,
         refs=["ref_lyra_full.png", "env_night_sky.png"],
         note="チェイス #5b リラ② 滑空",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night sky above the steam "
             "city, a big softened moon with a halo. Start on a distant small white-and-cyan figure in the sky, then the "
             "framing tightens as the porcelain-white android girl — silver-white bob, white dress with gold trim, glowing "
             "cyan core, large brass wings with glowing cyan edges — glides from left to right with thin white steam jets "
             "trailing behind her; she looks down toward the rooftops below and her cyan eyes track a target. "
             "The sea of white steam and amber city lights far below, deep navy sky. Wind and steady steam hiss.")),
    dict(name="sp06_vault", cut="6", elems="D1,D4,D6", dialogue=False,
         refs=["ref_zeff_full.png", "env_detail_railing.png"],
         note="② レールヴォルト（vault）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; a thick iron rooftop "
             "railing with brass ornaments fills the lower third, verdigris-green copper roofs behind, the sea of white "
             "steam glowing amber below. The slim thief in a long crimson-red scarf runs from left to right, plants one "
             "hand briefly on the railing and vaults over it, and keeps running. The framing starts a little wide and "
             "tightens slightly as he vaults; a brass pipe edge slides through the foreground once. The red scarf streams "
             "behind. Metal clang on the railing, boot steps.")),
    dict(name="sp07_slide", cut="7", elems="D1,D2,D4", dialogue=False,
         refs=["ref_zeff_full.png", "env_detail_steam_pipe.png"],
         note="③ スライド（slide・低い真横）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Low side view at night; "
             "a thick brass steam pipe crosses the top of the frame, verdigris-green copper roof behind. The slim thief in "
             "a long crimson-red scarf slides under the pipe from left to right, leaning far back with his legs forward; "
             "a puff of white steam bursts from the pipe as he passes; steam drifts once through the lower foreground; "
             "the framing tightens slightly toward the end. Hiss of steam, shoe scrape on copper.")),

    dict(name="sp08_balance", cut="8", elems="D1,D3,D4", dialogue=False,
         refs=["ref_zeff_full.png", "env_detail_iron_beam.png"],
         note="④ レールバランス（俯瞰追走）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; an overhead tracking "
             "camera above a narrow iron beam, the sea of white steam glowing amber far below, city lights beyond. "
             "The slim thief in a long crimson-red scarf walks carefully along the beam from left to right with both arms "
             "stretched out for balance, taking small careful steps; the camera starts wide showing the beam and the drop, "
             "then tightens on him as he windmills one arm to keep balance. Steam drifts through the lower foreground once. "
             "Hollow metallic clinks, wind.")),
    dict(name="sp28_lyra_dive", cut="8b", elems="D1,D2,D3", dialogue=False,
         refs=["ref_lyra_full.png", "ref_lyra_face.png", "env_course_panorama.png"],
         note="チェイス #8b リラ 降下・接近",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night sky above verdigris-green "
             "copper rooftops, the sea of white steam glowing amber below. Start high and wide on the sky; the porcelain-white "
             "android girl descends from the upper frame toward the roof, brass wings spread with glowing cyan edges, white "
             "steam jetting downward; she stops hovering just above the roof edge, her face set with quiet determination, the "
             "cyan core bright. The framing tightens as she descends. Steam hiss, wing click.")),
    dict(name="sp09_gapjump", cut="9", elems="D1,D2,D4", dialogue=False,
         refs=["ref_zeff_full.png", "env_course_panorama.png"],
         note="⑤ ギャップジャンプ（俯瞰→横・leap）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; an overhead-then-side "
             "camera above verdigris-green copper rooftops with a gap between them, the sea of white steam glowing amber far "
             "below. Start wide as the slim thief in a long crimson-red scarf runs and leaps from left to right across the "
             "gap: the framing tightens mid-leap so his stretched body fills the frame, the opposite roof and the sea of "
             "lights come into view, and a burst of white steam from the take-off drifts through the foreground once. Body "
             "stretched mid-air, no flip; the shot ends in mid-air over the opposite roof. Take-off thud, wind.")),
    dict(name="sp30_chase_2shot", cut="9b", elems="D1,D2,D3", dialogue=False,
         refs=["ref_zeff_full.png", "ref_lyra_full.png", "env_course_panorama.png"],
         note="チェイス #9b 2ショット追走（要検証）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; side view of "
             "verdigris-green copper rooftops, the sea of white steam glowing amber below, a big softened moon. In the "
             "foreground the slim thief in a long crimson-red scarf runs from left to right hugging a glowing cyan orb at his "
             "chest; far behind him in the night sky the winged android girl glides after him as a small white-and-cyan "
             "figure. The framing tightens slightly and he glances back over his shoulder at her for a moment, then faces "
             "forward. Steam drifts through the lower foreground once. Wind, footfalls, distant steam.")),

    dict(name="sp10_wallkick_foot", cut="10", elems="D1,D4,D5", dialogue=False,
         refs=["ref_zeff_full.png", "env_detail_brick_wall.png"],
         note="⑥a 壁キック（足元 insert）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Extreme close-up at night of "
             "a cream-and-brown boot with a brass toe cap kicking hard off a red brick wall; a small puff of brick dust "
             "bursts from the wall; the framing tightens further into the boot and dust; white steam drifts through the "
             "foreground once; warm amber window light behind. No face, no full body. Hard thump, dust.")),
    dict(name="sp11_wallkick_leap", cut="11", elems="D1,D2,D6", dialogue=False,
         refs=["ref_zeff_full.png", "env_detail_brick_wall.png"],
         note="⑥b 壁から跳ぶ（wall-run・whip pan で次へ）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; side view with the red "
             "brick wall at the left edge of the frame. The slim thief in a long crimson-red scarf leaps diagonally from the "
             "left edge across to a rooftop ledge on the right, body stretched, no flip, the scarf streaming behind him; the "
             "opposite ledge and its amber lamps come into view as the framing tightens; a whip pan at the end blurs toward "
             "the next rooftop. Brick dust, wind.")),
    dict(name="sp12_drop", cut="12", elems="D1,D2", dialogue=False,
         refs=["ref_zeff_full.png", "env_detail_chimney.png"],
         note="⑦ ドロップ（縦追従ティルト down）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; side view on top of a "
             "tall brick chimney with copper bands. The slim thief in a long crimson-red scarf jumps down from the chimney "
             "toward a lower verdigris-green copper roof, the scarf streaming upward; the camera tilts down following the "
             "fall as he drops behind the roof edge and disappears from view; the lower roof and the sea of white steam come "
             "into view. Wind whoosh, steam hiss.")),
    dict(name="sp13_roll", cut="13", elems="D1,D3,D6", dialogue=False,
         refs=["ref_zeff_full.png", "env_course_panorama.png"],
         note="⑧ ランディングロール（roll・挑戦枠）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; side view on a "
             "verdigris-green copper roof, the sea of white steam glowing amber behind. The slim thief in a long crimson-red "
             "scarf lands, tucks into a forward shoulder roll and rises smoothly to his feet in one fluid motion, then draws "
             "a quick breath with a small relieved smile; the framing tightens as he rises. Steam drifts once across the "
             "lower foreground. Landing thud, roof scrape, wind.")),

    dict(name="sp14_pose", cut="15", elems="D1,D3,D4", dialogue=False,
         refs=["ref_zeff_full.png", "ref_zeff_face.png", "ref_heart_full.png"],
         note="ゼフ② 決めポーズ（snap zoom・挑戦枠）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; a verdigris-green "
             "copper rooftop, the sea of white steam glowing amber below. Medium shot: the slim thief rises from a low "
             "crouch cradling a round brass orb with glowing cyan cores under his left arm, flicks one end of his long "
             "crimson-red scarf with his free hand so it billows across the foreground once, hooks a thumb in the scarf and "
             "flashes a cocky grin with a tiny fang; the camera snaps zoom to his face at the end. Cloth whoosh, wind.")),
    dict(name="sp15_slip", cut="16", elems="D1,D2,D3,D4", dialogue=True,
         refs=["ref_zeff_full.png", "ref_zeff_face.png", "env_course_panorama.png"],
         note="ゼフ③ ズッコケ（push-in・台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; a verdigris-green "
             "copper rooftop, the sea of white steam glowing amber behind. Medium shot: the slim thief steps on a loose "
             "copper panel and slips, arms windmilling wildly, nearly falls, catches himself and freezes in a stiff awkward "
             "stance; one end of his crimson-red scarf droops and drags across the foreground; a puff of white steam and dust "
             "pops from the panel; the camera pushes in fast to his sheepish embarrassed grin as he says in a small voice: "
             "\"……見なかったことにしてくれ。\" Hold the sheepish face for a second.")),
    dict(name="sp16_orb_roll", cut="17", elems="D1,D2,D5", dialogue=False,
         refs=["ref_heart_full.png", "ref_candela_full.png", "env_detail_copper_roof.png"],
         note="E1 転がるハート＋白い前足（insert）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; low-angle close-up on "
             "verdigris-green copper roof panels. A round brass orb with glowing cyan cores and a small valve on top rolls "
             "from left to right across the copper panels, wobbling to a stop; the framing starts on the orb then tightens "
             "as two white cat paws appear in the foreground right beside it, the cyan glow lighting the white fur; only the "
             "paws are visible. Rolling clatter, then a soft bell chime.")),
    dict(name="sp17_candela", cut="18", elems="D1,D2,D3,D4", dialogue=False,
         refs=["ref_candela_full.png", "ref_candela_face.png", "ref_heart_full.png"],
         note="カンテラ① くわえて振り返る（snap zoom）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night; an iron railing, the "
             "night city and the sea of white steam behind. A chubby black-and-white tuxedo cat with big green eyes, white "
             "chest, muzzle and front paws and a brass bell collar walks along the railing from left to right holding a round "
             "brass orb with glowing cyan cores gently in his mouth, the cyan glow lighting his white muzzle and the bell; he "
             "stops and turns his head to the camera with a smug look; the camera snaps zoom to his face at the end; orb "
             "light and a wisp of steam pass through the foreground once. Short meow, bell chime.")),
]

# 比較版・代替カット（既存プロンプトの部分置換で作る）
VARIANTS = [
    dict(base="sp02_dr_angry", name="sp02_dr_angry_static", note="（比較）静止版（R5 検証）",
         repl=[("The camera pushes in fast to a close-up of his angry face as he ",
                "The camera is static in a medium shot of him as he "),
               ("Hold the angry face for a second.", "He stays angry through the end.")]),
    dict(base="sp09_gapjump", name="sp09_gapjump_static", note="（比較）静止版（R7 フォールバック）",
         repl=[("an overhead-then-side camera above", "a static side camera beside"),
               ("the framing tightens mid-leap so his stretched body fills the frame, ", "")]),
    dict(base="sp16_orb_roll", name="sp24_orb_only", note="代替 E1a ハートのみ（前足なし）",
         repl=[("as two white cat paws appear in the foreground right beside it, the cyan glow lighting the white fur; only the ",
                "and stops; the cyan glow lights the copper panels; no characters are visible. "),
               ("paws are visible. ", "")]),
    dict(base="sp13_roll", name="sp25_land_crouch", note="代替 着地クラウチング（前転なし）",
         repl=[("lands, tucks into a forward shoulder roll and rises smoothly to his feet in one fluid motion, then draws ",
                "lands in a low crouch with both hands on the copper roof, then slowly stands up, and draws ")]),
    dict(base="sp14_pose", name="sp26_pose_noheart", note="代替 ゼフ② ハートなし",
         refs=["ref_zeff_full.png", "ref_zeff_face.png", "env_course_panorama.png"],
         repl=[(" cradling a round brass orb with glowing cyan cores under his left arm", " with both hands free"),
               ("with his free hand", "with one hand")]),
]


def build_entries():
    by_name = {c["name"]: c for c in CUTS}
    entries = [dict(c) for c in CUTS]
    for v in VARIANTS:
        base = by_name[v["base"]]
        pr = base["prompt"]
        for a, b in v["repl"]:
            if a not in pr:
                raise SystemExit(f"variant {v['name']}: pattern not found: {a[:50]}")
            pr = pr.replace(a, b)
        entries.append(dict(name=v["name"], cut=base["cut"], elems=base["elems"],
                            dialogue=base["dialogue"],
                            refs=v.get("refs", base["refs"]),
                            note=v["note"] + f"（{base['name']} から派生）", prompt=pr,
                            variant_of=base["name"]))
    return entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    entries = build_entries()
    if args.list:
        for e in entries:
            print(f"{e['name']:24s} cut={e['cut']:5s} elems={e['elems']:12s} "
                  f"dlg={int(e['dialogue'])} refs={len(e['refs'])}")
        return
    os.makedirs(SPECS, exist_ok=True)
    manifest = {"set": "steampunk_parkour", "title": "STEAM HEART",
                "width": W, "height": H, "length": L, "input_subdir": INPUT_SUB,
                "engine": "Singularity V3 + ref2v_turbo_4step / 4step / seed42",
                "cuts": []}
    for e in entries:
        txt = e["prompt"].strip() + "\n"
        with open(os.path.join(P, e["name"] + ".txt"), "w", encoding="utf-8") as f:
            f.write(txt)
        spec = {"name": e["name"],
                "prompt_file": f"projects/steampunk_parkour/prompts/steampunk_parkour/{e['name']}.txt",
                "width": W, "height": H, "length": L,
                "ref_image_size": "match",
                "images": [f"{INPUT_SUB}/{r}" for r in e["refs"]],
                "guides": []}
        with open(os.path.join(SPECS, e["name"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)
        manifest["cuts"].append({
            "name": e["name"], "cut": e["cut"], "elems": e["elems"],
            "dialogue": e["dialogue"], "refs": e["refs"], "note": e["note"],
            "variant_of": e.get("variant_of"),
            "prompt_sha1": hashlib.sha1(txt.encode("utf-8")).hexdigest()[:12],
        })
    with open(os.path.join(P, "sp_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print(f"wrote {len(entries)} prompts + specs; manifest cuts={len(manifest['cuts'])}")


# ---------------------------------------------------------------------------
# v2（PLAN_v2_ja.md）追加カット — 2027-01-01。静（B）は very slow push-in / static、動（S/A）は quick push-in 等。
# ---------------------------------------------------------------------------
CUTS += [
    dict(name="sp32_city_establish", cut="v2-0", elems="D1", dialogue=False,
         refs=["env_city_panorama.png", "env_course_panorama.png"],
         note="v2 街の俯瞰（静・タイトル）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. High wide shot of the "
             "steam city at night: the sea of white steam glows amber between verdigris-green copper roofs, a big "
             "softened moon with a halo hangs in the deep navy sky, a distant clock tower and an iron bridge rise out "
             "of the steam, vapor lamps glow along the rooftops. The camera pushes in very slowly. No characters. "
             "Distant steam hiss and one low steam whistle.")),
    dict(name="sp18_heart_glow", cut="v2-2", elems="D2", dialogue=False,
         refs=["ref_heart_full.png", "env_roof_lab.png"],
         note="v2 台座の orb が脈打つ（静）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Close-up at night of a "
             "round brass orb with glowing cyan cores and a small valve on top, resting on a stone pedestal on a "
             "rooftop; the cyan core pulses slowly like a heartbeat and a thin wisp of white steam rises from the "
             "valve; behind it a warm lab window and brass pipes. Static camera with a very slow push-in. "
             "Quiet: a soft hum only.")),
    dict(name="sp33_dr_pride", cut="v2-3", elems="D1,D3,D4", dialogue=True,
         refs=["ref_dr_full.png", "ref_heart_full.png", "env_roof_lab.png"],
         note="v2 博士が orb を掲げて自慢（静・台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Medium shot in front of "
             "a rooftop workshop at night. The short round old inventor — big cloud-like white mustache, brass goggles "
             "on his forehead, burnt-brown leather apron, round copper boiler backpack with one short smokestack — "
             "puffs out his chest, puts one hand on his hip and proudly raises a round brass orb with glowing cyan "
             "cores to eye level with the other hand; round puffs of white steam float up from his backpack; his "
             "mustache curls in a smug smile. He says proudly in a high-pitched old man's voice: "
             "\"見たか！これが世界にたったひとつの最新作、ステームハートじゃ！\" The camera pushes in very slowly. "
             "Hold his proud face for a second.")),
    dict(name="sp34_steal", cut="v2-4", elems="D5,D2", dialogue=False,
         refs=["ref_zeff_full.png", "ref_heart_full.png", "env_roof_lab.png"],
         note="v2 手が orb を掴む（動・insert）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Close-up insert at "
             "night: a cream-gloved hand snatches a round brass orb with glowing cyan cores from a stone pedestal; the "
             "cyan light spills on the glove and the stone; the hand lifts the orb up and out of the frame as the "
             "camera tilts up with it quickly. Clean and fast. Cloth rustle and a soft clink.")),
    dict(name="sp35_lyra_boot", cut="v2-6", elems="D5,D3", dialogue=False,
         refs=["ref_lyra_full.png", "ref_lyra_face.png"],
         note="v2 リラ起動：目が開きコアが灯る（静）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Extreme close-up of the "
             "porcelain-white android girl's face in darkness; her cyan eyes open and the cyan core on her chest lights "
             "up; her silver-white bob catches the glow. Static camera with a very slow push-in. "
             "A soft mechanical hum and a click.")),
    dict(name="sp36_lyra_interest", cut="v2-15", elems="D5,D3", dialogue=False,
         refs=["ref_lyra_face.png", "ref_lyra_full.png"],
         note="v2 リラの興味：目に走る姿、コアが明るく（静・感情の核）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Close-up of the android "
             "girl's face at night; her cyan eyes track a tiny running figure with a small cyan spark reflected in "
             "them; the core on her chest brightens with curiosity; she tilts her head very slightly. Very slow "
             "push-in, otherwise static. Quiet: distant steam only, no dialogue.")),
]


CUTS += [
    dict(name="sp29_zeff_glance", cut="v2-18", elems="D6,D3", dialogue=False,
         refs=["ref_zeff_full.png", "ref_zeff_face.png", "env_course_panorama.png"],
         note="v2 ゼフの振り返り（焦り・動）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Medium shot: the slim "
             "thief in a long crimson-red scarf runs left to right along verdigris-green copper roofs and glances back "
             "over his shoulder with a worried grin, his scarf whipping, then faces forward; a quick push-in toward his "
             "face; the sea of white steam glows amber behind. Footfalls and wind.")),
    dict(name="sp37_lyra_hand", cut="v2-27", elems="D5,D3", dialogue=False,
         refs=["ref_lyra_full.png", "ref_heart_full.png", "env_course_panorama.png"],
         note="v2 届かない手（静）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Close-up at night: a "
             "white hand reaches down toward a glowing brass orb rolling on verdigris-green copper roof panels; the "
             "fingers stop just short of it; the cyan glow lights the fingertips. Static camera with a very slow "
             "push-in. Quiet: a rolling clatter and a soft hum.")),
    dict(name="sp38_zeff_look", cut="v2-29", elems="D3,D1", dialogue=False,
         refs=["ref_zeff_full.png", "ref_zeff_face.png", "env_course_panorama.png"],
         note="v2 ゼフがリラを見上げる（静）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Medium close-up: the "
             "slim thief in a long crimson-red scarf on the roof looks up over his shoulder with a sheepish, defeated "
             "grin and a small shrug; his scarf settles; the sea of white steam glows amber behind him. Very slow "
             "push-in. Quiet wind.")),
    dict(name="sp39_lyra_look", cut="v2-30", elems="D3,D1", dialogue=False,
         refs=["ref_lyra_full.png", "ref_lyra_face.png", "env_course_panorama.png"],
         note="v2 リラが首をかしげる（静・人間味）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Medium close-up: the "
             "android girl hovers above a rooftop and tilts her head slightly toward the thief; her cyan core pulses "
             "softly; a faint puzzled but gentle expression on her face; night sky and steam behind. Very slow "
             "push-in. Quiet hum.")),
    dict(name="sp22_lyra_cat", cut="v2-31", elems="D3,D2", dialogue=True,
         refs=["ref_lyra_full.png", "ref_candela_full.png", "env_course_panorama.png"],
         note="v2 リラ③ 猫を見つけて止まる（静・台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Medium shot at night: "
             "the porcelain-white android girl lands softly on a verdigris-green copper roof and goes perfectly still, "
             "staring at a chubby black-and-white tuxedo cat with big green eyes and a brass bell collar sitting on an "
             "iron railing; her eyes brighten and she tilts her head; she says quietly, almost blankly: "
             "\"……猫です。かわいい。\" Static camera with a very slow push-in. A soft bell chime and quiet wind.")),
    dict(name="sp20_candela_away", cut="v2-opt", elems="D6", dialogue=False,
         refs=["ref_candela_full.png", "ref_heart_full.png", "env_detail_railing.png"],
         note="v2 カンテラが去る（静・任意）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Medium shot from behind: "
             "the chubby black-and-white tuxedo cat walks away along an iron railing at night holding a glowing brass "
             "orb in his mouth, his tail held high, never looking back; the orb's cyan glow lights the railing; he "
             "grows smaller as he walks into the steam. Very slow push-in. A soft bell chime and light footsteps.")),
    dict(name="sp41_endcard", cut="v2-32", elems="D1", dialogue=False,
         refs=["ref_heart_full.png"],
         note="v2 エンドカード：orb の光（静）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Close-up of the round "
             "brass orb glowing softly in darkness; a thin wisp of white steam rises from its small valve; the cyan "
             "core pulses slowly; the image fades very slowly. No characters. A single quiet hum.")),
]


# v3 追加 9 カット（PLAN_v3_ja.md）— 動機・猫の予兆・因果・受容・安堵を埋める
CUTS += [
    dict(name="sp43_zeff_sneak", cut="v3-1", elems="D1,D3", dialogue=False,
         refs=["ref_zeff_full.png", "ref_zeff_face.png", "env_course_panorama.png"],
         note="v3 ゼフが屋根を這って忍び込み orb を覗く（静・動機）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night. The slim "
             "17-year-old thief — messy chestnut-brown hair, cropped deep-teal hooded jacket, thick long crimson-red "
             "scarf — creeps on hands and knees along the edge of a verdigris-green copper roof toward a stone "
             "pedestal, and peeks over the edge; a soft cyan glow from below lights his face and his amber eyes widen "
             "with a sly grin. Very slow push-in, otherwise static. Quiet wind.")),
    dict(name="sp44_cat_watch", cut="v3-2", elems="D1,D3", dialogue=False,
         refs=["ref_candela_full.png", "ref_candela_face.png", "env_detail_railing.png"],
         note="v3 カンテラが柵の上で物陰から見ている（静・猫の予兆）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night. The chubby "
             "black-and-white tuxedo cat with big green eyes and a brass bell collar sits on a thick iron railing in "
             "the shadows, its tail swaying slowly, eyes narrowing as it watches something below; faint amber vapor "
             "lamps glow behind it. Very slow push-in, otherwise static. Quiet wind.")),
    dict(name="sp21_zeff_feed", cut="v3-9", elems="D2,D3", dialogue=True,
         refs=["ref_zeff_full.png", "ref_candela_full.png", "env_course_panorama.png"],
         note="v3 ゼフが猫にエサ（静・伏線／台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night on a verdigris-"
             "green copper roof. The slim thief crouches low, his long crimson-red scarf pooled at his feet, and holds "
             "out one cream-gloved hand, palm up, with a small piece of dried food; the chubby black-and-white tuxedo "
             "cat pads up from the right and sniffs his palm. The thief mutters gruffly: "
             "\"ほら、食えよ。……誰にも言うなよ。\" Very slow push-in, otherwise static. Quiet wind, a tiny bell chime.")),
    dict(name="sp50_lyra_close", cut="v3-15", elems="D1,D2", dialogue=False,
         refs=["ref_lyra_full.png", "env_course_panorama.png"],
         note="v3 リラが低く飛び真上から影が落ちる（動）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night above verdigris-"
             "green copper rooftops. The porcelain-white android girl flies low and fast from the upper frame toward "
             "the rooftops, her large brass wings spread wide with glowing cyan edges, white steam jetting behind her; "
             "her shadow sweeps across the copper roofs below. Quick push-in. Wind and steam hiss.")),
    dict(name="sp51_lyra_line", cut="v3-16", elems="D3", dialogue=True,
         refs=["ref_lyra_full.png", "ref_lyra_face.png", "env_course_panorama.png"],
         note="v3 リラの独白「……速い。」（静／台詞）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night. Medium close-up "
             "of the porcelain-white android girl hovering, her cyan eyes tracking a running figure far below; her "
             "brass wings hold still and the cyan core on her chest pulses; she tilts her head a little and says "
             "quietly: \"……速い。\" Very slow push-in, otherwise static. Quiet wind.")),
]


CUTS += [
    dict(name="sp45_cat_snatch", cut="v3-26", elems="D2,D5", dialogue=False,
         refs=["ref_candela_full.png", "ref_heart_full.png", "env_detail_copper_roof.png"],
         note="v3 猫が orb をくわえる（静・因果の補完）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night, low angle on "
             "verdigris-green copper roof panels. A round brass orb with glowing cyan cores rolls to a stop; the head "
             "of the chubby black-and-white tuxedo cat enters from the right and gently takes the orb's top valve in "
             "its mouth, lifting it; the cyan glow lights its white muzzle. Static camera, slight push-in. "
             "A soft bell chime, quiet.")),
    dict(name="sp47_zeff_shrug", cut="v3-30", elems="D3", dialogue=False,
         refs=["ref_zeff_full.png", "ref_zeff_face.png", "env_course_panorama.png"],
         note="v3 ゼフが肩をすくめて笑う（静・受容）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night. Medium shot of "
             "the slim thief on a verdigris-green copper roof: he looks up over his shoulder, lifts both cream-gloved "
             "hands in a small shrug and gives a sheepish, lopsided grin; his long crimson-red scarf settles; the sea "
             "of white steam glows amber behind him. Very slow push-in, otherwise static. Quiet wind.")),
    dict(name="sp46_dr_relief", cut="v3-33", elems="D3", dialogue=False,
         refs=["ref_dr_full.png", "ref_dr_face.png", "env_roof_lab.png"],
         note="v3 博士の安堵（静・感情の 3 段目）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night, in front of the "
             "rooftop workshop. Medium shot of the short round old inventor — big cloud-like white mustache, brass "
             "goggles on his forehead, burnt-brown leather apron, round copper boiler backpack — as he looks out over "
             "the steam city; his shoulders drop in relief and a small warm smile appears; a glass globe vapor lamp "
             "glows amber beside him. Very slow push-in, otherwise static. Quiet: soft hum and distant steam.")),
    dict(name="sp48_endcard_cat", cut="v3-35", elems="D1", dialogue=False,
         refs=["ref_candela_full.png", "ref_heart_full.png", "env_night_sky.png"],
         note="v3 エンドカード：猫が orb を持つシルエット＋月（静）",
         prompt=(
             "2D anime film style, cel-shaded anime illustration, steampunk Victorian fantasy. Night. Silhouette of "
             "the chubby black-and-white tuxedo cat sitting on an iron railing, holding a glowing round brass orb in "
             "its mouth, against a big softened moon with a halo and drifting steam clouds; the cyan core is the only "
             "bright light. The camera pushes in very slowly. Quiet hum. Space above the cat for a title.")),
]


if __name__ == "__main__":
    main()

