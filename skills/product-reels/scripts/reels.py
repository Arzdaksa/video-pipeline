#!/usr/bin/env python3
"""Product folder -> two 9:16 marketing reels + caption.txt per version. See ../SKILL.md.

  python3 reels.py <product folder> [--version v1] [--out DIR]

Shirt folders have design.json (apparel-design) + photos/<v>/mockups.json (printify-shop).
3D folders have product.json (fusion-print-design) + photos/photos.json (product-photos).
Writes <out>/<slug>-<v>/reel_1.mp4 (slideshow), reel_2.mp4 (kinetic), caption.txt, check.jpg.
Optional <out>/<slug>-<v>/reel.json overrides any text field (hook1, kinetic, kinetic_sub,
captions, hashtags, body, title_short).
"""
import argparse, functools, glob, io, json, math, os, random, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, XF = 1080, 1920, 30, 0.4          # frame, fps, crossfade seconds
FONTS = os.path.expanduser("~/.claude/skills/apparel-design/fonts/")
HEAD, ITAL = FONTS + "ArchivoBlack-Regular.ttf", FONTS + "Lora-Italic.ttf"
OUT = os.path.expanduser("~/Documents/TheCodeDungeon/Factory/reels")
HERE = os.path.dirname(os.path.abspath(__file__))
BANG = os.path.join(os.path.dirname(HERE), "bang")          # puppeteer + gsap + render.mjs (shirts)
TEXT_W = 900                                  # 9:16 universal safe width
HOOK_Y, CAP_Y = 350, 1440                     # keeps clear of top 120 px / bottom 320 px UI
CREAM, INK, RED = (246, 239, 227), (29, 27, 26), (228, 87, 46)   # SmallJokeSupply brand.py
TEXT_FIELDS = ("hook1", "kinetic", "kinetic_sub", "captions", "hashtags", "body", "title_short")


def jload(path, default=None):
    return json.load(open(path)) if os.path.exists(path) else default


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def first_sentence(text, max_words=12):
    s = re.split(r"(?<=[.!?])\s", (text or "").strip())[0]
    s = re.split(r"[:;]| — ", s)[0].strip()
    words = s.split()
    if len(words) <= max_words:
        return s
    cut = " ".join(words[:max_words])
    return cut.rsplit(",", 1)[0] if "," in cut else cut + "…"   # end on a clause, not mid-thought


def hashtags(tags, house):
    out = []
    for t in tags:
        h = "#" + re.sub(r"[^a-z0-9]", "", t.lower())
        if len(t.split()) <= 3 and 2 < len(h) <= 20 and h not in out and h != house:
            out.append(h)
    return out[:4] + [house]


# ---------------------------------------------------------------- product data

def shirt_versions(folder, slug, only):
    design = jload(f"{folder}/design.json")
    keys = [only] if only else [k for k in design["versions"] if os.path.isdir(f"{folder}/photos/{k}")]
    for v in keys:
        dv = design["versions"].get(v.split("-")[0]) or {}
        listing = jload(f"{folder}/listings/{v}/product.json", {})
        mock = jload(f"{folder}/photos/{v}/mockups.json", [])
        photos = [f"{folder}/{m['file']}" for m in mock if m.get("position") != "other"][:5]
        if not photos:
            sys.exit(f"{slug}/{v}: no front mockups in photos/{v}/mockups.json")
        pub = jload(f"{folder}/listings/{v}/published.json", [])
        url = next((e["etsy_url"] for e in reversed(pub) if e.get("etsy_url")), "")
        pf = dv.get("print_files", {})
        dark = "light_ink" in pf                       # light ink exists -> show it on a dark shirt
        slogan = dv.get("slogan") or listing.get("title", "").split("–")[0]
        main, _, sub = slogan.partition("—")
        title = listing.get("title", dv.get("title_idea", slug))
        yield dict(
            name=f"{slug}-{v}", kind="shirt", photos=photos, folder=folder, version=v,
            hero=f"{folder}/{pf['light_ink' if dark else 'dark_ink']}" if pf else photos[0],
            hero_bg=(37, 40, 42) if dark else (243, 238, 223),       # preview_25282A / F3EEDF
            fg=CREAM if dark else INK, accent=RED, card_bg=CREAM, card_fg=INK,
            title_short=title.split("–")[0].strip(),
            hook1=first_sentence(listing.get("description")) or main.strip(),
            kinetic=main.strip(), kinetic_sub=("— " + sub.strip()) if sub.strip() else "",
            captions=[c.strip() for c in title.partition("–")[2].split(",") if c.strip()][:4],
            hashtags=hashtags(listing.get("tags", []), "#funnyshirts"),
            url=url, ai=bool(dv.get("ai_art")), shop="SmallJokeSupply on Etsy",
        )


def model_versions(folder, slug, only):
    prod, shots = jload(f"{folder}/product.json"), jload(f"{folder}/photos/photos.json", {})
    for v in prod["versions"]:
        if only and v["id"] != only:
            continue
        vid = v["id"]
        listed = [p for p in shots.get(vid, []) if p["kind"] != "thumbnail"]   # thumbnail has baked-in text
        listed.sort(key=lambda p: p["kind"] != "lifestyle")                    # most striking frame first
        photos = [f"{folder}/{p['file']}" for p in listed]
        front = f"{folder}/photos/{vid}/sources/render_front.png"
        if os.path.exists(front):
            photos.append(front)
        if not photos:
            sys.exit(f"{slug}/{vid}: no photos in photos/photos.json")
        listing = jload(f"{folder}/listings/{vid}/listing.json", {})
        pub = jload(f"{folder}/listings/{vid}/published.json", [])
        url = next((e["url"] for e in reversed(pub) if e.get("visibility") == "PUBLIC"), "")
        cols = [hexrgb(c) for c in v.get("colours", {}).values()]
        accent = next((c for c in cols if 60 < sum(c) / 3 < 200), (212, 175, 55))
        render = next((f"{folder}/{p['file']}" for p in listed if p["kind"] == "render"), photos[0])
        yield dict(
            name=f"{slug}-{vid}", kind="model", photos=photos, hero=render, hero_bg=None,
            fg=(255, 255, 255), accent=accent, card_bg=(24, 24, 26), card_fg=(255, 255, 255),
            title_short=v["name"],
            hook1=first_sentence(listing.get("description")) or v["name"],
            kinetic=first_sentence(v.get("hero_feature"), 8), kinetic_sub=v["name"],
            captions=v.get("selling_points", [])[:4],
            hashtags=hashtags(listing.get("tags_cults") or listing.get("tags", []), "#3dprinting"),
            url=url, ai=any(p.get("ai") for p in listed), shop="garydaksa on Cults3D",
        )


def load_products(folder, only=None):
    folder = os.path.abspath(os.path.expanduser(folder)).rstrip("/")
    slug = os.path.basename(folder)
    if os.path.exists(f"{folder}/design.json"):
        return list(shirt_versions(folder, slug, only))
    if os.path.exists(f"{folder}/product.json"):
        return list(model_versions(folder, slug, only))
    sys.exit(f"{folder}: no design.json (shirt) or product.json (3D model)")


# ---------------------------------------------------------------- drawing

@functools.lru_cache(None)
def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(text, f, width):
    lines, cur = [], ""
    for w in text.split():
        nxt = (cur + " " + w).strip()
        if cur and f.getlength(nxt) > width:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    return lines + ([cur] if cur else [])


def text_block(text, size, fill, box=None, path=HEAD, width=TEXT_W, pad=34):
    """Wrapped, centred text on an optional rounded pill. Shrinks until every word fits."""
    while size > 24:
        f = font(path, size)
        lines = wrap(text, f, width - 2 * pad)
        if all(f.getlength(l) <= width - 2 * pad for l in lines):
            break
        size -= 6
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * 1.05)
    bw = int(max(f.getlength(l) for l in lines)) + 2 * pad
    im = Image.new("RGBA", (bw, lh * len(lines) + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if box:
        d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 28, fill=box)
    for i, l in enumerate(lines):
        d.text(((bw - f.getlength(l)) / 2, pad + i * lh), l, font=f, fill=fill)
    return im


def overlay(frame, sprite, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0:
        return
    if abs(scale - 1) > 0.005:
        sprite = sprite.resize((max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))), Image.BILINEAR)
    if alpha < 1:
        sprite = sprite.copy()
        sprite.putalpha(sprite.getchannel("A").point(lambda a: int(a * alpha)))
    frame.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), sprite)


def spring(t):
    """0 -> 1 with one overshoot, t in seconds."""
    return 1.0 if t > 1.2 else 1 - math.exp(-7 * t) * math.cos(11 * t)


def pop(t):          # caption entrance: 0.8 -> 1 with overshoot, fades in over 0.1 s
    return (0.8 + 0.2 * spring(t), min(1.0, t / 0.1)) if t >= 0 else (1, 0)


def slam(t):         # kinetic word entrance: 1.7 -> 1
    return (1.7 - 0.7 * spring(t), min(1.0, t / 0.06)) if t >= 0 else (1, 0)


def thump(t):       # chip entrance: 1.25 -> 1, stays inside the safe width
    return (1.25 - 0.25 * spring(t), min(1.0, t / 0.06)) if t >= 0 else (1, 0)


def ease(p):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(p, 0.0), 1.0))


def load(path, alpha=False):
    im = Image.open(path)
    if alpha:
        im = im.convert("RGBA")
        im = im.crop(im.getchannel("A").getbbox())
        im.thumbnail((1400, 1400))
        return im
    return im.convert("RGB")


def canvas(path, bg=None, k=1.2):
    """Photo on a k×-oversized 9:16 canvas: blurred-pad (or solid bg), never stretched."""
    cw, ch = int(W * k), int(H * k)
    img = load(path, alpha=bg is not None and path.endswith(".png"))
    if bg is None:
        s = max(cw / img.width, ch / img.height)
        base = img.resize((int(img.width * s) + 1, int(img.height * s) + 1)).crop((0, 0, cw, ch))
        base = Image.blend(base.filter(ImageFilter.GaussianBlur(50)), Image.new("RGB", (cw, ch)), 0.2)
    else:
        base = Image.new("RGB", (cw, ch), bg)
    s = min(cw / img.width, ch / img.height)
    if bg is not None:
        s *= 0.78                                 # print file: whole design stays in frame at 1.15x punch
    elif img.height * s < 0.5 * ch:               # landscape photo on 9:16: fill half the height, crop sides
        s = 0.5 * ch / img.height
    im = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
    base.paste(im, ((cw - im.width) // 2, int(ch * 0.47 - im.height / 2)), im if im.mode == "RGBA" else None)
    return base


def window(cv, zoom, cx, cy):
    """Crop a W×H-shaped window (zoom 1 = whole canvas) centred at (cx, cy) fraction, resize to frame."""
    ww, wh = cv.width / zoom, cv.height / zoom
    x = min(max(cx * cv.width - ww / 2, 0), cv.width - ww)
    y = min(max(cy * cv.height - wh / 2, 0), cv.height - wh)
    return cv.resize((W, H), Image.BILINEAR, box=(x, y, x + ww, y + wh))


# ---------------------------------------------------------------- segments: (seconds, fn(t) -> frame, crossfade_in)

def ken_burns(path, idx, dur, texts=(), bg=None):
    """Seeded per-slide motion: zoom in or out 1.0<->1.12, pan direction from the seed, never two alike."""
    r = random.Random(idx * 7919 + 17)
    z0, z1 = (1.0, 1.12) if (idx % 2 == 0) != (r.random() < 0.25) else (1.12, 1.0)
    dx, dy = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)][(idx * 3 + r.randrange(8)) % 8]
    cv = canvas(path, bg)

    def fn(t):
        p = ease(t / dur)
        z = z0 + (z1 - z0) * p
        a = (1 - 1 / 1.12) / 2 * 0.8 * (p - 0.5)          # pan inside the margin the zoom leaves
        f = window(cv, z, 0.5 + dx * a, 0.5 + dy * a)
        for sprite, cy, t0, anim in texts:
            overlay(f, sprite, W / 2, cy, *anim(t - t0))
        return f
    return dur, fn


def punch(path, dur, texts=(), bg=None):
    """Hard-cut shot that snaps 1.0 -> 1.12 in ~0.25 s, then drifts: the cheap pattern interrupt."""
    cv = canvas(path, bg)

    def fn(t):
        f = window(cv, 1.0 + 0.12 * spring(t) + 0.03 * t / dur, 0.5, 0.47)
        for sprite, cy, t0, anim in texts:
            overlay(f, sprite, W / 2, cy, *anim(t - t0))
        return f
    return dur, fn


def kinetic(p, bgimg):
    """Words slam in one by one (bang-motion style); last word in the accent colour."""
    words = p["kinetic"].upper().split()
    size = 190
    while size > 60:
        f = font(HEAD, size)
        lines = wrap(" ".join(words), f, TEXT_W)
        lh = int(sum(f.getmetrics()) * 1.0)
        if all(f.getlength(l) <= TEXT_W for l in lines) and lh * len(lines) <= 1000:
            break
        size -= 10
    sprites, y = [], H * 0.44 - lh * len(lines) / 2
    i = 0
    for line in lines:
        x = (W - f.getlength(line)) / 2
        for w in line.split():
            col = p["accent"] if i == len(words) - 1 else p["fg"]
            im = Image.new("RGBA", (int(f.getlength(w)) + 20, lh + 20), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((10, 10), w, font=f, fill=col)
            sprites.append((im, x - 10 + im.width / 2, y - 10 + im.height / 2, i * 0.28 - 0.1))  # word 1 visible at frame 0
            x += f.getlength(w + " ")
            i += 1
        y += lh
    t_sub = len(words) * 0.28 + 0.15
    sub = text_block(p["kinetic_sub"], 58, p["fg"], path=ITAL) if p["kinetic_sub"] else None
    dur = min(t_sub + 1.4, 5.0)

    def fn(t):
        fr = bgimg.copy()
        for im, cx, cy, t0 in sprites:
            overlay(fr, im, cx, cy, *slam(t - t0))
        if sub:
            overlay(fr, sub, W / 2, y + 60 + sub.height / 2, *pop(t - t_sub))
        return fr
    return dur, fn


def outro(p, dur=2.4):
    title = text_block(p["title_short"], 86, p["card_fg"])
    cta = text_block("LINK IN BIO", 72, (255, 255, 255), box=p["accent"] + (255,), width=620)
    shop = text_block(p["shop"], 54, p["card_fg"], path=ITAL)
    bg = Image.new("RGB", (W, H), p["card_bg"])

    def fn(t):
        f = bg.copy()
        overlay(f, title, W / 2, 760, *pop(t))
        overlay(f, cta, W / 2, 1060, *pop(t - 0.25))
        overlay(f, shop, W / 2, 1240, *pop(t - 0.45))
        return f
    return dur, fn


# ---------------------------------------------------------------- reels

def caption_sprite(text, p):
    return text_block(text, 64, (255, 255, 255), box=(20, 20, 22, 200))


def reel_slideshow(p):
    photos = p["photos"][:5]
    d = 2.4 if len(photos) > 3 else 3.0
    hook = text_block(p["hook1"], 76, (255, 255, 255), box=(20, 20, 22, 215))
    segs = []
    for i, ph in enumerate(photos):
        texts = [(hook, HOOK_Y, -1, pop)] if i == 0 else []       # hook on screen from frame 0
        if i and i - 1 < len(p["captions"]):
            texts.append((caption_sprite(p["captions"][i - 1], p), CAP_Y, 0.35, pop))
        segs.append(ken_burns(ph, i, d, texts) + (i > 0,))
    return segs + [outro(p) + (True,)]


def reel_kinetic(p):
    if p["hero_bg"]:
        bg = Image.new("RGB", (W, H), p["hero_bg"])
    else:
        bg = canvas(p["photos"][0]).resize((W, H)).filter(ImageFilter.GaussianBlur(30))
        bg = Image.blend(bg, Image.new("RGB", (W, H)), 0.55)
    segs = [kinetic(p, bg) + (False,), punch(p["hero"], 2.2, bg=p["hero_bg"]) + (False,)]
    rest = [ph for ph in p["photos"] if ph != p["hero"]][:3]
    for i, ph in enumerate(rest):
        cap = p["captions"][i] if i < len(p["captions"]) else None
        chip = [(text_block(cap, 64, (255, 255, 255), box=p["accent"] + (255,)), CAP_Y, 0.12, thump)] if cap else []
        segs.append(punch(ph, 1.4, chip) + (False,))
    return segs + [outro(p) + (True,)]


def render(path, segs):
    starts, t = [], 0.0
    for i, (d, _, xf) in enumerate(segs):
        t -= XF if (i and xf) else 0
        starts.append(t)
        t += d
    n = round(t * FPS)
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path],
                          stdin=subprocess.PIPE)
    keep, picks = [], {0, n // 3, 2 * n // 3, n - 1}
    for k in range(n):
        tt = k / FPS
        act = [i for i, s in enumerate(starts) if s <= tt < s + segs[i][0]] or [len(segs) - 1]
        i = act[-1]
        fr = segs[i][1](tt - starts[i])
        if len(act) > 1:
            j = act[-2]
            fr = Image.blend(segs[j][1](tt - starts[j]), fr, min(1.0, (tt - starts[i]) / XF))
        ff.stdin.write(fr.tobytes())
        if k in picks:
            keep.append(fr.resize((270, 480)))
    ff.stdin.close()
    if ff.wait():
        sys.exit(f"ffmpeg failed on {path}")
    return check_spec(path), keep


def check_spec(path):
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", path],
                           capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    dur, s = float(info["format"]["duration"]), info["streams"][0]
    assert (s["width"], s["height"]) == (W, H) and 8 <= dur <= 20, f"{path}: {s} {dur:.1f}s out of spec"
    return dur


def grab(mp4, t):
    png = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB").resize((270, 480))


def bang_reels(p, d):
    """Shirts: a bang-motion page (<d>/bang/index.html, ?v=1 and ?v=2) rendered frame by frame."""
    page = f"{d}/bang/index.html"
    if not os.path.exists(page):
        subprocess.run([sys.executable, f"{HERE}/shirt_assets.py", p["folder"], p["version"], f"{d}/bang"], check=True)
        sys.exit(f"{d}/bang/assets is ready. Write {page} with the bang-motion skill (product-reels SKILL.md), then re-run.")
    durs, thumbs = [], []
    for i in (1, 2):
        mp4 = f"{d}/reel_{i}.mp4"
        subprocess.run(["node", f"{BANG}/render.mjs", page, f"v={i}", "export", mp4, str(FPS)], check=True)
        dur = check_spec(mp4)
        durs.append(dur)
        thumbs += [grab(mp4, t) for t in (0, dur * .5, dur * .7, dur - .5)]
    return durs, thumbs


def caption_txt(p, durs):
    body = p.get("body") or (f"{p['title_short']} · {p['captions'][0]}" if p["captions"] else p["title_short"])
    tags = p["hashtags"]
    assert 3 <= len(tags) <= 5, f"need 3-5 hashtags, got {tags}"
    notes = [f"LINK = {p['url'] or '(not live yet: use the link in bio)'}",
             (f"reel_1.mp4 {durs[0]:.1f}s · reel_2.mp4 {durs[1]:.1f}s (bang-motion, bang/index.html) · 1080x1920 30fps"
              if p["kind"] == "shirt" else
              f"reel_1.mp4 slideshow {durs[0]:.1f}s · reel_2.mp4 kinetic {durs[1]:.1f}s · 1080x1920 30fps"),
             "Silent on purpose: pick a trending sound in the app before posting."]
    if p["ai"]:
        notes.append("Contains AI-generated imagery: turn on the platform's AI-generated content label.")
    return (f"{p['hook1']}\n\n{body}\n\n🔗 {{LINK}}\n\n{' '.join(tags)}\n\n"
            "----- notes (not for posting) -----\n" + "\n".join(notes) + "\n")


def build(p, out):
    d = os.path.join(out, p["name"])
    os.makedirs(d, exist_ok=True)
    p.update({k: v for k, v in jload(f"{d}/reel.json", {}).items() if k in TEXT_FIELDS})
    if p["kind"] == "shirt":
        durs, thumbs = bang_reels(p, d)
    else:
        durs, thumbs = [], []
        for name, segs in (("reel_1.mp4", reel_slideshow(p)), ("reel_2.mp4", reel_kinetic(p))):
            dur, keep = render(f"{d}/{name}", segs)
            durs.append(dur)
            thumbs += keep
    sheet = Image.new("RGB", (270 * 4, 480 * 2), "white")
    for i, th in enumerate(thumbs[:8]):
        sheet.paste(th, (270 * (i % 4), 480 * (i // 4)))
    sheet.save(f"{d}/check.jpg", quality=85)
    open(f"{d}/caption.txt", "w").write(caption_txt(p, durs))
    print(f"{d}: reel_1 {durs[0]:.1f}s, reel_2 {durs[1]:.1f}s, caption.txt, check.jpg")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--version", help="one version / listing folder, e.g. v1 or v1-crew (default: all)")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    for prod in load_products(a.folder, a.version):
        build(prod, a.out)
