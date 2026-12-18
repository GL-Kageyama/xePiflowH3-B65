#!/usr/bin/env python3
"""Generate 16 verification prompts (4 motifs x 4 styles) + manifest.json."""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
OUT = os.path.join(REPO_ROOT, "prompts", "verify")
os.makedirs(OUT, exist_ok=True)

MOTIFS = [
    {
        "key": "balloon", "label": "気球と鏡面湖",
        "scene": "A dreamlike golden-hour aerial scene above a mirror-calm alpine lake ringed by autumn mountains, where dozens of jewel-toned hot-air balloons drift slowly above the glassy water.",
        "effect": "Mid-shot, the nearest balloon's fabric ripples like liquid mercury, bursts into thousands of luminous golden particles, and the particles spiral upward into a colossal translucent bioluminescent sky-whale-shaped balloon with glowing cyan veins and a slow-pulsing heart of light; a soft vertical rift of aurora ribbons opens in the sky, neighboring balloons briefly duplicate into ghostly neon afterimages, and their reflections on the lake flip into an upside-down floating city of glowing lanterns. Holographic koi fish and sparkling mist drift past during a speed-ramped bullet-time orbit, and the whale-balloon turns its glowing eye toward the lens, releasing a ring of shimmering stardust.",
        "sound": "Calm wind over the lake, faint water ripples and soft creaks of balloon ropes; at the transformation a deep crystalline whoosh, shimmering particle sparkles, a resonant whale-like song, the airy crackle of an aurora portal, and the gentle hiss of drifting stardust fading into serene stillness.",
        "music": "Dreamy ethereal synth pads with airy choir, a slow pulsing sub-bass swell during the transformation, sparkling arpeggios at the whale reveal, resolving into a warm uplifting cinematic ambience",
    },
    {
        "key": "deepsea", "label": "深海のクラゲとクジラ",
        "scene": "A luminous deep-sea world where giant glowing jellyfish and a gentle whale glide through dark blue water pierced by soft shafts of light, tiny plankton sparkling around them.",
        "effect": "The water ripples dissolve into a starfield as if ocean and space merge; jellyfish bloom into spiral galaxies trailing comet-like light, the whale's body scatters into a school of luminous fish that reassemble around a glowing crescent moon, and a coral reef morphs into a crystalline floating city. A ring of bubbles freezes into glass spheres during a slow-motion orbit around the camera, then shatters into silver stardust.",
        "sound": "Muffled underwater ambience, distant whale calls and soft bubbles; at the transformation crystalline chimes, a deep sub-bass rumble, a rushing water-to-stars whoosh and glassy bubble pings, then calm ocean ambience returns.",
        "music": "Slow ambient pads with ethereal choir, delicate piano notes, a deep resonant synth swell at the galaxy reveal, and shimmering tones fading into stillness",
    },
    {
        "key": "neoncity", "label": "雨のネオン未来都市",
        "scene": "A rain-soaked futuristic city at night, neon signs reflecting in rippling puddles, a lone commuter holding a transparent umbrella walks beside an elevated railway while a sleek train passes.",
        "effect": "Rain freezes into suspended crystal droplets during bullet-time; puddle reflections flip into a parallel upside-down neon city; holographic sign glyphs lift off the buildings and spiral into a giant glowing light dragon that swims between skyscrapers; the passing train dissolves into streams of pixels that reassemble into glowing koi swimming along the street; translucent UI-like holograms ripple across the walls and dissolve into spores of light.",
        "sound": "Steady rain, a distant train rumble, city hum and footsteps in puddles; at the transformation a glitchy electronic whoosh, reversed-rain shimmer, deep synth boom, cascading digital sparkles, and soft rain returning.",
        "music": "Moody synthwave pads, a pulsing bassline and soft arpeggios; a rising cinematic swell at the dragon reveal, resolving into neon-lit ambient chords",
    },
    {
        "key": "sakura", "label": "夜桜と狐の神社",
        "scene": "A night-time Japanese shrine courtyard in full cherry blossom, glowing paper lanterns and festival stalls lining the path, a white fox spirit with luminous eyes and a wandering samurai standing under a great old tree.",
        "effect": "Petals lift into the air and transform into luminous koi fish swimming through the night sky; ink-wash swirls curl around the courtyard and briefly reveal a giant full-moon portal; within one continuous camera pan the scene morphs from snow-dusted winter to vibrant spring to crimson autumn, and paper lanterns rise to arrange themselves into a glowing constellation.",
        "sound": "Soft night wind, rustling blossoms, distant festival drums and koto notes, quiet footsteps on stone; at the transformation a silky whoosh, paper flutter, wind-chime sparkles, a deep taiko hit, and gentle river shimmer.",
        "music": "Japanese-inspired atmospheric score with koto, shakuhachi and warm strings, a taiko swell during the seasonal morph, delicate bells at the moon portal, and a serene ending",
    },
]

STYLES = [
    {
        "key": "live", "label": "実写シネマ",
        "desc": "Live-action cinema, photorealistic, anamorphic lens flares, fine film grain, shallow depth of field, practical in-camera VFX, realistic materials and lighting, 8K cinematic detail.",
        "sound_suffix": " Natural location sound with cinematic clarity.",
        "music_suffix": ", performed by a full cinematic orchestra with hybrid percussion",
    },
    {
        "key": "anime", "label": "日本アニメ",
        "desc": "Japanese hand-drawn cel-shaded anime, bold clean line art, vivid flat colors, painted backgrounds, dynamic sakuga animation, speed lines and impact frames, dramatic compositing with glowing highlights.",
        "sound_suffix": " Crisp anime sound design with exaggerated whooshes and sparkling accents.",
        "music_suffix": ", arranged as an energetic anime opening-style piece with bright brass and strings",
    },
    {
        "key": "illust", "label": "イラスト/絵本",
        "desc": "Painterly storybook illustration brought to life, textured digital brushstrokes, decorative shapes, layered paper-cut depth, luminous gouache accents, subtle parallax motion, stylized artistic composition.",
        "sound_suffix": " Soft storybook ambience with delicate chimes and gentle paper rustles.",
        "music_suffix": ", played on music box, harp and warm chamber strings with whimsical accents",
    },
    {
        "key": "3dcg", "label": "3Dアニメ/トイ",
        "desc": "Stylized 3D animated film, soft global illumination, toy-like vinyl and clay materials, miniature set depth of field, smooth cinematic camera moves, whimsical tactile lighting.",
        "sound_suffix": " Tactile miniature-world sound design with soft percussive foley and playful sparkles.",
        "music_suffix": ", playful orchestral marimba and pizzicato strings with a warm family-film feel",
    },
]
def compose(motif, style):
    return (
        "integrated_multimodal_description: [Shot 1] "
        + style["desc"] + " " + motif["scene"] + " " + motif["effect"]
        + " The camera glides smoothly with a dreamlike push-in and a speed-ramped bullet-time orbit at the main transformation; glowing particles drift past the lens; crisp edges, richly detailed, cinematic lighting.\n\n"
        + "overall_soundscape: " + motif["sound"] + style["sound_suffix"] + "\n\n"
        + "non_diegetic_music: " + motif["music"] + style["music_suffix"] + "."
    )


def main():
    manifest = []
    idx = 1
    for motif in MOTIFS:
        for style in STYLES:
            name = f"{idx:02d}_{motif['key']}_{style['key']}"
            prompt = compose(motif, style)
            with open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8") as f:
                f.write(prompt)
            manifest.append({
                "id": idx, "name": name,
                "motif": motif["key"], "motif_label": motif["label"],
                "style": style["key"], "style_label": style["label"],
                "file": f"prompts/verify/{name}.txt",
                "prompt_sha1": hashlib.sha1(prompt.encode()).hexdigest(),
                "seed": 1000 + idx, "width": 864, "height": 480, "frames": 124,
                "out": f"pih3/{name}",
            })
            idx += 1
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print(f"wrote {len(manifest)} prompts -> {OUT}")


if __name__ == "__main__":
    main()

