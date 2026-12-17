---
name: product-reels
description: Turn a finished product from the user's shops into two short vertical marketing videos (9:16, 8-20 s) plus caption.txt for organic posting on TikTok, Reels or Shorts. Works on an apparel-shop product folder (design.json + Printify mockups) or a 3D-model shop product folder (product.json + listing photos). Use whenever the user wants a reel, short, TikTok, promo clip, or marketing video for a shirt, mug or 3D model, wants social content for the shops, or runs the Factory's organic-marketing stage. It never posts: the user posts the files.
---

# Product reels

One command makes, per product version, `~/Documents/TheCodeDungeon/Factory/reels/<slug>-<version>/`:

| File | What |
|---|---|
| `reel_1.mp4`, `reel_2.mp4` | **Shirts → bang-motion** (user, 2026-12-02: the slideshow shirt reels were "very bad"). Two designed reels from one page, `bang/index.html` (`?v=1`, `?v=2`), rendered frame by frame. **3D models → Pillow**: reel_1 is a slideshow (hook on frame 0, seeded Ken Burns, blurred-pad, fact captions, outro card) and reel_2 is kinetic (hero claim word by word, punch-in cuts with fact chips). |
| `caption.txt` | Hook line, body line, `{LINK}` placeholder, 3-5 hashtags, then notes that are not for posting (live URL, AI-label reminder, sound reminder). |
| `check.jpg` | 8 frames (4 per reel) to eyeball before handing over. |

1080×1920, 30 fps, H.264, **silent**, because a trending sound picked in the app reaches more people than a stock track. The script checks the size and the 8-20 s duration and stops if either is wrong.

```bash
python3 ~/.claude/skills/product-reels/scripts/reels.py "<product folder>"                 # every version
python3 ~/.claude/skills/product-reels/scripts/reels.py "<product folder>" --version v1    # one (v1-crew, mug… also work for shirts)
```

Sources it reads:
- **Shirts** (`~/Documents/TheCodeDungeon/buisness/apparel-shop/<slug>/`): `design.json` (slogan, print files, ai_art), `photos/<v>/mockups.json` (front mockups only; the size chart is skipped), `listings/<v>/product.json` (title, description, tags), and `published.json` (the Etsy URL).
- **3D models** (`~/Documents/3d models/ai_modeling/<slug>/`): `product.json` (name, hero_feature, selling_points, colours), `photos/photos.json` (lifestyle first, then the render; the thumbnail is skipped because it has text baked in), `photos/<v>/sources/render_front.png`, `listings/<v>/listing.json` and `published.json` (the PUBLIC Cults URL).

## Shirts: bang-motion route
Read the installed `bang-motion` skill (SKILL.md, `references/anti-ppt.md`, `references/opener-konsep.md` §Pop flat berfoto, `references/techniques.md` §1, §7c, §7d) before writing the page. Its laws apply: style brief first, a concept picked from three, no slideshow structure, deterministic timeline. Steps:
1. Run `reels.py <shirt folder> --version v1`. The first run has no page yet, so it writes `reels/<slug>-<v>/bang/assets/` (shirt cutouts `shirt_<n>.png` with their measured colours in `colours.json`; mockup order does not follow `garment_colors`; fonts.css with data-URI fonts because Chrome blocks file:// fonts; gsap.min.js) and stops.
2. Write `bang/index.html`: the style brief as a top comment, two timelines picked by `?v=1` / `?v=2`, and `window.OPENER = {tl, DURATION, seek, ready, W:1080, H:1920}`, where `seek` clamps t ≥ 1e-4 so zero-time sets show on frame 0. Make it a new concept for each design; never copy another product's page (bang-motion Hukum #3). House rules for these reels:
   - The hook or slogan is readable on frame 0.
   - The shirt cutout fills 50-100 % of the frame width.
   - Colours come from `apparel-shop/brand/brand.py` (cream #F6EFE3, ink #1D1B1A, red #E4572E) plus the print's own colours.
   - Fonts are the shirt's own (Archivo Black / Lora Italic).
   - No translucent caption chips, and no static end card: the close keeps moving.
   - 8-20 s, and text stays out of the top 120 px and the bottom 320 px.
3. Iterate on stills before exporting: `node ~/.claude/skills/product-reels/bang/render.mjs <page> "v=1" snap <dir> 0 3.5 7 …`. Look at them, fix, repeat.
4. Re-run `reels.py`. It exports both MP4s (`render.mjs … export`), checks the spec, writes `check.jpg` from the encoded videos, and rewrites caption.txt.

Example: `reels/600-suspects-v1/bang/index.html`. v1 is the bulb "lineup": one bulb goes out, the camera pushes into it and lands on the shirt. v2 is flat pop: bulb stickers, and the slogan rides a colour montage. Its brief is in its top comment. Read it for the API, not as a template.

## Workflow
1. **Write the hooks first** (that's the job worth doing; the defaults are only safe fallbacks). Create `reels/<slug>-<v>/reel.json`. Any field may be omitted:
   ```json
   {"hook1": "This lighthouse is secretly a dice tower",
    "kinetic": "This lighthouse is a dice tower",
    "kinetic_sub": "24 cm tall · prints with no supports",
    "captions": ["No supports, no glue", "5 keyed parts just stack", "Fits dice up to 25 mm"],
    "hashtags": ["#dicetower", "#ttrpg", "#3dprinting"], "body": "…", "title_short": "…"}
   ```
   Rules, from the `short-form-video` skill: the hook opens a loop ("secretly", "every December…") in ≤ 10 words, `kinetic` is ≤ 7 words, its **last word lands in the accent colour**, and captions are 3-7 words. **Every claim must come from the product files.** Never invent a size, feature, price or review. Shirts: the slogan is usually the best `kinetic`, and that is the default.
2. Run the script.
3. **Look at `check.jpg`** (Read it). Check that the hook is readable at frame 0, no text is cut off or stretched, and the print or model is fully in frame. Fix `reel.json` and re-run if not.
4. Hand over the folder path and the caption. **Never post, upload or message anyone.** The user posts. Remind them of the AI-label note when the caption has one (3D lifestyle photos and AI illustration shirts are AI-generated).

## Tuning
Shirt reels live in each product's `bang/index.html`; the renderer (puppeteer + gsap) is in `bang/` (`npm i` there if node_modules is missing). 3D reels: all in `scripts/reels.py`: `HOOK_Y`/`CAP_Y` (safe zone: top 120 px and bottom 320 px stay clear), slide length in `reel_slideshow`, word cadence `0.28` s in `kinetic`, brand colours `CREAM/INK/RED` (from `apparel-shop/brand/brand.py`). Fonts are the OFL ones in `~/.claude/skills/apparel-design/fonts/`. Craft references: the installed `photo-slideshow` (iart-ai/ecommerce-video-skills) and `short-form-video` (iart-ai/tiktok-video-skills) skills. The script follows their rules with Pillow + ffmpeg instead of Remotion, so it needs no Node project.
