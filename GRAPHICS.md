# GRAPHICS.md — how the universes look, and how they don't

The renderer is `web/index.html` (byte-identical to `docs/index.html`, which is
what GitHub Pages serves). This file is the working documentation of it: what
the drawing is made of, what it does well, what it still does badly, and what
changed and when.

**Update this file in the same commit as any change to the drawing.** A
renderer change without a line here is a renderer change nobody can review.

---

## 1. The house rules (owner's brief of 2026-10-28, superseding the 8-bit lock)

**Decision, 2026-10-28.** The owner retired the pixel-world lock: "it no
longer has to look like an 8-bit game". Resolution goes up everywhere so the
owner can walk through the worlds himself. What replaces it:

- **The worlds are painted at the screen's own resolution** (devicePixelRatio
  aware), naturalistic but restrained — a lit terrarium, not a game. No
  `image-rendering: pixelated`, no tile blow-up. Coasts, shallows and wood
  edges are smooth contours over the model's grid (marching squares on a
  smoothed field per material); canopies, huts, lodgings and bars are drawn
  as forms with a lit and a shaded side under one light from the top left.
  The ground for the current view is cached on an offscreen canvas per
  quarter-octave zoom step, so a 2016 MacBook repaints it only when the
  camera crosses a step or leaves the cached margin.
- **People keep the rig** (§2 "The anatomy rig"): realistic proportion
  checked against the canon, the body as the record, never stick figures or
  blobs; children never get genital detail at any zoom.
- **One palette: TERRARIUM.** Named for what the screen is — two lit worlds
  seen from a dark room. A warm near-black console (`--surface #14130f`,
  `--surface-2 #1c1a15`), paper ink (`--ink #ede6d6`), a muted and a dim
  grey-brown for secondary text, one accent — lamplight amber
  (`--accent #e4b456`) — meaning "live / chosen", and one quiet hue per
  world: sea-glass `--eden #8ec5d6`, moss `--lagoon #a6c98a`, plus
  `--warn #ec8f74` for a reading outside its band. The world tokens
  (`--w-deep`, `--w-shallow`, `--w-sand`, `--w-grass`, `--w-floor`,
  `--w-can`, `--w-night`, `--w-fire`, …) are muted earths so the people
  are the warmest, brightest thing on screen. The canvas reads its colours
  from these tokens (`PALETTE_TOKENS`), so there is one palette, not two.
  It is our own combination, not a borrowed named scheme.

  | Text token on | `--surface` | `--surface-2` |
  |---|---|---|
  | `--ink` | 14.95 | 13.98 |
  | `--muted` | 6.73 | 6.29 |
  | `--dim` | 4.93 | 4.61 |
  | `--accent` | 9.70 | 9.07 |
  | `--eden` | 9.83 | 9.20 |
  | `--lagoon` | 10.04 | 9.39 |
  | `--warn` | 7.74 | 7.24 |

  All clear WCAG AA (4.5:1); `tests/test_style.py` recomputes this table.
- **Type:** Jost for the console (a Futura-like geometric face; system
  fallbacks Futura / Avenir Next), Source Serif 4 for reading (the book,
  the research claims; fallbacks Iowan Old Style / Palatino / Georgia). Two
  families, no Inter / Poppins / Roboto, no emoji icons, no glassmorphism,
  no gradients as decoration (the fire's and EDEN's lamplight are light,
  not ornament).
- **One screen, no scroll.** At 1440×900, 1024×768 and 390×844 the page is
  exactly the viewport (`html, body { height:100dvh; overflow:hidden }`) —
  and that is not a licence to clip: everything long (the record, the
  research, help, the book) is read in **pages** with ‹ Prev / Next ›, ←/→ in
  a dialog, a swipe on a phone, and a page indicator. No scrollbars, no
  nested scroll areas. `paginate()` lays content out once, invisibly, and
  packs it into pages of the box's height, splitting a paragraph taller than
  a page at its sentences.
- **Reading order of the first screen**, checked in the screenshots:
  (1) the two worlds — side by side, stacked under ~700 px — largest and
  first; (2) the instrument strip directly under them; (3) the record;
  (4) the chrome (one masthead line, the world headings, the dialogs' buttons).
- Two universes, always visible together. The comparison *is* the product.
- The camera is a documentary eye: it finds something worth watching, closes
  in on it, then pulls back. The viewer may take it, or WALK in at a
  person's height.

---

## 2. How the picture is made

The model's grid supplies locations; drawing happens at the canvas's device
resolution. No low-resolution world canvas is enlarged. The camera's `h` is
half the visible height in world tiles; its aspect determines the width.

| Layer | What it is | Update |
|---|---|---|
| Ground | Smooth coast/wood contours and structures, painted from the model's terrain | Cached by view margin, zoom step and world geometry |
| Live ground | Water movement | Every visible frame |
| Sites and encounters | Food places, recorded wildlife encounters, actual animals and boats | From each snapshot, animated between observations |
| People | Rigged bodies from the sprite cache, ordered by drawn depth | Every visible frame |
| Light | Day-part/season grade, then firelight and EDEN's actual windows/pool | After people, so the same light reaches bodies and ground |
| Overlay | Occupancy outlines, contained captions, selection marks | At device resolution |
| Reading surfaces | World headings, instrument strip, selected-person card, paged record and dialogs | When their data or available geometry changes |

### Audit corrections — 29 October 2026

- The combined-pair sprite uses both complete body records and each person's
  variation in its key. Batching requires reciprocal, known-adult partners
  who are stationary and within one and a half tiles. Others retain their
  individual activity drawing. The reflected sprite shares the unreflected
  image's baseline. The pair remains two bodies drawn from the existing rig.
- The documentary drawing no longer invents a midwife or moves a nearby woman
  into a birth. Recent encounters may turn an already armed participant toward
  the event; they never replace a sleeper's or bystander's recorded activity.
- Iteration changes clear actor interpolation, selection, diaries and camera
  targets. Injuries, ageing and body changes refresh locomotion. An identical
  mirror terrain payload retains its heat/ground cache; content comparison
  happens once per incoming terrain object, never every animation frame.
- EDEN's window light uses the same pen offset and window coordinates as the
  day painter, and its outdoor pool light uses the actual pool location. The
  grade is applied first; lamplight follows, using TERRARIUM tokens.
- Personal records use measured pages when their facts or diary would cover
  the person. Name and activity remain visible; short cards fit their content.
  Arrow keys and Prev/Next expose every fact without an internal scroll.
- Follow framing reserves the selected card's measured height and keeps the
  hearth scale after resizing. Phone MORE uses up to 30% of the viewport so
  a portrait and its card can remain visible together. At map edges only the
  portion covered by the card can extend beyond the world.
- On phones, one expanded main-page region is read at a time: a world's
  details, instruments, or the longer record. Opening another closes the
  previous expansion. Both live scenes remain visible; every control remains
  available. Stacked headings keep their own content height instead of
  inheriting the taller heading's empty space.
- The book, source notes and record split nested blocks at real DOM boundaries
  without losing text or images. Archive and Origin image bases stay separate;
  a failed obsolete book request cannot overwrite another open document.
  Help and failure sheets fit their content on phones; Book and Research keep
  their full reading area. Help is remeasured from its full source on resize.
- Snapshot text is escaped at the HUD, card, record and instrument boundaries.
  Failure recovery returns focus to the visible reader.

### The sprite cache

`figureSprite(actor, act, bucket, moving, s, dress)` returns a canvas keyed by
everything the drawing reads: activity, body parameters, sex, dress, the
withdrawn kind, the animation bucket, whether the actor is walking, which way
they face, a variation index (only when zoomed in far enough for it to show),
and the zoom bucket. A cached figure is therefore never someone else's body.

The cache is capped (420 sprites at close zoom, 1400 far away) and cleared when
it overflows. Clear it too eagerly and the frame cost doubles; never clear it
and a long run leaks.

### The instrument strip

One strip under the two worlds, eight cells across (four at ≤1100 px; a 2×4
grid behind a one-line bar under 700 px). Each cell is a label, then EDEN's
current value and yearly record, then LAGOON's, on **one** scale, with a
dotted reference tick where the literature gives one:

| Gauge | Reads | Tick (source) | Coloured when |
|---|---|---|---|
| Population | log pop vs time in founding doublings; Universe 25 laid under it with its phases A–D | Calhoun 1973 curve | never |
| Births−deaths /100 adults | per year | 0 | below 0 |
| Yearlings / prior births | current ages 1–2 divided by last annual births, capped at 100% | none: different cohorts, not infant survival | never |
| Breeders · withdrawn | count · % of adults | none: the extinction clock | under 10 |
| Claimants / place | per nest box or hearth | 1.0 | above 1 |
| Sink | % at the busiest food point | 25% (even), 60% (Calhoun 1962) | 60% or more |
| Food in store | days; EDEN ∞ by premise | none | under 30 days |
| Violent deaths /100k | per year, log | 1 and 524 (Pinker 2011) | above 524 |

The population x-axis is *time divided by the founders' doubling time*
(Calhoun's mice: 55 days; ours: the census year the founders first doubled),
so a mouse curve and a human curve can share one axis. Values come from
`u.gauges` (live) and `u.census` (yearly, fields from
`snap.calhoun.census_fields`; old 4-field rows read as null). Clicking a cell
opens a one-line note with the sources, ending "Model readings, not findings
about people." Ink on the house palette; colour only for a reading outside
its band; no gradients.

### The camera ladder

Three rungs, named by how tall an adult stands on screen: **island** (6 CSS
px), **camp** (18) and **hearth** (48). `rungH(key, r)` turns a rung into the
camera's half-height for the panel's real size. The establishing shot is the
camp rung on the largest camp (`largestCamp`: the densest 3×3 block of 6-tile
cells), not the bounding box of everyone — that box put the sea between two
camps in the middle of the picture. Close shots and a clicked person go to the
hearth rung; when nothing remarkable is happening the close shot is where
most people are, not one person picked by the clock. EDEN's automatic eye is
kept inside the pen (the beach and lawn outside it are dressing). The first
shot, and any shot more than three view-heights from the last, is a cut
rather than a glide. Keys 1/2/3 jump to a rung; the wheel still zooms freely.

### The pose solver

`solvePose(act, phase, moving, view)` is the single source of truth for a
figure's joints. It returns joint offsets in a 32-unit figure space — the
shoulder line, the hip line, knees, ankles, elbows, wrists, the head tilt, and
flags for the tool, the basket, the carried load and whether the pose is
sitting or lying.

### The anatomy rig

`drawSketch` no longer draws the solver's joints directly. `buildRig` maps
them onto a skeleton with this body's own proportions — pelvis, spine, chest,
neck, head, clavicles, shoulders/elbows/wrists, hips/knees/ankles, each with
one parent (`RIG_PARENT`) — and `ik2` solves each arm and leg as two bones of
fixed length: the solver says where a hand or foot goes, the skeleton decides
how the limb gets there, and a planted foot stays planted.

Proportion by age (`AGE_BAND`, `HEADS`, `STATURE`, `LEG_FRAC`, `ARM_FRAC`),
from the anthropometric canon: 4 heads at birth, ~5 at two or three, ~6 at
six, ~7 at twelve, 7.5–8 adult; the hip joint climbs from 38% of stature to
just over half. Shoulders and hips are equal in both sexes until puberty;
then a man's shoulders are ~1.25× his hips and a woman's hips about her
shoulders' width; a woman stands ~7% shorter. Arm and leg thickness is a
fraction of stature and is a little lighter in women.

The standing adult is checked against the Loomis canon, computed from the
renderer's own tables in `tests/test_style.py`: crotch at half height, knee a
quarter of the way up, elbow at the waist, wrist at the crotch. **Standing is
a stance, not a crouch** (`P.rest`): the leg is exactly hip-to-ankle long so
a standing leg is straight, the pelvis is level but for a small contrapposto
(the hip rides up over the weight leg, the shoulders tilt the other way), the
spine upright with a slight S, the arms hanging beside the trunk — clear of
the hip by the carrying angle — with a soft elbow. Walking bends only the
swing knee; when a planted foot would be out of reach the pelvis comes down
instead of the foot leaving the ground.

The skin is painted around the bones under one light from the top left, in
two tones of the person's own skin. Each limb is two capsules joined at the
joint, swelling over the muscle belly and narrowing at the knee, elbow,
wrist and ankle; `paintForm` fills it in shadow and lays the lit body over
it toward the light. The trunk is **two masses**: a ribcage (an egg, widest
at the chest, under a level shoulder line at the clavicles) and a pelvis (a
wedge from the iliac crest to the crotch), each lit separately so the waist
between them stays in half-shadow; a woman's breast is part of the ribcage's
silhouette, not a shape stuck on. Interior lines are gone except where one
form overlaps another and where the body is the record (famine ribs, the
fold of a fat belly). Hands are small mittens along the forearm; a foot is
a wedge about a head long pointing the way the person faces. The head keeps
its skull and jaw, with its far side in shadow; the hair is a silhouette
that stops at a hairline (long hair falls behind the shoulders), never a
disc.

**Small figures are drawn for their size.** From ~10 to ~26 px tall
(`drawFar`) a figure is silhouette first: a head, shoulders wider than the
waist, arms set apart from the trunk, two legs with daylight between them,
a lit and a shaded side, a thin ink edge so pale skin reads on sand, and the
garment's colour at the hips. Under ~10 px (`drawTiny`) it is an upright
two-tone mark on whole pixels.

**Garments** follow the existing modesty share (`dressOf`): resort wear in
EDEN (trunks or a brief and top), a hide wrap with a belt in LAGOON, fur over
the trunk in a hard winter — over the body, following its masses, with a
shaded side. Children under twelve wear nothing and never get genital
detail.

### The camera

`pickShot` scores what is happening — a hunting party, a fishing party, a
foraging party, the crowd at a hopper, the beautiful ones apart — and moves
the camera to the best of it, then pulls back to the whole world. The viewer
can take the camera at any time: drag to pan, wheel to zoom, click a person to
follow, WASD to walk in at eye height.

---

## 3. The walk cycle

A walk is not a sine wave. The pose solver builds it from two phases:

- **Stance** (62% of the cycle): the foot is on the ground and the body passes
  over it. The knee is nearly straight and slightly ahead.
- **Swing**: the foot travels forward and lifts on an arc, the knee bends
  forward and then extends to plant.

The body rises over each planted leg and drops as the next one lands (two
bobs per cycle). The hips travel toward the leg that is carrying the weight;
the shoulders travel the other way, because the spine counter-rotates. The
arms swing against the leg on the same side.

This is the same set of ideas that motion-capture training sets encode — a
*contact* phase with a planted foot, a *swing* phase with a bent knee, and
weight transfer between the two — applied by hand to a 32-unit figure.

---

## 4. The figure

The drawing is ink over a flat wash of skin, the way a figure study is drawn.

- **Trunk.** Neck root at the top, trapezius sloping out to the shoulders,
  ribcage narrowing to the waist, iliac crest flaring to the pelvis, the
  crotch closing the shape. One soft pass down the far side gives it volume,
  because the light comes from the north-west.
- **Limbs.** Rooted *inside* the silhouette (the shoulder joint under the
  deltoid, the hip joint inside the pelvis) so the joints read as joints.
  Each limb is one tapering contour with the muscle bowed on the outer side,
  a joint cap, and a loose second pass over the main line.
- **Head.** A skull and a jaw, not an egg. Hair as strokes; the back of the
  head is a filled shape; the face is only drawn when the figure is close
  enough for a face to be legible. Below the `s>=3.5` detail rung the eye
  is a bold dark almond — drawn to stay ink at ~1 px, where the old pale
  sclera read as a smear — and above it the layered eye (sclera, iris,
  pupil, catch-light). Fingers arrive at `s>=3.0` and the toe hint at
  `s>=3.2` (2026-11-18).
- **Hands and feet.** A hand is a palm with a thumb and finger strokes; a foot
  is a wedge with a heel and a toe that meets the ground.
- **The body is the record.** Width follows BMI, muscle follows strength
  (strong 7–9: bulging limbs, squared deltoids, pectorals; weak 0–2: thinner
  limbs and a stoop), famine (BMI < 15) takes the limbs to the bone so the
  joints stand out and the ribs and hollow cheeks show, the hunger flag
  stoops and hollows the face, a belly shows obesity or pregnancy, a bandage
  marks an injury and a limp changes the leg. Every one of these is in the
  sprite key.
- **Several people on one tile** are fanned out inside it on a sunflower
  spiral (display only) and drawn back to front, instead of reading as one
  figure.

### The pair

The current pair is one non-graphic composition of two bodies from the rig.
Each body retains its own age, build, condition and variation. Two unrelated
people sharing a tile are never treated as partners. Children and unknown ages
cannot enter the combined-pair path; individual adult detail has the separate
known-age-of-at-least-18 gate. The earlier removed draft is historical.

---

## 5. What happened on 28 October 2026, and the guard that came of it

Six commits came back from the other machine trying to "upgrade" the
graphics. They were re-palettied to a Ghibli watercolour, given large round
chibi heads, given anime faces, smoothed off the pixel grid, and the couple
was quietly deleted. The result was worse than what it replaced: the hair
was drawn as overlapping filled circles, so every figure had a black blob
where its head should be; the bodies were six heads tall instead of seven
and a half; and the sex the owner had asked for by name was gone.

**Why it went wrong.** The brief was written in prose — "chunky pixels",
"flat 16-colour palettes", "an adult is about 7.5 heads" — and prose is easy
to agree with and easy to ignore. Each commit was a *stylistic substitution*
rather than a fix for a defect: the defects were that crowds interpenetrate,
that the night is an overlay, and that firelight does not reach the people
standing in it. None of those were addressed.

**The guard.** `tests/test_style.py` now pins the measurable parts of the
brief, so the next attempt fails the suite instead of the eye:

- the palette, exactly as shipped, and every colour flat;
- `imageSmoothingEnabled` never true — the figures are pixels;
- the figure sprite is a 60×60 box, so a "higher resolution" re-skin has to
  be argued for in the test file;
- an adult is between 7.0 and 8.5 heads tall, computed from the renderer's
  own tables;
- the head has a jaw, and is not an ellipse again;
- the couple is drawn as one picture, and the walk has a planted foot.

Checked against the six commits that came back, that guard fails **six of
its nine tests**. That is the point: the failure now costs a minute, not a
whole session of looking at the wrong thing.

**What was kept** from that pass: the collarbones, which are real anatomy
and made the shoulder line read. Nothing else.

## 6. What does not work (yet)

This is the honest list. Each line is a defect, not a design.

1. *(fixed 2026-11-18, second half)* The same-tile
   spiral already existed, but its spread was capped at a 0.46-tile radius
   and every figure stayed life-size regardless of how many shared the tile
   — fine for a hopper queue of five, not for the sixty or more that pile
   into one in EDEN's death phase. The radius is now uncapped
   (`0.17·√n`, so a packed tile of 40 spreads past a full tile into its
   neighbours' space) and each figure in a crowd of more than ~9 shrinks
   toward a 0.4× floor as a function of `n`. The decision this makes is
   "nobody is hidden; a packed crowd reads as smaller, denser bodies, the
   way a real packed room does" — not true occlusion. The remaining
   clause — people who are NOT on the same tile whose grown or shrunk
   sprites still overlap — is fixed too (2026-11-18): a display-only
   deterministic relaxation (`separateOverlapping()`) runs between the fan
   and the y-sort. Still, uncoupled, upright people only (`A_SLEEP`,
   `A_MATE` and infants excluded — the mats carry them); torso half-width
   `0.13·STATURE·FAT_W·crowdScale`, height `1.68·STATURE·crowdScale`;
   one-tile grid buckets; up to three sweeps, re-bucketing between sweeps;
   symmetric x-push `min(0.75, (w₁+w₂)−|dx|)/2 + 0.015)` per side, dead
   stacks resolved by id parity; mutates only `nudge`. On the frozen
   Y617 record the 20 genuine cross-tile overlapping pairs (dx ≈ 0–0.3,
   dy ≈ 0.1–1.1 — the hopper crowd at (50,23)/(49,23)/(50,24) and the
   cluster at (24,48)/(24,49)) all clear to **zero residual in three
   sweeps**, at a cost of ≈ +0.8–1.0 ms per EDEN frame at 123 people.
   The caveat that survives both halves, and is unchanged by either:
   **the live death phase itself is unaudited** — the frozen record is
   the only extremity of density on disk, and 20 → 0 is one record's
   number. Depth ordering against the world's own geometry is fixed
   (items 6, 6a, 6b). Evidence: `docs/audits/2026-11-18-density/`.
2. **A crowded establishing shot cannot supply portraits.** It frames the
   largest camp; documentary close shots and manual zoom provide individual
   detail — the close-shot legibility clause was witnessed 2026-11-18 on
   the frozen Y617 record (hearth rung at th=1.15; click-select → follow +
   card with name/activity/vitals; zero pageerrors); evidence and honest
   negatives in `docs/audits/2026-11-18-close-shot/`. Very crowded
   populations still
   require further visual review on the instrument (the live run sits at
   POP 207; no death-phase heap exists on disk and none was fabricated).
3. *(fixed 2026-11-17: the dome's painted horizon band becomes a star field
   and a small moon at dusk and night — deterministic `hash2` positions, a
   few stars breathing on the tick — and the resort's lodgings are drawn as
   volumes under the same top-left light as everything else: CABANA roof
   plane, shaded front face, lit west edge, contact shadow. The night
   windows moved to the day painter's own face coordinates. Evidence:
   `docs/audits/2026-11-17-realism/`. The ground underneath the grade is
   still the day artwork by design — the grade is light, not a second
   world.)*
4. **The island rung is a map.** At 6 px a person is a body's mass; it is
   only reached on request (key 1, wheel). The auto camera uses camp and
   hearth.
5. *(fixed 2026-10-28: the grade is painted after the people and the fire
   after the grade, so firelight now reaches the figures in its circle.)*
6. *(fixed 2026-11-17: huts and EDEN lodgings; the rest of the list is
   6a/6b)* Huts and cabanas were in the baked
   layer, so a person always drew over them, even when standing behind.
   They are now painted per-frame in the people's own back-to-front order
   (huts and lodgings merged into the people's y-sort in `render()`), so a
   person behind a roofline is lost to it and a person in front still
   stands over it.
6a. *(fixed 2026-11-17: buffet bars, camp assets, hearth ring; the camp's
   perimeter wall ring stays baked)* The EDEN buffet bars, the LAGOON camp
   assets (granary, pen, records bench) and the hearth stone ring left the
   baked layer and are painted per-frame in the same merge (keys `Y+2`,
   `s.y+1.85`, `s.y+4.0`, `s.y-1.3`, `s.y+2.41` beside the person key
   `a.y+a.nudgeY`), so a person behind a counter or a half-built store is
   lost to it. The wall ring stays baked on purpose: its north and south
   faces want opposite sort orders, so no single key is right, and a
   person behind it still reads over it.
6b. *(fixed 2026-11-17/18; scrubs, palms, mangroves and the camp's
   perimeter wall stay baked)* Tree crowns left the baked layer and are
   painted per-frame in the same merge (key `tyd+0.35+tr*0.75`, the
   shadow's south edge, beside the person key `a.y+a.nudgeY`), so a person
   behind a crown is lost to it and a person in front still stands over it.
   Measured before lifting: the bake is a cached offscreen canvas, but only
   36 crowns are visible at the camp rung (≈0.3 ms a frame); the whole-map
   upper bound (613 crowns, 12.4 ms) is unreachable at any named rung. The
   frozen record held no clean natural witness (its still people cluster
   on one hut-crowded tile); the witness is a controlled A/B in a scratch
   copy and is recorded in `docs/audits/2026-11-17-trees/`.
7. *(fixed 2026-10-28: children have their own proportions by age band.)*
   The current pair uses two calls to the same rigged body painter.
8. *(fixed 2026-11-02: a standing activity's animation budget doubled from
   12 to 24 buckets (`GESTURE_BUCKETS`), halving the angular jump between
   frames of a hoe swing, a cast, a talking gesture — the same reasoning
   `WALK_BUCKETS=48` already used for walking. Still not continuous: a
   gesture is a cycle of discrete poses either way, just a finer one.)*

---

## 7. The sleeper

A person asleep is the hardest figure to draw and the easiest to get wrong.
A body curled into a ball reads as a bundle, not as a person, and a crowd of
them reads as a litter on the grass — which is exactly what it looked like
on the night of the 29th of October, when the owner said that everyone
looked fetal.

What makes a sleeper read as asleep, seen from above:

- **the legs are long and straight.** A sleeper's legs are stretched out
  along the ground, not folded. The rig used to carry the standing pose
  through the rotation, which left the limbs bunched.
- **one arm is folded under the head.** That single bend is what says
  "asleep" rather than "collapsed".
- **there is a bedroll under them**, with a woven edge, and a pillow at the
  head end.
- **there is a blanket over the legs and hips**, in a colour of its own,
  with a fold across it. From above, the blanket is the first thing you
  see, and it is what separates a sleeping person from a shape on the
  grass.

Bedrolls follow stature once. Infants have a smaller mat without a pillow;
older children and adults in furnished EDEN have a pillow. LAGOON begins
with bare-ground sleeping; hide/fur bedding is drawn only when its existing
clothing/cultural state supplies it, without a resort pillow. The cover reaches toward the ankles
and is drawn at both near and far detail levels.

**Audited 2026-11-05: a sleeper at the furthest LOD was a flat blob, not a
mark.** `drawSketch` picked a detail tier from `32*k` alone, except that a
lying figure (asleep, mating, or an infant) was excluded from the sub-10px
`drawTiny` branch and always fell through to `drawFar` instead — a tier built
for the 10-26px band, whose per-limb minimum-pixel floors (`Math.max(D.shW,
2.2*px)` and the like) are sized for that band's `px`. Below 10px, `px=1/k`
grows past those floors' working range and every limb collapses toward the
same oversized minimum, erasing the taper that makes a trunk read as a trunk
— worst for a sleeper, since night is half of every day and a sleeping camp
is mostly what's on screen at a wide establishing shot. `drawTiny` draws from
the same local joint positions with no assumption about the canvas's own
rotation, so it holds up lying down exactly as well as standing: a lying
figure now takes the same `32*k<10` branch a standing one does, with
`drawSleepCover` still painted over it. Pinned by
`test_a_lying_figure_gets_the_tiny_mark_below_10px_too` in `tests/test_style.py`.

## 8. Changelog

Every change to the drawing gets a line here, newest first.

- **2026-11-18 — the far-tier eye (and quieter fingers/toes).** Owner
  direction: more precise anatomy. The honest part that moved: below the
  `s>=3.5` detail rung the eye was a pale sclera with a sub-pixel pupil —
  legible as nothing at the hearth rung (`s≈2.6`, the eye is ~1.1 px). It
  is now a bold dark almond; the layered tier (sclera/iris/pupil/
  catch-light), the closed-lash branch, all gates that decide *whether* a
  face exists, and every anatomy pin are untouched. Fingers draw from
  `s>=3.0` (was 4), the toe separation hint from `s>=3.2` (was 4). Zero
  DOM delta — canvas paint only, so the MSH chrome cost is unchanged (no
  chrome before/after measured or claimed); engine untouched at
  `2026.11.12.6`; no trajectory moved. Pixel evidence (synthetic fixtures,
  8× head crops, 1,920/2,880,000 channel diffs, max 86), the gate run
  (135 tests OK after the mirror re-sync), the three-viewport MSH checks
  (12/12, 11/11, 11/11, zero errors) and the honest limits (at s=2.6 the
  fix makes one pixel ink, not a face) are in
  `docs/audits/2026-11-18-anatomy/`.
- **2026-11-18 — VR frame-time honesty, opt-in.** `vr.html` gains
  `?perf=1`: a rolling median of up to 60 frame deltas plus the last
  frame's draw calls and triangles (`renderer.info.render`) on a fixed
  mono badge, `pointer-events:none`; off by default, and when off not
  one element is created and the frame loop pays a single boolean.
  Headless Chromium (SwiftShader) capture verifies the badge, the
  zero-DOM default and zero pageerrors; it establishes the TABLE
  view's scene counts (138 draws, ~1.6M tris) and **not** a hardware
  frame time — the Quest remains the honest unknown until someone
  wears it, and this change is the instrument, not the measurement.
  Viewer-only; mirror identical; deploy vr.html synced; no trajectory
  moved; engine untouched at `2026.11.12.6`. Evidence and limits in
  `docs/audits/2026-11-18-vr-perf/`.
- **2026-11-18 — the crowd cache stops wiping itself.** §6 item 1's
  extremity question — what a 1,000-body heap would do — measured on a
  synthetic graft (300/600/1,200 labeled-synthetic bodies on the frozen
  Y617 record, scratch only). Painting dominated everything: at 423
  bodies, geometry costs 5.7 ms, the cross-tile pass is ~free, and the
  same-tile fan *helps* (528 ms without it). The real defect was the
  sprite cache: `figureSprite` keyed variation on the **nominal** scale
  `s`, never on the drawn size `s·crowdScale`, so a 0.4× crowd member
  carried a ~20k-key space against a 420/1400-cap wipe-everything valve
  and the cache emptied and rebuilt every frame; and `fit()` — on every
  HUD reflow via ResizeObserver — wiped the whole cache unconditionally.
  Fix: keys read the drawn size (`ds≥3`→20 variants, `ds≥2`→4,
  `ds≥1.5`→2, else 0; walk bucket quantizes below 2.5); caps 420/1400 →
  2048/4096 as a labeled safety valve; `fit()` wipes only when a canvas
  size actually changed (`spriteBakeKey`). Measured single renders
  (min/median): 223 bodies 27.7/93.6 → 2.9/3.5 ms; 723: 1053/1132 →
  267/281 ms; 1323: 2082/2137 → 406/470 ms; the 123 baseline is
  unchanged at 1.2/1.4 ms. 423 remains bimodal (87.5/174.9) — since
  explained as compositor flush attribution on the software-rastered
  canvas (period 5 in call space; identical draw lists; vanishes
  off-DOM), not a code path; see the audit addendum. No visual change by
  construction (keys, not paint); chrome untouched (zero DOM delta); LAGOON
  untouched; engine untouched at `2026.11.12.6`. The live death phase
  remains unaudited — stated plainly, again. Evidence and honest
  negatives in `docs/audits/2026-11-18-crowd-cache/`.
- **2026-11-18 — crowds stop standing inside each other.** §6 item 1,
  fixed (second half); a changelog line above stands and its "sprites
  still overlap" clause is superseded by this fix. A display-only
  deterministic relaxation (`separateOverlapping()` in `render()`) runs
  between the same-tile fan and the y-sort: still, uncoupled, upright
  people — `A_SLEEP`, `A_MATE` and infants excluded, their mats carry
  them — are bucketed into one-tile cells and overlapping pairs are
  pushed apart symmetrically in x, `min(0.75, (w₁+w₂)−|dx|)/2 + 0.015)`
  per side, up to three sweeps with the cells re-bucketed between sweeps;
  dead stacks resolve by id parity; the pass mutates only `nudge` and
  never the record. On the frozen Y617 record (EDEN, POP 123) the
  before/after witness is two frame pairs — the hopper crowd at
  (50,23)/(49,23)/(50,24) and the cluster at (24,48)/(24,49) — where
  **20 genuine cross-tile pairs clear to 0 residual in three sweeps**;
  at the pixel level an interpenetrating mass now reads as five distinct
  people, and the prone infant in the corner is untouched. Cost, measured
  single-render (90 samples, min/median) because poll traffic pollutes
  batch totals: ≈ +0.8–1.0 ms per EDEN frame, +0.1–0.2 ms on LAGOON at
  17 people; an A/B build with the pass removed renders at the previous
  build's speed, so the delta is the pass, and it scales with local
  overlapping pairs, not with population. Viewer-only; no trajectory
  moved; engine untouched at `2026.11.12.6`. The live death phase remains
  unaudited — said plainly; the witness is the frozen record, and 20 → 0
  is one record's number. Evidence and honest negatives live in
  `docs/audits/2026-11-18-density/`.
- **2026-11-18 — the woods hide whoever stands behind them.** §6 item 6b,
  fixed. LAGOON's tree crowns left the baked ground layer and are painted
  per-frame in the people's own back-to-front order, the same merge as
  items 6 and 6a (key `tyd+0.35+tr*0.75`, the shadow's south edge; person
  `a.y+a.nudgeY`); the standalone `drawTree` painter makes the same three
  strokes the bake used to batch (shadow, shade crown, lit side) at the same
  detail thresholds, and the collection reuses the bake's own predicate and
  positions, culled to the viewport. Scrubs, palms and mangroves stay baked
  (they are low), the camp's perimeter wall stays baked (6a's reason), and
  EDEN has no trees to lift. The cost was measured before the change, not
  assumed: 36 crowns visible at the camp rung ≈ 0.3 ms a frame, against a
  whole-map upper bound of 12.4 ms that no named rung reaches. The frozen
  record held no clean natural witness — its still people behind a crown
  all sit on the hut-crowded tile (144–145, 89–92), where hut and crown
  are ambiguous, and with a hut-free margin the clean-candidate list is
  empty — so the witness is a controlled A/B in a scratch copy (never
  deployed, server stopped): actor 591 display-shifted onto a clean crown,
  same camera, same clock, only y changed; behind, half the body is lost to
  the crown, in front, the whole figure stands over its south lobe. The
  record on disk is untouched. Viewer-only; no trajectory moved; engine
  untouched at `2026.11.12.6`. Evidence and honest negatives live in
  `docs/audits/2026-11-17-trees/`.

- **2026-11-17 — the counter, the grain store and the hearth join the
  order.** §6 item 6a, fixed. The EDEN buffet bars, the LAGOON camp assets
  (granary, pen, records bench) and the hearth stone ring left the baked
  ground layer and are painted per-frame in the people's own back-to-front
  order, the same painter's-algorithm merge as item 6 (bars `Y+2`; assets
  `s.y+1.85` / `s.y+4.0` / `s.y-1.3`; hearth `s.y+2.41`; person
  `a.y+a.nudgeY`). The four standalone painters replaced the single
  `drawCampAssets`. The camp's perimeter wall ring stays baked on purpose —
  its north and south faces want opposite sort orders. Trees stay baked and
  are now tracked as item 6b. The frozen record held no still person behind
  any of the new occluders, so no pixel-level witness exists for them; item
  6's witness stands, and the negative is recorded, not staged. §6 item 1's
  stale clause was reworded: depth ordering against the world's own
  geometry is fixed (items 6 and 6a); cross-tile people order already
  existed. Separation at extreme local density was then open — 2026-11-18
  closes it (see that entry).
  Viewer-only; no trajectory moved; engine untouched at `2026.11.12.6`.
  Evidence and honest negatives live in
  `docs/audits/2026-11-17-occluders/`.

- **2026-11-17 — the world's own geometry hides whoever stands behind it.**
  §6 item 6, partially closed. LAGOON's huts and EDEN's lodgings left the
  baked ground layer and are painted per-frame in the people's own
  back-to-front order (a painter's-algorithm merge in `render()`, keyed
  beside the people: hut `h[1]+1.05`, lodging `Y+2`, person
  `a.y+a.nudgeY`), so a person behind a roofline is lost to it and a person
  in front still stands over it. The baked painter's culling is kept
  (off-view skipped, water sites not drawn). Trees, the buffet bars and the
  camp assets remain baked and are not occluders yet — §6 item 6a. Item 1
  (crowd interpenetration at extreme density) is untouched: this is depth
  ordering against buildings, not co-location. Viewer-only; no trajectory
  moved; engine untouched at `2026.11.12.6`. Witnesses and honest negatives
  (the live record moves faster than a camera can aim, so the witness
  frames come from the deployed frozen snapshot; the EDEN facade clip is
  sub-pixel) live in `docs/audits/2026-11-17-occlusion/`.

- **2026-11-17 — EDEN's lodgings read as buildings, and the dome's sky has a
  night.** §6 item 3 closed. The condos and capsule hotels were a flat 2×2
  tile with a colour band; they are now volumes under the same top-left
  light as everything else — CABANA roof plane with a sunlit top sliver and a
  fascia shadow, a shaded front face with a lit west edge and a deeper east
  jamb, a contact shadow hugging the base — with the windows, pods and door
  on that face. `edenNight`'s lit windows moved to the face's own
  coordinates, so day and night paint the same building. The horizon band
  the daylight painter paints with clouds becomes a star field and a small
  moon (crater seas in half shade) at dusk and night: deterministic `hash2`
  positions per band, a few stars breathing on the tick, `P.cloud` only, no
  new palette token, no new chrome. Viewer-only; no trajectory moved.
  Captures and honest negatives (the display light cycles 4× a model year,
  so a DAY clock can sit under a dark display phase; the 1440 frames were
  taken at dsf 1 because a dsf-2 shot straddles the 2.5 s part clock) live in
  `docs/audits/2026-11-17-realism/`.

- **2026-11-02 — a gesture gets its own cycle, not the walk's leftovers.**
  §6 item 8: standing activities (farming, fishing, talking, grooming,
  birth) shared the walk cycle's old 12-position budget. They now have
  their own named constant, `GESTURE_BUCKETS=24`, used everywhere a
  non-walking pose is picked — doubling the frames in a hoe swing or a
  cast without touching how long the whole cycle takes (`PERIOD[act]` is
  unchanged; only the steps inside it got finer).
  `tests/test_style.py::TestTheGesture` pins both call sites against a
  silent regression back to the old number. Found by re-reading GRAPHICS.md's
  own "what does not work (yet)" list after a monitoring pass that turned
  up no live bugs — the system was healthy; this was the next thing on the
  list, not a fix for an incident.

- **2026-11-02 — two honest speeds.** The default view is a timelapse and
  now looks like one: `timeSpeedup()` returns 8× in the default (century-a-
  day) mode and feeds into `updateActorsStep`'s walk calculation, so people
  cover ground fast enough to be seen doing something inside a short
  viewing window instead of creeping at a real walking pace no one would
  notice against the clock. The **REAL-TIME** button (`timebtn`) asks the
  instrument's own clock to slow to a day taking a day
  (`POST /pace`, `sim/server.py`) and `timeSpeedup()` returns 1 — nobody is
  drawn faster than the walker was ever tuned to look. The button is
  disabled on the web mirror, which has no server to ask; it still shows
  whichever pace the instrument was actually running when it last pushed
  a snapshot. `tests/test_style.py::TestRealTime` pins the multiplier, the
  walk step actually consulting it, and the button's label/pressed-state/
  mirror-disabled behaviour.

- **2026-11-01 — a crowd spreads instead of stacking.** The per-tile spiral
  (§6 item 1) no longer caps its radius at 0.46 tiles or keeps every figure
  at life size regardless of crowd size: radius grows as `0.17·√n`
  uncapped, and figures in a tile holding more than ~9 people shrink
  toward 0.4× scale, shadow included. A hopper queue of three still looks
  like three life-size people; a death-phase pileup of forty now reads as
  a dense, legible crowd instead of a wall of identical overlapping
  bodies. Nobody is removed from the draw list — the fix is spacing and
  scale, not occlusion. `tests/test_style.py` does not pin the spiral's
  constants, so this did not need a style-test change.

- **2026-10-29 — finish the terrarium audit.** Identity, body caches, mirrored
  terrain reuse, aligned night light, document pagination, source escaping,
  compact expanded states and selected-person framing were corrected. The
  mismatched-cohort gauge is labelled **YEARLINGS / PRIOR BIRTHS**, with no
  survival reference band. The legacy `infant_survival` field remains for
  contract compatibility; it is not an infant-survival measurement. The style
  test intentionally pins the absence of those invalid reference ticks.
  Screenshots, measurements and remaining limits: `docs/audits/2026-10-29/README.md`.


- **2026-10-28 — the timeline and the first run.** The Book reader has a
  one-row timeline under the page: years before 2026 on a log scale (so the
  Big Bang and the last century both have room), the chapters' eras as faint
  bands (the current one in amber), the book's 69 events as ticks, the date
  at the handle ("13.8 billion years ago", "11,000 BCE", "1945"). The handle
  follows the page being read; dragging it, clicking it, or ←/→ when it has
  focus goes to the chapter whose era holds that point (the narrowest era;
  the whole-story chapters are skipped). The help card (?) opens THE FIRST
  RUN — `archive/archive.json`, the record of the original two universes —
  in the same paged reader. Figures sit in a fixed box so page breaks are
  known before the pictures load; pages are measured once the reading faces
  are loaded, and a page that renders taller than it measured gives its last
  block to a new page rather than cutting it.

- **2026-10-28 — the worlds at work.** For the owner's "we need to SEE them
  survive": LAGOON's huts come from the record (`u.huts`, one per bonded
  pair) and are drawn in stages — a ring of poles leaning to a tied peak,
  thatch climbing it as the work goes on, a finished hut with a door; the
  single decorative camp hut is gone, the hearth stays. No shelter, no hut.
  (A hut site the record puts on a water tile is not drawn — the act fixture
  has two.) Encounters (`u.encounters`) are what the documentary eye looks
  for first and are drawn where they happened: a deer down, a cat springing,
  a cat driven off, a cat killed, the marks where someone was taken or
  mauled; anyone standing by a cat raises a spear and faces it. The 14-field
  people rows reach the body: a load on the back or a carcass across the
  shoulders (`carry`), and hunger ≥7/10 draws a person gaunt. A woman giving
  birth has the nearest woman kneel by her; a mother with an infant cradles
  it; the watch stands at the fire with a spear upright. The couple is now
  two rigged bodies lying together on a mat, turned to each other — nothing
  more explicit at any zoom. Spears, hoes, baskets, loads and infants are
  drawn at camp size too. EDEN is a resort island: a calm painted sea, a
  beach, a mown lawn with palms, the pool with loungers, the dome's glass
  edge round the pen, bars with stools, loungers by the boardwalks. The
  record box takes only the lines it has, and its controls sit in one row
  on a phone.

- **2026-10-28 — modernised: full resolution, TERRARIUM, one screen.** The
  8-bit lock is retired by the owner (§1). The tile builders (`buildBase9`,
  `buildSemi9`, `buildBase6` at 12 px a tile, blown up with
  `pixelated`) are replaced by painters that draw the ground at device
  resolution from the model's grid, cached per view and zoom step. One
  palette on `:root`; the canvas reads it. The record, the research (with a
  new first section, "From Universe 25 to here", from `book/origin.json`),
  the help and the new BOOK (`book/book.json`, table of contents, chapters,
  figures with credit and licence) are read in pages; the page never
  scrolls. Deer and big cats redrawn as animals with a gait, eased between
  the engine's positions. A stub book (marked STUB) stands in until the
  writer's arrives. The local server does not yet serve `/book/`; on GitHub
  Pages (`docs/book/`) it is served as a file.

- **2026-10-28 — people, not puppets.** The owner's verdict on the rig pass
  was that the people still looked wrong, and they did: the standing pose
  was a crouch (legs 1–3% longer than hip-to-ankle, so every IK knee bent),
  the trunk was one sack, the arms hung over the torso, hands had spikes,
  feet were half a head long, the crotch sat at 55% of height, a contour
  stroke ran through every form, and at camp size (18 px) a figure was a
  smudge. Fixed as described in §2 "The anatomy rig"; the canon landmarks,
  the rest pose, mitten hands and the small-size drawings are pinned in
  `tests/test_style.py`. Comparison: `compare-48px-detail.png` and the
  galleries at 48/18/6 px in the review folder.

- **2026-10-28 — the instrument strip.** The four-line per-world HUD is gone:
  each world's heading is one line (name, year, hour, population, phase or
  age, what the camera is on; click for the rest), and the numbers that were
  stacked under it are now eight shared gauges in one strip, both worlds on
  one scale with literature ticks (§2). The corner population sparklines are
  replaced by the population gauge. At 1440×900 the world headings went from
  102 px each to 25 px; the strip is 48 px.

- **2026-10-28 — the anatomy rig, the ladder, and the night after the
  people.** Figures are skeleton-driven (`buildRig`, `ik2`, `RIG_PARENT`) with
  proportions by age and sex from the anthropometric canon, and a painted
  three-tone skin around capsule limbs with muscle bellies; hair is a
  silhouette. Body build reads BMI, strength, injury, pregnancy and the
  hunger flag. Camera: island/camp/hearth rungs (6/18/48 CSS px), the
  establishing shot on the largest camp. The night grade and fire are painted
  after the people. Labels only for the chosen person and at most two births
  or fights. Identical record lines coalesce as ×N with a year range (and
  record text is escaped). Under 700 px the worlds stack and each HUD
  collapses to one line (tap the heading to open it). Optional `sites` are
  drawn if the summary carries them. Art system locked as pixel world +
  painted ink figures (§1); `tests/test_style.py` pins the rig, the age
  table, the sex widths, the stature difference and the sprite key.
  Follow-up the same day: EDEN's eye kept inside the pen and the fallback
  shot on the densest cluster (it had framed one sleeper on empty sand);
  far shots cut instead of gliding; fish drawn as fish; `farm` sites; the
  controls hint hidden under 1180 px where it wrapped the masthead;
  `tools/shoot.py` accepts the stacked layout under 700 px.

- **2026-10-28 — audit and MSH repair.** Both worlds remain side by side at
  390, 1024 and 1440 px. World headings reserve space above the cameras and
  align the comparison; identity, time/population, then activity/conditions
  form a reading order. The record stays below the picture. Research has one
  reading scroll and separate Model tests / The books views, readable claims,
  explicit verdicts, keyboard containment, escaped snapshot text and a working
  CLOSE button. Adult-only anatomical detail is gated on a known age of at
  least 18, with that distinction included in the sprite key. Establishing
  shots fit population bounds; close shots follow
  their subjects instead of lingering on empty ground. Captions stay within
  their scene. The broken combined-pair draft was removed; individual body
  sprites, the cache, pose solver, particles and camera controls remain.
  Evidence and remaining limits: `docs/audits/2026-10-28/README.md`.
- **2026-10-29 — the sleepers were read as bundles.** A curled body looked
  like a fetal shape on the grass. The sleeper now lies stretched out on one
  side with an arm folded under the head, on a bedroll with a pillow and a
  blanket over the legs. See §7.
- **2026-10-29 — EDEN has a night.** The resort's lights come on at dusk:
  the windows of the lodgings are lit, the glow falls out of them, and the
  pool is lit from under the water. The food is still free — that is the
  experiment — but the pen is a lit stage in the dark instead of a colour
  wash over it.
- **2026-10-29 — every world names its people its own way.** EDEN begins
  with Adam and Eve and the line after them; LAGOON with Rahul and
  Siddhartha, Ganesh and Shiva. The people themselves are the same in both
  worlds — the founders have the same bodies and tempers — but a name is a
  cultural invention, and each world invents its own. A world has no names
  at the beginning: the first name anyone gives is the first child's, and
  after that everyone has one.
- **2026-10-28 — the pair is one picture, and only ever a real pair.** A
  couple is drawn as one scene — in profile, from the front, from behind —
  rather than as two people who happen to be on the same tile. The first
  version of that scene grouped anybody doing the same thing on the same
  tile, which put strangers in bed with each other, and it drew both bodies
  from one template, so a fat person and a thin one looked alike. It now
  couples only the two whose recorded partner is the other, and each body
  keeps its own width, its own strength and its own skin. The individual
  sprites, the cache, the pose solver, the particles and the camera are
  untouched.

- **2026-10-28 — the figures were rebuilt.** The trunk was a slab; it is now a
  real torso (trapezius, ribcage, waist, ilium, crotch) with a neck, and a
  soft shadow pass for volume. Limbs now root inside the silhouette instead of
  sprouting from its edge. Hands have palms and thumbs, feet are wedges with
  heels, and the head has a jaw. Props were floating in mid-air: the forage
  basket now hangs from the hand that carries it.
- **2026-10-28 — the walk was a slide.** The feet moved on a sine wave, which
  skates. It is now a stance/swing cycle with a planted foot, a knee that
  bends and extends, a body that rises and falls, hips that travel over the
  standing leg, shoulders that counter-rotate, and arms that swing against
  the leg on the same side.
- **2026-10-28 — the shadow swallowed the figure.** It was scaled by the zoom
  level, so at close zoom it was several body-widths across and the ground
  under a crowd went black. It is now the size of the body that casts it.
- **2026-10-28 — combined-pair draft (withdrawn in audit).** The draft tried
  to render two actors as one picture. Its identity and pairing regressions
  prevented shipping; the individual activity sprites remain.
- **2026-10-27 — the record strip, the mirror banner and the intro card** came
  in from the other branch; the short-landscape CSS was fitted to the strip.
- **2026-10-28 — the Ghibli/manga pass was reverted.** Chunky pixels, flat
  sixteen-colour palettes, 7.5-head adults, the pair drawn as one picture and
  the planted-foot walk are all back, and `tests/test_style.py` now fails any
  attempt to take them away again. The collarbones were kept.


## Audit update — 2026-10-30

The earlier stance/swing code did not plant a foot in world coordinates:
its hardcoded distance per stride disagreed with the rig, and pelvis sway
moved the foot again. The profile stride now derives from leg length,
stature and the shared 62% stance phase. A wider ten-unit foot sweep and slower individual pace avoid a rapid
short-step shuffle. Support transfers smoothly instead of snapping sides;
children scale speed with stature and catch-up is bounded. These are drawing
calibrations, not a change to simulated travel. Fixed 30 Hz motion steps preserve
movement at different rendering frame rates. Forty-eight cached walk poses
reduce visible stepping while keeping the sprite cache. Front/back views
share contact timing; the projection remains a drawn 2D approximation.

The minimum half-unit sprite scale prevented island-sized people from ever
reaching the small-figure drawing. Rendering now respects the camera scale;
age stage is part of the cache key. Sleeper arms retain their solver targets,
the bedroll scales stature once, and the same cover is painted at both LODs.
New LAGOON sleepers get no invented mattress or pillow; EDEN is furnished,
and LAGOON hide/fur bedding follows its existing clothing state.
Mobile reader images fit their page rather than adding a horizontal scroll.

Freshwater seeps use the model's water-site positions and reserve fraction:
wet surface shrinks as water is drawn, leaving a mud basin at zero. The
fetching-water activity and personal water deficit are visible; climate and
camp reserves appear with the world's expanded facts. Both worlds, paged
records, existing camera controls, sprites, rigs and particles remain.
The default clock is 100 simulated years per real day; local snapshots poll
at 600 ms, while the mirror retains its configured upload interval.

An explicit restart can keep iteration 1 while rewinding the day. The local
viewer now discards its old world response on that rewind and fetches the
new terrain; otherwise an open page could retain the preceding landscape.

Research also provides a paged Runs reader: recorded outcomes first, candidate
lessons and missing evidence second. It shares the existing reading surface
and preserves both worlds on the observation screen.


### Local craft assets and active work — 2026-10-30

Current snapshots provide `camp_state` for each LAGOON settlement. Hearths,
flames, firelight and new smoke follow that camp's `fire` state. A global
technology discovery no longer creates a fire at every camp, and does not
invent defensive walls. The header's age/technology label remains a historical
discovery label, not proof of local construction or an individual's proficiency. Grain stores, records benches and domestic-stock
pens are drawn only from local completion/work fields, using TERRARIUM.
An occupied pen marks aggregate domestic stock; it does not invent positions
or identities for individual animals. Construction is modest ground scenery,
with its cache key including local progress at the same eighth-step precision
as huts. There are no new panels or badges.

The existing selected-person activity and diary read the person's active
`crafts` job: tending fire, knapping tools, preserving food, building a grain
store, animal care, making records or caring. A walking worker retains the
actual job in the existing details card. Missing `camp_state` is a legacy
snapshot: the previous fire/wall approximation remains available and is
explicitly labelled unverified in the expanded world facts. An authoritative
empty array or a local false value never falls back to global technology.


### Active instruction — 2026-10-30

The existing selected-person activity, canvas caption and diary read the
snapshot's person-specific `instruction` intent. A seeker is “seeking fishing
instruction”; a teacher is “explaining stone tools”. These describe current
contact and intent, not completed learning or proficiency. Only known topics,
seeking/teaching roles and a distinct positive partner ID are accepted; missing,
empty or malformed legacy data keeps the existing activity. Instruction text
uses the current card and caption, with no new panel. In worlds at most 700
CSS pixels wide, the compact HUD keeps the selected name without repeating
the full activity. This includes each half of a tablet comparison.

### Resolution v2 and the real island — 2026-10-31 (same day, second step)

- **Figure sprites**: base canvas raised again, 60 → 80 units (~3.6× the original 40-box). Minimum sprite scale raised 1.5 → 2.0, so even the most distant figures draw from a sprite built at 160+ device pixels. Pins renamed and re-set in the same commit: `test_a_sprite_is_eighty_units_wide` (80) and a min-scale pin (2.0); onscreen sizing still depends only on zoom, so the larger box changes backing-store resolution, not apparent size.
- **Ground grain**: the first mottle starts earlier (`tb≥3`, was 6) and a second micro-grain appears at `tb≥12`; mottle colors now follow tile kind (sand / canopy / hill / grass light-and-dark pairs), and every new color enters through `TERRARIUM`-style CSS tokens (`--w-hill`, `--w-hill-l`, `--w-hill-d` → `P.hill`, `P.hillL`, `P.hillD`), keeping the no-raw-hex floor rule.
- **The island itself (terrain v3, next genesis/resseed only)**: `fields9` gains a `hill` field when the island carries hills; the ground paints a hill rim (0.40) and fill (0.50) over the grass base; the tree pass grows hill scrubs, coconut palms leaning over the open sea, and mangrove clumps holding enclosed lagoon shores (`enclosed()` = water walled by land on ≥3 sides), each in their own stroke colors and frond levels by zoom.
- **The island is summarized, not invented**: an `islands9` census (land masses after flood-fill, beach/coast counts, hills) is computed once per terrain key and feeds the HUD stat line: `ISLETS n` when more than two land masses exist, `HILL COUNTRY` when hills are substantial. Nothing about ecology is claimed by these labels — they report terrain.
- **EDEN's amenities in the stat line**: the contract now carries `facilities` (pool/bar/theater/field, 0–1); EDEN's expanded facts show `POOL n% / BAR n% / THEATER n% / FIELD n%` next to the post counts. The labels report levels the resort has built — they claim nothing about what the amenities do to anyone.

### Manga faces and a living sea — 2026-10-31 (third step, MANGA_PLAN.md §B started)

- **The expression system** (`expressionOf`): every activity maps to a readable face — sleep closes the eyes, a fight grits the teeth under a lowered brow, eating opens the mouth, talk lifts the brow, the withdrawn look downcast (the beautiful ones have a face now). Pinned in `test_style.py` (`TestTheFace`): each core activity yields a valid `[brow, lid, mouth, tilt]`, a sleeper's lid is 0, and the eye is layered, not a dot.
- **The eye is an eye**: sclera, iris, pupil, catch-light, a heavy upper lash and a thin lower lash at hearth zoom; a closed lid is one lash line. The mouth has shapes (closed, soft, talking, eating, gritted, downcast) instead of one line. Nostrils and jaw stubble (adult men) at the closest rung.
- **Hair moves as hair**: strand clumps stroke the cap — a symmetric part in a front view, back-flow in profile — instead of one solid mass.
- **A living sea** (`drawLiveGround`, per-frame, outside the cached ground): the swell lands as foam where it did before, plus drifting glints with the light, and on each shore tile's own clock a fish jumps and leaves a widening ring. Cache behavior unchanged: the terrain stays baked; only the water's life is repainted.
- Costs: faces and hair live inside the sprite cache (zero per-frame cost); the water pass touches only visible shore tiles at camp/hearth zoom (`ts>=6`, splashes `ts>=10`). `web/index.html` and `docs/index.html` byte-identical.
- Live-run caveat unchanged: the LAGOON in flight keeps its v1 island, so none of this appears on screen until its next reseed; `web/index.html` and `docs/index.html` remain byte-identical (same-commit rule).


### The VR viewer — 2026-11-02

`web/vr.html` is the Meta Quest build (byte-identical to `docs/vr.html`). It
is the same record seen from inside the terrarium, not a second simulation:
it reads `/state` and `/world` (or the published gist via `config.js`), and
draws the terrain, settlements, huts, animals and people the model reports.
Three.js **r160** is vendored as `web/three.module.min.js` (MIT, copied
byte-for-byte to `docs/`); there is no CDN, import map or build step.

- **Two places to stand.** TABLE sets both universes side by side as lit
  dioramas on one dark table, EDEN left and LAGOON right, each with a
  record-label sprite above it. INSIDE puts the viewer at human scale in one
  world: the island/pen ground is walked with WASD on a desktop, or with a
  controller stick and teleport in a headset. Teleport refuses open water.
- **The clock (corrected 2026-11-03).** The record runs at its own
  100-years-per-real-day pace. Polling never authorizes invented behavior.
  The viewer interpolates only between recorded positions along a dry straight
  segment; if that segment crosses water or cuts a dry corner, it snaps to the
  recorded endpoint rather than inventing a route. No random roaming between
  packets. Snapshot activity remains the source for sleep, care, birth and
  gestures. These drawing changes do not alter engine pace or state.
- **Held record / continue.** Holding a snapshot freezes its applied positions
  and actions while breathing and the recorded activity's gestures animate.
  Polling still retains the latest pending packet; continue applies it. The
  HUD reports the held context and source age; an unknown wall time is unknown,
  not a fabricated zero age. This is observation playback, not live simulation.
  No `/pace` calls, writes or observer intervention.
- **Graphics.** ACES tone mapping with PCF soft shadows; a procedural sky
  with dawn/day/dusk/night, sun, stars and drifting cloud; a water shader
  with swell, foam and glints; flickering firelight from camps; instanced
  people (head, hair, torso, arm segments, leg segments, hands, feet,
  trunks) with the same age/sex/stature/BMI proportions as the 2D rig;
  instanced beasts; a grain-textured ground. EDEN's pool, bar, theater and
  field are drawn only when `facilities` is above zero, and LAGOON's huts,
  wood, game and boats only when the record carries them. A sprite label
  in TABLE and an in-headset slate report year, time of day, population,
  camp/hut/animal counts, facilities and the current clock.
- **Pins.** `tests/test_vr.py` holds the mirror equality, local-only assets,
  three.js revision, WebXR session/controller/slate strings, held-record
  preservation, dry recorded travel, age-scaled pose landmarks, TERRARIUM tokens and the two
  server routes. Runtime checks used headless Chrome at 960×640; a headset
  test on a Quest is still outstanding, and one SwiftShader run crashed at
  1100×760 when entering LAGOON. WebXR needs a secure page: GitHub Pages is
  HTTPS; on a local network use `adb reverse tcp:6969 tcp:6969` and open
  `http://localhost:6969/vr.html` in the headset browser.


### 2026-11-03 visual audit

The Nov3 audit uses an exact public snapshot, with actual small surviving
populations and dated records. 2D expanded facts use each world's natural header
height; opening EDEN does not manufacture a blank LAGOON band. Maternal status
means a child under3, not proof of current caregiving. Material variation uses
existing ground/forest/coast geometry and TERRARIUM colors, not invented
resources. VR sitting/lying landmarks scale with actual body height, preserving
proportions for small bodies rather than retaining adult-length pose offsets.
See `docs/audits/2026-11-03/` for retained before/after viewports, numeric checks,
source hashes, failures and limitations. Quest/headset operation remains
unverified unless separately exercised on real hardware.

The Nov3 VR proportion repair uses the canonical 2D HEADS, LEG_FRAC, ARM_FRAC
and child shoulder/hip tables. Pubertal dimorphism ramps at12/15/18 rather than
applying adult differences to infants. Standing, sitting and lying poses retain
articulated fixed-length chains. This is not the full 2D planted-foot inverse-
kinematics solver in3D; that remains a limitation. Record interpolation snaps
for stationary bodily activities, missing terrain or an obstructed dry chord.
Reused IDs reset at iteration changes and calendar rewinds, preserving ordinary
same-person continuity without animating an ancestor into a new founder.

Jost and SourceSerif4 are vendored, unmodified, with SIL Open Font Licenses and
origin/SHA256 records in `web/fonts/README.md`, mirrored under `docs/fonts/`.
Typography therefore survives an offline instrument/viewer without a font CDN.


## 2026-11-03: an hour per year, a closer documentary camera

The default instrument clock is 2.5 seconds per part: ten seconds per day,
360 days per real hour. The 2D viewer keeps the actual model time in its HUD,
but grades the scene through four representative light cycles per model year.
This display clock never changes sleep, biological age or a recorded action.
At real-time instrument pace, the light follows the actual model part. Held
records do not extrapolate light beyond their recorded day.

The 2D hearth rung now gives an adult 84 CSS pixels (formerly 48), so a
person's anatomy, condition and activity can be inspected without guessing.
Island and camp remain 6 and 18 pixels. Existing wheel zoom, skeleton lengths,
planted-foot walk, camera, body cache, particles and paired contact survive.
Far figures gain tapered limbs, neck, jaw/hair silhouette and feet; close
figures gain restrained clavicle and oblique landmarks tied to the skeleton.
These are illustrative drawings, not calibrated anthropometry.

### 2026-11-03 — human-scale volumes and a readable viewing light

The VR crowd now uses one connected lathed shoulder/rib-cage/waist/pelvis
surface rather than a uniform capsule. Twenty radial sides give the trunk a
smooth contour. The skull has a tapered jaw, twenty longitudinal segments and
sixteen latitude segments; a scalp hemisphere replaces the full hair sphere
that obscured the face. Human-scale views add ears, eyes, nose and mouth from
shared instanced geometry. Twelve-sided tapered limb volumes, elongated hands
and feet replace round-ended uniform limbs and ball feet. Age/sex dimensions,
recorded action/position, instancing, and child protections are preserved.
The lying support includes the actual elongated foot depth. This is procedural
anatomy, not a scanned or photorealistic human; the existing fixed-length limb
chain is still not a full planted-foot 3D inverse-kinematic gait.

The default instrument pace is now one model year per real hour (360 days,
1,440 parts, 2.5 seconds per part). In the normal VR view, illumination is an
explicit representative montage: four smooth dawn/day/dusk/night cycles per
model year, with anchors at phases 0, ¼, ½, ¾. This avoids a night flash every
ten seconds; the bodies still sleep and act on their actual model day. Slow
instrument time and INSPECT use the recorded actual time of day. INSPECT holds
the applied record and lets the observer walk around it; it does not pause or
slow the instrument. CONTINUE applies the newest record. The former REAL-TIME
button has been renamed INSPECT to make that distinction visible.

The device-resolution cap rises from 2 to 2.5. Extra face geometry is enabled
only inside a world; crowds still share draw calls. Frame rate must be
measured on MacBook/Quest before any performance claim — `?perf=1` (2026-11-18)
puts a rolling 60-frame frame-time median and the last frame's draw
calls/triangles on a fixed badge (zero DOM when off); a headless-SwiftShader
capture proved only the scene counts (138 draws, ~1.6M tris at the table),
never a hardware figure. Quest remains the honest unknown until someone
wears it.

### 2026-11-03 — human anatomy, clothing and distance-driven 3D gait

The second human pass replaces the shared rotational hourglass with a closed
ring surface with independent lateral widths and anterior/posterior depths.
Adult male and female meshes differ through rib cage, waist and pelvis;
juveniles use a neutral surface. Dimensions remain on the canonical age/sex
skeleton. Hip roots now lie at 0.52 of the half-pelvis width, inside the pelvic
mass, rather than 0.92 (which put the thighs outside the trunk). Shoulder
roots lie below the shoulder contour; palms follow their forearms and have a
small thumb rather than remaining vertical ellipsoids. Brow, sclera, pupil,
nose and mouth landmarks retain each body's pose and orientation.

Clothing now follows the same recorded modesty/identity/season rule as the 2D
viewer: an EDEN swimsuit, a LAGOON hide wrap, or winter fur. A garment covers
its region rather than turning the entire skin green or brown. Bare adult
figures in a close human-scale view have restrained external anatomical
landmarks, including non-erect male anatomy and female pubic contours.
Explicit external detail requires a finite numeric age of at least 18 and
known sex; missing/unknown ages and minors never receive it. Covered bodies
and records of mating or birth do not receive that detail. Adult clinical
front/profile fixtures are separate from neutral child proportion fixtures.
Female nipple positions follow the same torso-ring front surface, avoiding
floating markers or details hidden inside the skin.

A walking phase now follows distance actually interpolated along a permitted
recorded path; wall time no longer advances the feet independently of travel.
During 62% stance, local foot travel cancels body displacement. A two-bone leg
solver preserves thigh/shin lengths and drops the pelvis enough to reach the
planted ankle. The same-side hand counter-swings against that foot. This is a
straight-segment planted-ankle rig, not a full contact/turning/terrain dynamics
solver. Arm IK likewise preserves bone lengths while rendering observed
walking, eating, drinking, talking, grooming and gathering poses. Quiet thorax
breathing continues while inspecting a held record; none of these gestures
changes an action, intention, body location or biological clock.

The actual drawBody instance matrices, not a reimplemented rig formula, are
sampled across age/sex/walk phases for bone lengths, planted ankle drift and
counter-swing. Actual transformed geometry bounds cover standing, seated and
lying bodies. These tests and the clinical surface ray intersections are
retained with production-loop captures in the human-round2 audit. This remains
procedural, stylized anatomy; it is not a scanned human or a physiological
motion capture model. MacBook/Quest performance still requires target testing.

### Second 2D life-study pass

Three-quarter bodies now project frontal shoulder/waist/hip breadth at0.76,
including the attached limb roots. The canonical bone lengths and stride stay
unchanged. Supplied stationary front/back views are honored instead of being
forced into profile. Walking arms hang beside the thighs and counter-swing;
the ribcage and pelvic crest follow the rig. Close ink no longer thickens into
black goggles and heavy body contours as the figure is enlarged.

Neutral adult external male/female anatomy is one separate painter. It requires
known finite age>=18, uncovered hips, an appropriate view/scale and a non-intimate
pose. The painter sits after the nearer leg but before the nearer arm, so the
anatomy survives the thigh pass while the hand can still occlude it. Unknown
ages, all minors, clothing and private actions fail closed. Actual pixel
comparisons verify visible bare-adult detail and zero changes for minors or
covered bodies. Clinical diagnostic sheets contain only explicitly aged adults.

Independent actual-render probes cover944 age/sex/phase cases. Bone-length
error stays below6.3e-15 logical units and straight-stance drift is below.003CSSpx
at the84px hearth rung. This is a projection/illustration improvement, not new
physiology or a claim to surveyed human anatomy. Empty observer headings now
say EMPTY instead of retaining an earlier growth phase; the engine and its
natural reseed rules are untouched.

### 2026-11-04 — skinned near-field humans in the headset viewer

The near people in `vr.html` are now real skinned bodies instead of instanced
segments: Quaternius Universal Base Characters moved by the Universal
Animation Library, both CC0, loaded through three r160 `GLTFLoader` and
`SkeletonUtils` (MIT, vendored in `web/addons/`, mirrored to `docs/`). Far
people stay on the instanced figures, which also remain the fallback whenever
asset loading fails — a page that cannot fetch the GLB still shows every
person. Licences and provenance live in `web/humans/CREDITS.md`;
`tools/build_humans.py` is the only path from the raw packs to `web/humans/`
(1024 px JPEG textures, used clips only, ~10 MB).

The record decides everything the body shows. Age sets head size and leg
length; BMI paints fat as a front belly or starving thinness; strength paints
muscle; each person carries one of four skin tones, a sex-appropriate
hairpiece, beards on men, and grey hair from 60. The source bodies are painted
as athletes, so their default muscle tone is deliberately toned down at
material level. Everyone — children included — wears a garment cut from their
own skin mesh (EDEN swimwear, LAGOON hide, winter fur), so clothing follows
every pose instead of floating. The CC0 base meshes carry no genital detail;
combined with universal clothing, nothing explicit can be drawn in 3D. Showing
bare adults as bodies are remains the owner's decision, as in the 2D painter.

Clips map to the recorded activity only. Walk, jog and sprint are matched to
ground speed; work kneels, talking gestures, fighting punches, rites dance;
resting, eating, tending and withdrawing sit on the ground with legs out;
sleep is a curled side-lie after the first attempt read as corpses; mating and
birth reuse the lying set without a death clip. Feet are planted on the
terrain and the body leans into recorded travel. None of this writes to the
record: `humans.js` only reads the same state the instanced crowd reads.

Budgets: 40 skinned figures on desktop, 24 in a headset. The near layer picks
by apparent size with hysteresis, so bodies do not pop at the edge; everyone
past the budget stays on the instanced figures. `web/humans/study.html` shows
eight body types in 13 poses for judging the bodies directly, independent of a
live universe. `tests/test_humans.py` (14 cases) pins the asset contract.

Measured the same day with an engine-grown crowd (169 people, EDEN year 114,
lab arc on a dev instance): inside EDEN at human scale holds **59.9 fps
median** with exactly 40/40 skinned figures (256 draw calls, 2.08 M
triangles); the table view and the 2D terrarium also hold 59.9 fps at the same
population; no page errors; the one-screen law holds at 1024 and 390. The
instanced layer holds 1,000 people per world, 3.9× the documented live peak.
Full numbers and retained captures: `docs/audits/2026-11-04-crowd/`. Quest
frame rate remains unverified on real hardware.


## 2026-11-10: the frame gets a light

The worlds were drawn well enough and shown badly: a flat fill under a flat
frame. The terrarium now has a light model of its own, all of it reading the
display light the record already carries — no new state, no simulation effect:

- **The frame.** `atmosphere()` grades every world canvas once per frame: a
  sky-light/ground-bounce gradient in soft-light (cool blue at night, warm
  amber at dawn and dusk, neutral at high day), a low warm wash on the sun
  side, and a multiply vignette that deepens at night. "A dark, warm room
  looking into two lit worlds" was the palette's promise; this is the room.
- **The surface.** A deterministic ground grain is painted into the cached
  ground canvas (tile scale), and a device-pixel speckle pattern
  (`grainScreen`) is tiled over the blit — the texture survives the
  upscale at every rung, where tile-sized dots used to smooth away.
- **EDEN's volume.** The pen's beach carries one long diagonal shade from
  the same corner as the room's lamp, and the lodgings and buffet bars now
  throw soft elliptical contact shadows instead of offset rectangles.

Zoom gates, budgets and every pinned contract are unchanged; the skeletons,
forms, screentones and hard shadows are untouched. Captures at 390/1024/1440
(day, dusk, night, phase-forced via the real state) live in the audit folder;
`tools/shoot.py` geometry checks hold (12/12, 11/11, 11/11).

## 2026-12-07: the viewer gets a door, and a real frame-time reading

`vr.html` was a complete, live, both-worlds viewer with no way in from the
dashboard — reachable only by typing the URL. The masthead now carries a
**3D** button (`web/index.html`/`docs/index.html`, beside REAL-TIME),
wired to a plain `location.href="vr.html"`; pinned by
`tests/test_style.py`'s `TestTheVRViewer`.

Every frame-time figure on record before today (the 59.9 fps/169-person
reading above, the 138-draws/~1.6M-tris table capture) was taken through a
headless SwiftShader software rasterizer — real geometry counts, never a
real GPU's timing. Loaded `?perf=1` through an actual WebGL context for the
first time, against a copy of the live state (EDEN 225 people, LAGOON 21,
night), server on an isolated scratch data directory so the live run was
never touched:

| View | ms/frame | draws | triangles |
|---|---|---|---|
| TABLE (both worlds) | 39.6 | 139 | 2.29M |
| EDEN, INSIDE (40 skinned figures) | 67.3-67.4 | 261-264 | 3.16-3.18M |
| LAGOON, INSIDE (21 people, no skinned-figure budget pressure) | 72.3 | 124 | 1.10M |

Two things worth flagging rather than tuning blind: **INSIDE roughly halves
the frame rate TABLE gets**, on both worlds — the skinned-figure/near-field
pass is the real cost center, not raw crowd size. And **LAGOON is the
slower world despite a tenth of EDEN's people and a third of its
triangles** — its organic terrain/water geometry and shaders cost more than
EDEN's boxed resort does, which the triangle count alone doesn't explain.
Still not the 2016 MacBook itself (this reading came from the sandboxed
Browser pane's own GPU), so "Quest/MacBook remains the honest unknown"
still holds literally — but it is the first non-headless number on record,
and the INSIDE-vs-TABLE and LAGOON-vs-EDEN gaps are real findings to carry
into any future VR work, not artifacts of the measurement method.

On the engine side: `tools/lab.py --from <a copy of the live state.json>
--days 3600` (continuing from today's real population, never the live run
itself) advanced 3,600 sim-days in 388.9s wall-clock — **9.26 sim-days/sec,
~38.9s per simulated year**. As with every other `tools/lab.py` timing in
STUDY.md, this is workbench throughput, not a confirmed 2016 MacBook figure
— but the live server paces itself at 1 year per real hour (3,600s) by
deliberate throttle regardless of raw engine speed, so the comparison still
holds *as a ratio*: the engine has roughly **92× headroom** over that pace
at today's combined population (246), wherever it's actually run. `encounters.candidates()`'s per-actor full-
population scan (see `sim/encounters.py`) is genuinely O(n²) per tick, and
EDEN's own `social_sight()` deliberately covers the whole pen rather than a
local radius — but at today's scale that quadratic term is not yet a
practical bottleneck. It would start eating this headroom at something
closer to the Calhoun-scale sweep's 2,866-person peak (STUDY.md) — a
~12× population increase implies roughly a ~144× cost increase from that
term alone, which the 92× margin would not absorb. Worth re-measuring if
EDEN's pen is ever actually expanded that far; not worth optimizing blind
before then.
