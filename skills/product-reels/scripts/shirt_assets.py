#!/usr/bin/env python3
"""Prepare a bang-motion shirt reel folder: shirt cutouts + inlined fonts + GSAP.

  python3 shirt_assets.py <apparel product folder> <version> <out dir>

Writes <out>/assets/shirt_<n>.png (transparent, one per front mockup), fonts.css (Archivo Black +
Lora Italic as data URIs, since Chrome blocks file:// font loads), gsap.min.js, and colours.json
(file -> measured shirt colour hex; mockup order does not follow garment_colors).
"""
import base64, json, os, shutil, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

FONTS = os.path.expanduser("~/.claude/skills/apparel-design/fonts/")
GSAP = os.path.expanduser("~/.claude/skills/product-reels/bang/node_modules/gsap/dist/gsap.min.js")


def bg_mask(im, th):
    """Flood-fill the white backdrop from the corners; everything not reached is the shirt."""
    m = im.copy()
    for c in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
        ImageDraw.floodfill(m, c, (255, 0, 255), thresh=th)
    return ImageChops.difference(m, Image.new("RGB", m.size, (255, 0, 255))).convert("L").point(lambda v: 255 if v > 8 else 0)


def shared_mask(dark):
    """All Printify mockups of one product share a silhouette: take it from the darkest shirt
    (loose threshold works there), then cut the light floor shadow under the hem."""
    a = bg_mask(dark, 60)
    w, h = a.size
    bottom = h
    for y in range(h - 1, 0, -1):
        px = [dark.getpixel((x, y)) for x in range(0, w, 4) if a.getpixel((x, y))]
        if len(px) > 20 and sum(sum(p) for p in px) / (3 * len(px)) < 60:
            bottom = y
            break
    ImageDraw.Draw(a).rectangle((0, bottom - 2, w, h), fill=0)
    return a.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.2))


def main(folder, version, out):
    folder = os.path.abspath(os.path.expanduser(folder))
    os.makedirs(f"{out}/assets", exist_ok=True)
    mocks = [m for m in json.load(open(f"{folder}/photos/{version}/mockups.json")) if m.get("position") != "other"]
    ims = [Image.open(f"{folder}/{m['file']}").convert("RGB") for m in mocks]
    lum = lambda im: sum(im.resize((1, 1), Image.BOX).getpixel((0, 0)))
    a = shared_mask(min(ims, key=lum))
    bb = a.getbbox()
    names = {}
    for i, im in enumerate(ims):   # mockup order does NOT follow garment_colors, so record the measured colour
        cut = im.convert("RGBA")
        cut.putalpha(a)
        cut = cut.crop(bb)
        cut.save(f"{out}/assets/shirt_{i + 1}.png")
        hem = cut.crop((cut.width // 3, int(cut.height * .78), 2 * cut.width // 3, int(cut.height * .9))).convert("RGB")
        names[f"shirt_{i + 1}"] = "#%02X%02X%02X" % hem.resize((1, 1), Image.BOX).getpixel((0, 0))
    json.dump(names, open(f"{out}/assets/colours.json", "w"), indent=1)
    css = ""
    for fam, f, style in [("Archivo Black", "ArchivoBlack-Regular.ttf", "normal"), ("Lora", "Lora-Italic.ttf", "italic")]:
        b64 = base64.b64encode(open(FONTS + f, "rb").read()).decode()
        css += f"@font-face{{font-family:'{fam}';font-style:{style};src:url(data:font/ttf;base64,{b64}) format('truetype')}}\n"
    open(f"{out}/assets/fonts.css", "w").write(css)
    shutil.copy(GSAP, f"{out}/assets/gsap.min.js")
    print(f"{out}/assets: {', '.join(names)} (colours.json has each one's measured colour)")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
