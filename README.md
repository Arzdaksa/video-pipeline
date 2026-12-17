![Video pipeline](docs/cover.jpg)

# Video pipeline

**One product in, finished reels out: two vertical videos and a caption for each platform.**

```
● reels         per product         two 9:16 videos + caption for TikTok / Reels / Shorts
● montage       on demand           the film on my site, cut from real screens of my projects
```

| Path | What it does |
| --- | --- |
| [`skills/product-reels`](skills/product-reels) | Turns any product from the shops into two short vertical videos |
| [`montage/`](montage) | The 29 s montage on [my site](https://arzdaksa.github.io), made with [/brag](https://github.com/latent-spaces/brag) and HyperFrames from real screens of my projects. Music: Sascha Ende, [ende.app](https://ende.app/en) (CC BY 4.0); sounds: [Kenney](https://kenney.nl) (CC0) |

Render the montage yourself:

```bash
cd montage && npx hyperframes preview      # edit in the browser
cd montage && npx hyperframes render       # MP4
```

## How it fits together

<!--diagram:video-->
```mermaid
flowchart LR
  n00["An idea<br/><small>product or topic</small>"]
  n10["Claude Code<br/><small>hooks + script</small>"]
  n20["HTML scenes<br/><small>GSAP animation</small>"]
  n30["HyperFrames<br/><small>frame by frame</small>"]
  n40["Vertical reels<br/><small>9:16 MP4</small>"]
  n41["Caption<br/><small>per platform</small>"]
  n50["Me<br/><small>post by hand</small>"]
  n00 --> n10
  n10 --> n20
  n20 --> n30
  n30 --> n40
  n30 --> n41
  n40 --> n50
  n41 --> n50
  classDef in fill:#1f1b16,color:#f7f4ee,stroke:#1f1b16
  classDef ai fill:#ff5a1f,color:#1f1b16,stroke:#ff5a1f
  classDef tool fill:#2f6bff,color:#ffffff,stroke:#2f6bff
  classDef out fill:#13804a,color:#ffffff,stroke:#13804a
  classDef you fill:#fdfbf7,color:#1f1b16,stroke:#1f1b16,stroke-dasharray:5 4
  class n00 in
  class n10 ai
  class n20,n30 tool
  class n40,n41 out
  class n50 you
```
<!--/diagram-->

**Stack** · HyperFrames · GSAP · ffmpeg · Claude Code

---

<sub>Part of <a href="https://arzdaksa.github.io">the Factory</a> · <a href="https://github.com/Arzdaksa/factory">factory</a> · <a href="https://github.com/Arzdaksa/video-pipeline">video-pipeline</a> · <a href="https://github.com/Arzdaksa/david-gold-bot">david-gold-bot</a> · <a href="https://github.com/Arzdaksa/glide">glide</a> · <a href="https://github.com/Arzdaksa/mymoneymove">mymoneymove</a></sub>
