# ARC design exploration: two concepts

Local only. Nothing here is linked from the live site, copied into `public/` or deployed. Every image comes from
renders ARC already has (`public/spin`, `public/journey`, `public/layers`, `public/why`), except the Blender
previews in `renders/`, which are single CPU stills, not sequences.

Rules used: Taste Skill (art direction, type, copy, layout) and Emil Kowalski's skills (motion and interaction).
Product facts come only from `src/data/product.ts`; no specs are invented.

## Shared ground rules

- **Copy.** Sentence case. The H1 names the category. The hero carries one hard fact: the 0.3 mm parting line.
  Buttons say verb plus object ("Configure ARC", "Add to cart (demo)"); no "Explore" or "Learn more". About
  60–80 words a screen.
- **Motion budget.** One hero entrance (about 1.1 s), then one scroll-driven "dealt moment", sticky only there.
  No scroll reveals, fades on scroll or parallax anywhere else. Hover effects only on fine pointers
  (`@media (hover:hover) and (pointer:fine)`).
- **Easing tokens.**
  - UI: `cubic-bezier(.23,1,.32,1)`.
  - Entrance: `cubic-bezier(.22,1,.36,1)`.
  - Travel: `cubic-bezier(.77,0,.175,1)`.
- **Timings.**
  - Hover: 150 ms in, 120 ms out.
  - Press: `scale(.97)` over 160 ms.
  - Finish change: crossfade with `blur(2px)`, 200 ms.
- **Configurator rotation.** Drag rotates 1:1 with pointer capture. On release it carries on with momentum
  (d = 0.998) and settles, so the controller feels like an object, not a slider.
- **Reduced motion.** The entrance, momentum and scroll scrub are all off: the page shows a fixed frame and plain
  controls.

## Concept A: Studio precision

A product photographed on a pale aluminium sweep, like an industrial-design press kit. The controller is the darkest
thing on the page, so the eye lands on it first.

| Token | Value | Use |
| --- | --- | --- |
| Ground | `#e6e8eb` | Page, cool aluminium, not cream |
| Plate | `#d9dce0` | Stage behind product |
| Ink | `#15171b` | Text |
| Mute | `#5d636c` | Secondary text |
| Rule | `#c4c8ce` | Hairlines between spec rows |
| Signal | `#e2591b` | One accent: the status light's orange; primary button and active state only |

- **Type.** Archivo throughout (variable width axis):
  - display: expanded width (wdth 112), weight 500, tight tracking (-3%);
  - text: normal width, weight 400 and 500.

  One family whose width changes carries the industrial tone without a second font.
- **Homepage.**
  - Full-height hero: H1 on the left, the controller large on the right at a three-quarter angle.
  - Dealt moment: a two-screen sticky turntable. Scrolling turns the controller through 96 real frames while three
    short captions, one per stage (sticks, controls, shoulders), change beside it.
  - Then the exploded layers render with three spec rows, a finishes strip, and a quiet footer.
- **Configurator.**
  - Big stage on the left: drag to rotate, with momentum.
  - Right column: finish name, finish description, three finish chips, spec rows from the layer data, $189
    sample price, and one filled "Add to cart (demo)" button.
- **Lighting proposal for A** (`renders/02`, `renders/03`):
  - one large overhead softbox;
  - two tall strip lights for edge lines;
  - black flags either side, so graphite stays deep instead of mid-grey;
  - a satin floor.

## Concept B: Night cinematic

The controller as the hero of a film still. It builds on what ARC's journey renders already do well: deep blue
haze, the orange ring, and a heavy, close camera.

| Token | Value | Use |
| --- | --- | --- |
| Night | `#090c12` | Page |
| Deep | `#0f141c` | Raised panels |
| Haze | `#9fb2cc` | Secondary text, cool |
| Paper | `#eef1f5` | Primary text, never pure white |
| Line | `#1f2733` | Hairlines |
| Amber | `#ff8a3d` | Status light, active finish and primary button only |

Dark-ground-with-one-accent is a common default, so B earns it from the subject. The blue and amber come from the
journey renders' own lighting and the product's real status light, not from a palette picker.

- **Type.** Two families with clearly different jobs:
  - Big Shoulders Display (weight 500) for the large condensed headlines, in a machined, stencilled-signage tone;
  - Hanken Grotesk 400/500 for everything you read.
- **Homepage.**
  - Hero: the journey render full-bleed, with the headline set low over the floor.
  - Dealt moment: a three-screen sticky section that scrubs the 193-frame journey (the camera pushes in to the
    stick, pulls back and turns the controller over), with stage captions.
  - Then the "Why ARC" desk shot as a wide band, and a finish row leading to the configurator.
- **Configurator.**
  - Full dark stage with the finish name set very large behind the controller.
  - A bottom dock holds the three finish pills, price and button. On phone the dock becomes a sheet anchored to the
    bottom edge.
- **Lighting proposal for B** (`renders/04`, `renders/05`):
  - two cold blue strip rims behind;
  - one low warm key;
  - a thin top slit;
  - a polished dark floor for a reflection.

## Material proposal (both concepts)

Single preview stills in `renders/`, current against proposed. Only the material values change; the model is the
same and `arc.blend` is never saved.

| Part | Now | Proposed | Why |
| --- | --- | --- | --- |
| Shell | rough 0.50, coat 0.12 | rough 0.46, coat 0.28 at 0.32 | A thin satin lacquer draws the silhouette with a highlight line |
| Spine | rough 0.36 | rough 0.24, specular 0.6 | Reads as machined metal against polymer |
| Grips | rough 0.72 | + sheen 0.14 (cool tint) | Rubber reads as rubber under rim light, not a black hole |
| Face keys, bumpers | coat 0.30 | coat 0.60 at 0.12 | Glossy caps on a matte shell signal precision parts |
| Cross pad | rough 0.42 | rough 0.30 | Satin, not chrome |
| Stick tops | rough 0.80 | + sheen 0.12 | Shows the dimple texture |
| Status light | emission 5 | emission 9 | A hotter core that blooms slightly in B |

The full spin and journey sequences would need re-rendering to adopt any of this. That is the expensive step this
exploration is meant to settle first.
