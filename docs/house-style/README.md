# Portal house style

The portal pages use the house kit (version 2.0.0, MIT, `packages/comatrix_portal/static/house-kit/`, licence beside it).
Only its page files are copied: tokens, fonts, components, premium pieces and the drawkit library. The kit's guards
and word lists are not copied; run the guards from a checkout of the kit.

## How it fits together

- `static/editorial.css` keeps the old `--sd-*` names, but each one is now a kit token, so light and dark come from the kit.
- `scripts/build_portal_figures.py` draws every figure on the three key pages and writes it between
  `<!--hk:fig NAME N-->` markers. Charts are drawn from the same model functions the API serves.
  Run it after changing a figure; `--check` (also a test) fails if a page is out of date.
- The server serves `/static/house-kit/` for `.css`, `.js` and `.woff2` files only.

## Evidence labels (proposed, not yet approved by the owner)

| Label | Means |
|---|---|
| Simulated | Worked out by this repository's computer simulation. Matches the code's own airlock label. |
| Illustrative | A drawing or teaching example that explains a mechanism; not a result. |
| Assumed | A figure taken as given, with no source in this repository. |
| Not known | No source; the gap is shown as a gap. |

Nothing on a page is labelled Measured.

## Three directions per key page, and the pick

**Overview (`/landing`).**
A: a long article with the drawing in the middle. B: a board with the system drawing first, a count row and a
"how sure" side panel. C: a numbers-first dashboard.
Picked B. It puts the mechanism and the evidence state in the first screen. C would lead with numbers before the reader knows what they measure.

**Interactive Lab (`/`).**
A: rebuild the four steps as kit boards. B: keep the interactive canvases and steps, move the frame, colours and type onto the kit, and replace the evidence list with a drawn ladder.
C: a single long page with no steps.
Picked B. The canvases and their tests are the page's core, and B changes the look without touching behaviour.

**Whitepaper (`/whitepaper`).**
A: a two-column paper with a contents rail and figures in line. B: a single centred column with margin notes.
C: a slide-like paper.
Picked A. Readers jump between sections, and the rail keeps that one tap away on desktop.

## Before and after

`lab-before-after.jpg`, `overview-before-after.jpg`, `whitepaper-before-after.jpg`: 1440 and 390 px, light and dark.
