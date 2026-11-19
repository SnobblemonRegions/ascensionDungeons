---
name: Dungeon Block Sets (The Specimen Chest)
description: A steel plan chest of seventeen drawers on near-black, black felt inside, brass label frames, typed label cards, crisp pixel specimens.
colors:
  ground: "#090b0c"
  chest: "#2c3b44"
  chest-hi: "#3b4d58"
  chest-lo: "#1c272d"
  chest-rail: "#4a5c66"
  edge: "#0f1619"
  felt: "#0c0e0f"
  felt-tray: "#171c1f"
  felt-line: "#252c30"
  brass: "#b99a4d"
  brass-hi: "#e2c675"
  brass-lo: "#6e5c2b"
  card: "#e4ebee"
  ink: "#182126"
  text: "#d9e2e6"
  muted: "#9db0ba"
  focus: "#f3d77f"
  brass-ink: "#1a1405"
typography:
  display:
    fontFamily: "'Big Shoulders Display', 'Arial Narrow', sans-serif"
    fontSize: "clamp(2.4rem, 5.2vw, 4.6rem)"
    fontWeight: 800
    lineHeight: 0.92
    letterSpacing: "0.015em"
  headline:
    fontFamily: "'Big Shoulders Display', 'Arial Narrow', sans-serif"
    fontSize: "clamp(1.9rem, 3.4vw, 2.6rem)"
    fontWeight: 800
    lineHeight: 0.95
    letterSpacing: "0.015em"
  title:
    fontFamily: "'Big Shoulders Display', 'Arial Narrow', sans-serif"
    fontSize: "1.45rem"
    fontWeight: 800
    lineHeight: 0.95
    letterSpacing: "0.015em"
  body:
    fontFamily: "'Atkinson Hyperlegible', system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "'Special Elite', 'Courier New', monospace"
    fontSize: "0.84rem"
    fontWeight: 400
    lineHeight: 1.25
    letterSpacing: "0.04em"
  control:
    fontFamily: "'Atkinson Hyperlegible', system-ui, sans-serif"
    fontSize: "0.86rem"
    fontWeight: 700
    lineHeight: 1.1
rounded:
  xs: "2px"
  sm: "4px"
  md: "6px"
  lg: "8px"
  chest: "12px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
  frame: "18px"
components:
  plate:
    backgroundColor: "#d6dee2"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "14px 22px 16px"
  drawer-front:
    backgroundColor: "{colors.chest-hi}"
    rounded: "{rounded.md}"
    padding: "10px 10px 12px"
  drawer-front-open:
    backgroundColor: "{colors.chest-lo}"
    textColor: "{colors.text}"
  label-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "7px 9px 9px"
  tray:
    backgroundColor: "{colors.felt-tray}"
    textColor: "{colors.muted}"
    rounded: "{rounded.md}"
    padding: "10px 10px 12px"
  switch-segment:
    backgroundColor: "#192024"
    textColor: "{colors.muted}"
    typography: "{typography.control}"
    padding: "9px 13px"
  switch-segment-selected:
    backgroundColor: "{colors.brass}"
    textColor: "{colors.brass-ink}"
  specimen-cell:
    backgroundColor: "#000000"
    rounded: "{rounded.xs}"
    size: "96px"
  tag-pilot:
    backgroundColor: "{colors.brass}"
    textColor: "{colors.brass-ink}"
    rounded: "{rounded.xs}"
    padding: "4px 7px"
  tag-first-pass:
    backgroundColor: "#cdd8dd"
    textColor: "#1d272c"
    rounded: "{rounded.xs}"
    padding: "4px 7px"
---

# Design System: Dungeon Block Sets (The Specimen Chest)

## Overview

**Creative North Star: "The Specimen Chest"**

A steel plan chest of seventeen drawers, one per dungeon type, each holding its blocks as catalogued specimens. The whole page is the chest: enamelled slate-steel drawer fronts on a near-black ground, black felt where the specimens lie, brass for every frame and pull, paper-pale typed cards for every label. It is a working catalogue, not a gallery: the owner scans fronts, pulls one open, reads three trays, and judges a block under a light level or as a tiled repeat. The world survives with all content removed: rivets in the frame corners, a stamped plate, drawer fronts with pulls.

Density is moderate and tactile. Surfaces are physical objects with bevels, inset felt and cast shadows; the only flat, true-to-pixel things are the textures themselves, which are always shown crisp at integer scales so a 16x16 block stays a 16x16 block. Brass is the single warm voice; everything else is cool steel, felt black and pale card stock.

**Key Characteristics:**
- Steel frame, felt interior, brass trim, paper cards: four materials, each with one job.
- Condensed industrial display for names, typewriter for labels, hyperlegible sans for reading and controls.
- Textures nearest-neighbour only, at integer multiples of 16px (96px cells, 144px loupe, 48px swatches, 32px on narrow screens).
- Depth is physical: bevel highlights, inset felt, cast shadows. No glow, no blur-glass.

## Colors

Cool slate-steel and felt black, lit by one brass accent and pale card stock for text surfaces.

### Primary
- **Drawer Brass** (#b99a4d): selected switch segment, the "Pilot" tag, label-card frame body, drawer pulls, selection highlight. Its highlight (#e2c675) and shadow (#6e5c2b) form the 3-stop brass gradient on card frames and pulls; the highlight alone marks the open drawer, the pressed specimen ring, and emphasised words in running text.

### Secondary
- **Enamel Slate** (#2c3b44): the chest body and drawer fronts, graded from #3b4d58 at the top lip to #1c272d at the base. The open drawer's side rails are #4a5c66; hairline edges are #0f1619.

### Neutral
- **Ground Black** (#090b0c): page ground, with a faint cool radial lift (#131b1e) top-left.
- **Felt Black** (#0c0e0f): trays' floor, the switch panel and footer; trays sit one step up at #171c1f with a #252c30 hairline.
- **Label Card** (#e4ebee) with **Ink** (#182126): typed cards and the title plate (plate face runs #d6dee2 to #aab8c0).
- **Frost Text** (#d9e2e6) and **Muted Steel** (#9db0ba): body text and secondary text on dark.
- **Focus Gold** (#f3d77f): the only focus ring colour, 3px.
- **Brass Ink** (#1a1405): text on any brass fill.

### Named Rules
**The One Brass Rule.** Brass marks what is selected, labelled or pullable, and nothing else. A second accent hue is not part of this world; type identity comes from shape language in the textures, never from UI colour.

**The Specimen Is The Only Colour Rule.** Saturated hues appear only inside texture previews. The chrome stays steel, felt, brass and card.

## Typography

**Display Font:** Big Shoulders Display 800 (with Arial Narrow, sans-serif), uppercase
**Body Font:** Atkinson Hyperlegible 400/700 (with system-ui, sans-serif)
**Label Font:** Special Elite 400 (with Courier New, monospace)

**Character:** A stamped, condensed industrial voice for names; a typewriter for anything that reads as a catalogue label; a clear sans for sentences and controls. Fonts are embedded as data URIs so the board is self-contained.

### Hierarchy
- **Display** (800, clamp 2.4rem to 4.6rem, 0.92, uppercase, 0.015em): the title on the stamped plate only.
- **Headline** (800, clamp 1.9rem to 2.6rem, 0.95, uppercase): the open drawer's name on its label card.
- **Title** (800, 1.45rem, 0.95, uppercase): type names on drawer-front cards; loupe name at 1.35rem.
- **Body** (400, 1rem, 1.5): page text; running notes 0.85 to 0.98rem, lines held to 34ch to 62ch.
- **Label** (Special Elite 400, 0.84 to 0.95rem, 0.04em on tray and switch headings): card sublines, tray headings, specimen captions, tags (0.8rem).
- **Control** (Atkinson 700, 0.86rem): switch segments.

### Named Rules
**The Typed Label Rule.** Anything that names, classifies or captions a specimen is set in the typewriter face; sentences are never.

**The Display Is For Names Rule.** The condensed face is uppercase and used only for the title and for type/block names.

## Layout

One centred chest, max 1480px, 18px frame padding, 18px gap between the top bar, body and footer. The top bar holds the plate at left and the switch panel pinned to the right, wrapping on narrow widths. From 1040px the body is two columns: the open drawer (340px to 31rem, sticky at 16px from the top, scrolling inside itself when taller than the viewport) beside an auto-fill grid of drawer fronts (min 200px, 16px gap). Below 1040px the drawer stacks above the fronts; at 560px and below fronts shrink to 172px minimum, swatches to 32px and the loupe stacks. The shared-vocabulary drawer spans three columns on wide screens and the full row below 1040px. Spacing steps in use: 3, 6 to 10, 12 to 14, 16, 18, 20px; no single base unit is enforced.

## Elevation & Depth

Hybrid and physical: every depth cue is a lit-from-above metal or felt cue. Raised pieces (chest, plate, fronts, cards) take a 1px white-at-8 to 10% top inset highlight, a hairline inner edge and a cast shadow below; recessed pieces (felt, trays, switch panel, open drawer fronts) take dark inset shadow at the top.

### Shadow Vocabulary
- **Chest** (`0 34px 70px rgba(0,0,0,.6), 0 6px 16px rgba(0,0,0,.4)`): the whole cabinet on the ground.
- **Front, rest / hover** (`0 10px 18px rgba(0,0,0,.4)` lifting to `0 16px 24px rgba(0,0,0,.45)` with translateY(-3px)): drawer fronts.
- **Card** (`0 4px 10px rgba(0,0,0,.4)`): label cards.
- **Felt inset** (`inset 0 10px 18px rgba(0,0,0,.65)`): the open drawer's felt floor; trays use `inset 0 2px 8px rgba(0,0,0,.7)`.
- **Specimen** (`0 0 0 2px #2b363c, 0 5px 10px rgba(0,0,0,.55)`): cells; hover ring turns brass, pressed ring is 3px brass-hi.

### Named Rules
**The Lit-From-Above Rule.** Highlights sit on top edges, shadows fall downward, recesses darken at their top. Never reverse it.

## Shapes

Small, machined corners: 12px on the chest, 8px on panels and the open drawer, 6px on fronts, plate, trays and switch groups, 4px on label cards and the loupe, 2 to 3px on specimen cells and tags. Specimens are always square. Brass frames are a 4px gradient border around a paper card. Pulls are 84x12px pills (7px radius). The chest has four rivet dots in its corners. Between fronts runs a 7px dark rail. The open drawer wears 6px lighter side rails. The pull-open reveal is a 0.55s clip-path and 10px drop (suppressed under reduced motion); front hover is a 0.35s ease-out lift.

## Components

### Title Plate
Pale stamped steel plate (#d6dee2 to #aab8c0), 6px corners, display type in Ink with a white 1px emboss text-shadow, a one-line Atkinson subtitle under it, capped at 44rem.

### Drawer Front
A full-width button: steel gradient face, a label card with name, dungeon, three 48px wall swatches and a status tag, and a brass pull beneath. Hover lifts 3px. The open front goes recessed (dark gradient, inset shadow, 2px brass inset ring), its pull sinks to #2a343a, and its tag reads "Open" in brass-hi.

### Label Card
Pale card, ink typewriter text, 4px gradient brass frame, optional dashed-top status line. The only place body-adjacent text sits on a light surface.

### Open Drawer
Face (steel with a label card and pull) over a felt floor holding: the 144px loupe (always full brightness) with name and role, a shape-language paragraph with brass-hi lead words, a tray "Going down: the wall in each band" (three walls), and a tray "The same in every band" (trim, floor, border, pillar, relief, light). Hover or click on any 96px specimen inspects it in the loupe.

### Switches
Two segmented groups (Light level 15 / 10 / 4; Repeat Single / 3x3) in a felt panel on the frame. Idle segments are dark with muted text, the selected segment is brass with brass-ink text, hover lifts to #222c31. Light level darkens uniformly by brightness 1 / .68 / .34 (emissive "light" blocks excepted) with a corner vignette at Dim; a note states this is approximate. 3x3 shrinks the texture to a third of the cell and tiles it.

### Tags
Typewriter 0.8rem chips on a front: "Pilot" in brass, "First pass" and "Shared" in pale steel (#cdd8dd), "Open" in brass-hi. Provenance, not decoration.

### Specimen Cell
96px black square (6x), pixelated, 2px steel ring, with a typed caption and a small sans sub-caption below. Focus ring is Focus Gold 3px.

## Do's and Don'ts

### Do:
- **Do** render every texture with `image-rendering: pixelated` at an integer multiple of 16px (96, 144, 48, 32).
- **Do** keep brass for selection, labelling and pulls only, and put Brass Ink on brass fills.
- **Do** put names in Big Shoulders uppercase and captions and classifications in Special Elite.
- **Do** keep raised parts lit from above and recessed parts inset-dark, and keep felt darker than steel.
- **Do** mark provenance (Pilot, First pass, Shared) on every type, and keep the light-switch approximation note.
- **Do** honour reduced motion and keep the 3px Focus Gold ring on every control.

### Don't:
- **Don't** smooth, blur or fractionally scale a texture preview.
- **Don't** colour the chrome by dungeon type; types differ by shape, not by UI hue.
- **Don't** tabulate the types into a flat texture gallery or tab bar; the unit is a drawer.
- **Don't** set sentences in the typewriter face or the display face.
- **Don't** add a second accent colour, gradient text, or glassy blur panels.

## Known drift (recorded, not canonised)
Shipped with owner consent: the open drawer is a sticky side panel rather than a drawer opening in place; Dark's wall reads weakly at swatch size; Normal and Grass read similarly; the tallest drawer scrolls inside itself at 900px window height. These are build defects, not rules for future surfaces. The title-plate text-shadow emboss and Muted Steel at 0.8rem sizes are one-off treatments, not system tokens.
