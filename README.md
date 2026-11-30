# ARC controller concept

A one-page launch site for **ARC**, a fictional gaming controller made for a portfolio. The opening is a cinematic
camera move through an arched hall, scrubbed by the scroll: the whole product, a stick macro, the control face and the
rear shoulders. Then "Why ARC", the design intention beside a gaming-setup image; "Designed in layers", an exploded
view of the exterior parts with three callouts; and a finish configurator with a 360° turntable and a demo cart. ARC
is not a real product and the cart never charges anything. The footer carries that disclosure, links to each section
and a short credit; how the site was built is documented here, for the case study.

The live design is **Concept B, night cinematic**: condensed display type, blue haze and restrained amber accents.
Stack: React 19, Vite, TypeScript, GSAP with ScrollTrigger and Lenis. The product and scene are modelled and rendered
offline in Blender 5.2 (Cycles); the browser draws those renders to 2D canvases without requiring WebGL. Where
supported, the scroll journey decodes from H.264 video in a Web Worker, with WEBP frames as the fallback. The
configurator remains a 96-frame image turntable. Playback depends on the browser, device and loading conditions.

[Live site](https://arc-j11j.netlify.app/) · [Portfolio case study](https://daniel-pires.netlify.app/work/arc/)

![Concept B opening on desktop](docs/screenshots/concept-b/desktop-01-hero.webp)

| Why ARC | Designed in layers | Finishes |
| --- | --- | --- |
| ![Why ARC on desktop](docs/screenshots/concept-b/desktop-03-why.webp) | ![Designed in layers](docs/screenshots/concept-b/desktop-04-layers.webp) | ![The finish configurator](docs/screenshots/concept-b/desktop-05-configurator.webp) |

[Phone opening](docs/screenshots/concept-b/phone-01-hero.webp). Current screenshots are in
`docs/screenshots/concept-b/`; the original files directly under `docs/screenshots/` show the 24 November design
and remain available for the portfolio's before/after story.

Early design references: `design/arc-v2/`. The later A/B explorations and art direction are in
`design/concepts/ART-DIRECTION.md`. The working briefs are kept out of the repository (see `.gitignore`).

## Run it

```powershell
npm install
npm run dev        # http://localhost:5173
npm run build      # type-check + production build into dist/
npm run preview    # serve the production build on http://localhost:4173
```

Add `?static` to the URL to see the plain-image fallback (no canvases). With the OS "reduce motion" setting on, the
journey becomes four still compositions and the turntable jumps instead of easing.

## Where to edit

| What | File |
| --- | --- |
| Product name, sample price, finishes, chapter copy, layer callout copy, Why ARC copy, footer credit | `src/data/product.ts` |
| Opening copy and the scroll journey (frame drawing) | `src/components/Showcase.tsx` |
| "Why ARC" section (lazy setup image) | `src/components/Why.tsx` |
| Setup image (composite of the backdrop and an ARC render) | `design/why-arc/compose_why.py` → `public/why/` |
| Footer links, disclosure and credit | `src/components/Details.tsx` |
| Journey frame plan (frame count and spacing) | `design/arc-v4/plan_journey.py` → `src/data/journeyFrames.json` |
| "Designed in layers" section (callouts, lazy render) | `src/components/Layers.tsx` |
| Exploded render and callout positions | `design/arc-v4/render_layers.py` → `src/data/layersAnchors.json`, `design/arc-v4/encode_layers.py` |
| Configurator (turntable, keyboard controls, finish picker) | `src/components/Configurator.tsx` |
| Frame counts and paths of the rendered media | `src/media.ts` |
| Cart logic and local storage | `src/hooks/useCart.ts`, `src/components/CartDrawer.tsx` |
| Colours, type scale, layout | `src/styles.css` (tokens at the top) |
| Controller model (Blender) | `design/arc-v4/build_arc.py` → `design/arc-v4/arc.blend` |
| Current Concept B renders and material overrides | `design/arc-v4/render_b.py`, `design/arc-v4/render_lib.py` |
| Shared scene, camera shots and original render jobs | `design/arc-v4/render_scene.py` |
| Journey video encoder and frame indexes | `design/arc-v4/encode_journey_video.py` → `public/renders-b/journey/` |
| Journey video support check, worker and shared cropping | `src/journeyVideo.ts`, `src/journeyVideo.worker.ts`, `src/crop.ts` |
| Web GLB export | `design/arc-v4/export_glb.py` → `design/arc-v4/arc.glb` |

## The model

`build_arc.py` builds ARC in Blender. Every moulded part is a signed distance field built from constructive
operations: smooth unions for the body, rounded intersections for controlled edge radii (a crisp face edge and a
defined shoulder top, fuller radii on the grips), and subtractions for the stick and button wells, the port, the bumper
pockets and the trigger finger scoops. The front shell, back shell, rubber grips, titanium spine, bumpers and triggers
are separate parts with real ~0.3 mm parting gaps. Fields are sampled at 0.36 mm (0.12-0.15 mm for small controls) and
meshed with OpenVDB. Legends and wordmarks are real text geometry. Materials are grouped (shell, grip, spine, plastic,
rubber, metal, buttons, liner, legend, engrave, accent), so finishes swap coherently; procedural bump gives the polymer
micro-texture, pebbled grips, brushed spine and dimpled stick caps. Raw units are 12 mm; the root converts to metres.

`export_glb.py` writes a decimated, Draco-compressed GLB (about 0.7 MB) with the same material groups, for any
future live 3D use. The website itself does not load it. Concept B applies `proposed_materials()` from
`render_lib.py` at render time; these material overrides do not rewrite `arc.blend`.

## Renders

`RENDER_ROOT` in `src/media.ts` is `/renders-b`. The current journey and finish turntables load from
`public/renders-b/`. The original `public/journey/`, `public/spin/` and `public/spin-s/` are retained for comparison;
they are not the current journey or turntable sources. Layers, the setup image and cart thumbnails keep their
existing `/layers/`, `/why/` and `/renders/` paths.

To regenerate Concept B, use the existing model and the dedicated render/encode pipeline:

```powershell
$b = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
# Rebuild the model only when its geometry needs changing:
& $b --background --factory-startup --python design\arc-v4\build_arc.py
& $b --background --factory-startup --python design\arc-v4\render_b.py -- test
& $b --background --factory-startup --python design\arc-v4\render_b.py -- turntable all
& $b --background --factory-startup --python design\arc-v4\render_b.py -- journey both
# Encode complete WEBP sets into public/renders-b/:
& .\design\arc-v4\integrate_b.ps1
# Add each journey's H.264 video and byte-range index beside its WEBP set:
& $b --background --factory-startup --python design\arc-v4\encode_journey_video.py -- public/renders-b/journey work/journey-b desktop,desktop-s,phone
```

`render_b.py` uses Cycles on the CPU with OpenImageDenoise. It reuses the scene and cameras from `render_scene.py`,
applies the Concept B materials, and writes masters to `work/journey-b/` and `work/spin-b/`. Existing frames are
skipped unless a frame range is explicitly supplied. `run_b.ps1` runs the full render sequence;
`integrate_b.ps1` refuses incomplete sets before encoding them into `public/renders-b/`. `encode_b.ps1` is a
separate review encoder into `design/concepts/frames-b/`, not the production destination.

- **Journey:** 193 frames per device through four chapter keyframes (desktop keys 0, 71, 139, 192; phone 0, 85,
  134, 192). `plan_journey.py` spaces the frames so that each step changes the picture by about the same amount
  (measured from an earlier render), instead of a fixed number of eased frames per chapter: the busiest moves get
  the most frames. The plan is `src/data/journeyFrames.json` (frame positions along the camera move, and the key
  frames). Concept B's `render_b.py -- journey both` reads the plan and writes lossless PNG masters to
  `work/journey-b/<device>/`. The production files are:

  | Set in `public/renders-b/journey/` | Dimensions | H.264 MP4 | WEBP fallback, 193 files |
  | --- | --- | --- | --- |
  | `desktop` | 1920×1200 | 5.21 MiB | 13.95 MiB |
  | `desktop-s` | 1440×900 | 3.62 MiB | 9.44 MiB |
  | `phone` | 828×1794 | 3.66 MiB | 11.40 MiB |

  Sizes describe the current checked-in assets, not a visitor's guaranteed transfer. Each MP4 has a matching
  `<set>.json` index with codec `avc1.640032`, dimensions and 193 byte-range samples. The encoder uses a keyframe
  every eight frames and no B-frames. WEBP files remain necessary for unsupported or failed video decoding and
  for the four still compositions in reduced-motion and `?static` mode.

  The page picks the smallest set that is not enlarged by more than 10% (`JOURNEY_SETS` / `pickJourneySet` in
  `src/media.ts`), so ordinary desktop windows get 1440 and large or high-density screens 1920. Shots are defined in
  `DESKTOP` / `PHONE` at the top of `render_scene.py` (product yaw/tilt, camera orbit, lens, lens shift, focus,
  aperture, light levels). Original render jobs remain in `render_scene.py`; their older masters and the earlier
  145-frame experiments in `work/` are historical, not the Concept B production pipeline.
- **Turntables:** 96 frames per finish (3.75° apart) on a transparent stage with a shadow catcher, in two sizes made
  from the same 1440×1080 Concept B masters (`work/spin-b/<finish>/`) with `reencode.py`:
  - `public/renders-b/spin/<finish>`: 1200×900 WEBP 85, about 7.4–7.6 MiB per finish;
  - `public/renders-b/spin-s/<finish>`: 960×720 WEBP 85, about 5.1–5.3 MiB per finish.

  The viewer uses the smaller set unless it would be enlarged by more than 10% (`TURN_SETS` / `pickTurnSet` in
  `src/media.ts`), so phones and ordinary desktop screens get 960 and high-density desktops 1200. Concept B uses
  a warm low key, cool fill and cobalt edge lights; the original neutral turntable lighting is historical. The product is sized from
  `TURN_SAFE`, its measured outline over all frames (`work/turn_bounds.py`). The viewer blends neighbouring frames
  while turning and settles on a single frame when released. The selected finish loads every frame (the current
  angle first, then coarse to fine); the others preload every fourth.
- **Thumbnails:** `public/renders/thumb-<finish>.png` for the cart.
- **Designed in layers:** `render_layers.py -- final layers` moves the real parts of `arc.blend` apart along the
  controller's depth axis (titanium spine with its centre keys; front shell with sticks, cross pad and buttons; back
  shell with bumpers, triggers and port; rubber grips), on a light studio with a transparent film and shadow catcher,
  2400×1500. It also projects a surface point on the spine, back shell and right grip to `src/data/layersAnchors.json`,
  which places the callouts. `encode_layers.py` writes `public/layers/exploded-{2400,1600,1000}.webp` (304 / 139 /
  64 KB). The page loads the render about one screen before the section (its own observer: the browser's lazy
  loading starts while the reader is still in the journey). The callouts are a tab list: pointer, touch, and
  arrow keys / Home / End.
- **Why ARC setup image:** the desk backdrop was generated with ForgeGUI's cloud image generation (no controller in
  it; prompt and job in `design/why-arc/PROMPT.txt`). The controller is this project's own render, the Silver
  turntable frame 06 (`design/why-arc/source/`). `compose_why.py` cuts the controller from its transparent render,
  tones it for the dark room, adds a cobalt rim from the light strip, contact shadows and grain, and writes
  `public/why/setup-{1800,1200}.webp` (3:2, 43 / 20 KB) and `setup-p-{1000,640}.webp` (4:5 for phones, 31 / 14 KB).
  It runs in headless Chromium's software canvas, not on the GPU. The section loads the image about one screen
  before it arrives (`useNear`), and phones get the 4:5 crop below the text.
- **Scene:** a satin floor, a low thin platform, receding arches with light strips housed in channels, overhead beams,
  side pillars with light slots, foreground framing forms, a backlit far wall, thin volumetric haze and cobalt beams.
  The product has its own neutral key, cobalt rims and a small warm kicker that turn with the camera.

## Browser playback

The journey is a scroll-scrubbed frame source, not an autoplaying video element. `Showcase.tsx` chooses the
appropriate size, then `openJourneyVideo()` checks WebCodecs, Worker support and the MP4 index. It requests
`prefer-software` decoding first, then `no-preference`; the browser determines which decoder is available.

`JourneyVideo` starts `journeyVideo.worker.ts`, which streams the selected MP4 once into a compressed byte buffer.
The index supplies each sample's byte range, so no runtime MP4 demuxer is needed. The worker decodes one group
of at most eight frames at a time, crops wanted frames with the shared `cropBitmap()` helper, and transfers
`ImageBitmap`s to the page. The page draws and blends them on its 2D canvas. `optimizeForLatency` is false: the
recorded Chrome tests found that enabling it reduced decoder throughput.

If the support check, index, worker, video fetch or decoding fails, the journey continues with WEBP frames.
That path fetches the opening alone, then chapter keys and a coarse pass, then frames nearest the reader's position,
four fetches at a time. A failed opening is replaced by its neighbour and retried. `createImageBitmap` decodes and
crops the images, with a loaded-image fallback where that API is unavailable. Up to six image decodes run at once.

Both paths retain a window of wanted frames (normally 14 ahead and 6 behind on desktop, 11 and 5 on phones), plus
anchors every 24th frame. The video path shifts more of that window ahead during fast movement. Off screen, the
journey releases decoded images outside the small current-position window. WEBP fetching pauses there; an already
started video stream continues in its worker until downloaded. The compressed video buffer is separate from the
decoded-frame budget.

**Decoded-frame budgets.** Each canvas publishes its count (`data-decoded`, `data-budget`) for the checks:
- journey: 30 frames on desktop, 26 at phone size;
- turntable: 36 on desktop, 24 at phone size (`CACHE` in `Configurator.tsx`). These cover the frames being drawn, a
  ring around the angle (longer ahead), the angle a turn is heading for, anchors, and one frame per other finish.
  Everything else is released.

These are retained-image budgets, not caps on total browser or decoder memory. Before/after measurements are in
`qa/perf/PERFORMANCE-REPORT.md`. The drawn position is fractional: while scrolling, each pair of neighbouring frames is
cross-blended (they differ by a few pixels), and when the scroll settles the view eases onto the nearest single frame,
so it always rests sharp. `journeyPosition` in `Showcase.tsx` keeps half of the rendered ease at each chapter, so the
camera slows for reading but never stops dead while the page moves.

Wheel, keyboard and in-page link scrolling are smoothed by Lenis (`src/smoothScroll.ts`), driven by the GSAP ticker so
ScrollTrigger and the page text share one interpolated scroll position. Touch scrolling stays native; reduced motion
and `?static` keep native scrolling throughout. Turntables start loading only when the configurator is within 400 px
of the viewport, with no placeholder image, so nothing competes with the opening screen. The selected finish takes
priority, and switching finishes preserves and resumes partially loaded turns.

### Performance evidence

`qa/perf/PERFORMANCE-REPORT.md` is chronological. Its 24 November memory/transfer tables and WEBP-only frame
experiments describe earlier builds; they are not current Concept B/video benchmarks. Later entries cover video
decoding on 28 November and the worker/high-refresh fixes on 29 November. Conditions differ between those runs.

The latest entry includes the owner's Chrome on an AMD Radeon laptop at 300 Hz, 1536×703 CSS pixels at DPR 1.25,
with graphics acceleration enabled. The picture trailed the scroll by at least one journey frame for 0% of
scrolling time at 720 and 1200 px/s, with a 3.4 ms median animation frame. At 1800 and 2400 px/s it trailed for
29% and 61% of scrolling time, respectively.
These are measurements for that setup and scripted scroll speeds, not a general smoothness guarantee. Final
worker results for the phone-size cases were not rerun in that table.

Physical-phone testing and Safari remain outstanding. A phone-sized Chromium viewport, including CPU/network
throttling, does not test a phone's decoder, GPU, memory limits, mobile data connection or native touch feel.

For historical context, the earlier WEBP-only comparison found:

- **Frames.** `work/journey_ghost.py` compares neighbouring frames (mean absolute pixel difference, 0–255) and the
  error of the cross-fade the page shows between two frames:

  | | largest step between frames | worst cross-fade error |
  | --- | --- | --- |
  | desktop, 145 frames (before) | 11.2 | 8.0 |
  | desktop, 193 planned frames | 6.6 | 4.4 |
  | phone, 145 frames (before) | 18.5 | 15.1 |
  | phone, 193 planned frames | 8.4 | 5.9 |

  The planned set reduced the largest neighbouring-frame changes and cross-fade error in those comparisons.
- **Scrolling** (`scripts/perf_journey.py`, steady and fast scrolls through the journey). At 1440×900 the new build
  shows the needed frames throughout: fast scrolling went from 76 of 107 animation frames showing a neighbour
  frame to none, and from 13 slow (over 25 ms) animation frames to none. At 1920×1080 and at phone size, decoding
  more frames per scroll distance costs more: fast phone-size scrolling shows a neighbouring frame in many
  animation frames (the frames are close together, so the jump is small) and has about 20–30 slow animation frames
  out of 175, against roughly 2–13 for the old build. Unlimited parallel decoding, a symmetric window, a cap of 10
  and skipping the resize were all tried and did not do better overall. Details: `qa/perf/PERFORMANCE-REPORT.md`.

## QA scripts

- `scripts/qa_interactions.py [url]`: functional checks for the opening, chapter navigation, the rail, finish selection
  (pointer and keyboard), turntable drag/touch/keys (including rapid presses), reset, cart quantities and thumbnails,
  persistence, focus handling, the phone first screen, reduced motion, the `?static` fallback and console errors.
- `scripts/qa_screens.py [url] [tag]`: desktop (1440×900) and phone (390×844) screenshots of every chapter, the
  configurator and each finish, saved to `qa/screenshots/<tag>/`.
- `scripts/qa_turntable_loading.py [url]`: focused checks for deferred loading, rapid finish changes with delayed
  images, complete turntables, rotation and exact default-image restoration after a cancelled touch gesture.
  Run against the dev server to include React StrictMode's setup replay.
- `scripts/qa_cache.py [url]`: decoded-frame budgets and release (journey and turntable) through scrolling, flicks,
  wrapping angles, finish switches and resize; a blocked opening frame and a blocked turntable frame; deep links
  (`/#configure`); video selection and `.mp4`/`.json` failure falling back to WEBP. Also run it against the dev server.
- `scripts/perf_report.py [url] [label] [scenarios]`: transfer, time to the opening, journey and usable
  turntable, finish changes, process memory and drag smoothness for desktop, throttled phone size and warm phone
  size, written to `qa/perf/<label>.json`. `scripts/perf_summary.py before after` compares two runs.
- `scripts/qa_visual_compare.py <before_url> <after_url>`: viewer screenshots at website size, with PSNR.
- `scripts/qa_layers.py [url] [tag]`: the layers section on desktop, phone size, tablet and reduced motion: lazy
  loading, callouts on their anchors, 44 px targets, tab semantics and keys, contrast, overflow, the footer
  disclosure, the nav link and `/#layers`, `?static`, and that the configurator and cart still work.
- `scripts/qa_why.py [url] [tag]`: Why ARC and the footer on desktop, phone size and reduced motion: lazy loading,
  the right crop per screen, image beside or below the text, word count, every footer link reaching its section,
  44 px targets, the disclosure and credit, `/#why`, Back after a footer link, and `?static`.
- `scripts/perf_journey.py <url> <label> [WxH]`: journey smoothness while scrolling (draws that had to show a
  neighbouring frame because the needed ones were not decoded yet, position change per animation frame, pacing).
- `work/journey_ghost.py <folder>`: how different neighbouring journey frames are, and the error of cross-fading
  across a missing frame.
- `design/arc-v4/render_studio.py -- [tag] [finish]`: the bare model on a neutral grey studio backdrop (three-quarter,
  front, rear, side, top, stick close-up), for judging shape and surfaces.

The 29 November performance-report entry records cache **45/45** (production and StrictMode), interactions
**64/64**, layers **64/64**, Why **57/57**, and a passing turntable-loading suite. These are the recorded run
results; changing source or media requires a new build and relevant checks. The older raw logs under `qa/logs/`
are dated 24 November and should not be presented as logs of the newer worker/video runs.

## Design notes

- **Palette:** night `#090c12`, deep navy `#0f141c`, paper white `#eef1f5`, haze `#9fb2cc`, and amber `#ff8a3d`.
  The journey supplies its own cobalt light and blue haze.
- **Type:** Big Shoulders Display for condensed headings and Hanken Grotesk for reading, loaded from Google Fonts
  in `index.html`, with CSS fallbacks. Archivo belongs to the earlier design.
- **Model and scene:** original, built procedurally in Blender; no third-party models. The downloaded candidates that
  were reviewed and not used are excluded from the repository.
- **Generated imagery:** the desk backdrop of the setup image (ForgeGUI) and the early concept references in
  `design/arc-v2/` were made with image generation; their prompts are kept alongside them. The footer credit says so.
- **Copy:** the page describes what the renders show and what the design intends. It makes no performance claims
  (battery, latency, grip, durability, fingerprints), because ARC has never been built or tested.

## Publishing

`npm run build` writes a static site to `dist/`; any static host can serve it. Media paths are absolute
(`/renders-b/journey/`, `/renders-b/spin/`, `/why/` …), so serve the site from the root of a domain or subdomain (for example Netlify, Vercel or
Cloudflare Pages). A GitHub Pages project site lives under `/<repository>/` and would need a `base` setting in
`vite.config.ts` plus base-relative media paths first.

**Netlify (set up):** Add new site → Import an existing project → GitHub → this repository. `netlify.toml` supplies
the build command (`npm run build`), the publish folder (`dist`) and Node 24, so the defaults can be accepted. Every
push to `main` redeploys. **Cloudflare Pages** also works: framework preset Vite, build command `npm run build`, output
folder `dist`.

`public/_headers` (read by both hosts) caches the hashed files in `/assets/` for a year and the rendered media for a
week, including `/renders-b/*`, and sends basic security headers. The worker is emitted as a Vite asset. Publish
the whole build, including the MP4 files, their JSON indexes and the WEBP fallbacks; the old claim that every file
is under 0.4 MB does not apply to the videos. Both original and Concept B media are currently copied into `dist/`.

**No secrets:** the site is static and uses no API keys or environment variables, so none should be added on the
host. Anything placed in a `VITE_` variable is bundled into the public JavaScript. `.env` files, key files and host
CLI folders are ignored by Git. The original publishing pass recorded a scan of the repository, history and built
output with no keys or tokens found; that historical scan does not replace checking later changes.

**Live:** [arc-j11j.netlify.app](https://arc-j11j.netlify.app/).

**Link previews:** `index.html` carries `og:url`, `canonical` and an absolute `og:image` pointing at
`public/og/arc-share.jpg` (1200×630, about 75 KiB), made from `public/renders-b/journey/desktop/000.webp` by
`design/share/make_share.py`, using the Concept B type and colours. Both image URLs currently end in `?v=2`.
After remaking the image, raise the `?v=` number on `og:image` and `twitter:image` so
link previews and the week-long `/og/*` cache pick it up. If the site address changes, update those URLs.

What the repository leaves out (`.gitignore`): `node_modules`, `dist`, the render masters and experiments in `work/`
(regenerated by the Blender scripts), check screenshots and logs, Blender backup files, the unused third-party
candidates and the working briefs. Checked-in `public/` media includes both original and Concept B sets;
`design/arc-v4/arc.blend` is about 28 MiB. Repository and deployed sizes change when renders are regenerated.

## Licence

The code is MIT-licensed. The ARC design, model, renders, frames and screenshots are all rights reserved: you can
view them here and on the site, but not reuse them without permission. The generated desk backdrop in the setup
image is subject to ForgeGUI's terms. See [LICENSE](LICENSE) for exactly which files fall under which terms.
