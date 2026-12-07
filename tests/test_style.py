"""The house style, as law.

The owner's brief of 2026-10-28 retired the 8-bit world: the worlds are now
painted at the screen's own resolution on one designed palette, TERRARIUM,
whose tokens live on `:root` and are the only source of colour for the
canvas. The people keep their anatomy rig and the canon it is checked
against; the page is one screen that never scrolls, and anything long is
read in pages. GRAPHICS.md §1 is the prose version of what is pinned here.

Style written only in prose is style that gets lost at the end of a long
session. This file pins the measurable parts of the brief, so a change that
breaks them fails the suite instead of the eye.

**Change one of these on purpose and you must change it here too, in the
same commit, where the owner will see it.**
"""

import os
import json
import shutil
import subprocess
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDERER = os.path.join(ROOT, "web", "index.html")
MIRROR = os.path.join(ROOT, "docs", "index.html")

# TERRARIUM, as shipped: the console tokens and the world tokens on :root.
# GRAPHICS.md §1 names the palette and gives the contrast table.
TERRARIUM = {
    "--surface": "#14130f", "--surface-2": "#1c1a15", "--ink": "#ede6d6",
    "--muted": "#a39b88", "--dim": "#8a8372", "--line": "#37332a",
    "--accent": "#e4b456", "--eden": "#8ec5d6", "--lagoon": "#a6c98a",
    "--warn": "#ec8f74",
    "--w-deep": "#2b5770", "--w-shallow": "#6fa1ac", "--w-sand": "#d6c294",
    "--w-grass": "#6d8a4b", "--w-floor": "#4a6436", "--w-can": "#3f6236",
    "--w-night": "rgba(14,20,44,0.50)", "--w-fire": "#ffae5a",
}
TEXT_TOKENS = ("--ink", "--muted", "--dim", "--accent", "--eden", "--lagoon", "--warn")
SURFACES = ("--surface", "--surface-2")


def read_renderer():
    with open(RENDERER) as f:
        return f.read()


def root_tokens(src):
    m = re.search(r":root \{(.*?)\n  \}", src, re.S)
    assert m, "the palette has no :root block"
    return dict(re.findall(r"(--[\w-]+):\s*([^;]+);", m.group(1)))


def luminance(hexcol):
    h = hexcol.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def numbers_in(src, name):
    """A `var NAME=[...]` table, as a list of floats."""
    m = re.search(r"var %s\s*=\s*\[([^\]]*)\]" % re.escape(name), src)
    assert m, "the renderer has no %s table" % name
    return [float(x) for x in re.findall(r"-?\d+\.?\d*", m.group(1))]


class TestThePalette(unittest.TestCase):
    def test_the_palette_is_terrarium(self):
        """One designed palette, on :root, as named in GRAPHICS.md."""
        toks = root_tokens(read_renderer())
        for k, v in TERRARIUM.items():
            self.assertEqual(toks.get(k), v, f"{k} changed")

    def test_text_clears_wcag_aa(self):
        """Every text colour reads on every console surface at 4.5:1."""
        toks = root_tokens(read_renderer())
        for t in TEXT_TOKENS:
            for s in SURFACES:
                self.assertGreaterEqual(contrast(toks[t], toks[s]), 4.5, f"{t} on {s}")

    def test_the_canvas_takes_its_colours_from_the_tokens(self):
        """The painters read P, and P is read from :root — no second palette."""
        src = read_renderer()
        self.assertIn("var PALETTE_TOKENS={", src)
        self.assertIn("getComputedStyle(document.documentElement)", src)
        self.assertNotRegex(src, r"var P = \{", "a literal palette object is back")

    def test_no_slop_faces(self):
        """No Inter / Poppins / Roboto as the design face (anti-slop rule 4)."""
        src = read_renderer()
        for face in ("Inter", "Poppins", "Roboto", "Montserrat", "Open Sans"):
            self.assertNotRegex(src, r"family=%s\b|\"%s\"" % (face.replace(" ", "\\+"), face))


class TestTheResolution(unittest.TestCase):
    def test_the_world_is_not_pixelated(self):
        """The 8-bit world is retired: no pixelated canvas, no tile blow-up."""
        src = read_renderer()
        self.assertNotIn("image-rendering:pixelated", src)
        self.assertNotRegex(src, r"var PX\s*=")

    def test_the_ground_is_painted_at_device_resolution_and_cached(self):
        src = read_renderer()
        self.assertIn("function drawGround(", src)
        self.assertIn("function groundStep(", src)        # cached per quarter-octave zoom
        self.assertIn("function fillField(", src)         # smooth coasts, not tile steps
        self.assertIn("devicePixelRatio", src)

    def test_a_sprite_is_eighty_units_wide(self):
        """The figure sprite is a fixed box in figure units, sized for
        resolution: 80 units so a fitted pair and a close-up hand keep
        their edges (60 was the 2026-10-30 step, 40 the original)."""
        src = read_renderer()
        body = src.split("function figureSprite(")[-1].split("function ")[0]
        m = re.search(r"Math\.ceil\((\d+)\*sq\)", body)
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), 80)

    def test_the_min_sprite_scale_keeps_distant_people_sharp(self):
        src = read_renderer()
        body = src.split("function figureSprite(")[-1].split("function ")[0]
        m = re.search(r"Math\.max\(([\d.]+), s>=2", body)
        self.assertIsNotNone(m)
        self.assertEqual(float(m.group(1)), 2.0)

    def test_a_lying_figure_gets_the_tiny_mark_below_10px_too(self):
        """Audited 2026-11-05: drawFar's per-limb minimum-pixel floors are
        tuned for the 10-26 px band it owns. Below 10 px they swamp the real
        anatomy and a lying figure (sleep, most of every night) balloons into
        one flat, undifferentiated blob instead of drawTiny's proportioned
        two-tone mark. A lying figure must take the same <10px branch a
        standing one does."""
        src = read_renderer()
        body = src.split("function drawSketch(")[-1].split("\nfunction ")[0]
        self.assertNotIn("32*k<10 && !lying", body)
        self.assertRegex(body, r"if\s*\(32\*k<10\)\{")


class TestTheVRViewer(unittest.TestCase):
    """Audited 2026-12-07: vr.html is a real, live, both-worlds 3D viewer —
    it was just invisible, with no link from the main dashboard. Promoting
    it is a discoverability fix, not a rebuild: pin that the masthead
    actually offers a way in."""

    def test_the_masthead_links_to_the_3d_viewer(self):
        src = read_renderer()
        masthead = src.split('<div id="masthead">')[1].split("</div>")[0]
        self.assertIn('id="vrbtn"', masthead)
        self.assertIn('location.href="vr.html"', src)


class TestOneScreen(unittest.TestCase):
    def test_the_page_never_scrolls(self):
        src = read_renderer()
        self.assertIn("html, body { height:100dvh; overflow:hidden; }", src)
        css = src.split("<style>")[1].split("</style>")[0]
        self.assertNotIn("overflow-y:auto", css, "a scrolling region is back")
        self.assertNotIn("overflow:auto", css)

    def test_long_content_is_read_in_pages(self):
        src = read_renderer()
        self.assertIn("function paginate(", src)
        for bar in ('id="recpager"', 'id="respager"', 'id="bookpager"'):
            self.assertIn(bar, src)
        self.assertIn('openBook("book/book.json")', src)
        self.assertIn("loadJSONOnce(src)", src)
        self.assertIn('loadJSONOnce("book/origin.json")', src)


class TestTheBody(unittest.TestCase):
    def table(self, name):
        return numbers_in(read_renderer(), name)

    def heads_at(self, age):
        bands, heads = self.table("AGE_BAND"), self.table("HEADS")
        self.assertEqual(len(bands), len(heads), "the age table changed shape")
        i = max(j for j, a in enumerate(bands) if age >= a)
        return heads[i]

    def test_an_adult_is_about_seven_and_a_half_heads(self):
        """The proportions are the brief: an adult is not a chibi."""
        heads = self.heads_at(30)
        self.assertGreater(heads, 7.0,
                           f"an adult is only {heads:.1f} heads tall — that is a "
                           f"stylisation, not a body")
        self.assertLess(heads, 8.5,
                        f"an adult is {heads:.1f} heads tall — too stretched")

    def test_children_have_the_proportions_of_children(self):
        """Head to height by age, from the anthropometric canon: 1/4 at
        birth, ~1/5 at two or three, ~1/6 at six, ~1/7 at twelve. A child is
        not a small adult."""
        for age, want in ((0, 4.0), (3, 5.0), (6, 6.0), (12, 7.0)):
            got = self.heads_at(age)
            self.assertAlmostEqual(got, want, delta=0.35,
                                   msg=f"at {age} a body is {got} heads, not ~{want}")

    def test_the_head_is_sized_from_the_table(self):
        """The drawn head is the table's head: stature / heads, and the
        skull is drawn 2.12 radii tall."""
        src = read_renderer()
        self.assertRegex(src, r"headH=H/HEADS\[i\]")
        self.assertRegex(src, r"hr:headH/2\.12")

    def test_a_man_is_wider_at_the_shoulder_a_woman_at_the_hip(self):
        """Adult widths, as fractions of stature: a man's shoulders outgrow
        his hips; a woman's hips are about as wide as her shoulders."""
        src = read_renderer()
        m = re.search(r"var sh=lerp\(SH_FRAC\[ci\], fem\?([\d.]+):([\d.]+), dm\)\*H, "
                      r"hp=lerp\(HP_FRAC\[ci\], fem\?([\d.]+):([\d.]+), dm\)\*H", src)
        self.assertIsNotNone(m, "the shoulder and hip widths moved")
        f_sh, m_sh, f_hp, m_hp = map(float, m.groups())
        self.assertGreater(m_sh / m_hp, 1.15, "a man's shoulders are not wider than his hips")
        self.assertLess(abs(f_hp / f_sh - 1.0), 0.12, "a woman's hips are not about her shoulders")

    def test_the_figure_is_a_skeleton_with_a_skin(self):
        """Every joint of the rig has a parent, and the drawing is solved
        through it: the pose solver places hands and feet, the skeleton keeps
        the bones their length, the skin is painted around the bones."""
        src = read_renderer()
        m = re.search(r"var RIG_PARENT=\{(.*?)\};", src, re.S)
        self.assertIsNotNone(m, "the rig is gone")
        joints = set(re.findall(r"(\w+):", m.group(1)))
        for j in ("pelvis", "spine", "chest", "neck", "head", "clavL", "clavR",
                  "shL", "shR", "elbL", "elbR", "wriL", "wriR",
                  "hipL", "hipR", "kneeL", "kneeR", "ankL", "ankR"):
            self.assertIn(j, joints, f"the rig has no {j}")
        body = src.split("function drawSketch(")[1].split("\nfunction ")[0]
        self.assertIn("buildRig(", body, "the figure is not drawn from the rig")
        self.assertIn("function ik2(", src, "limbs are no longer solved")
        self.assertIn("paintForm(", body, "the skin is no longer painted")

    def test_a_woman_stands_shorter_than_a_man(self):
        """Adult men are about 7% taller than women; the drawing says so."""
        self.assertIn("STATURE[B.ab]*(fem?1-0.07*D.dm:1)", read_renderer())

    def test_the_body_reads_from_the_record(self):
        """BMI, strength, injury, pregnancy and hunger all reach the drawing
        and the sprite key, so a cached figure is never someone else's body."""
        src = read_renderer()
        key = src.split("function figureSprite(")[1].split("var sp=")[0]
        for field in ("B.fat", "B.mus", "B.hurt", "B.preg", "B.hungry", "B.ab"):
            self.assertIn(field, key, f"{field} is not in the sprite key")

    def test_children_never_get_genital_detail(self):
        """Every genital stroke sits behind the adult gate."""
        src = read_renderer()
        helper = src[src.index("function externalAnatomyVisible("):src.index("function drawSketch(")]
        self.assertIn("B.adult===true", helper)
        self.assertIn("!dress && !private_ && view!==2", helper)
        self.assertIn("if (!externalAnatomyVisible(", helper)
        self.assertIn("adult: Number.isFinite(a.age) && a.age>=18", src)

    def test_the_head_has_a_jaw(self):
        """A plain oval is an egg, not a head."""
        src = read_renderer()
        self.assertNotIn("g.ellipse(hcx, hcy, hr*0.88, hr,", src,
                         "the head is an ellipse again; it lost its jaw")
        self.assertIn("quadraticCurveTo", src)

    def test_a_pair_is_drawn_as_one_picture(self):
        """The owner asked for this by name. It was quietly deleted once."""
        src = read_renderer()
        self.assertIn("function drawMating(", src,
                      "the couple is no longer drawn as one picture")
        self.assertIn("function matingSprite(", src)
        self.assertIn("matingSprite(", src.split("function matingSprite(")[-1],
                      "the pair sprite is never used by the renderer")

    def test_the_walk_has_a_planted_foot(self):
        """A foot that slides on a sine wave is not a walk."""
        src = read_renderer()
        self.assertIn("function leg(p)", src,
                      "the stance/swing walk cycle is gone")
        self.assertIn("stance", src)
        self.assertIn("swing", src.lower())


class TestTheStandingBody(unittest.TestCase):
    """The canon a figure drawer checks a standing adult against (Loomis 1943):
    crotch at half height, knee a quarter of the way up, elbow at the waist,
    wrist at the crotch. Computed from the renderer's own tables, so a change
    to the rig that breaks the canon fails here."""

    def setUp(self):
        self.src = read_renderer()

    def num(self, pattern):
        m = re.search(pattern, self.src)
        self.assertIsNotNone(m, f"the rig moved: {pattern}")
        return float(m.group(1))

    def landmarks(self):
        H = 32.0
        heads = numbers_in(self.src, "HEADS")[7]
        leg_frac = numbers_in(self.src, "LEG_FRAC")[7]
        arm_frac = numbers_in(self.src, "ARM_FRAC")[7]
        head_h = H / heads
        sh_y = head_h * (1 + self.num(r"shY=headH\*\(1\+\(i<=1\?[\d.]+:([\d.]+)\)\)"))
        hip_y = H * (1 - leg_frac)
        leg = 31.2 - hip_y - 0.3
        thigh = leg * self.num(r"thigh:leg\*([\d.]+)")
        upper = arm_frac * H * self.num(r"upper:arm\*([\d.]+)")
        crotch = hip_y + head_h * self.num(r"crotch:headH\*([\d.]+)") * self.num(r"crotchY=hipY\+D\.crotch\*([\d.]+)")
        waist = sh_y + (hip_y - sh_y) * self.num(r"waY=shY\+\(hipY-shY\)\*([\d.]+)")
        shoulder = sh_y + 0.9
        return dict(H=H, crotch=crotch, knee=hip_y + 0.3 + thigh, elbow=shoulder + upper,
                    wrist=shoulder + arm_frac * H * 0.99, waist=waist)

    def test_crotch_at_half_height(self):
        L = self.landmarks()
        self.assertAlmostEqual(L["crotch"] / L["H"], 0.5, delta=0.04)

    def test_knee_a_quarter_from_the_ground(self):
        L = self.landmarks()
        self.assertAlmostEqual((L["H"] - L["knee"]) / L["H"], 0.25, delta=0.03)

    def test_elbow_at_the_waist_and_wrist_at_the_crotch(self):
        L = self.landmarks()
        self.assertLess(abs(L["elbow"] - L["waist"]), 1.5)
        self.assertLess(abs(L["wrist"] - L["crotch"]), 1.0)

    def test_standing_is_not_a_crouch(self):
        """The leg is exactly as long as hip to ankle, so a standing leg is
        straight; standing sets the rest pose (level pelvis, contrapposto)."""
        self.assertIn("leg=(31.2-hipY-0.3);", self.src)
        self.assertIn("P.rest=1; P.lean=0;", self.src)
        self.assertIn("var tilt=P.rest?", self.src)

    def test_hands_are_mittens_and_small_figures_have_their_own_drawing(self):
        body = self.src.split("function drawSketch(")[1].split("\nfunction ")[0]
        # The mittens decision stands at every size except the tightest rung,
        # where 2026.11.12.3 gave the rig real hands: a thumb off the forearm's
        # normal, and four tapered fingers from the knuckles out, gated on
        # s>=4. They are drawn as tapering quads along the hand's own axes,
        # never as straight-line spikes.
        finger_block = body.split("the fingers, from the knuckles out")
        self.assertTrue(len(finger_block) > 1, "the hand has no fingers at all")
        gated = finger_block[1].split("ink*0.9")[0]
        self.assertIn("s>=4", gated, "fingers must be gated to the tight rung")
        self.assertIn("quadraticCurveTo", finger_block[1],
                      "fingers must taper, not spike")
        self.assertNotIn("lineTo(fx+Math.cos", body,
                         "the old straight-line spikes returned")
        self.assertIn("function drawFar(", self.src)      # 10-26 px: silhouette first
        self.assertIn("function drawTiny(", self.src)     # under 10 px: an upright mark


class TestTheInstrumentStrip(unittest.TestCase):
    """The researcher's strip: eight gauges, both worlds on one scale, ticks
    where the literature gives one, and a note that says these are model
    readings. Its references are pinned so a tick cannot drift silently."""

    def gauges(self):
        src = read_renderer()
        block = src.split("var GAUGES=[")[1].split("\n];")[0]
        return re.findall(r'\{ key:"(\w+)", label:"([^"]+)"(?:, ticks:\[([^\]]*)\])?', block)

    def test_eight_gauges_in_order(self):
        keys = [k for k, _, _ in self.gauges()]
        self.assertEqual(keys, ["pop", "net", "inf", "brd", "clm", "snk", "food", "vio"])

    def test_reference_ticks_are_the_cited_ones(self):
        ticks = {k: [float(x) for x in t.split(",")] if t else [] for k, _, t in self.gauges()}
        self.assertEqual(ticks["net"], [0])
        # This legacy field divides different cohorts; survival references
        # would imply a comparison the observation cannot support.
        self.assertEqual(ticks["inf"], [])
        self.assertEqual(ticks["clm"], [1])
        self.assertEqual(ticks["snk"], [25, 60])         # even over four hoppers; Calhoun 1962
        self.assertEqual(ticks["vio"], [1, 524])         # Pinker 2011
        self.assertEqual(ticks["brd"], [])               # the extinction clock has no tick

    def test_every_note_says_it_is_a_model_reading(self):
        src = read_renderer()
        self.assertIn('var NOT_FINDINGS=" Model readings, not findings about people.";', src)
        self.assertIn("GAUGES[i].note+NOT_FINDINGS", src)

    def test_old_census_rows_are_tolerated(self):
        """Live saves carry 4-field rows; a missing column reads as null."""
        self.assertIn("r.length>i", read_renderer())

    def test_no_gradient_in_the_strip(self):
        src = read_renderer()
        block = src.split("// =========================================================== the instrument strip")[1].split("// =========================================================== god panel")[0]
        self.assertNotIn("Gradient(", block)


class TestTheWorldsAtWork(unittest.TestCase):
    """The owner's brief: we must SEE them survive — build, hunt, fish, farm,
    court, give birth, defend themselves — and see EDEN as a resort island."""

    def setUp(self):
        self.src = read_renderer()

    def test_huts_come_from_the_record_in_stages(self):
        self.assertIn("(u.huts||[]).forEach", self.src)
        body = self.src.split("function drawHut(")[1].split("\nfunction ")[0]
        self.assertIn("if (p<1){", body, "no construction stages")
        self.assertIn("P.hutdoor", body, "a finished hut has a door")
        self.assertNotIn("paintHut9", self.src, "the decorative camp hut is back")

    def test_encounters_are_drawn_and_filmed(self):
        for kind in ("deer_kill", "cat_hunt", "fought_off", "taken", "mauled"):
            self.assertIn(kind, self.src)
        self.assertIn("function drawEncounters(", self.src)
        self.assertIn("(u.encounters||[]).forEach", self.src.split("function pickShot(")[1])

    def test_carry_and_hunger_reach_the_body(self):
        self.assertIn("a.carry = p.length>12 ? (p[12]|0) : 0;", self.src)
        self.assertIn("a.hun = p.length>13 ? (p[13]|0) : -1;", self.src)
        key = self.src.split("function figureSprite(")[1].split("var sp=")[0]
        for f in ("B.carry", "B.gaunt", "B.infant"):
            self.assertIn(f, key)
        self.assertIn("function drawHeld(", self.src)

    def test_the_couple_is_drawn_from_the_rig(self):
        body = self.src.split("function drawMating(")[1].split("\nfunction ")[0]
        self.assertEqual(body.count("drawSketch("), 2, "the pair is not two rigged bodies")

    def test_watch_stands_with_a_spear(self):
        case = self.src.split("case A_WATCH:")[1].split("break; }")[0]
        self.assertNotIn("P.sit=1", case)
        self.assertIn("P.tool=1", case)

    def test_eden_is_a_resort_island(self):
        body = self.src.split("var EDEN_WORLD={")[1].split("\n};")[0]
        for part in ("a resort island in a calm, painted sea", "the dome's edge",
                     "buffet bars are painted per-frame", "loungers", "the pool"):
            self.assertIn(part, body)
        # the bars themselves moved out of the baked layer into the per-frame
        # occlusion merge (GRAPHICS.md §6 item 6a); the stools line lives on
        # in drawBuffetBar — pin both so a silent revert fails loudly
        self.assertIn("stools along the counter", self.src)

    def test_tree_crowns_occlude_in_the_people_order(self):
        # GRAPHICS.md §6 item 6b: the woods' crowns left the baked LAGOON
        # layer and are painted per-frame in the people's own back-to-front
        # order. The bake keeps only the low growth, the merge collects the
        # crowns with the bake's own predicate, keyed at the shadow's south
        # edge, and drawTree is reached only through the merge — pin the
        # whole chain so a silent revert fails loudly (the negative pin is
        # the baked layer no longer batching crowns into one pass)
        self.assertIn("var scrubs=[], palms=[], mangs=[];", self.src)
        self.assertIn("function drawTree(g, x, y, r, seed, tb){", self.src)
        self.assertIn("var occl=[], oi=0, tb=groundStep(ts);", self.src)
        self.assertIn("occl.push({y:tyd+0.35+tr*0.75, tree:[txd,tyd,tr,hash2(txd,tyd)]});", self.src)
        self.assertIn("else if (o.tree) drawTree(g, o.tree[0], o.tree[1], o.tree[2], o.tree[3], tb);", self.src)
        self.assertNotIn("for (i=0;i<trees.length;i+=3) crown(", self.src)

    def test_cross_tile_crowds_are_separated_before_the_ysort(self):
        # GRAPHICS.md §6 item 1 (second half): people who are NOT on the
        # same tile but whose drawn torsos still overlap are separated by
        # a display-only deterministic relaxation, run between the same-tile
        # fan and the y-sort. Eligibility excludes the lying (A_SLEEP,
        # A_MATE) and infants (stage===0) — the fan and the mats carry
        # them — and the pass writes nothing but nudge onto the actor.
        # Pin the chain so a silent revert fails loudly.
        self.assertIn("(function separateOverlapping(){", self.src)
        self.assertIn("if (dact===A_SLEEP||dact===A_MATE||b.stage===0) return;", self.src)
        self.assertIn("var push=Math.min(0.75,(a.w+b.w-Math.abs(ddx))/2+0.015);", self.src)
        self.assertIn("P.forEach(function(o){ o.a.nudge=o.n; });", self.src)
        # order: same-tile fan, then separation, then the y-sort
        fan = self.src.index("var crowd={};")
        sep = self.src.index("(function separateOverlapping(){")
        srt = self.src.index("list.sort(function(a,b){ return (a.y+a.nudgeY)-(b.y+b.nudgeY); });", fan)
        self.assertLess(fan, sep)
        self.assertLess(sep, srt)

    def test_crowd_members_share_one_sprite_per_visible_difference(self):
        # §6 item 1: a crowd member drawn at crowdScale < 1 shows no limb
        # difference, so the shared sprite cache keys on the drawn size
        # (s*crowdScale), not the nominal figure scale — otherwise a
        # packed crowd needs far more keys than the cache holds and the
        # safety valve wipes everything, every frame. Pin the gate so a
        # silent revert (nominal-scale keys) fails loudly.
        self.assertIn("var ds = s*(a.crowdScale||1);", self.src)
        self.assertIn("var vk = ds>=3 ? (a.v%20) : (ds>=2 ? (a.v%4) : (ds>=1.5 ? (a.v%2) : 0));", self.src)
        self.assertIn("var bk = ds>=2.5 ? bucket : Math.floor(bucket/4)*4;", self.src)

    def test_fit_wipes_the_sprite_cache_only_when_the_canvas_size_changes(self):
        # §6 item 1: fit() runs on every HUD reflow (ResizeObserver) — which
        # is what happens when the crowd grows and POP text wraps. The
        # shared sprite cache must die only with a canvas-size change.
        self.assertIn('var spriteCache={}, spriteCount=0, spriteBakeKey="";', self.src)
        self.assertIn('if (bakeKey !== spriteBakeKey){ spriteCache={}; spriteCount=0; spriteBakeKey=bakeKey; }', self.src)


class TestTheReader(unittest.TestCase):
    """The Book, its timeline, and the archive of the first run, in one reader."""

    def setUp(self):
        self.src = read_renderer()

    def test_the_timeline_is_a_log_scale_of_years_ago(self):
        self.assertIn('id="tltrack"', self.src)
        self.assertIn('role="slider"', self.src)
        self.assertIn("function tlX(at){ var ago=Math.max(0,-at); return 1-Math.log(1+ago)/Math.log(1+TL.max); }", self.src)
        self.assertIn("function tlChapterAt(", self.src)

    def test_the_first_run_opens_in_the_same_reader(self):
        self.assertIn('"archive/archive.json"', self.src)
        self.assertIn('id="archivebtn"', self.src)

    def test_a_page_never_cuts_its_last_block(self):
        self.assertIn("this.target.scrollHeight>this.target.clientHeight+1", self.src)


class TestTheMirror(unittest.TestCase):
    def test_the_mirror_is_identical(self):
        with open(RENDERER) as a, open(MIRROR) as b:
            self.assertEqual(a.read(), b.read(),
                             "web/index.html and docs/index.html have diverged")


class TestTheGesture(unittest.TestCase):
    """GRAPHICS.md §6 item 8: a standing gesture used to loop through 12
    positions — a stutter at close zoom, not motion. Both places that chose
    a bucket count for a non-walking pose must agree, and must not have
    quietly regressed back to the old number."""

    def test_both_bucket_sites_use_the_named_constant_not_the_old_number(self):
        src = read_renderer()
        self.assertIn('GESTURE_BUCKETS=24', src.replace(' ', ''))
        self.assertNotIn('WALK_BUCKETS:12', src)
        self.assertNotIn(':WALK_BUCKETS:12', src)
        self.assertIn('moving?WALK_BUCKETS:GESTURE_BUCKETS', src.replace(' ', ''))
        self.assertIn('WALK_BUCKETS:GESTURE_BUCKETS)', src.replace(' ', ''))


class TestTheFace(unittest.TestCase):
    """Manga-grade faces (MANGA_PLAN.md §B): every core activity maps to a
    readable expression — brows, lid, mouth — and the eye is layered."""

    def setUp(self):
        self.src = read_renderer()

    @unittest.skipUnless(shutil.which('node'), 'Node is a workbench-only viewer test runner')
    def test_every_activity_maps_to_a_readable_expression(self):
        body = self.src.split("function expressionOf(")[-1].split("\nfunction ")[0]
        js = ("var A_WALK=1,A_SLEEP=17,A_FIGHT=14,A_HUNT=3,A_SCOUT=19,A_EAT=12,"
              "A_TALK=7,A_WITHDRAW=13,A_GROOM=21,A_MATE=8,A_BIRTH=9;function expressionOf("
              + body +
              "\nvar acts=[A_SLEEP,A_FIGHT,A_HUNT,A_SCOUT,A_EAT,A_TALK,A_WITHDRAW,A_GROOM,A_MATE,A_BIRTH,A_WALK];"
              "\nvar out=acts.map(function(a){return expressionOf(a,{stage:2,hungry:false,gaunt:false},false,0);});"
              "\nvar ok=out.every(function(e){return e.length===4 && e[0]>=-1 && e[0]<=1"
              " && e[1]>=0 && e[1]<=1 && e[2]>=0 && e[2]<=5;});"
              "\nconsole.log(JSON.stringify({ok:ok, sleepLid:expressionOf(A_SLEEP,{},false,0)[1]}));")
        out = subprocess.run(['node', '-e', js], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        res = json.loads(out.stdout)
        self.assertTrue(res["ok"], "every core activity yields a valid [brow, lid, mouth, tilt]")
        self.assertEqual(res["sleepLid"], 0, "a sleeper's eyes are closed")

    def test_the_eye_is_layered_not_a_dot(self):
        body = self.src.split("function drawEyeProfile(")[-1].split("\nfunction ")[0]
        self.assertIn("iris", body)
        self.assertIn("pupil", body)

    def test_the_mouth_has_its_shapes(self):
        body = self.src.split("function drawMouthShape(")[-1].split("\nfunction ")[0]
        for shape in ("talking", "eating", "gritted", "downcast"):
            self.assertIn(shape, body, f"mouth shape '{shape}' missing")

    def test_hair_moves_as_hair(self):
        self.assertIn("strand clumps", self.src)


@unittest.skipUnless(shutil.which('node'), 'Node is a workbench-only viewer test runner')
class TestActualSocialContact(unittest.TestCase):
    def helper(self, expression):
        src = read_renderer()
        self.assertTrue('function contactPartner(' in src, 'Actual-contact helper missing')
        helper = src[src.index('function contactPartner('):src.index('function craftActivity(')]
        body = re.search(r'var AGE_BAND=\[[^;]+;', src).group(0) + src[src.index('function ageBand('):src.index('// The rig\'s measurements')]
        js = helper + body + '\nprocess.stdout.write(JSON.stringify(' + expression + '));'
        return json.loads(subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True).stdout)

    def test_bond_or_matching_actions_do_not_create_contact(self):
        self.assertEqual(self.helper("[contactPartner({},1,'mate'),contactPartner({social:{1:{kind:'mate',other:2,mutual:false,contact:false}}},1,'mate')]"), [0,0])

    def test_only_reciprocal_mutual_contact_links_the_actual_pair(self):
        self.assertEqual(self.helper("contactPartner({social:{1:{kind:'mate',other:3,mutual:true,contact:true},3:{kind:'mate',other:1,mutual:true,contact:true}}},1,'mate')"),3)

    def test_missing_arrival_wrong_partner_kind_and_asymmetric_contact_are_rejected(self):
        self.assertEqual(self.helper("[{kind:'mate',other:1,mutual:true,contact:false},{kind:'mate',other:9,mutual:true,contact:true},{kind:'groom',other:1,mutual:true,contact:true}].map(function(x){return contactPartner({social:{1:{kind:'mate',other:2,mutual:true,contact:true},2:x}},1,'mate');})"),[0,0,0])

    def test_pending_and_actual_labels_do_not_claim_an_encounter_from_a_bond(self):
        self.assertEqual(self.helper("[socialActivity({},1,8),socialActivity({},1,21),socialActivity({},1,7),socialActivity({social:{1:{kind:'mate',other:2,mutual:true,contact:true},2:{kind:'mate',other:1,mutual:true,contact:true}}},1,8)]"),['seeking a partner','seeking grooming contact','','mating'])

    def test_expanded_activity_counts_do_not_call_pending_intent_sex(self):
        src = read_renderer()
        contact = src[src.index('function contactPartner('):src.index('function craftActivity(')]
        tally = src[src.index('function doingHTML('):src.index("// The world's own facts")]
        js = contact + "var ACT_LABEL=[];" + tally + "process.stdout.write(JSON.stringify(doingHTML([[1,1,0,0,1,8],[1,1,0,1,2,8]],{})));"
        result = json.loads(subprocess.run(['node','-e',js], check=True,capture_output=True,text=True).stdout)
        self.assertIn('2 seeking a partner', result)
        self.assertNotIn('making love', result)
        self.assertNotIn('mating', result)

    def test_first_snapshot_populates_record_before_any_animation_frame(self):
        src = read_renderer()
        poll = src[src.index('function poll(){'):src.index('// 30 frames a second')]
        setup = "var called=false,received=null,packet={events:[],u:{eden:{iter:1,day:0,size:48,people:[],detail:{}},lagoon:{iter:1,day:0,people:[],detail:{}}}},polling=false,SNAP=false,state=null,pollSeq=0,snapBad=false,snapReady=false,worldInfo={},lagoonIter=1,edenSize=0,EM=6,actors6={},actors9={},heat9=null,ground={};var document={getElementById:function(id){return id==='research'?{hidden:true}:null;}};function fetchJSON(){return Promise.resolve(packet);}function hideFail(){}function syncActors(){}function keepDiary(){}function freshness(){}function updateStrip(){}function updateRecords(events){called=true;received=events;}function showFail(){}function updateTimeUI(){}"
        js = setup + poll + "poll();setTimeout(function(){process.stdout.write(JSON.stringify([called,received]));},0);"
        result = json.loads(subprocess.run(['node','-e',js],check=True,capture_output=True,text=True).stdout)
        self.assertEqual(result,[True,[]])

    def test_compact_ordinary_sleeping_selection_does_not_duplicate_activity(self):
        src = read_renderer()
        hud = src[src.index('function hudText('):src.index('function refreshHud(')]
        setup = "var width=390,selected=true,document={getElementById:function(){return {clientWidth:width};}},shots={},view={},hudExtra='';function whoInfo(){return selected?{name:'Ganga',act:'sleeping',craft:'',instruction:'',social:''}:null;}function escapeHTML(s){return String(s);}function doingHTML(){return '';}function statLine(){return '';}"
        js = setup + hud + "var u={phase:'innocence',tech:['preservation'],year:10,pop:25,tod:'night'};var compact=hudText(u,'l');width=720;var wide=hudText(u,'l');selected=false;var unselected=hudText(u,'l');process.stdout.write(JSON.stringify([compact,wide,unselected]));"
        result = json.loads(subprocess.run(['node','-e',js],check=True,capture_output=True,text=True).stdout)
        self.assertIn('GANGA', result[0])
        self.assertNotIn('SLEEPING', result[0])
        self.assertIn('SLEEPING', result[1])
        for html in (result[0], result[2]):
            for status in ('AGE OF PRESERVATION', 'POP 25', 'NIGHT'):
                self.assertIn(status, html)
        self.assertNotIn('GANGA', result[2])

    def test_unaccepted_intents_use_neutral_pose_without_breaking_walking(self):
        self.assertEqual(self.helper("[socialDrawAct({}, {id:1,act:8,moving:false,age:18}),socialDrawAct({}, {id:1,act:21,moving:false}),socialDrawAct({}, {id:1,act:8,moving:true,age:18}),socialDrawAct({social:{1:{kind:'mate',other:2,mutual:true,contact:true},2:{kind:'mate',other:1,mutual:true,contact:true}}},{id:1,act:8,moving:false,age:18})]"),[11,11,8,8])
        self.assertEqual(self.helper("[16,17,18,undefined].map(function(age){return socialDrawAct({social:{1:{kind:'mate',other:2,mutual:true,contact:true},2:{kind:'mate',other:1,mutual:true,contact:true}}},{id:1,act:8,moving:false,age:age});})"),[11,11,8,11])


@unittest.skipUnless(shutil.which('node'), 'Node is a workbench-only viewer test runner')
class TestRealTime(unittest.TestCase):
    """The default pace is a timelapse (GRAPHICS.md); Real-Time is the one
    mode that plays people at the walker's own tuned, believable speed —
    the button's name must not be a sped-up lie (see server.py /pace)."""

    def setUp(self):
        self.src = read_renderer()

    def test_default_mode_is_sped_up_and_realtime_plays_at_the_tuned_pace(self):
        body = self.src[self.src.index('var TIMELAPSE_SPEEDUP='):self.src.index('var actorClocks=')]
        js = (body +
              "var out={};timeMode='default';out.timelapse=timeSpeedup();"
              "timeMode='realtime';out.realtime=timeSpeedup();"
              "process.stdout.write(JSON.stringify(out));")
        result = json.loads(subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(result["realtime"], 1, "real time must not be quietly sped up")
        self.assertGreater(result["timelapse"], 1, "the default pace must read faster than a real walk")

    def test_the_walk_step_actually_applies_the_speedup(self):
        step = self.src[self.src.index('function updateActorsStep('):self.src.index('// ---- particles')]
        self.assertIn('timeSpeedup()', step, "the walk calculation stopped consulting the mode")

    def test_button_label_and_pressed_state_follow_the_server_not_a_guess(self):
        fn = self.src[self.src.index('function updateTimeUI(){'):self.src.index('document.getElementById("timebtn").addEventListener')]
        setup = ("var SNAP=false,timeMode='default',timePending=false;"
                 "function mkBtn(){return {disabled:false,title:'',textContent:'',_on:false,setAttribute:function(k,v){this[k]=v;},"
                 "classList:{toggle:function(name,v){this.own=v;}}};}"
                 "var btn=mkBtn();var document={getElementById:function(){return btn;}};")
        js = (setup + fn +
              "var out=[];updateTimeUI();out.push([btn.textContent,btn.classList.own,btn.disabled]);"
              "timeMode='realtime';updateTimeUI();out.push([btn.textContent,btn.classList.own,btn.disabled]);"
              "SNAP=true;updateTimeUI();out.push([btn.textContent,btn.disabled]);"
              "process.stdout.write(JSON.stringify(out));")
        result = json.loads(subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(result[0], ["REAL-TIME", False, False])
        self.assertEqual(result[1], ["CONTINUE", True, False])
        self.assertEqual(result[2], ["REAL TIME NOW", True], "a mirror has no server to ask; it must not offer a live toggle")


class TestContentSizedWorlds(unittest.TestCase):
    def setUp(self):
        self.src = read_renderer()

    def test_opening_one_world_cannot_impose_its_heading_height_on_the_other(self):
        fn = self.src[self.src.index('function alignWorldHeads(){'):self.src.index('function fit(){')]
        self.assertIn('el.style.minHeight=""', fn)
        self.assertNotIn('offsetHeight', fn)
        self.assertNotIn('height+"px"', fn)

    def test_console_reading_sizes_and_control_targets_do_not_shrink_to_fit(self):
        floors = {'.gauge .gl': 11, '.gw': 11, '.gv': 12, '#reclines': 12}
        for selector, floor in floors.items():
            rules = re.findall(re.escape(selector) + r"\s*\{([^}]+)\}", self.src)
            self.assertTrue(rules, selector)
            for rule in rules:
                match = re.search(r"font-size:\s*([\d.]+)px", rule)
                if match:
                    self.assertGreaterEqual(float(match.group(1)), floor, selector)
        controls = re.search(r"button\s*\{([^}]+)\}", self.src).group(1)
        self.assertIn('min-height:28px', controls)
        self.assertIn('min-width:28px', controls)
        self.assertNotIn('min-height:16px', self.src)
        self.assertIn('line-height:18px; font-size:12px', self.src)

    def test_current_unknown_yearling_ratio_does_not_reuse_historical_value(self):
        spec = self.src[self.src.index('{ key:"inf"'):self.src.index('{ key:"brd"')].strip().rstrip(',')
        last_fn = re.search(r'function last\(a\)\{[^\n]*', self.src).group(0)
        js = (last_fn + "var G=" + spec + ";var out=["
              "G.now({gauges:{infant_survival:null}},[1]),"
              "G.now({gauges:{infant_survival:0}},[1]),"
              "G.now({gauges:{infant_survival:.7}},[1]),"
              "G.now({gauges:{}},[1]),G.now({},[.7]),G.now({gauges:{}},[]),G.fmt(null)];"
              "process.stdout.write(JSON.stringify(out));")
        result = json.loads(subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(result, [None, 0, .7, 1, .7, None, '–'])

    def test_age_cohort_is_not_claimed_as_clinical_fertility(self):
        gauge = self.src[self.src.index('{ key:"brd"'):self.src.index('{ key:"clm"')]
        self.assertIn('16–45 COHORT', gauge)
        self.assertIn('not clinical fertility', gauge)
        self.assertIn('not an extinction rule', gauge)
        self.assertIn('col(rows,"breeders")', gauge)
        self.assertNotIn('at 0 there is no recovery', self.src)
        self.assertIn('aria-description', self.src)

    def test_stale_bundle_age_is_not_repeated_in_world_titles(self):
        block = self.src[self.src.index('var STALE_SEC='):self.src.index('function freshness(){')]
        js = ("var SNAP=true;Date.now=function(){return 2000000;};" + block +
              "snapReady=true;snapWall=800;var out=[mirrorNote()];snapWall=1940;out.push(mirrorNote());"
              "snapBad=true;out.push(mirrorNote());process.stdout.write(JSON.stringify(out));")
        result = json.loads(subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(result, ['', '  ·  1 MIN AGO', ''])
        self.assertIn('white-space:nowrap', re.search(r'(?m)^  \.pageind \{([^}]+)', self.src).group(1))
        self.assertIn('pagers.rec.label=function(i,n)', self.src)

    def test_parenthood_is_not_presented_as_an_actual_care_action(self):
        card = self.src[self.src.index('function paintCard('):self.src.index('function alignWorldHeads(){')]
        self.assertIn('if (w.flags&8)  bits.push("has a child under 3")', card)
        self.assertNotIn('bits.push("minding an infant")', card)
        self.assertIn('temper\\u00a0', card)
        self.assertIn('self\\u2011control\\u00a0', card)

    def test_phone_clock_has_a_compact_label_and_full_accessible_meaning(self):
        fn = self.src[self.src.index('function updateTimeUI(){'):self.src.index('document.getElementById("timebtn").addEventListener')]
        setup = ("var window={innerWidth:390},SNAP=false,timeMode='default',timePending=false;"
                 "var btn={classList:{toggle:function(){}},setAttribute:function(k,v){this[k]=v;}};"
                 "var document={getElementById:function(){return btn;}};")
        js = (setup + fn + "var out=[];updateTimeUI();out.push([btn.textContent,btn['aria-label']]);"
              "SNAP=true;updateTimeUI();out.push([btn.textContent,btn.disabled,btn['aria-label']]);"
              "process.stdout.write(JSON.stringify(out));")
        result = json.loads(subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(result[0][0], '1×')
        self.assertIn('Slow the world', result[0][1])
        self.assertEqual(result[1][:2], ['TIME', True])
        self.assertIn('instrument', result[1][2])


@unittest.skipUnless(shutil.which('node'), 'Node is a workbench-only viewer test runner')
class TestRecordedActorMotion(unittest.TestCase):
    def probe(self, code):
        src = read_renderer()
        block = src[src.index('function syncActors('):src.index('// ---- particles')]
        setup = ("var actors6={},actors9={},terr9=null,tick=0,timeMode='realtime';"
                 "var A_WALK=1,A_FORAGE=2,A_HUNT=3,A_SCOUT=19;"
                 "function actor(act,x,y,tx,ty){return {id:1,x:x,y:y,tx:tx,ty:ty,act:act,"
                 "ltx:tx,lty:ty,wk_:{pace:.03,stride:.7,ph0:0},vx:0,vy:0,dist:0,wait:0,face:1,eface:1};}")
        js = setup + block + code
        return json.loads(subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True).stdout)

    def test_stationary_recorded_actions_cut_to_new_record_instead_of_walking(self):
        result = self.probe("var out=[8,9,10,11,12,13,17,21,22].map(function(act){var a=actor(act,1,1,4,1);"
                            "a.vx=.2;actors6={1:a};updateActorsStep(actors6,null,8);return [a.x,a.y,a.act,a.moving,a.vx];});"
                            "process.stdout.write(JSON.stringify(out));")
        for act, row in zip([8,9,10,11,12,13,17,21,22], result):
            self.assertEqual(row, [4,1,act,False,0])

    def test_lagoon_water_and_dry_diagonal_corner_gaps_are_not_walked(self):
        result = self.probe("var out=[];for(var diagonal of [false,true]){terr9=Array.from({length:6},()=>Array(6).fill(0));"
                            "terr9[1][2]=2;if(diagonal)terr9[2][1]=2;var a=actor(1,1,1,diagonal?3:4,diagonal?3:1);"
                            "actors9={1:a};updateActorsStep(actors9,null,6);out.push([a.x,a.y,a.moving,a.act]);}"
                            "process.stdout.write(JSON.stringify(out));")
        self.assertEqual(result, [[4,1,False,1],[3,3,False,1]])

    def test_missing_lagoon_terrain_is_not_permission_to_invent_a_route(self):
        result = self.probe("var a=actor(1,1,1,4,1);actors9={1:a};updateActorsStep(actors9,null,6);"
                            "process.stdout.write(JSON.stringify([a.x,a.moving,a.act]));")
        self.assertEqual(result, [4,False,1])

    def test_known_dry_recorded_walk_keeps_easing_and_distance_driven_phase(self):
        result = self.probe("terr9=Array.from({length:6},()=>Array(6).fill(0));var a=actor(1,1,1,4,1);actors9={1:a};"
                            "for(var i=0;i<30;i++)updateActorsStep(actors9,null,6);"
                            "process.stdout.write(JSON.stringify([a.x,a.y,a.moving,a.act,a.walkc]));")
        self.assertGreater(result[0], 1)
        self.assertLess(result[0], 4)
        self.assertEqual(result[1:4], [1,True,1])
        self.assertGreater(result[4], 0)




@unittest.skipUnless(shutil.which('node'), 'Node is a workbench-only viewer test runner')
class TestDisplayLight(unittest.TestCase):
    def light(self, mode, days):
        src=read_renderer()
        helper=src[src.index('function displayLight('):src.index('// ---- the palette lives')]
        js='var timeMode='+json.dumps(mode)+';'+helper+';process.stdout.write(JSON.stringify('+json.dumps(days)+'.map(day=>displayLight({day,part:0,tod:"night",night:true}))));'
        return json.loads(subprocess.run(['node','-e',js],check=True,capture_output=True,text=True).stdout)

    def test_four_cycles_per_year_with_daylight_at_day_and_dark_at_night(self):
        a=self.light('default',[0,22.5,45,67.5,90,112.5,157.5,247.5,337.5,360])
        self.assertEqual(a[1]['tod'],'day');self.assertEqual(a[1]['dark'],0)
        self.assertEqual(a[3]['tod'],'night');self.assertEqual(a[3]['dark'],1)
        self.assertEqual(a[0],a[4]);self.assertEqual(a[0],a[-1])
        for i in [6,7,8]:self.assertEqual(a[i]['dark'],1)

    def test_slow_mode_uses_actual_recorded_light(self):
        a=self.light('realtime',[0,22.5,67.5])
        self.assertTrue(all(v['tod']=='night' and v['dark']==1 for v in a))

    def test_hearth_camera_resolves_a_whole_person(self):
        self.assertEqual(numbers_in(read_renderer(),'RUNG_PX'),[6,18,84])




@unittest.skipUnless(shutil.which('node'), 'Node is a workbench-only viewer test runner')
class TestClinicalAnatomy(unittest.TestCase):
    def evaluate(self, expression):
        src=read_renderer()
        tables=src[src.index('var AGE_BAND='):src.index('// The skeleton.')]
        body=src[src.index('function ageBand('):src.index('// The rig\'s measurements')]
        helper=src[src.index('function externalAnatomyVisible('):src.index('function drawSketch(')]
        js=tables+body+'var INK_SOFT="black";'+helper+';process.stdout.write(JSON.stringify('+expression+'));'
        return json.loads(subprocess.run(['node','-e',js],check=True,capture_output=True,text=True).stdout)

    def test_unknown_nonfinite_and_minor_ages_never_enable_external_detail(self):
        got=self.evaluate("[undefined,null,NaN,Infinity,-1,0,6,12,17,17.999,18,30,70].map(age=>externalAnatomyVisible(bodyOf({age}),1,4,'',false))")
        self.assertEqual(got,[False]*10+[True]*3)

    def test_clothing_private_actions_back_view_and_small_scale_occlude(self):
        got=self.evaluate("[['',false,1,4],['swim',false,1,4],['hide',false,1,4],['fur',false,1,4],['',true,1,4],['',false,2,4],['',false,1,1]].map(([dress,private_,view,s])=>externalAnatomyVisible(bodyOf({age:30}),view,s,dress,private_))")
        self.assertEqual(got,[True]+[False]*6)

    def test_actual_painter_stops_before_any_canvas_call_for_a_minor(self):
        got=self.evaluate("(()=>{let calls=0;const g=new Proxy({},{get:()=>()=>{calls++},set:()=>true}),J={pelvis:[0,16]},D={hpW:3,crotch:1,headH:4};let minor=drawExternalAnatomy(g,J,D,bodyOf({age:17}),0,1,4,'',false,.3),before=calls;let adult=drawExternalAnatomy(g,J,D,bodyOf({age:30}),1,1,4,'',false,.3);return {minor,before,adult,calls};})()")
        self.assertFalse(got['minor']);self.assertEqual(got['before'],0)
        self.assertTrue(got['adult']);self.assertGreater(got['calls'],0)


if __name__ == "__main__":
    unittest.main()
