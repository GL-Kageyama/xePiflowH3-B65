#!/usr/bin/env python3
"""Build GUI workflow JSONs for EverWorld-Omni-1.0 (core nodes only) from our API-verified graphs.

Outputs to workflows/08_thirdparty_ext/everworld/ and the mirror under
$XEPI_ROOT/ComfyUI/user/default/workflows/08_thirdparty_ext/everworld/.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
HDD = "/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2"
ROOT = os.environ.get("XEPI_ROOT", os.path.join(HDD, "xepiflow"))
OUT_ROOTS = [os.path.join(REPO_ROOT, "workflows"), os.path.join(ROOT, "ComfyUI", "user", "default", "workflows")]
UNET = "everworld_omni_1.0_turbo_pruned_int8_convrot.safetensors"
TE = "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"
VAE = "minimax_h3_video_vae_int8_convrot.safetensors"
AVAE = "minimax_h3_audio_vae_fp32.safetensors"
SIGMAS = "1.000000000, 0.972972973, 0.923076923, 0.800000000, 0.571428571, 0.333333333, 0.000000000"


def mk(id, t, pos, size, widgets, inputs=(), outputs=()):
    n = {"id": id, "type": t, "pos": list(pos), "size": list(size), "flags": {}, "order": id, "mode": 0,
         "properties": {"Node name for S&R": t},
         "inputs": [{"localized_name": nm, "name": nm, "type": ty, "link": None} for nm, ty in inputs],
         "outputs": [{"localized_name": nm, "name": nm, "type": ty, "links": []} for nm, ty in outputs]}
    if widgets is not None:
        n["widgets_values"] = widgets
    return n


def link(nodes, links, src, sslot, dst, dname, ty):
    lid = len(links) + 1
    sn = next(n for n in nodes if n["id"] == src)
    dn = next(n for n in nodes if n["id"] == dst)
    sn["outputs"][sslot]["links"].append(lid)
    idx = next(i for i, inp in enumerate(dn["inputs"]) if inp["name"] == dname)
    dn["inputs"][idx]["link"] = lid
    links.append([lid, src, sslot, dst, idx, ty])


def save_wf(nodes, links, out_name, wf_id, subdir="everworld"):
    wf = {"id": wf_id, "revision": 1, "last_node_id": max(n["id"] for n in nodes),
          "last_link_id": len(links), "nodes": nodes, "links": links, "groups": [],
          "config": {}, "extra": {"everworld_omni": {"model": "EverWorld-Omni-1.0", "builder": "scripts/make_omni_workflows.py"}},
          "version": 0.4}
    for base in OUT_ROOTS:
        d = os.path.join(base, "08_thirdparty_ext", subdir)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, out_name), "w", encoding="utf-8") as f:
            json.dump(wf, f, ensure_ascii=False, indent=1)
        print("WROTE", os.path.join(d, out_name))


def read_prompt(rel):
    return open(os.path.join(REPO_ROOT, rel), encoding="utf-8").read().strip("\n")


NOTE_COMMON = (
    "## EverWorld-Omni-1.0 (A1) · core nodes only\n"
    "- Diffusion: `" + UNET + "` (pruned turbo int8, 19.68GiB, 6-step lcm)\n"
    "- TE: `" + TE + "` / VAEs: `" + VAE + "` + `" + AVAE + "`\n"
    "- Turbo schedule: ManualSigmas 6 intervals + KSamplerSelect `lcm`, CFG 1 (BasicGuider).\n"
    "- **Do NOT stack external H3 speed LoRAs** (LightX2V / PDD / turbo4step) on Omni Turbo.\n"
    "- Existing H3 LoRAs containing adaln_proj keys mismatch the AdaLN-pruned weights (see results §10).\n"
)


def base_nodes(extra_note=""):
    nodes = [
        mk(1, "MarkdownNote", (0, 0), (520, 240), [NOTE_COMMON + extra_note]),
        mk(2, "UNETLoader", (0, 280), (420, 82), [UNET, "default"], outputs=[("MODEL", "MODEL")]),
        mk(3, "CLIPLoader", (0, 400), (420, 106), [TE, "minimax", "default"], outputs=[("CLIP", "CLIP")]),
        mk(4, "VAELoader", (0, 540), (420, 58), [VAE], outputs=[("VAE", "VAE")]),
        mk(5, "VAELoader", (0, 630), (420, 58), [AVAE], outputs=[("VAE", "VAE")]),
        mk(6, "ManualSigmas", (0, 720), (420, 82), [SIGMAS], outputs=[("SIGMAS", "SIGMAS")]),
        mk(7, "KSamplerSelect", (0, 840), (420, 58), ["lcm"], outputs=[("SAMPLER", "SAMPLER")]),
        mk(8, "RandomNoise", (0, 930), (420, 82), [42, "fixed"], outputs=[("NOISE", "NOISE")]),
    ]
    return nodes


def finish_nodes():
    return [
        mk(30, "BasicGuider", (520, 720), (300, 46), None,
           inputs=[("model", "MODEL"), ("conditioning", "CONDITIONING")], outputs=[("GUIDER", "GUIDER")]),
        mk(31, "SamplerCustomAdvanced", (860, 560), (300, 130), None,
           inputs=[("noise", "NOISE"), ("guider", "GUIDER"), ("sampler", "SAMPLER"), ("sigmas", "SIGMAS"), ("latent_image", "LATENT")],
           outputs=[("output", "LATENT"), ("denoised_output", "LATENT")]),
        mk(32, "VAEDecode", (1200, 420), (210, 46), None,
           inputs=[("samples", "LATENT"), ("vae", "VAE")], outputs=[("IMAGE", "IMAGE")]),
        mk(33, "VAEDecodeAudio", (1200, 520), (210, 46), None,
           inputs=[("samples", "LATENT"), ("vae", "VAE")], outputs=[("AUDIO", "AUDIO")]),
        mk(34, "CreateVideo", (1450, 460), (280, 130), [24, 8, "sRGB", "auto", "none"],
           inputs=[("images", "IMAGE"), ("audio", "AUDIO")], outputs=[("VIDEO", "VIDEO")]),
    ]


def common_links(nodes, links):
    link(nodes, links, 2, 0, 30, "model", "MODEL")
    link(nodes, links, 8, 0, 31, "noise", "NOISE")
    link(nodes, links, 30, 0, 31, "guider", "GUIDER")
    link(nodes, links, 7, 0, 31, "sampler", "SAMPLER")
    link(nodes, links, 6, 0, 31, "sigmas", "SIGMAS")
    link(nodes, links, 31, 0, 32, "samples", "LATENT")
    link(nodes, links, 4, 0, 32, "vae", "VAE")
    link(nodes, links, 31, 0, 33, "samples", "LATENT")
    link(nodes, links, 5, 0, 33, "vae", "VAE")
    link(nodes, links, 32, 0, 34, "images", "IMAGE")
    link(nodes, links, 33, 0, 34, "audio", "AUDIO")

def make_t2va():
    W, H, L = 768, 448, 124
    nodes = base_nodes("T2VA · prompt-only (from prompts/thirdparty/a1_t2va.txt)\n")
    nodes.append(mk(10, "MiniMaxH3ImageToVideo", (520, 200), (440, 300),
                    [read_prompt("prompts/thirdparty/a1_t2va.txt"), W, H, L],
                    inputs=[("clip", "CLIP"), ("vae", "VAE"), ("first_frame", "IMAGE"), ("last_frame", "IMAGE")],
                    outputs=[("CONDITIONING", "CONDITIONING"), ("LATENT", "LATENT")]))
    nodes += finish_nodes()
    nodes.append(mk(35, "SaveVideo", (1450, 640), (320, 330), ["pih3/gui_tp_omni_t2va", "auto", "auto", "auto"],
                    inputs=[("video", "VIDEO")], outputs=[("VIDEO", "VIDEO")]))
    links = []
    common_links(nodes, links)
    link(nodes, links, 3, 0, 10, "clip", "CLIP")
    link(nodes, links, 4, 0, 10, "vae", "VAE")
    link(nodes, links, 10, 0, 30, "conditioning", "CONDITIONING")
    link(nodes, links, 10, 1, 31, "latent_image", "LATENT")
    link(nodes, links, 34, 0, 35, "video", "VIDEO")
    save_wf(nodes, links, "h3_tp_omni_t2va.json", "h3-tp-omni-t2va")


def make_ref2va():
    W, H, L = 768, 448, 124
    nodes = base_nodes(
        "REF2VA · reference image as <Picture 1> (prompt prompts/thirdparty/a1_ref2va.txt)\n"
        "- A1 measurement: wall ~148s warm at 768x448/124f, seed42, 6-step lcm.\n")
    nodes.append(mk(11, "LoadImage", (520, 60), (300, 320), ["anime/characters/c03_woman_neutral.png", "image"],
                    outputs=[("IMAGE", "IMAGE"), ("MASK", "MASK")]))
    nodes.append(mk(10, "MiniMaxH3ReferenceToVideo", (860, 200), (460, 420),
                    [read_prompt("prompts/thirdparty/a1_ref2va.txt"), W, H, L, "match"],
                    inputs=[("clip", "CLIP"), ("vae", "VAE"), ("audio_vae", "VAE"),
                            ("ref_images", "COMFY_AUTOGROW_V3"), ("ref_images.ref_image_0", "IMAGE")],
                    outputs=[("CONDITIONING", "CONDITIONING"), ("LATENT", "LATENT")]))
    nodes += finish_nodes()
    nodes.append(mk(35, "SaveVideo", (1450, 640), (320, 330), ["pih3/gui_tp_omni_ref2va", "auto", "auto", "auto"],
                    inputs=[("video", "VIDEO")], outputs=[("VIDEO", "VIDEO")]))
    links = []
    common_links(nodes, links)
    link(nodes, links, 3, 0, 10, "clip", "CLIP")
    link(nodes, links, 4, 0, 10, "vae", "VAE")
    link(nodes, links, 5, 0, 10, "audio_vae", "VAE")
    link(nodes, links, 11, 0, 10, "ref_images.ref_image_0", "IMAGE")
    link(nodes, links, 10, 0, 30, "conditioning", "CONDITIONING")
    link(nodes, links, 10, 1, 31, "latent_image", "LATENT")
    link(nodes, links, 34, 0, 35, "video", "VIDEO")
    save_wf(nodes, links, "h3_tp_omni_ref2va.json", "h3-tp-omni-ref2va")


def make_compose2va():
    W, H, L = 768, 448, 124
    nodes = base_nodes(
        "COMPOSE2VA · first frame (frame_idx 0) + optional last frame (-1) + <Picture 1> ref\n"
        "- A1 measurement: first/last PSNR ~20 dB (partial anchor at 6-step turbo); see results §10.\n")
    nodes.append(mk(11, "LoadImage", (520, 20), (300, 260), ["anime/characters/c03_woman_neutral.png", "image"],
                    outputs=[("IMAGE", "IMAGE"), ("MASK", "MASK")]))
    nodes.append(mk(12, "LoadImage", (520, 300), (300, 260), ["express/fl2_first.png", "image"],
                    outputs=[("IMAGE", "IMAGE"), ("MASK", "MASK")]))
    nodes.append(mk(13, "LoadImage", (520, 580), (300, 260), ["express/fl2_last.png", "image"],
                    outputs=[("IMAGE", "IMAGE"), ("MASK", "MASK")]))
    nodes.append(mk(10, "MiniMaxH3ReferenceToVideo", (860, 120), (460, 420),
                    [read_prompt("prompts/thirdparty/a1_compose2va.txt"), W, H, L, "match"],
                    inputs=[("clip", "CLIP"), ("vae", "VAE"), ("audio_vae", "VAE"),
                            ("ref_images", "COMFY_AUTOGROW_V3"), ("ref_images.ref_image_0", "IMAGE")],
                    outputs=[("CONDITIONING", "CONDITIONING"), ("LATENT", "LATENT")]))
    nodes.append(mk(14, "MiniMaxH3AddGuide", (1360, 120), (320, 178), [0],
                    inputs=[("positive", "CONDITIONING"), ("vae", "VAE"), ("audio_vae", "VAE"),
                            ("latent", "LATENT"), ("image", "IMAGE"), ("audio", "AUDIO")],
                    outputs=[("positive", "CONDITIONING")]))
    nodes.append(mk(15, "MiniMaxH3AddGuide", (1360, 320), (320, 178), [-1],
                    inputs=[("positive", "CONDITIONING"), ("vae", "VAE"), ("audio_vae", "VAE"),
                            ("latent", "LATENT"), ("image", "IMAGE"), ("audio", "AUDIO")],
                    outputs=[("positive", "CONDITIONING")]))
    nodes += finish_nodes()
    nodes.append(mk(35, "SaveVideo", (1900, 640), (320, 330), ["pih3/gui_tp_omni_compose2va", "auto", "auto", "auto"],
                    inputs=[("video", "VIDEO")], outputs=[("VIDEO", "VIDEO")]))
    links = []
    common_links(nodes, links)
    link(nodes, links, 3, 0, 10, "clip", "CLIP")
    link(nodes, links, 4, 0, 10, "vae", "VAE")
    link(nodes, links, 5, 0, 10, "audio_vae", "VAE")
    link(nodes, links, 11, 0, 10, "ref_images.ref_image_0", "IMAGE")
    link(nodes, links, 10, 0, 14, "positive", "CONDITIONING")
    link(nodes, links, 4, 0, 14, "vae", "VAE")
    link(nodes, links, 10, 1, 14, "latent", "LATENT")
    link(nodes, links, 12, 0, 14, "image", "IMAGE")
    link(nodes, links, 14, 0, 15, "positive", "CONDITIONING")
    link(nodes, links, 4, 0, 15, "vae", "VAE")
    link(nodes, links, 10, 1, 15, "latent", "LATENT")
    link(nodes, links, 13, 0, 15, "image", "IMAGE")
    link(nodes, links, 15, 0, 30, "conditioning", "CONDITIONING")
    link(nodes, links, 10, 1, 31, "latent_image", "LATENT")
    link(nodes, links, 34, 0, 35, "video", "VIDEO")
    save_wf(nodes, links, "h3_tp_omni_compose2va.json", "h3-tp-omni-compose2va")


if __name__ == "__main__":
    make_t2va()
    make_ref2va()
    make_compose2va()

