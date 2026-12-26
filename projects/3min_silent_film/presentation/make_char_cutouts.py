#!/usr/bin/env python3
"""Make transparent cutouts of the film's canonical characters (rembg) for slide illustrations."""
from pathlib import Path
from PIL import Image
from rembg import remove, new_session

PROJ = Path(__file__).resolve().parent.parent
OUT = Path('/run/media/kage/f05ae347-9db3-4565-a855-b77216515df2/xepiflow/verify_film/presentation/assets/chars')
ITEMS = {
    'girl': 'assets/characters/c01_girl_watercolor.png',
    'boy': 'assets/characters/c02_boy_watercolor.png',
    'dragon': 'assets/characters/c10_dragon_watercolor.png',
    'whale': 'assets/characters/whale_main.png',
    'drop': 'assets/props/prop1_rainbow_drop.png',
}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sess = new_session('u2net')
    for name, rel in ITEMS.items():
        im = Image.open(PROJ / rel).convert('RGB')
        cut = remove(im, session=sess, post_process_mask=True)
        bbox = cut.getbbox()
        if bbox:
            cut = cut.crop(bbox)
        # pad a little and limit size
        w, h = cut.size
        m = 700 / max(w, h)
        if m < 1: cut = cut.resize((int(w * m), int(h * m)))
        dest = OUT / f'{name}.png'
        cut.save(dest)
        a = cut.split()[-1]
        cov = sum(1 for v in a.getdata() if v > 32) / (cut.width * cut.height)
        print(name, cut.size, 'alpha_cov=%.2f' % cov, dest.name)

if __name__ == '__main__':
    main()
