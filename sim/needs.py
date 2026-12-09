"""Needs, places, and one decision loop for both worlds.

Before this, each world had its own assigner: a roulette of activity
*labels*, weighted by crowd and shortfall. The food arrived because there
were adults, not because anyone went and got it. Hunger was a property of
the band and not of a person. The big cat was a number in a dictionary and
the hunt was a roll against it.

This is the other way round. A person has a body with meters. The world
has places with things in them. The person perceives what is within
reach, scores what it could do against what it needs and what the doing
would cost, commits, and the world changes when the work is done.

Both worlds run the same loop. What differs is the **condition**: how much
food is around, how crowded it is, how violent, what the floor of
technology is, whether you have to work for your dinner. EDEN's food is
provisioned — that is the premise of the experiment and it is not a bug.
LAGOON's food is wild, and it only arrives if somebody goes and gets it.

Standard library only, like the engine.
"""

import random
from typing import Optional
import skills
import learning
import encounters
import drives

# The number of parts in a day. The engine owns the truth of this; it is
# repeated here so that this module stands alone.
PARTS_PER_DAY = 4

# ---- meters -------------------------------------------------------------
# Hunger is the old one: 0 is fed, 40 is death. Energy and solitude are
# new, and both are personal — you cannot be tired on someone else's
# behalf, which is the whole point.

HUNGER_MAX = 40.0        # at this, the person dies
ENERGY_MAX = 1.0
SOLITUDE_MAX = 1.0

HUNGER_PER_DAY = 0.9     # how fast an empty belly comes back
ENERGY_PER_WORK = 0.055  # a day of work costs this much
ENERGY_PER_TRAVEL = 0.012
ENERGY_PER_SOCIAL = 0.008
SLEEP_PER_PART = 0.2     # one night's sleep gives back three days of work
INTIMACY_DAYS = 7.0     # illustrative time to full personal social urgency
INTIMACY_WEIGHT = 1.5   # competes with work; not a fitted reproductive rate
SOLITUDE_PER_DAY = 0.05  # isolation, if you are alone
SOLITUDE_CROWDED = 0.02  # and the pressure of too many people, if you are not

# ---- conditions ---------------------------------------------------------
# The two sealed worlds. Same people, same decision function; different
# conditions. Everything that used to be a separate story script lives
# here as a number.

CONDITIONS = {
    "EDEN": {
        "food": "provisioned",     # the resort fills the hoppers. It is free.
        "abundance": 1.0,          # how much a site gives
        "crowding": 1.0,           # how many share a space
        "violence": 0.45,          # how often a quarrel becomes a killing
        "tech_floor": ["fire", "stone_tools"],
        "must_work_to_eat": False,  # no: that is the whole point of EDEN
        "night_sleep": 0.75,       # share of the unurgent who turn in
        "work_drive": 0.0,         # nothing to build: the resort is finished
        "comfort_eat": 0.5,        # appetite fills a day nothing else fills
        "social": 1.5,             # how much a person wants company
        "posts": True,             # are there posts to keep?
        "party": False,            # do people work in parties?
        "mate": "free",            # free of bonds, or only with a partner
        "fight": 0.6,              # how readily a quarrel becomes a fight
    },
    "LAGOON": {
        "food": "wild",
        "abundance": 0.45,
        "crowding": 0.3,
        "violence": 1.0,
        "tech_floor": [],
        "must_work_to_eat": True,
        "night_sleep": 0.85,
        "work_drive": 0.6,
        "comfort_eat": 0.0,
        "social": 1.1,
        "posts": False,
        "party": True,
        "mate": "bonded",
        "fight": 0.0,      # LAGOON's violence is resolved by its own law
    },
}

HUNGRY = 14.0            # hunger at which food is all a body wants
CROWD_FACES = 8.0        # faces within five paces that still feel like company

# How far a person will walk for a meal, in tiles. LAGOON is a big island
# and food is scarce in it; EDEN's bars are close and always there.
REACH = {"EDEN": 18, "LAGOON": 26}

# A meal, and what it costs the body to eat it.
MEAL = 12.0              # hunger removed per meal
MEAL_CARRY = 24.0        # how much one trip brings home
CARRY_PER_DAY = 8.0      # what a worker brings back for the camp


def _cos(deg):
    import math
    return math.cos(math.radians(deg))


def _sin(deg):
    import math
    return math.sin(math.radians(deg))


def _age(u, p):
    """Age in years. A person carries a birth day, not an age."""
    return (u.get("day", 0) - p.get("b", 0)) / 360.0


def near_count(u, p):
    """How many others are within about five paces: the 3x3 block of
    4-tile cells around this person, from the tick's density grid."""
    dens = (u.get("_ctx") or {}).get("dens")
    if dens is None:
        return sum(1 for q in u.get("people", []) if q is not p
                   and abs(q.get("x", 0) - p.get("x", 0)) <= 5
                   and abs(q.get("y", 0) - p.get("y", 0)) <= 5)
    gx, gy = p.get("x", 0) >> 2, p.get("y", 0) >> 2
    n = sum(dens.get((gx + dx) * 4096 + gy + dy, 0) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    return max(0, n - 1)


TERRITORY_RADIUS = 2     # a nest box's own footprint: close enough to be "at the door"


def household_of(p, q):
    """Partner, parent, child, or a fellow holder of the same box — a
    condo's co-occupants are cohabitants, not intruders on each other,
    however they are or are not related."""
    return (q["id"] in (p.get("p"), p.get("mom"), p.get("dad"))
            or q.get("mom") == p["id"] or q.get("dad") == p["id"]
            or (p.get("box", -1) is not None and p.get("box", -1) >= 0
                and q.get("box") == p.get("box")))


def home_intrusion(u, p):
    """Is one of the placeless standing at this person's own box right now?

    A box used to lower its holder's fight-weight uniformly, everywhere, all
    the time — Calhoun's own territorial males did the opposite: they
    defended their own ground against the *dispossessed* and left everyone
    else alone (RESEARCH.md line 30: "surplus males, with nowhere to
    emigrate... became hyperaggressive"; "covered in wounds from sporadic
    attacks" describes the placeless victims, not the holders). The
    intrusion this answers is specifically from that surplus population, not
    from a neighbor in the next box over, and not from a child — audited
    2026-12-09, three times over. A first version flagged ANY non-household
    stranger nearby, and a tightly packed layout (Calhoun's own 256 boxes on
    this pen's 48 tiles put neighboring holders 0-1 tiles apart —
    tools/sweep.py --study calhoun) meant every box-holder was "intruding"
    on their own neighbors, collapsing the population regardless of
    architecture. Restricting the trigger to the placeless helped, but a
    120-year check still showed fights climbing into the tens of thousands:
    every child is "placeless" too (nobody claims a box before
    `minds.ADULT_AGE`), and children are mobile. Restricting further to
    placeless *adults* still wasn't enough: confirmed empirically (a
    synthetic one-wanderer check against the real 256-box layout) that a
    single placeless adult standing at one spot reads as "at the door" of
    **eight** different holders at once, since that many boxes sit within
    TERRITORY_RADIUS of each other there — the same density that broke the
    first version, one remove later. The fix is to ask the question the
    right way round: not "is a placeless adult within range of MY box" but
    "of every box in the pen, is MINE the one nearest to them" — a wanderer
    is always at exactly one door, never several, however densely the boxes
    are packed. This is still the one check that lets box count and
    spacing — the architecture the Ramsden & Adams critique says should
    matter (STUDY.md's five-pen sweep; RESEARCH.md:37d, 204) — change
    anything at all: a tight pen leaves less open floor for that surplus to
    mill in unseen, so they end up at someone's nearest door more often.
    """
    if u.get("kind") != "EDEN" or p.get("box") is None or p["box"] < 0:
        return False
    hx, hy = p.get("hx"), p.get("hy")
    if hx is None or hy is None:
        return False
    if abs(p.get("x", 0) - hx) > TERRITORY_RADIUS or abs(p.get("y", 0) - hy) > TERRITORY_RADIUS:
        return False                                        # not home right now
    import minds
    from engine import eden_design
    boxes = eden_design(u)["boxes"]
    adult_years = minds.ADULT_AGE / 360.0
    for q in u.get("people", []):
        if q is p or q.get("w") or household_of(p, q):
            continue
        if q.get("box") is not None and q["box"] >= 0:
            continue                                        # a holder, not the surplus
        if _age(u, q) < adult_years:
            continue                                         # a child, not the surplus
        qx, qy = q.get("x", 0), q.get("y", 0)
        if abs(qx - hx) > TERRITORY_RADIUS or abs(qy - hy) > TERRITORY_RADIUS:
            continue
        nearest = min(range(len(boxes)), key=lambda i: (boxes[i][0] - qx) ** 2 + (boxes[i][1] - qy) ** 2)
        if nearest == p["box"]:
            return True
    return False


def cond_of(u):
    return CONDITIONS.get(u.get("kind", "LAGOON"), CONDITIONS["LAGOON"])


# ---- places -------------------------------------------------------------

def make_sites(u, rng=None, camps=None):
    """The places in this world that hold food, and how much is in them.

    LAGOON gets wild places: berries in the woods, fish in the shallows,
    game in the deep woods. EDEN gets the four hoppers, which the resort
    keeps filled — that is the condition of the world, and it is written
    down as one rather than left to look like a coincidence.
    """
    rng = rng or random.Random(u.get("seed", 69))
    if u.get("kind") == "EDEN":
        from engine import hoppers, eden_size
        sites = []
        for i, (hx, hy) in enumerate(hoppers(u)):
            sites.append({"x": hx, "y": hy, "kind": "hopper", "left": 900.0,
                          "max": 900.0, "regrow": 0.0, "provisioned": True,
                          "id": i})
        return sites
    # Physical patches belong to the land, not to camps or their RNG.
    # One representative patch per habitat cell bounds local food; a new
    # settlement can reach an existing stock but cannot create another one.
    from engine import terrain_of
    terr = terrain_of(u)
    n = len(terr)
    sites = []
    for by in range(2, n - 2, 8):
        for bx in range(2, n - 2, 8):
            woods, shores = [], []
            for y in range(by, min(by + 8, n - 2)):
                for x in range(bx, min(bx + 8, n - 2)):
                    if terr[y][x] in (1, 5):       # woods and the hillcountry
                        woods.append((x, y))
                    if terr[y][x] == 3 and any(terr[y+dy][x+dx] == 2
                            for dx, dy in ((1,0), (-1,0), (0,1), (0,-1))):
                        shores.append((x, y))
            for spots, kind, amount, regrow in ((woods, "plants", 90., 3.),
                                               (shores, "fish", 120., 2.)):
                if spots:
                    x, y = spots[len(spots)//2]
                    sites.append({"x": x, "y": y, "kind": kind, "left": amount,
                                  "max": amount, "regrow": regrow, "provisioned": False})
    sites.extend(water_sources(u))
    return sites


def water_sources(u):
    """Inland rain-fed freshwater banks, separately identified from saltwater.

    Their sites abstract small catchments/seeps on dry land; they do not
    change saved terrain or claim a hydrological survey. Rainfall replenishes
    a finite shared reserve, which a person must visit to drink or fetch.
    """
    from engine import terrain_of
    terr = terrain_of(u)
    n = len(terr)
    sites = []
    for by in range(2, n-2, 24):
        for bx in range(2, n-2, 24):
            candidates = [(x, y) for y in range(by, min(by+24, n-2))
                          for x in range(bx, min(bx+24, n-2))
                          if terr[y][x] in (0, 1, 5) and all(
                              terr[y+dy][x+dx] != 2 for dx,dy in
                              ((2,0),(-2,0),(0,2),(0,-2)))]
            if candidates:
                # the hill country catches the rain: a bank prefers a
                # hillside seep, otherwise the ground closest to the cell
                x, y = min(candidates,
                           key=lambda q: ((q[0]-bx-12)**2 + (q[1]-by-12)**2)
                                         - (400 if terr[q[1]][q[0]] == 5 else 0))
                sites.append({"x":x, "y":y, "kind":"water", "left":180.,
                              "max":180., "regrow":24., "provisioned":False})
    return sites


def reconcile_sites(u):
    """Repair legacy per-camp duplicates without refilling depleted stocks."""
    if u.get("resource_version") == 2:
        return
    merged = {}
    from engine import terrain_of
    terr = terrain_of(u)
    n = len(terr)
    for source in u.get("sites") or []:
        s = dict(source)
        x,y,kind = s["x"],s["y"],s["kind"]
        if kind == "game":
            continue
        if kind == "fish" and not (1 <= x < n-1 and 1 <= y < n-1 and
                terr[y][x] != 2 and any(terr[y+dy][x+dx] == 2
                  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))):
            continue
        key = (x,y,kind)
        s.pop("st", None)
        if key in merged:
            merged[key]["left"] = min(merged[key]["left"], s["left"])
        else:
            merged[key] = s
    if merged or u.get("sites"):
        for s in water_sources(u):
            merged.setdefault((s["x"],s["y"],s["kind"]), s)
        u["sites"] = list(merged.values())
    else:
        u["sites"] = make_sites(u)
    u["resource_version"] = 2


FARM_YIELD = 10.0        # what a worked field gives back in a growing day
FARM_HOLD = 160.0        # what a field holds at harvest


def ensure_sites(u, rng=None):
    if u.get("kind") == "EDEN":
        from engine import hoppers
        actual = [(s['x'],s['y']) for s in u.get('sites') or [] if s['kind'] == 'hopper']
        if actual != list(hoppers(u)):
            u["sites"] = make_sites(u, rng)
    else:
        reconcile_sites(u)
    # every tilled field is a place that holds food once it is sown
    have = {(s["x"], s["y"]) for s in u["sites"] if s["kind"] == "farm"}
    for fx, fy in u.get("farms") or []:
        if (fx, fy) not in have:
            u["sites"].append({"x": fx, "y": fy, "kind": "farm", "left": 0.0,
                               "max": FARM_HOLD, "regrow": FARM_YIELD,
                               "provisioned": False, "worked": None})
    return u["sites"]


def regrow_sites(u, days=1):
    """Wild places come back. Slowly, and not in EDEN, which is provisioned.

    And not evenly: in the lean season the groves do not fill, which is
    why a year has a hungry half and a fed half. The season is the
    world's, not the band's.
    """
    from engine import lagoon_season
    plant_mult, fish_mult, winter = lagoon_season(u.get("day", 0), u.get("terrain_version", 1) >= 2)
    dry = 0.3 if u.get("drought", 0) > 0 else 1.0
    for s in u.get("sites") or []:
        if s.get("provisioned"):
            continue
        season = fish_mult if s["kind"] == "fish" else plant_mult
        k = season * (dry if s["kind"] in ("plants", "farm", "water") else 1.0)
        if s["kind"] == "farm":
            # a field grows only if it was worked: tending is the sowing
            k *= 1.0 if s.get("worked") is not None and s["worked"] >= u.get("day", 0) - 30 else 0.0
            k *= 0.25 if season < 1.0 else 1.0
        s["left"] = min(s["max"], s["left"] + s["regrow"] * days * k)


SIGHT = 6                  # tiles; an illustrative perception radius
MEMORY_SITES = 24           # bounded personal notes, never inherited
MEMORY_TRAIL = 12


def _remember(u, p, site, gained=None):
    memory = p.setdefault('experience', {'sites': [], 'trail': []})
    notes = memory['sites']
    key = site['x'], site['y'], site['kind']
    note = next((m for m in notes if (m['x'], m['y'], m['kind']) == key), None)
    if note is None:
        note = {'x': key[0], 'y': key[1], 'kind': key[2], 'visits': 0, 'gained': None}
    else:
        notes.remove(note)
    note.update(left=float(site['left']), max=float(site['max']), seen_day=u.get('day', 0))
    note.update(origin=p['id'], via=None, heard_day=None, path=[p['id']])
    if gained is not None:
        note['gained'] = float(gained)
        note['visits'] += 1
    notes.append(note)
    del notes[:-MEMORY_SITES]


REPORT_AGE = 90             # model days; illustrative communication limits
REPORT_HOPS = 3
CONTACT_RADIUS = 4


def capture_contact(u, p):
    """Freeze knowledge at a completed social act, before movement/reassignment."""
    import minds
    if (p.get('a') not in (minds.A_TALK, minds.A_GROOM) or p.get('w') or p.get('ab')
            or _age(u,p) < 3 or (p['x'],p['y']) != (p.get('tx'),p.get('ty'))):
        return None
    if p.get('a') == minds.A_GROOM:
        from engine import terrain_of
        terrain = terrain_of(u) if u.get('kind') == 'LAGOON' else None
        if encounters.capture(u,p,{q['id']:q for q in u.get('people',[])},u.get('parts',0),terrain) is None:
            return None
    observe_sites(u,p)
    return {'id':p['id'], 'x':p['x'], 'y':p['y'], 'skills':_skill_snapshot(p),
            'request':dict(p['learning']) if p.get('learning') else None,
            'offer':dict(p['teaching']) if p.get('teaching') else None, 'notes':[
        dict(n, path=list(n.get('path',[p['id']]))) for n in p['experience']['sites']]}


def exchange(u, contacts, events=None):
    """One report per listener/day, using frozen contacts: never a same-part cascade.

    Neither inventories nor technology are consulted to verify distant claims.
    Original observation time survives every retelling; heard time is separate.
    """
    living = {p['id']:p for p in u.get('people',[]) if not p.get('w') and not p.get('ab')}
    contacts = {c['id']:c for c in contacts if c is not None and c['id'] in living}
    grid = {}
    for c in contacts.values():
        grid.setdefault((c['x']//4)*4096+c['y']//4, []).append(c)
    from engine import terrain_of
    terr = terrain_of(u) if u.get('kind') == 'LAGOON' and contacts else None
    day = u.get('day',0)
    lesson_frames = list(u.pop('_demos', []))
    for pid in sorted(contacts):
        listener, at = living[pid], contacts[pid]
        memory = listener['experience']
        can_report = memory.get('heard_on') != day
        own = {(n['x'],n['y'],n['kind']):n for n in memory['sites']}
        best = None
        gx,gy = at['x']//4,at['y']//4
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                for speaker in grid.get((gx+dx)*4096+gy+dy,()):
                    if speaker['id'] == pid:
                        continue
                    x,y = speaker['x']-at['x'], speaker['y']-at['y']
                    if x*x+y*y > CONTACT_RADIUS**2:
                        continue
                    # Direct dry segment, not a global land-component shortcut
                    # across a nearby lagoon/strait. No occlusion model implied.
                    steps = max(abs(x),abs(y),1)
                    if terr is not None:
                        cells = [(round(at['x']+x*i/steps),round(at['y']+y*i/steps)) for i in range(steps+1)]
                        if any(terr[cy][cx] == 2 for cx,cy in cells):
                            continue
                        if any(ax != bx and ay != by and (terr[ay][bx] == 2 or terr[by][ax] == 2)
                               for (ax,ay),(bx,by) in zip(cells,cells[1:])):
                            continue
                    lesson_frames.append((speaker,[at]))
                    if not can_report:
                        continue
                    for note in speaker['notes']:
                        path = note.get('path',[speaker['id']])
                        age = day-note['seen_day']
                        if pid in path or len(path) > REPORT_HOPS or not 0 <= age <= REPORT_AGE:
                            continue
                        previous = own.get((note['x'],note['y'],note['kind']))
                        if previous is not None and previous['seen_day'] >= note['seen_day']:
                            continue
                        priority = (note['seen_day'], -len(path), -speaker['id'])
                        if best is None or priority > best[0]:
                            best = priority,speaker['id'],note
        if best is None:
            continue
        _, speaker, note = best
        previous = own.get((note['x'],note['y'],note['kind']))
        # A report is not a personal harvest. Preserve only the listener's
        # own use counters, and never refresh its original observation date.
        received = {k:note[k] for k in ('x','y','kind','left','max','seen_day')}
        received.update(origin=note.get('origin',speaker),via=speaker,heard_day=day,
                        path=list(note.get('path',[speaker]))+[pid],
                        visits=previous.get('visits',0) if previous else 0,
                        gained=previous.get('gained') if previous else None)
        if previous is not None:
            memory['sites'].remove(previous)
        elif len(memory['sites']) >= MEMORY_SITES:
            oldest = min(memory['sites'],key=lambda n:n['seen_day'])
            if oldest['seen_day'] >= received['seen_day']:
                continue
            memory['sites'].remove(oldest)
        memory['sites'].append(received)
        memory['heard_on'] = day
    _teach_frames(u, lesson_frames, events)


def observe_sites(u, p):
    """Only nearby, connected resources become personal observations.

    Notes copy numbers, not live site references. Their stock estimates remain
    stale when the person leaves. A trail records actual positions, not plans.
    """
    memory = p.setdefault('experience', {'sites': [], 'trail': []})
    trail = memory['trail']
    x, y = p.get('x', 0), p.get('y', 0)
    if not trail or (x-trail[-1][0])**2 + (y-trail[-1][1])**2 >= 9:
        trail.append([x, y])
        del trail[:-MEMORY_TRAIL]
    from engine import terrain_of, same_land
    terr = terrain_of(u) if u.get('kind') == 'LAGOON' else None
    sites = u.get('sites') or []
    cache = u.get('_perception_grid')
    if cache is None or cache[0] is not sites or cache[1] != len(sites):
        grid = {}
        for site in sites:
            grid.setdefault((site['x']//8)*4096+site['y']//8, []).append(site)
        cache = (sites, len(sites), grid)
        u['_perception_grid'] = cache
    local = (site for dx in (-1,0,1) for dy in (-1,0,1)
             for site in cache[2].get((x//8+dx)*4096+y//8+dy, ()))
    for site in local:
        if ((site['x']-x)**2 + (site['y']-y)**2 <= SIGHT*SIGHT
                and (terr is None or same_land(terr, x, y, site['x'], site['y']))):
            _remember(u, p, site)
    st = camp_of(u,p)
    if st is not None and at_camp(u,p):
        if _age(u,p) >= 3 and p.get('skill_day') != u.get('day',0):
            artifacts = [('fire',fire_lit(u,st)), ('shelter',any(h.get('done') for h in st.get('huts',[]))),
                         ('preservation',st.get('prepared',0.) > 0),
                         ('granary',built(st,'granary')), ('writing',built(st,'writing'))]
            for tech,exists in artifacts:
                if exists and skills.expose(p,tech,u.get('day',0),basis='artifact'):
                    p['skill_day'] = u.get('day',0)
                    break
        memory['camp'] = {k:st.get(k,0.) for k in ('x','y','store','water','mouths')}


def known_camp(u, p):
    st = camp_of(u,p)
    if st is None:
        return None
    if at_camp(u,p):
        return st
    memory = p.get('experience',{}).get('camp') or {}
    return memory if (memory.get('x'),memory.get('y')) == (st['x'],st['y']) else {}


def known_sites(u, p, kind, reach, empty=False):
    """Belief views for planning; distant physical stocks are never consulted.

    Old quantities tend toward uncertainty, not knowledge of regrowth. An
    empty remembered patch may be checked again after seven model days.
    """
    observe_sites(u, p)
    from engine import terrain_of, same_land
    terr = terrain_of(u) if u.get('kind') == 'LAGOON' else None
    for note in p['experience']['sites']:
        if note['kind'] != kind:
            continue
        d2 = (note['x']-p['x'])**2 + (note['y']-p['y'])**2
        if d2 >= reach*reach or (terr is not None and not same_land(terr, p['x'], p['y'], note['x'], note['y'])):
            continue
        age = max(0, u.get('day', 0)-note['seen_day'])
        if not empty and note['left'] <= 0 and age < 7:
            continue
        belief = dict(note)
        certainty = 30.0/(30.0+age)
        belief['left'] = note['left']*certainty + note['max']*.25*(1-certainty)
        belief['left'] /= 1.+.25*max(0,len(note.get('path',[p['id']]))-1)
        yield belief, d2**.5


def explore_target(u, p):
    """Scout visible dry terrain, never an unseen resource's coordinates."""
    observe_sites(u, p)
    from engine import terrain_of, same_land
    terr = terrain_of(u)
    offsets = [(6,0),(4,4),(0,6),(-4,4),(-6,0),(-4,-4),(0,-6),(4,-4)]
    turn = (p.get('id', 0)+u.get('day', 0)+u.get('part', 0)) % len(offsets)
    offsets = offsets[turn:]+offsets[:turn]
    choices = []
    offsets += [(dx//2,dy//2) for dx,dy in offsets] + [(1,0),(0,1),(-1,0),(0,-1)]
    for dx, dy in offsets:
        x,y = p['x']+dx,p['y']+dy
        if (0 < y < len(terr)-1 and 0 < x < len(terr[y])-1 and terr[y][x] != 2
                and same_land(terr,p['x'],p['y'],x,y)):
            novelty = min((x-a)**2+(y-b)**2 for a,b in p['experience']['trail'])
            choices.append((novelty,(x,y)))
    return max(choices, key=lambda v:v[0])[1] if choices else None


def _field_to_work(u, p, reach):
    from engine import terrain_of, same_land
    terr = terrain_of(u)
    best, bd = None, reach * reach
    for s, _ in known_sites(u, p, 'farm', reach, empty=True):
        d = (s["x"] - p.get("x", 0)) ** 2 + (s["y"] - p.get("y", 0)) ** 2
        if d < bd and same_land(terr,p["x"],p["y"],s["x"],s["y"]):
            best, bd = s, d
    return best


def nearest_site(u, p, kind, reach):
    """The best known place, balancing expected stock against travel."""
    best = None
    bd = reach * reach
    px, py = p.get("x", 0), p.get("y", 0)
    utility = -1.0
    for s, distance in known_sites(u, p, kind, reach):
        d = (s["x"] - px) ** 2 + (s["y"] - py) ** 2
        value = (0.2 + s['left']/max(1.,s['max']))/(1.+distance/SIGHT)
        if value > utility:
            utility = value
            bd = d
            best = s
    return best, (bd ** 0.5 if best else None)


# ---- the inner life -------------------------------------------------------
# Three mechanics, all consequences of the record rather than scripts:
#
# TASTE (drives.taste): a stable personal lean toward a kind of day, from
# identity alone. Applied where a choice is genuinely open; an urgent
# body's dominant option survives any taste.
#
# PROJECTS (goal): a person with an open choice may commit to a personal
# project for a run of days — grow the store, sit with kin, walk far,
# master the craft. It biases their own decisions, completes on actual
# outcomes, and can be given up. This is what makes a life an arc a
# viewer can follow rather than a string of reactions.
#
# BONDS (aff): actual completed contact moves a bounded affinity between
# two people — grooming and mating up, fights down, healing up. Affinity
# tilts whom one sits beside, tends, and (a little) courts, and crosses
# thresholds into friendship and feud. Bookkeeping over recorded history,
# not a theory of mind.

ACT_TASTE = {}
for _a in (2, 3, 4, 5, 6, 18, 19):        # forage..scout, work
    ACT_TASTE[_a] = "work"
for _a in (7, 15, 16, 21):                # talk, play, rite, groom
    ACT_TASTE[_a] = "company"
for _a in (11, 17):                       # rest, sleep
    ACT_TASTE[_a] = "still"
for _a in (1, 19):                        # walk, scout
    ACT_TASTE[_a] = "roam"
for _a in (10, 22):                       # tend, drink
    ACT_TASTE[_a] = "care"
for _a in (12,):                          # eat
    ACT_TASTE[_a] = "indulge"
for _a in (14,):                          # fight
    ACT_TASTE[_a] = "quarrel"

GOAL_PHRASE = {
    "work": "see a job through",
    "company": "spend the days with people",
    "still": "take the days easily",
    "roam": "walk the far side of the world",
    "care": "look after somebody",
    "indulge": "eat well for a run of days",
}

GOAL_WEIGHT = 1.30        # a project bends its own choices
TASTE_WEIGHT = 0.14       # a taste swings an open choice by up to this share
AFF_WEIGHT_SIT = 25.0     # affinity pulls a companion this many tiles closer
AFF_WEIGHT_TEND = 20.0
AFF_FRIEND = 0.6
AFF_FEUD = -0.6
AFF_MAX = 1.0
AFF_KEEP = 12             # bounded: the heart keeps only so many names
RIVALRY_PULL = 0.5        # how often a grudge chooses which way to walk
AFF_SPEND = 0.45          # a feud-brawl's close gives this much back
AFF_SCRATCH = 0.15        # a brawl between strangers cools by this much
BLOOD_PRICE = 0.35        # what a life pays: the feud cools by this much


def taste_factor(u, p, act):
    """The multiplier one person's tastes put on one option."""
    cat = ACT_TASTE.get(act)
    if cat is None:
        return 1.0
    return 1.0 + TASTE_WEIGHT * drives.taste(u, p, cat)


def aff_of(p, other_id):
    try:
        return (p.get("aff") or {}).get(str(other_id), 0.0)
    except (TypeError, ValueError):
        return 0.0


def aff_touch(u, p, other_id, delta):
    """Move a bond from what actually happened between two people.

    Bounded in size and range, pruned deterministically, JSON-safe keys.
    Threshold crossings are said out loud once: a friendship is when the
    record shows two people kept choosing each other; a feud is when they
    kept meeting badly."""
    if other_id is None or not delta or other_id == p.get("id"):
        return
    aff = p.setdefault("aff", {})
    key = str(other_id)
    prev = aff.get(key, 0.0)
    new = max(-AFF_MAX, min(AFF_MAX, prev + delta))
    aff[key] = round(new, 3)
    if len(aff) > AFF_KEEP:
        for k in sorted(aff, key=lambda k: (-abs(aff[k]), int(k)))[AFF_KEEP:]:
            del aff[k]
    buf = u.setdefault("_buff", [])
    day = u.get("day", 0)
    name_of = {q["id"]: q.get("n", "?") for q in u.get("people", []) or []}
    you = name_of.get(other_id, "#" + str(other_id))
    if prev < AFF_FRIEND <= new:
        buf.append((day, "bond",
                    f"{p.get('n', '?')} and {you} have become close."))
    elif prev <= AFF_FEUD < new:
        buf.append((day, "peace",
                    f"{p.get('n', '?')} and {you} have made their peace."))
    elif prev > AFF_FEUD >= new:
        buf.append((day, "feud",
                    f"{p.get('n', '?')} cannot abide {you} any more."))


# ---- the gift between camps (Malinowski, Argonauts of the Western Pacific) --
# A camp with lore and a full larder sends goods to another camp on the same
# land. The store really moves, and a named pair — one from each camp — keeps
# the partnership: the kula is between partners, not crowds. Over years the
# partnerships become the ring the scripture counts. Bounded, once a year,
# and only where there is something to give.
GIFT_MIN_STORE = 3.0        # a camp does not give away its larder
GIFT_MIN_ADULTS = 4         # a party needs people to send
GIFT_PARTNERS = 3           # the ring keeps only so many standing partners
GIFT_TRUST = 0.6            # a standing exchange partnership
GIFT_SHARE = 0.25           # a gift gives up at most this share of the store
GIFT_CAP = 2.0


def exchange_partners(u):
    """The standing partnerships between camps, each counted once."""
    out = 0
    seen = set()
    for i, st in enumerate(u.get("settlements", [])):
        for k, v in (st.get("gifts") or {}).items():
            if v >= GIFT_TRUST:
                key = (min(i, int(k)), max(i, int(k)))
                if key not in seen:
                    seen.add(key)
                    out += 1
    return out


def kula(u, day, rng, events):
    """The yearly exchange: a gift between camps, and the pair that keeps it."""
    sts = u.get("settlements") or []
    if len(sts) < 2 or "lore" not in (u.get("tech") or []):
        return
    from engine import age_of, ADULT_AGE, same_land, terrain_of
    terr = terrain_of(u)
    for si, st in enumerate(sts):
        if st.get("store", 0.0) < GIFT_MIN_STORE:
            continue
        mine = [q for q in u.get("people", [])
                if q.get("st", 0) == si and not q.get("w")
                and age_of(q, day) >= ADULT_AGE]
        if len(mine) < GIFT_MIN_ADULTS:
            continue
        # the nearest other camp with people in it, on walkable land
        best, bd = None, 1 << 30
        for ti, other in enumerate(sts):
            if ti == si:
                continue
            theirs = [q for q in u.get("people", [])
                      if q.get("st", 0) == ti and not q.get("w")
                      and age_of(q, day) >= ADULT_AGE]
            if len(theirs) < 2:
                continue
            d = (other["x"] - st["x"]) ** 2 + (other["y"] - st["y"]) ** 2
            if d < bd and same_land(terr, st["x"], st["y"], other["x"], other["y"]):
                bd, best = d, (ti, other, theirs)
        if best is None:
            continue
        ti, other, theirs = best
        goods = min(st["store"] * GIFT_SHARE, GIFT_CAP)
        if goods < 0.5:
            continue
        party = mine[:2]                              # a pair walks it, not a crowd
        st["store"] = st.get("store", 0.0) - goods    # the goods leave with them
        for giver in party:
            giver["gift"] = {"to": ti, "goods": goods / len(party), "stage": "out"}
        events.append((day, "LAGOON", "gift",
                       f"{party[0].get('n', '?')} sets out for "
                       f"{other.get('n', 'the far camp')} with goods — "
                       f"the exchange between the camps is kept."))


def gift_arrive(u, p, day, events):
    """A carrier stands at the far camp: the goods move, the pair is made."""
    g = p.pop("gift", None)
    if not g:
        return
    camps = u.get("settlements") or []
    if not (0 <= g.get("to", -1) < len(camps)):
        return
    if g.get("stage") == "out":
        camps[g["to"]]["store"] = camps[g["to"]].get("store", 0.0) + g.get("goods", 0.0)
        # the partnership grows both ways, bounded, pruned deterministically
        for a, b in ((u["settlements"][p.get("st", 0)], g["to"]),
                     (camps[g["to"]], p.get("st", 0))):
            gift = a.setdefault("gifts", {})
            gift[str(b)] = min(1.0, gift.get(str(b), 0.0) + GIFT_SHARE)
            if len(gift) > GIFT_PARTNERS:
                for k in sorted(gift, key=lambda k: (-gift[k], int(k)))[GIFT_PARTNERS:]:
                    del gift[k]
        # the partnership is made where the goods land; an empty far camp
        # still receives the goods, and the carrier still walks home
        mine = [q for q in u.get("people", [])
                if q is not p and q.get("st", 0) == g["to"] and not q.get("w")]
        u["stories"] = u.get("stories", 0.0) + 0.1
        if mine:
            taker = mine[p["id"] % len(mine)]
            aff_touch(u, p, taker["id"], 0.25)
            aff_touch(u, taker, p["id"], 0.25)
            events.append((day, "LAGOON", "gift",
                           f"{p.get('n', '?')} brings the goods to {taker.get('n', '?')} — "
                           f"the exchange between the camps is kept."))
        p["gift"] = {"to": g["to"], "goods": 0.0, "stage": "back"}


def spend_quarrel(u, p):
    """A brawl, once its time has run, gives a little back — more if it
    was a feud.

    A quarrel inside a feud is an institution, not just damage (Gluckman,
    The Peace in the Feud): two men who walk away alive from the same
    brawl have spent some of the heat, so its close returns AFF_SPEND of
    the record where the feud's own pool keeps the fire. Ordinary
    strangers who brawl cool only a scratch, AFF_SCRATCH — their net is
    feudward, and so feuds are born in the crowd. Both touches only move
    the same bounded record; nothing else is granted.

    The close is kept by the brawl's own clock (the third field of `fx`,
    set in pick_fight), settled wherever the day has since taken the
    fighter: a fight can be cut short by a reassignment, a withdrawal, or
    a killing, and the record still says when it was over."""
    fx = p.get("fx")
    if not fx:
        return                      # no brawl under way
    # States saved under 2026.11.09.1 carry the older two-field form
    # [other, was-feud]; their brawl is over by definition (it was in
    # progress when the file was written), so it settles on sight.
    until = fx[2] if len(fx) > 2 else 0
    if u.get("parts", 0) < until:
        return                      # the brawl is still on
    heat = AFF_SPEND if fx[1] else AFF_SCRATCH
    aff_touch(u, p, fx[0], heat)
    p["fx"] = None


def rival_of(u, p):
    """The strongest grudge in the record, if the enemy can still be found.

    The long fuse: a feud is kept in the heart (pruning keeps the
    strongest names, and a grudge is strong), the enemy is worked out
    from the record alone, and walking toward them is the whole
    mechanic — what happens on meeting is already the world's to decide.
    Returns (enemy id, position), or None if no live adult enemy can be
    reached: withdrawn, across open water, or gone."""
    aff = p.get("aff") or {}
    foes = sorted((k for k, v in aff.items() if v <= AFF_FEUD),
                  key=lambda k: (aff[k], int(k)))
    for k in foes:
        for q in u.get("people", []):
            if q["id"] != int(k):
                continue
            from engine import age_of, ADULT_AGE, same_land, terrain_of
            if q.get("w") or q.get("ab") or not q.get("c", True) \
                    or age_of(q, u.get("day", 0)) < ADULT_AGE:
                break                                  # the name is cold
            if u.get("kind") == "LAGOON" and \
                    not same_land(terrain_of(u), p["x"], p["y"], q["x"], q["y"]):
                break                                  # the water decides
            return (q["id"], (q["x"], q["y"]))
    return None
    return None


def goal_progress(u, p, act):
    """A project advances on the actual outcome, and ends there."""
    goal = p.get("goal")
    if not goal:
        return
    cat = ACT_TASTE.get(act)
    if cat and cat == goal.get("cat"):
        p["goal"] = None
        p["goals_done"] = p.get("goals_done", 0) + 1
        u.setdefault("_buff", []).append(
            (u.get("day", 0), "project",
             f"{p.get('n', '?')} has seen it through: {goal.get('what', 'the project')}."))
    elif u.get("day", 0) > goal.get("until", 0):
        p["goal"] = None
        if u.get("day", 0) % 3 == 0:      # not every quiet giving-up is news
            u.setdefault("_buff", []).append(
                (u.get("day", 0), "project",
                 f"{p.get('n', '?')} lets {goal.get('what', 'the project')} go."))


def _maybe_form_goal(u, p, day, rng, act):
    """A person with a free mind may commit to a project for a run of days."""
    if p.get("goal") or rng.random() >= 0.02:
        return
    cat = ACT_TASTE.get(act)
    what = GOAL_PHRASE.get(cat)
    if not what:
        return
    # purpose proposes; temperament proposes its own kind of project
    if drives.taste(u, p, cat) < -0.4 and rng.random() < 0.5:
        return
    p["goal"] = {"what": what, "cat": cat, "until": day + rng.randint(3, 9)}


def mood_word(u, p):
    """One word for how the days have left this person. Derived from the
    record only — a reading the viewer can print, never a saved state."""
    day = u.get("day", 0)
    if p.get("gd", 0) > 0.5:
        return "grieving"
    if p.get("w"):
        return "far away"
    if p.get("hun", 0) > 25:
        return "hungry"
    if p.get("inj", 0) > 0.4:
        return "aching"
    if p.get("ene", 1) < 0.3:
        return "weary"
    aff = p.get("aff") or {}
    if aff and min(aff.values()) <= AFF_FEUD:
        return "feuding"
    if p.get("goal"):
        return "bent on something"
    if aff and max(aff.values()) >= AFF_FRIEND:
        return "warm"
    if p.get("intimacy", 0) > 0.7 and u.get("kind") == "EDEN":
        return "restless"
    return "content"


def aff_note(u, p):
    """The one bond worth saying: the closest, or the worst, by name."""
    aff = p.get("aff") or {}
    if not aff:
        return ""
    name_of = {}
    if u is not None:
        name_of = {q["id"]: q.get("n", "?") for q in u.get("people", [])}

    def label(k):
        # a bond can outlive its other side (grief is held, not cleared):
        # the dead are not in the people, so say so rather than strand the
        # reader with a bare number (2026.11.12.5, display text only)
        n = name_of.get(int(k))
        return n if n else "#" + k + ", gone"

    best = max(aff, key=lambda k: (aff[k], -int(k)))
    worst = min(aff, key=lambda k: (aff[k], int(k)))
    if aff[worst] <= AFF_FEUD:
        return f"at odds with {label(worst)}"
    if aff[best] >= AFF_FRIEND:
        return f"close to {label(best)}"
    return ""


def goal_text(p):
    """What a person is bent on, in words the viewer can print."""
    goal = p.get("goal")
    return goal.get("what", "") if goal else ""


# ---- the body -----------------------------------------------------------

def meters(u, p, day, rng, cond):
    """Update the personal meters. Nobody else's body is touched."""
    observe_sites(u, p)
    hun = p.get("hun", 0.0)
    ene = p.get("ene", 1.0)
    sol = p.get("sol", 1.0)

    # These are rates per day, and this runs once per part, so they are
    # divided by the number of parts in a day. (This is the bug that made
    # LAGOON starve in its ninth year, in a different engine.)
    D = PARTS_PER_DAY
    p['intimacy'] = (min(1.,max(0.,p.get('intimacy',0.))+1./(INTIMACY_DAYS*D))
                     if _age(u,p) >= 16 else 0.)

    # hunger: it comes back whether or not the world is kind
    hun += HUNGER_PER_DAY * (1.0 + 0.6 * _workload(u, p)) / D
    # energy: work and travel cost it, and it does not come back by itself
    import minds
    act = p.get("a")
    if act in minds.WORK_ACTS:
        ene -= ENERGY_PER_WORK / D
    elif act in (minds.A_TALK, minds.A_GROOM, minds.A_PLAY, minds.A_FIGHT):
        ene -= ENERGY_PER_SOCIAL / D
    if (p.get("x"), p.get("y")) != (p.get("tx"), p.get("ty")):
        ene -= ENERGY_PER_TRAVEL / D

    # solitude: being alone in a crowd is worse than being alone in a wood
    near = near_count(u, p)
    # Company restores, up to a band's worth of faces. Past that the
    # contacts are unchosen, and they wear instead of mend: Calhoun read
    # his withdrawn mice as animals overwhelmed by encounters they could
    # not refuse (Calhoun 1962; RESEARCH.md §1).
    excess = max(0.0, near - CROWD_FACES) / CROWD_FACES
    if near <= 0:
        sol -= SOLITUDE_PER_DAY / D
    else:
        sol = min(SOLITUDE_MAX, sol + 0.12 * min(near, 4) * max(0.0, 1.0 - excess) / D)
    if p.get("p") is not None:
        # a bond is company, even when it is the only one there is
        sol = min(SOLITUDE_MAX, sol + 0.06 / D)
    if excess > 0:
        sol -= SOLITUDE_CROWDED * min(3.0, excess) * cond.get("crowding", 0.5) / D

    # sleep and rest give it back, part by part, wherever the body lies
    if act == minds.A_SLEEP:
        ene += SLEEP_PER_PART
    elif act == minds.A_REST:
        ene += SLEEP_PER_PART * 0.4

    if u.get("kind") == "LAGOON":
        p["thirst"] = p.get("thirst", 0.0) + 1.0 / D
    p["hun"] = max(0.0, min(HUNGER_MAX * 1.2, hun))
    p["ene"] = max(0.0, min(ENERGY_MAX, ene))
    p["sol"] = max(0.0, min(SOLITUDE_MAX, sol))


# Water units are person-days of drinking, unlike the food/hunger units.
# Limits are explicit model hypotheses, not clinical survival predictions.
THIRST_MAX = 4.0
WATER_CARRY = 12.0


def drink(u, p, record=True):
    """Drink only water physically at hand, never ocean/lagoon saltwater."""
    if u.get("kind") == "EDEN":
        p["thirst"] = 0.0          # unlimited food AND water are its premise
        return 0.0
    thirst = p.get("thirst", 0.0)
    if thirst <= 0:
        return 0.0
    # Milk supplies water throughout the same nursing window as food.
    if _age(u, p) < 3.0:
        byid = (u.get("_ctx") or {}).get("byid")
        mother = (byid.get(p.get("mom")) if byid is not None else
                  next((q for q in u.get("people", []) if q["id"] == p.get("mom")), None))
        if mother is not None and u.get('kind') == 'LAGOON':
            from engine import terrain_of, same_land
            if not same_land(terrain_of(u), p['x'], p['y'], mother['x'], mother['y']):
                mother = None
        if (mother is not None and mother not in (u.get("_ctx") or {}).get("dead", [])
                and mother.get("thirst", 0.0) < 2.0 and
                abs(mother["x"]-p["x"]) <= 2 and abs(mother["y"]-p["y"]) <= 2):
            p["thirst"] = 0.0
            mother["thirst"] = mother.get("thirst", 0.0) + thirst * 0.6
            return thirst
    if p.get("carry_water", 0.0) > 0:
        got = min(thirst, p["carry_water"])
        p["carry_water"] -= got
        p["thirst"] -= got
        return got
    source = _site_at(u, p, "water")
    used_source = source is not None and source['left'] > 0
    if used_source:
        got = _take(source, thirst)
    else:
        st = camp_of(u, p)
        got = min(thirst, st.get("water", 0.0)) if st and at_camp(u, p) else 0.0
        if got:
            st["water"] -= got
    p["thirst"] -= got
    if record and used_source:
        _remember(u, p, source, got)
    return got


def water_target(u, p):
    """A thirsty person returns to stored water, or visits a real bank."""
    st = camp_of(u, p)
    observe_sites(u,p)
    belief = known_camp(u,p)
    if st and belief.get('water',0.) > 0 and not at_camp(u, p):
        from engine import terrain_of, same_land
        if same_land(terrain_of(u), p["x"], p["y"], st["x"], st["y"]):
            return _home_of(u, p)
    source, _ = nearest_site(u, p, "water", REACH["LAGOON"])
    if source is not None:
        return source['x'], source['y']
    if (p.get('a') in (1, 22) and (p.get('tx'), p.get('ty')) != (p['x'], p['y'])):
        return p['tx'], p['ty']
    return explore_target(u, p)


def _workload(u, p):
    """How hard this person's body is working, for the cost of a meal."""
    a = _age(u, p)
    bmi = p.get("bmi", 22)
    sn = p.get("sn", 0.5)
    if a < 16:
        return 0.6
    if a > 55:
        return 0.8
    if bmi >= 30:
        return 0.5                       # fat is a burden
    if bmi < 18:
        return 0.7                       # thin is a burden
    if sn >= 0.7:
        return 0.8                       # strong is a gift
    return 1.0


def body_capacity(p):
    """How much a person can do, given what they are made of.

    This is the answer to "bodies must matter": a starved or injured body
    works less and eats less, and now it is a number in the model rather
    than a number in a picture.
    """
    cap = 1.0
    cap *= 0.55 + 0.9 * min(1.0, p.get("ene", 1.0))
    cap *= 1.0 - 0.35 * min(1.0, p.get("hun", 0.0) / HUNGER_MAX)
    cap *= 1.0 - 0.4 * min(1.0, p.get("inj", 0.0))
    if p.get("bmi", 22) >= 32:
        cap *= 0.85
    if p.get("bmi", 22) < 17:
        cap *= 0.9
    return max(0.15, min(1.0, cap))


# ---- the night ------------------------------------------------------------

NIGHT_WORK_HUNGER = 28.0   # only this hungry does anybody keep working in the dark
NIGHT_KEEP = None          # acts the night does not interrupt; set on first use


def night(u, p, rng, part):
    """At dusk the day's work ends; at night the body sleeps.

    Where it sleeps is where it is: at the hearth if it is home, out at the
    patch if the stint is far from camp. Only the starving keep at it, and
    the dark costs them (the engine makes the big cat bolder at night).
    In the morning everybody decides again: a stint is a run of days, not
    a vow.
    """
    import minds
    global NIGHT_KEEP
    if NIGHT_KEEP is None:
        NIGHT_KEEP = (minds.A_WATCH, minds.A_BIRTH, minds.A_WITHDRAW, minds.A_TEND,
                      minds.A_MATE)
    if part != PARTS_PER_DAY - 1:
        if part == 0 and p.get("slept") and p.get("a") != minds.A_SLEEP:
            p.pop("slept", None)      # something else got them up first
            p.pop("was", None)
        if part == 0 and p.get("a") == minds.A_SLEEP and p.get("slept"):
            p.pop("slept", None)
            was = p.pop("was", None)
            if was and p.get("hun", 0.0) < HUNGRY:
                # a stint is a run of days: they get up and go on with it
                p["a"], p["tx"], p["ty"], p["ad"] = was
            else:
                p["ad"] = 0      # morning: decide again
                p["tx"], p["ty"] = p["x"], p["y"]
        return
    if p.get("a") in NIGHT_KEEP:
        return
    if p.get("hun", 0.0) > NIGHT_WORK_HUNGER and p.get("a") in minds.WORK_ACTS:
        return
    if p.get("a") == minds.A_EAT and p.get("hun", 0.0) > EAT_AT:
        return                   # nobody goes to bed on the way to dinner
    if p.get("a") in minds.WORK_ACTS and p.get("ad", 0) > 0:
        p["was"] = [p["a"], p["tx"], p["ty"], p["ad"]]
    h = hut_of(u, p)
    if h is not None and h["done"] and at_camp(u, p):
        p["tx"], p["ty"] = h["x"], h["y"]      # their own roof
    elif at_camp(u, p) or camp_of(u, p) is None:
        p["tx"], p["ty"] = _home_of(u, p)
    else:
        p["tx"], p["ty"] = p["x"], p["y"]    # sleeping out
    p["a"], p["ad"], p["slept"] = minds.A_SLEEP, 2, 1   # outlasts the night part


# ---- the decision --------------------------------------------------------

def _social_person(u, p, kind):
    """A visible incoming offer is information, never another body's choice."""
    from engine import terrain_of
    if not encounters.available(u,p,kind):
        return None
    terrain = terrain_of(u) if u.get('kind') == 'LAGOON' else None
    people = encounters.candidates(u,p,u.get('people',[]),kind,terrain)
    if kind != 'mate':
        minimum = 12 if u.get('kind') == 'LAGOON' else 16
        people = [q for q in people if _age(u,q) >= minimum]
        if u.get('kind') == 'LAGOON':
            people = [q for q in people if q['id'] in (p.get('p'),p.get('mom'),p.get('dad'))
                      or q.get('mom') == p['id'] or q.get('dad') == p['id']]
    if not people:
        return None
    incoming = encounters.offer(u,p,{q['id']:q for q in people},kind,terrain)
    if incoming is not None:
        return incoming
    # nobody is asking: pick one's own companion, pulled toward the bonds
    # actual history has grown and away from the dislikes
    def pull(q):
        return ((q['x']-p['x'])**2+(q['y']-p['y'])**2
                - AFF_WEIGHT_SIT * aff_of(p, q['id']))
    return min(people, key=pull)


def _social_target(u, p, q, kind):
    """Choose one's own dry place beside a locally observed meeting target."""
    from engine import terrain_of, dry_neighbors, same_land, eden_size
    incoming = q.get('social')
    anchor = (incoming['target'] if incoming and incoming['kind'] == kind
              and incoming['other'] == p['id'] else [q['x'],q['y']])
    point = {'x':anchor[0],'y':anchor[1]}
    terrain = terrain_of(u) if u.get('kind') == 'LAGOON' else None
    if ((p['x']-point['x'])**2+(p['y']-point['y'])**2 <= encounters.CONTACT_SQUARED
            and (terrain is None or reachable_contact(terrain,p,point))):
        return p['x'],p['y']
    if terrain is not None:
        choices = [xy for xy in dry_neighbors(terrain,*anchor)
                   if same_land(terrain,p['x'],p['y'],*xy)]
    else:
        n = eden_size(u)
        choices = [(anchor[0]+dx,anchor[1]+dy) for dx,dy in ((-1,0),(1,0),(0,-1),(0,1))
                   if 0 < anchor[0]+dx < n-1 and 0 < anchor[1]+dy < n-1]
    return min(choices,key=lambda xy:((xy[0]-p['x'])**2+(xy[1]-p['y'])**2,xy)) if choices else None


def update_social(u, p):
    """An offer can reopen only this actor's own nonurgent decision."""
    import minds
    from engine import terrain_of
    terrain = terrain_of(u) if u.get('kind') == 'LAGOON' else None
    byid = {q['id']:q for q in u.get('people',[])}
    own = p.get('social')
    if own and (encounters.state(u,p,byid,terrain) is None
                or (p.get('tx'),p.get('ty')) != tuple(own['target'])):
        p['social'] = None
        if p.get('a') in (minds.A_MATE,minds.A_GROOM):
            p['ad'] = 0
            p['tx'],p['ty'] = p['x'],p['y']
    if p.get('social') or p.get('a') not in (minds.A_REST,minds.A_WATCH,minds.A_TALK,minds.A_WORK):
        return
    if any(encounters.offer(u,p,byid,kind,terrain) is not None for kind in ('mate','groom')):
        p['ad'] = 0
        p['tx'],p['ty'] = p['x'],p['y']


def can_assist(u, p):
    """A helper's own bodily priorities remain active during care."""
    import minds
    return (_age(u,p) >= 12 and p not in (u.get('_ctx') or {}).get('dead', [])
            and not p.get('w') and not p.get('ab') and p.get('c',True)
            and p.get('a') not in (minds.A_SLEEP,minds.A_MATE,minds.A_BIRTH,minds.A_FIGHT,minds.A_WITHDRAW)
            and p.get('hun',0.) < HUNGRY and p.get('thirst',0.) < 1.
            and p.get('ene',1.) >= .4 and p.get('inj',0.) <= .45)


def assign(u, p, day, rng, cond=None, engine=None):
    """One decision for one person, in either world.

    Read the body; perceive the places; score what it could do against
    what it needs and what the doing would cost; commit to one thing.

    The roulette survives only as noise inside the scoring, not as the
    policy itself. That is the whole difference: a weighted choice between
    labels is a story, and a score against a need is a life.
    """
    cond = cond or cond_of(u)
    E = engine  # the activity codes; passed in so this module stays alone
    if E is None:
        import engine as E

    # A finished stint is a prior action, not a veto on this actor's
    # fresh choice. Birth/withdrawal are continuing bodily states; ongoing
    # activities and every other person's state remain protected.
    if (p.get("ad", 0) <= 0 and p.get("a") not in (E.A_BIRTH, E.A_WITHDRAW)
            and (p.get("x"), p.get("y")) == (p.get("tx"), p.get("ty"))):
        p["a"] = E.A_IDLE

    a = _age(u, p)
    hun = p.get("hun", 0.0)
    ene = p.get("ene", 1.0)
    sol = p.get("sol", 1.0)
    reach = REACH.get(u.get("kind"), 24)

    # Shared fuzzy rules, slightly different fixed personal sensitivity.
    # These are urgency grades, not probabilities. Absolute bodily guards
    # still operate outside this voluntary scorer. Food is
    # wanted twice over: by this belly, and by a camp whose store is low.
    # Foragers do not wait to starve before they go out; they go because
    # the band will eat tomorrow what is brought in today, and the larder
    # is everyone's to keep (Lee and DeVore, Man the Hunter, 1968).
    body_food = drives.response(u, p, "food", hun / HUNGRY)
    want_food = body_food
    if cond.get("must_work_to_eat") and a >= 12:
        want_food = max(want_food, 0.75 * larder_short(u, p))
    want_rest = drives.response(u, p, "rest", 1.0 - ene)
    want_company = drives.response(u, p, "company", 1.0 - sol)
    want_intimacy = drives.response(u, p, "intimacy", p.get("intimacy", 0.0))

    options = []   # (score, activity, target)
    scout = None
    social_options = {}

    # --- fetching freshwater ----------------------------------------------
    if cond.get("must_work_to_eat") and a >= 12:
        st = camp_of(u, p)
        belief = known_camp(u,p) or {}
        mouths = max(1, belief.get('mouths',1))
        lack = max(0.0, 1.0 - belief.get('water',0.) / (mouths * 2.0))
        source, dist = nearest_site(u, p, "water", reach)
        if source is not None:
            urgency = max(p.get("thirst", 0.0), lack * 0.9)
            options.append((urgency * 1.8 * (1.0 - 0.3 * dist/reach), E.A_DRINK,
                            (source["x"], source["y"]), source))
        elif max(p.get('thirst', 0), lack*.9) > .5:
            scout = explore_target(u, p)
            if scout is not None:
                options.append((max(p.get('thirst', 0), lack*.9)*1.8, E.A_WALK, scout, None))

    # --- food from the wild ------------------------------------------------
    if cond.get("must_work_to_eat"):
        if _has(u, "stone_tools", p):
            # the hunt: the nearest deer, wherever the herd has gone
            import animals
            deer = animals.nearest(u, p, animals.DEER, min(reach, SIGHT))
            if deer is not None:
                dist = ((deer["x"] - p.get("x", 0)) ** 2 + (deer["y"] - p.get("y", 0)) ** 2) ** 0.5
                # gathering feeds a band; meat is the prize, not the diet
                # (!Kung: ~60-70% plant food — Lee 1979)
                score = want_food * 1.3 * (1.0 - 0.5 * dist / float(reach))
                if p.get("s") == "m" and 16 <= a <= 35:
                    score *= 1.3             # young men's prestige as much as meat
                options.append((score, E.A_HUNT, (deer["x"], deer["y"]), None))
        food_known = False
        for kind, act in (("plants", E.A_FORAGE), ("fish", E.A_FISH)):
            if kind == "fish" and not _has(u, "fishing", p):
                continue
            site, dist = nearest_site(u, p, kind, reach)
            if site is None:
                continue
            food_known = True
            # Hunger is the strongest thing in a body: going to get food
            # beats everything else when the belly is empty. Beyond that the
            # further it is, the less it is worth, and the more there is
            # left, the better it is.
            score = want_food * 2.2 * (0.6 + 0.8 * cond.get("abundance", 0.5))
            score *= 1.0 - 0.5 * (dist / float(reach))
            score *= 0.4 + 0.6 * (site["left"] / max(1.0, site["max"]))
            score *= skills.level(p, 'fishing') if kind == 'fish' else 1.0
            options.append((score, act, (site["x"], site["y"]), site))

        if not food_known and want_food > .15 and a >= 12:
            scout = scout or explore_target(u, p)
            if scout is not None:
                options.append((want_food*1.5, E.A_WALK, scout, None))

        if _has(u, "agriculture", p):
            # a field wants work before it gives food: tend it while it
            # grows, and harvest when it is ripe (Diamond, ch. 6)
            field = _field_to_work(u, p, reach)
            if field is not None:
                ripe = field["left"] / field["max"]
                score = (0.5 + 0.9 * want_food) * (0.6 + 0.8 * ripe) * cond.get("work_drive", 0.5) * 1.6
                options.append((score, E.A_FARM, (field["x"], field["y"]), field))

    # --- food already in the camp -----------------------------------------
    store = camp_store(u, p)
    if store > 0 and at_camp(u, p):
        # what is in the camp is worth less than going to get more
        # eating is for this belly only: the larder does not make you hungry
        eat_w = body_food * 1.6
        if cond.get("comfort_eat") and hun > 2:
            # with nothing asked of you, a meal is something to do
            # (BOOKS.md: Frankl's existential vacuum; Freud on substitutes)
            eat_w += cond["comfort_eat"] * (1.0 - p.get("pu", 0.5)) * 0.6
        options.append((eat_w, E.A_EAT, _home_of(u, p), None))

    # --- sleep -------------------------------------------------------------
    # The body asks for rest when it is tired, and at night it asks harder.
    night = u.get("part", 0) == PARTS_PER_DAY - 1
    rest = want_rest * (1.4 if night else 0.8) * cond.get("night_sleep", 0.8)
    if night:
        rest += 0.25 * cond.get("night_sleep", 0.8)
    # but an empty belly keeps you up
    rest *= 1.0 - 0.75 * want_food
    options.append((rest, E.A_SLEEP, _home_of(u, p), None))

    # --- company -----------------------------------------------------------
    if want_company > 0.25:
        soc = cond.get("social", 1.0)
        # a hungry person does not stand about talking
        held = 1.0 - 0.6 * want_food
        options.append((want_company * 1.1 * soc * held, E.A_TALK, _home_of(u, p), None))
        companion = _social_person(u, p, 'groom')
        if companion is not None:
            target = _social_target(u, p, companion, 'groom')
            if target is not None:
                option = (want_company * 0.8 * soc * held, E.A_GROOM, target, None)
                options.append(option)
                social_options[id(option)] = ('groom', companion)

    study_option,teach_option,study_note,offer = None,None,None,None
    if ready_for_instruction(u,p):
        goal=p.get('learning')
        candidates=([dict(goal)] if goal and u.get('parts',0) < goal['until_part']
                    and not skills.knows(p,goal['tech']) else learning.candidate_notes(p,day))
        if candidates:
            study_note=min(candidates,key=lambda n:((n['x']-p['x'])**2+(n['y']-p['y'])**2,n['teacher'],n['tech']))
            score=.65*(.7+.3*want_company)*(1.-.75*want_food)*(.4+.6*ene)
            study_option=(score,E.A_TALK,study_target(u,p,study_note),None)
            options.append(study_option)
        offer=instruction_request(u,p)
        if offer:
            score=.8*(.7+.3*want_company)*(1.-.75*want_food)*(.4+.6*ene)
            teach_option=(score,E.A_TALK,(p['x'],p['y']),None)
            options.append(teach_option)

    craft_choice = None
    if cond.get('must_work_to_eat') and a >= 12 and at_camp(u,p):
        st = camp_of(u,p)
        candidates = []
        for tech in ('fire','preservation','stone_tools','granary','domestication','writing'):
            if not skills.knows(p,tech):
                continue
            need = ((tech == 'fire' and st.get('fire_until',-1) <= u.get('parts',0)+1)
                    or (tech == 'preservation' and st.get('store',0.)-st.get('prepared',0.) > 1.)
                    or (tech == 'stone_tools' and not skills.qualified(p,tech))
                    or (tech in CRAFT_WORK and not built(st,tech)))
            if need:
                candidates.append(tech)
        if candidates:
            craft_choice = candidates[0]
            options.append((.9*cond.get('work_drive',.5)*(1.-.7*want_food), E.A_WORK,(st['x'],st['y']),None))
    if can_assist(u,p) and skills.knows(p,'healing'):
        from engine import terrain_of, same_land
        dead = (u.get('_ctx') or {}).get('dead', [])
        patients = [q for q in u.get('people',[]) if q not in dead and not q.get('ab')
                    and q.get('inj',0.) > 0
                    and (q['x']-p['x'])**2+(q['y']-p['y'])**2 <= SIGHT*SIGHT
                    and same_land(terrain_of(u),p['x'],p['y'],q['x'],q['y'])]
        if patients:
            q = min(patients, key=lambda q: ((q['x']-p['x'])**2+(q['y']-p['y'])**2
                                             - AFF_WEIGHT_TEND * aff_of(p, q['id']), q['id']))
            options.append((.9*(1.-.5*want_food),E.A_TEND,(q['x'],q['y']),None))

    # Labor is a visible need, not permission to assign a helper's body.
    if a >= 16 and can_assist(u,p):
        mothers = [q for q in _visible_people(u,p) if q.get('a') == E.A_BIRTH]
        if mothers:
            mother = min(mothers, key=lambda q: ((q['x']-p['x'])**2+(q['y']-p['y'])**2
                                                 - AFF_WEIGHT_TEND * aff_of(p, q['id']), q['id']))
            options.append((.9*(1.-.5*want_food),E.A_TEND,(mother['x'],mother['y']),None))

    # --- work --------------------------------------------------------------
    # EDEN's people work for a place to be needed, not for food; LAGOON's
    # work for food is already in the options above, so this is the rest:
    # the posts, the building, the boat.
    if cond.get("must_work_to_eat") and _has(u, "shelter", p) and p.get("p") is not None \
            and a >= 16:
        h = hut_of(u, p)
        if h is None or not h["done"]:
            h = h or hut_of(u, p, make=True)
            options.append((cond.get("work_drive", 0.5) * 0.9 * (1.0 - 0.8 * want_food)
                            * (0.5 + 0.5 * ene), E.A_BUILD, (h["x"], h["y"]), None))
    if cond.get("work_drive") > 0 and u.get("boat") and (skills.knows(p,'shelter') or skills.knows(p,'fishing')):
        # the boat: work for a shore nobody has seen, when nothing is wrong
        options.append((cond.get("work_drive", 0.3) * 0.5
                        * (0.4 + 0.6 * _has(u, "lore", p)) * (1.0 - 0.7 * want_food),
                        E.A_BUILD, (u["boat"]["x"],u["boat"]["y"]), None))
    if cond.get("posts") and p.get("role") is not None:
        # a post to keep: the only thing in EDEN that is worth doing
        options.append(((0.9 + 0.6 * (p.get("pu", 0.5))) * (1.0 - 0.9 * want_food),
                        E.A_WORK, _home_of(u, p), None))
    if cond.get("party") and want_food > 0.15:
        # nobody works alone: if a party left lately for a place that still
        # holds food, go where they went (the pull of company on the work)
        party = _party_of(u, p)
        if party is not None:
            kind = KIND_OF_ACT.get(party['a'])
            site = next((s for s, _ in known_sites(u,p,kind,reach)
                         if s['x'] == party['x'] and s['y'] == party['y']), None)
            if site is not None:
                options.append((want_food * 2.0 + 0.2 * want_company, party["a"],
                                (site["x"], site["y"]), site))

    # --- mating, for those who can -----------------------------------------
    mate = (_social_person(u,p,'mate') if not u.get('innocent') and a >= 16
            and cond.get('mate') in ('free','bonded') else None)
    if mate is not None:
        target = _social_target(u,p,mate,'mate')
        if target is not None:
            # Bodily desire does not change merely because the biography
            # stores a bond. Local compatibility and the peer's own choice
            # still determine whether an encounter can happen.
            score = ((0.3 + 0.3 * want_company + INTIMACY_WEIGHT*want_intimacy)
                     * (1.0 - 0.85 * want_food) * (0.4 + 0.6 * ene))
            if cond.get("mate") == "free":
                score *= max(0.2, 1.0 - u.get("ennui", 0.0))
            option = (score, E.A_MATE, target, None)
            options.append(option)
            social_options[id(option)] = ('mate', mate)

    # --- the placeless -----------------------------------------------------
    # No bed of one's own and no post: the floor is all there is. Milling
    # is the symptom Calhoun saw first, and here it is a consequence of
    # having no place, not of a phase having been reached.
    placeless = u.get("kind") == "EDEN" and (p.get("box") is None or p["box"] < 0) \
        and p.get("role") is None
    if placeless and a >= 16:
        options.append((0.45 * (1.2 - p.get("pu", 0.5)), E.A_WALK, None, None))

    # --- the long fuse -----------------------------------------------------
    # A grudge is a place the feet know. Scored from what the record
    # holds — how deep the feud sits, how hungry the body is — it is one
    # more genuinely open choice, amplified by a taste for roaming, and
    # it aims the walk at the enemy: what happens on arrival is already
    # the world's to decide.
    rival = rival_of(u, p)
    if rival is not None and p.get("a") != E.A_FIGHT:
        rid, spot = rival
        grudge = -(p.get("aff") or {}).get(str(rid), AFF_FEUD)
        options.append(((0.16 * grudge) * (1.0 - 0.6 * want_food),
                        E.A_WALK, spot, None))

    # --- fighting ----------------------------------------------------------
    # A quarrel in a crowded pen is a fight; in a wood with two people in it,
    # it is a quarrel. This is the difference between the worlds, and it is a
    # number, not a script.
    if cond.get("fight", 0.0) > 0:
        temper = _aggression(p) * 2.0 * (1.3 - _self_control(p, a))
        # more than a band's worth of faces within five paces is a crowd
        excess = max(0.0, near_count(u, p) - CROWD_FACES) / CROWD_FACES
        weight = cond.get("fight") * excess * temper
        weight *= 1.0 - 0.6 * want_food
        intruded = home_intrusion(u, p)
        if intruded:
            # a stranger at the door is its own provocation — a holder does
            # not need the pen at large to be crowded to defend it, or the
            # general crowd-feedback term (which barely moves across pen
            # designs, per STUDY.md's five-pen sweep) would swallow the one
            # thing box count and spacing can actually change: how often
            # this moment happens at all.
            weight = max(weight, cond.get("fight") * temper * 0.7) * (1.0 - 0.6 * want_food)
        else:
            # the dispossessed fight; those with a place defend it less
            # often — away from their own door, where there is nothing of
            # theirs to lose.
            weight *= 1.0 if placeless else 0.35
        # almost all killers are men (Pinker, Better Angels, ch. 9)
        weight *= 1.0 if p.get("s") == "m" else 0.15
        if weight > 0.4:
            options.append((weight, E.A_FIGHT, (p.get("x", 0), p.get("y", 0)), None))

    # --- the withdrawal ----------------------------------------------------
    # A person with no company, no purpose and no work does not stay in the
    # middle of the pen. This is Calhoun's beautiful ones, and it is a
    # consequence here, not a script: it needs solitude, a low purpose and
    # a world that does not ask anything of you. Self-control brakes it
    # (DESIGN: anomie) — the same restraint that shapes every hard choice.
    if u.get("kind") == "EDEN" and sol < 0.25 and hun < 8 and p.get("pu", 0.5) < 0.25:
        restraint = max(0.08, 1.0 - 0.75 * _self_control(p, a))
        options.append(((2.0 + 1.4 * (0.25 - sol)) * restraint, E.A_WITHDRAW, None, None))

    if not options:
        options.append((0.3, E.A_REST, _home_of(u, p), None))

    # the score picks; the roulette only breaks near ties
    # the taste of the person, and the pull of their own project, bend
    # every option that is genuinely open; an urgent body's dominant
    # option survives both. The original option travels with its score —
    # the social intents below are keyed to the tuple's identity.
    weighted = []
    for o in options:
        s, a, t, st = o
        goal_w = GOAL_WEIGHT if (p.get("goal") and ACT_TASTE.get(a) == p["goal"].get("cat")) else 1.0
        weighted.append((s * taste_factor(u, p, a) * goal_w, a, t, st, o))
    options = weighted
    options.sort(key=lambda o: -o[0])
    best = options[0]
    if len(options) > 1 and options[1][0] > 0:
        top = [o for o in options if o[0] >= best[0] * 0.85]
        best = top[min(len(top) - 1, int(rng.random() * len(top)))]

    score, act, target, site, orig = best
    _maybe_form_goal(u, p, day, rng, act)
    if orig is study_option:
        previous=p.get('learning')
        if not previous or (previous['teacher'],previous['tech']) != (study_note['teacher'],study_note['tech']):
            learning.start(p,study_note,u.get('parts',0))
    else:
        learning.interrupt(p)
    p['teaching']=offer if orig is teach_option else None
    p.pop("was", None)        # a fresh decision replaces any paused stint
    p['craft'] = ({'skill':craft_choice,'x':target[0],'y':target[1]}
                  if craft_choice and act == E.A_WORK else None)
    p["a"] = act
    p["ad"] = _duration(act, rng)
    social = social_options.get(id(orig))
    if social is not None:
        kind, companion = social
        encounters.propose(u,p,companion,kind,u.get('parts',0),target)
    else:
        p['social'] = None
    if act == E.A_WALK and scout is not None and target == scout:
        p['ad'] = 0             # look again on arrival, not days of idling
    # the long fuse: when the walk was aimless — scouting, or the
    # placeless milling of a man with no post — a grudge may choose the
    # destination. It chooses only where the feet go; what happens on
    # meeting is already the world's to decide.
    if act == E.A_WALK and (target is None or
                            (scout is not None and target == scout)):
        rival = rival_of(u, p)
        if rival is not None and rng.random() < RIVALRY_PULL:
            target = rival[1]
    if target is not None:
        p["tx"], p["ty"] = target
    if site is not None:
        p["site"] = [site["x"], site["y"]]
        st = camp_of(u, p)
        if cond.get("party") and st is not None:
            party = st.get("party")
            if not party or u.get("day", 0) - party.get("d", 0) > 3:
                st["party"] = {"d": u.get("day", 0), "a": act,
                               "x": site["x"], "y": site["y"], "n": 1}
            elif party["x"] == site["x"] and party["y"] == site["y"]:
                party["n"] = party.get("n", 0) + 1     # one more joins
    return act


def _duration(act, rng):
    """Stint length in parts; longer work durations are specified in days."""
    from engine import days
    if act == 3:                # hunt: a day or two on a herd's trail
        return days(rng.randint(1, 2))
    if act in (2, 4):           # forage, fish: a proper stint
        return days(rng.randint(7, 15))
    if act == 5:                # farm
        return days(rng.randint(5, 12))
    if act == 6:                # build
        return days(rng.randint(4, 9))
    if act == 12:               # eat
        return days(1)
    if act == 17:               # sleep
        return days(rng.randint(1, 2))
    if act in (8, 7, 21):       # mate, talk, groom: one or two parts
        return rng.randint(1, 2)
    return days(rng.randint(1, 3))


def _has(u, tech, person=None):
    return skills.knows(person, tech) if person is not None else tech in (u.get("tech") or [])


def _aggression(p):
    try:
        import minds
        return minds.aggression(p)
    except Exception:
        return 0.5


def _self_control(p, age_years):
    try:
        import minds
        return minds.self_control(p, age_years * minds.DAYS_PER_YEAR)
    except Exception:
        return 0.5


def _party_of(u, p):
    """The working party this person could join, if one left recently."""
    st = camp_of(u, p)
    if st is None:
        return None
    party = st.get("party")
    if not party or u.get("day", 0) - party.get("d", 0) > 3 or party.get("n", 0) >= 14:
        return None
    return party       # read-only: joining is counted only on commitment


def _home_of(u, p):
    return p.get("hx", p.get("x", 0)), p.get("hy", p.get("y", 0))


LARDER_DAYS = 4.0        # how many days of food a band likes to have in

def larder_short(u, p):
    """How far the camp's store is from a few days' food: 0 full, 1 empty."""
    st = known_camp(u, p)
    if st is None:
        return 0.0
    mouths = st.get("mouths") or 1
    return max(0.0, 1.0 - st.get("store", 0.0) / (mouths * HUNGER_PER_DAY * 1.5 * LARDER_DAYS))


SPOIL = {"none": 0.04, "preservation": 0.008, "granary": 0.002}   # of the store, per day


def keep_stores(u):
    """Once a day: count the camps' mouths, and let food rot. Food does not
    keep without the craft to keep it, and a camp cannot hoard what spoils."""
    habit = "preserve" in (u.get("lessons") or [])
    count = {}
    for q in u.get("people", []):
        count[q.get("st", 0)] = count.get(q.get("st", 0), 0) + 1
    for i, st in enumerate(u.get("settlements") or []):
        st["mouths"] = count.get(i, 0)
        total = max(0., st.get('store',0.))
        prepared = min(total, max(0.,st.get('prepared',0.)))
        if built(st,'granary'):
            remaining = total*(1.-SPOIL['granary'])
            prepared *= 1.-SPOIL['granary']
        else:
            remaining = prepared*(1.-SPOIL['preservation'])+(total-prepared)*(1.-SPOIL['preservation' if habit else 'none'])
            prepared *= 1.-SPOIL['preservation']
        st['store'],st['prepared'] = remaining, min(remaining,prepared)
        st['farm_food'] = min(remaining,st.get('farm_food',0.)*(remaining/total if total else 0.))
        st["water"] = max(0.0, st.get("water", 0.0) * 0.99)


# ---- huts ---------------------------------------------------------------
# Once shelter is known, each bonded pair raises a hut of its own at the
# camp: days of cutting poles and thatching. A finished hut is where the
# pair sleeps, and a big cat does not go in after them (animals._guarded).

HUT_WORK = 10.0          # person-days to raise a hut


def hut_of(u, p, make=False):
    """The hut of this person's pair, made on first ask if make is True."""
    st = camp_of(u, p)
    if st is None:
        return None
    pair = p.get("p")
    if pair is None:
        return None
    key = min(p["id"], pair)
    huts = st.setdefault("huts", [])
    for h in huts:
        if h["own"] == key:
            return h
    if not make:
        return None
    import math
    from engine import terrain_of
    terr = terrain_of(u)
    n = len(terr)
    taken = {(h["x"], h["y"]) for h in huts}
    k = len(huts)
    x = y = None
    for tries in range(60):                   # dry ground, not on another hut
        ring = st.get("r", 5) + 1 + ((k + tries) // 10) * 2
        ang = (k + tries) * 2.39996           # the golden angle: no two huts on top
        cx = int(round(st["x"] + math.cos(ang) * ring))
        cy = int(round(st["y"] + math.sin(ang) * ring))
        if 1 <= cx < n - 1 and 1 <= cy < n - 1 and terr[cy][cx] != 2 \
                and (cx, cy) not in taken:
            x, y = cx, cy
            break
    if x is None:
        x, y = st["x"], st["y"]
    h = {"own": key, "x": x, "y": y, "w": 0.0, "done": False}
    huts.append(h)
    return h


# ---- the camp's store ----------------------------------------------------

def camp_of(u, p):
    """The camp a person belongs to."""
    if u.get("kind") == "EDEN":
        return None
    si = min(p.get("st", 0), max(0, len(u.get("settlements") or []) - 1))
    sts = u.get("settlements") or []
    return sts[si] if sts else None


def at_camp(u, p):
    """Is this person standing at their camp?"""
    st = camp_of(u, p)
    if st is None:
        return True          # EDEN: the resort is everywhere
    r = st.get("r", 5) + 3
    if abs(p.get("x",0)-st["x"]) > r or abs(p.get("y",0)-st["y"]) > r:
        return False
    from engine import terrain_of, same_land
    return same_land(terrain_of(u), p["x"], p["y"], st["x"], st["y"])


def camp_store(u, p):
    """How much food this person's camp is holding."""
    st = camp_of(u, p)
    if st is None:
        # EDEN: the resort's provision. It is free and it is always there.
        return 900.0
    return (known_camp(u,p) or {}).get("store", 0.0)


def carry_food(p, amount, kind):
    """Keep the source of an actual load; weight alone is not a carcass."""
    previous = p.get("carry", 0.0)
    p["carry_kind"] = kind if previous <= 0 or p.get("carry_kind") == kind else "mixed"
    p["carry"] = previous + amount


def add_to_store(u, p, amount):
    """Put food in the camp's store, for a camp that keeps one."""
    st = camp_of(u, p)
    if st is None:
        return
    st["store"] = st.get("store", 0.0) + amount


# ---- the work ------------------------------------------------------------

EAT_AT = 6.0             # hunger at which a person with food at hand eats
NURSING_COST = 0.6       # what a nursing mother's body pays per unit the infant takes


def _take(pantry, amount):
    """Take up to amount out of a pantry: a site, or a camp. What is taken
    is gone from it; nothing is eaten that nobody had."""
    got = max(0.0, min(pantry.get("left", pantry.get("store", 0.0)), amount))
    if "left" in pantry:
        pantry["left"] -= got
    else:
        total = pantry.get('store',0.)
        pantry["store"] = total-got
        for tag in ('prepared','farm_food'):
            pantry[tag] = min(pantry['store'],pantry.get(tag,0.)*(1.-got/total if total else 0.))
    return got


def _pantry_at(u, p):
    """The food within this person's reach right now: the site they stand
    on, or their camp's store. EDEN's hoppers are the resort's, and free."""
    import minds
    s = _site_at(u, p) if p.get("a") in KIND_OF_ACT else None
    if s is not None and (s["kind"] == "game" and not _has(u, "stone_tools", p)
                          or s["kind"] == "fish" and not _has(u, "fishing", p)
                          or s['kind'] == 'farm' and not _has(u,'agriculture',p)):
        s = None
    if s is not None and s["left"] > 0:
        return s             # a gatherer eats as she gathers
    st = camp_of(u, p)
    if st is not None and at_camp(u, p) and st.get("store", 0.0) > 0:
        return st
    return None


def eat(u, p, age_years=None, record=True):
    """The reflex: a hungry body with food at hand eats it. Run every part
    for everybody. Infants are fed by their mothers, and the mother pays."""
    a = _age(u, p) if age_years is None else age_years
    if p.get("hun", 0.0) <= EAT_AT:
        return 0.0
    if a < 3:
        byid = (u.get("_ctx") or {}).get("byid")
        m = (byid.get(p.get("mom")) if byid is not None else
             next((q for q in u.get("people", []) if q["id"] == p.get("mom")), None))
        if m is not None and u.get('kind') == 'LAGOON':
            from engine import terrain_of, same_land
            if not same_land(terrain_of(u), p['x'], p['y'], m['x'], m['y']):
                m = None
        if (m is not None and m not in (u.get("_ctx") or {}).get("dead", [])
                and m.get("hun", 0.0) <= HUNGER_MAX * 0.75
                and abs(m['x']-p['x']) <= 2 and abs(m['y']-p['y']) <= 2):
            got = min(p["hun"], MEAL * 0.5)
            p["hun"] -= got
            m["hun"] = m.get("hun", 0.0) + got * NURSING_COST
            return got
        if a < 0.5:
            return 0.0           # a newborn with no milk to be had
        # an orphan past six months is fed by the camp, as a band does
    if u.get("kind") == "EDEN":
        return 0.0               # EDEN eats at its hoppers; see fulfil
    if p.get("carry", 0.0) > 0:
        # nobody starves holding food: eat from the load first
        got = min(p["carry"], p["hun"], MEAL * body_capacity(p))
        p["carry"] -= got
        if p["carry"] <= 0:
            p["carry_kind"] = None
        p["hun"] -= got
        return got
    pantry = _pantry_at(u, p)
    if pantry is None:
        return 0.0
    technique = {'fish':'fishing','farm':'agriculture'}.get(pantry.get('kind'))
    factor = skills.level(p,technique) if technique else 1.
    got = _take(pantry, min(p["hun"], MEAL * body_capacity(p)*factor))
    p["hun"] -= got
    if record and pantry.get('kind') in ('plants', 'fish', 'farm'):
        _remember(u,p,pantry,got)
        if technique:
            practice_work(u,p,technique,u.get('day',0),got > 0)
    return got


def fulfil(u, p, day, rng, act, E=None):
    """What actually happened when the person arrived and did the thing.

    This is where the world changes, and it is only here: a person who
    reaches a berry patch and works it takes berries and carries them home;
    a person who reaches a hopper eats from it; a person who sleeps is less
    tired. Nothing happens because there were adults.
    """
    if E is None:
        import engine as E
    cap = body_capacity(p)

    if act == E.A_DRINK:
        source = _site_at(u, p, 'water')
        before = source['left'] if source is not None else 0.
        drink(u, p, record=False)
        got = 0.
        if source is not None and _age(u, p) >= 12:
            got = _take(source, max(0.0, WATER_CARRY - p.get("carry_water", 0.0)))
            p["carry_water"] = p.get("carry_water", 0.0) + got
            p["ad"] = 0          # fetching is a trip; bring the water home
        if source is not None:
            _remember(u,p,source,before-source['left'])
        return got

    if act == E.A_EAT and u.get("kind") == "EDEN":
        # the resort's hoppers: free, and always full. That is the premise.
        p["hun"] = max(0.0, p.get("hun", 0.0) - MEAL)
        return MEAL

    if act in (E.A_FORAGE, E.A_FISH, E.A_FARM):
        site = _site_at(u, p)
        if site is None:
            return 0
        kind = site["kind"]
        if kind == "game" and not _has(u, "stone_tools", p):
            return 0
        if kind == "fish" and not _has(u, "fishing", p):
            return 0
        technique = {'fish':'fishing','farm':'agriculture'}.get(kind)
        if technique and not skills.knows(p,technique):
            return 0
        if kind == "farm":
            site["worked"] = u.get("day", 0)
        before = site['left']
        eat(u, p, record=False)       # they eat there first, if hungry
        got = _take(site, CARRY_PER_DAY * cap*(skills.level(p,technique) if technique else 1.))
        if technique:
            practice_work(u,p,technique,day,kind == 'farm' or before > site['left'])
        _remember(u,p,site,before-site['left'])
        if got <= 0 and kind == "farm":
            return 0                 # tending a field that is not yet ripe
        if got <= 0:
            p["ad"] = 0              # picked over: decide again at once
            return 0
        carry_food(p, got, kind)
        return got

    if act == E.A_BUILD:
        h = hut_of(u, p)
        if h is not None and not h["done"] and abs(p["x"] - h["x"]) <= 1 \
                and abs(p["y"] - h["y"]) <= 1:
            if not skills.knows(p,'shelter'):
                return 0
            h["w"] += cap*skills.level(p,'shelter')
            practice_work(u,p,'shelter',day,True)
            if h["w"] >= HUT_WORK:
                h["done"] = True
                p["ad"] = 0
            return 1
        boat = u.get("boat")
        if (boat and abs(p["x"] - boat["x"]) <= 3 and abs(p["y"] - boat["y"]) <= 3
                and reachable_contact(E.terrain_of(u),p,boat)):
            techniques = [t for t in ('seacraft','shelter','fishing') if skills.knows(p,t)]
            if not techniques:
                return 0
            technique = 'seacraft' if 'seacraft' in techniques else max(techniques,key=lambda t:skills.level(p,t))
            boat["work"] = boat.get("work", 0) + cap*skills.level(p,technique)
            builders = boat.setdefault('builders',[])
            if p['id'] not in builders:
                builders.append(p['id'])
            practice_work(u,p,technique,day,True)
            return 1
        return 0

    if act == E.A_TALK:
        p["sol"] = min(SOLITUDE_MAX, p.get("sol", 0.0) + 0.2)
        for q in u.get("people", []):
            if q is p:
                continue
            if abs(q.get("x", 0) - p.get("x", 0)) <= 4 and abs(q.get("y", 0) - p.get("y", 0)) <= 4:
                q["sol"] = min(SOLITUDE_MAX, q.get("sol", 0.0) + 0.1)
        return 1

    return 0


KIND_OF_ACT = {2: "plants", 4: "fish", 5: "farm"}   # forage, fish, farm (the hunt follows animals)


def _site_at(u, p, kind=None):
    """The site of this kind a person is standing on, if any. The kind is
    the work they are doing: a berry picker does not eat the deer."""
    kind = kind or KIND_OF_ACT.get(p.get("a"))
    from engine import terrain_of, same_land
    terr = terrain_of(u) if u.get("kind") == "LAGOON" else None
    sites = u.get("sites") or []
    cached = u.get("_site_grid")
    if cached is None or cached[0] is not sites or cached[1] != len(sites):
        grid = {}
        for s in sites:
            grid.setdefault((s["x"]//4) * 4096 + s["y"]//4, []).append(s)
        cached = (sites, len(sites), grid)
        u["_site_grid"] = cached
    gx, gy = p.get("x",0)//4, p.get("y",0)//4
    best = None
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            for s in cached[2].get((gx+dx) * 4096 + gy+dy, ()):
                if kind is not None and s["kind"] != kind:
                    continue
                if abs(s["x"]-p.get("x",0)) > 1 or abs(s["y"]-p.get("y",0)) > 1:
                    continue
                if terr is not None and not same_land(terr,p["x"],p["y"],s["x"],s["y"]):
                    continue
                if best is None or s["left"] > best["left"]:
                    best = s

    return best


def deposit(u, p, day):
    """Carry what you have gathered back to the camp and put it down."""
    carried = p.get("carry", 0.0)
    water = p.get("carry_water", 0.0)
    if carried <= 0 and water <= 0:
        return 0
    st = camp_of(u, p)
    if st is None:
        p["carry"] = 0.0
        p["carry_kind"] = None
        return 0
    if not at_camp(u, p):
        return 0            # not home yet
    add_to_store(u, p, carried)
    if p.get('carry_kind') == 'farm':
        st['farm_food'] = st.get('farm_food',0.)+carried
    st["water"] = st.get("water", 0.0) + water
    p["carry_water"] = 0.0
    p["carry"] = 0.0
    p["carry_kind"] = None
    return carried


# Procedures are personal; completed works and prepared supplies are local assets.
CRAFT_WORK = {'granary': 40.0, 'domestication': 30.0, 'writing': 10.0}


def built(st: dict, tech: str) -> bool:
    return st.get('works', {}).get(tech, 0.) >= CRAFT_WORK[tech]


def fire_lit(u: dict, st: dict) -> bool:
    return st.get('fire_until', -1) > u.get('parts', 0)


def camp_has(u: dict, st: dict, tech: str) -> bool:
    """A present competent practitioner, never a historical world marker."""
    from engine import terrain_of, same_land
    terr = terrain_of(u)
    radius = st.get('r', 5)+3
    dead = (u.get('_ctx') or {}).get('dead', [])
    return any(q not in dead and not q.get('w') and not q.get('ab') and skills.qualified(q, tech)
               and abs(q['x']-st['x']) <= radius and abs(q['y']-st['y']) <= radius
               and same_land(terr, q['x'], q['y'], st['x'], st['y'])
               for q in u.get('people', []))


def farming_food(u: dict, p: dict) -> bool:
    st = camp_of(u, p)
    return bool(st and at_camp(u, p) and st.get('farm_food', 0.) >= max(1., st.get('mouths', 1)))


def reachable_contact(terr: list, a: dict, b: dict) -> bool:
    """Short direct contact cannot cross water or a diagonal water corner."""
    dx,dy = b['x']-a['x'],b['y']-a['y']
    count = max(1,abs(dx),abs(dy))
    cells = [(round(a['x']+dx*i/count),round(a['y']+dy*i/count)) for i in range(count+1)]
    return not (any(terr[y][x] == 2 for x,y in cells)
        or any(ax != bx and ay != by and (terr[ay][bx] == 2 or terr[by][ax] == 2)
               for (ax,ay),(bx,by) in zip(cells,cells[1:])))


def healing_near(u: dict, p: dict) -> bool:
    import minds
    from engine import terrain_of, same_land
    terr = terrain_of(u)
    key = u.get('parts', 0), len(u.get('people',[]))
    cached = u.get('_healers')
    if cached is None or cached[0] != key:
        cached = key, [q for q in u.get('people', []) if skills.qualified(q, 'healing')
                       and q.get('a') == minds.A_TEND and not q.get('w') and not q.get('ab')]
        u['_healers'] = cached
    dead = (u.get('_ctx') or {}).get('dead', [])
    alive = {q['id'] for q in u.get('people',[])}
    return any(q['id'] in alive and q not in dead and q.get('a') == minds.A_TEND and can_assist(u,q)
               and not q.get('w') and not q.get('ab') and skills.qualified(q,'healing')
               and abs(q['x']-p['x']) <= 2 and abs(q['y']-p['y']) <= 2
               and (q['x'], q['y']) == (q.get('tx'), q.get('ty'))
               and reachable_contact(terr,q,p) for q in cached[1])


def _skill_snapshot(p: dict) -> dict:
    return {t:dict(v) for t,v in p.get('skills', {}).items()}


def practice_work(u: dict, p: dict, tech: str, day: int, worked: bool) -> None:
    """An actual performed task can improve practice and be witnessed."""
    import minds
    if not worked or p in (u.get('_ctx') or {}).get('dead', []):
        return
    skills.practice(p, tech, day, worked=True)
    if not skills.can_teach(p, tech):
        return
    for q in _visible_people(u,p):
        if (not q.get('w') and _age(u,q) >= 3
                and q.get('a') not in (minds.A_SLEEP,minds.A_MATE,minds.A_BIRTH,minds.A_FIGHT)):
            learning.remember_work(q,p['id'],tech,p['x'],p['y'],day)
    # Witnesses are captured now, not after a later walk or camp relocation.
    witnesses = [{'id':q['id'], 'x':q['x'], 'y':q['y'], 'skills':_skill_snapshot(q)}
                 for q in u.get('people', []) if q is not p and not q.get('w') and not q.get('ab')
                 and _age(u, q) >= 3 and q.get('a') not in (minds.A_SLEEP, minds.A_MATE, minds.A_BIRTH, minds.A_FIGHT)
                 and (q['x']-p['x'])**2+(q['y']-p['y'])**2 <= CONTACT_RADIUS**2]
    if witnesses:
        u.setdefault('_demos', []).append((
            {'id':p['id'], 'x':p['x'], 'y':p['y'], 'skills':_skill_snapshot(p), 'topics':[tech]}, witnesses))


def _teach_frames(u: dict, frames: list, events: Optional[list] = None) -> None:
    """Instruction grants awareness only; no practice or stock-location reveal."""
    from engine import terrain_of
    dead = (u.get('_ctx') or {}).get('dead', [])
    living = {q['id']:q for q in u.get('people', []) if q not in dead and not q.get('w') and not q.get('ab')}
    terr = terrain_of(u) if u.get('kind') == 'LAGOON' and frames else None
    day = u.get('day', 0)
    offers = {}
    for teacher, listeners in frames:
        if teacher['id'] not in living:
            continue
        for listener in listeners:
            pid = listener['id']
            if pid == teacher['id'] or pid not in living or living[pid].get('skill_day') == day:
                continue
            dx,dy = teacher['x']-listener['x'],teacher['y']-listener['y']
            if dx*dx+dy*dy > CONTACT_RADIUS**2:
                continue
            if terr is not None and not reachable_contact(terr,teacher,listener):
                continue
            frozen_teacher = {'skills':teacher.get('skills', {})}
            frozen_listener = {'skills':listener.get('skills', {})}
            request=listener.get('request')
            offer=teacher.get('offer')
            requested=(teacher.get('topics') is None and request
                       and request['teacher'] == teacher['id'])
            if requested:
                if (not offer or offer.get('until_part',-1) < u.get('parts',0)
                        or offer['student'] != pid or offer['desired'] != request['tech']
                        or not skills.can_teach(frozen_teacher,request['tech'])):
                    continue
                topic=learning.missing_step(frozen_listener,request['tech'])
                topics=[topic] if topic == offer['tech'] else []
            else:
                topics=[row[0] for row in skills.TECH_LADDER]
            for order,(tech,parent,_,_) in enumerate(skills.TECH_LADDER):
                if tech not in topics or (teacher.get('topics') is not None and tech not in teacher['topics']):
                    continue
                if (not skills.can_teach(frozen_teacher, tech) or skills.level(frozen_listener, tech) > 0
                        or (parent is not None and not skills.knows(frozen_listener, parent))):
                    continue
                rank = (0 if requested else 1), order, teacher['id']
                offers.setdefault(pid,[]).append((rank,tech,teacher,bool(requested)))
                break
    for pid in sorted(offers):
        for _,tech,teacher,requested in sorted(offers[pid],key=lambda item:item[0]):
            verbal=teacher.get('topics') is None
            source=living[teacher['id']]
            if verbal and not learning.can_instruct(source,pid,day):
                continue
            if skills.expose(living[pid], tech, day, teacher=teacher['id'],
                             basis=('demonstration' if not verbal else 'requested_instruction' if requested else 'instruction'),
                             origin=teacher['skills'][tech].get('origin')):
                living[pid]['skill_day'] = day
                if verbal:
                    learning.record_instruction(source,pid,day)
                if requested and events is not None:
                    desired=teacher['offer']['desired']
                    message=f"{source['n']} explains {tech.replace('_',' ')} to {living[pid]['n']}"
                    if desired != tech:
                        message+=f", as a first step toward {desired.replace('_',' ')}"
                    events.append((day,u['kind'],'culture',message+'.'))
                goal=living[pid].get('learning')
                if goal and skills.knows(living[pid],goal['tech']):
                    learning.interrupt(living[pid])
                break


def perform_craft(u: dict, p: dict, day: int) -> None:
    """Quarter-day work, separate from the once/day food-harvest gate."""
    import animals
    import minds
    if u.get('kind') != 'LAGOON' or p.get('a') not in (minds.A_WORK, minds.A_WATCH, minds.A_TEND):
        return
    from engine import terrain_of, same_land
    dead = (u.get('_ctx') or {}).get('dead', [])
    if (p in dead or p.get('w') or p.get('ab')
            or (p['x'],p['y']) != (p.get('tx'),p.get('ty'))):
        return
    part = u.get('parts', 0)
    if p.get('craft_part') == part:
        return
    job = p.get('craft') or {}
    tech = 'fire' if p.get('a') == minds.A_WATCH else job.get('skill')
    if p.get('a') == minds.A_TEND:
        tech = 'healing'
    if not tech or not skills.knows(p, tech):
        return
    if p.get('a') == minds.A_WORK and (p['x'],p['y']) != (job.get('x'),job.get('y')):
        return
    p['craft_part'] = part
    st = camp_of(u, p)
    amount = body_capacity(p)*skills.level(p, tech)/PARTS_PER_DAY
    worked = False
    if tech == 'healing':
        worked = can_assist(u,p) and any(q not in dead and not q.get('ab') and q.get('inj', 0.) > 0
                     and abs(q['x']-p['x']) <= 1 and abs(q['y']-p['y']) <= 1
                     and reachable_contact(terrain_of(u),p,q)
                     for q in u.get('people', []))
    elif st is not None and at_camp(u, p):
        works = st.setdefault('works', {})
        if tech == 'preservation':
            available = max(0., st.get('store', 0.)-st.get('prepared', 0.))
            done = min(available, CARRY_PER_DAY*amount)
            st['prepared'] = st.get('prepared', 0.)+done
            worked = done > 0
        elif tech == 'fire':
            works['fire'] = works.get('fire', 0.)+amount
            if works['fire'] >= 1.:
                works['fire'] -= 1.
                st['fire_until'] = part+PARTS_PER_DAY
            worked = amount > 0
        elif tech == 'stone_tools':
            # Locally available craft materials remain an explicit abstraction.
            worked = amount > 0
        elif tech in CRAFT_WORK and not built(st, tech):
            animal = animals.nearest(u, p, animals.DEER, SIGHT) if tech == 'domestication' else None
            capture_ready = (animal is not None and (animal['x']-p['x'])**2+(animal['y']-p['y'])**2 <= 2)
            finishing = works.get(tech,0.)+amount >= CRAFT_WORK.get(tech,float('inf'))
            if tech != 'domestication' or (animal is not None and (not finishing or capture_ready)):
                works[tech] = min(CRAFT_WORK[tech],works.get(tech, 0.)+amount)
                worked = amount > 0
                if tech == 'domestication' and built(st, tech):
                    u['animals'].remove(animal)
                    st['domestic'] = st.get('domestic', 0)+1
    practice_work(u, p, tech, day, worked)
    if (not worked or (st is not None and tech in CRAFT_WORK and built(st,tech))
            or (tech == 'stone_tools' and skills.qualified(p,tech))):
        p['ad'] = 0
        p['craft'] = None


# The student knows a demonstrated method exists, not the teacher's whole mind.
def ready_for_instruction(u: dict, p: dict) -> bool:
    import minds
    return (_age(u,p) >= 12 and not p.get('w') and not p.get('ab')
            and p not in (u.get('_ctx') or {}).get('dead', [])
            and u.get('part',0) != PARTS_PER_DAY-1
            and p.get('hun',0.) < HUNGRY and p.get('thirst',0.) < 1.
            and p.get('ene',1.) >= .4 and p.get('inj',0.) <= .45
            and not (p.get('due') and p['due'] <= u.get('day',0))
            and p.get('a') not in (minds.A_BIRTH,minds.A_FIGHT,minds.A_MATE,
                                    minds.A_TEND,minds.A_WITHDRAW))


def _visible_people(u: dict, p: dict) -> list:
    from engine import terrain_of
    dead=(u.get('_ctx') or {}).get('dead',[])
    terr=terrain_of(u) if u.get('kind') == 'LAGOON' else None
    return [q for q in u.get('people',[]) if q is not p and q not in dead and not q.get('ab')
            and (q['x']-p['x'])**2+(q['y']-p['y'])**2 <= SIGHT*SIGHT
            and (terr is None or reachable_contact(terr,p,q))]


def _request_matches(u: dict, teacher: dict, pupil: dict, desired: Optional[str] = None) -> bool:
    """A current request after the caller has established direct local sight."""
    import minds
    goal=pupil.get('learning')
    return bool(goal and goal.get('until_part',-1) > u.get('parts',0)
                and goal['teacher'] == teacher['id'] and (desired is None or goal['tech'] == desired)
                and pupil.get('a') == minds.A_TALK and ready_for_instruction(u,pupil)
                and (pupil['x'],pupil['y']) == (pupil.get('tx'),pupil.get('ty'))
                and (pupil['x']-teacher['x'])**2+(pupil['y']-teacher['y'])**2 <= CONTACT_RADIUS**2)


def instruction_request(u: dict, teacher: dict) -> Optional[dict]:
    """An actually nearby communicated request, assessed at contact only."""
    import minds
    if (not ready_for_instruction(u,teacher)
            or not any(skills.can_teach(teacher,t) for t in teacher.get("skills",{}))):
        return None
    for q in sorted(_visible_people(u,teacher),key=lambda q:q['id']):
        goal=q.get('learning')
        if (not _request_matches(u,teacher,q)
                or q.get('skill_day') == u.get('day',0)
                or not skills.can_teach(teacher,goal['tech'])
                or not learning.can_instruct(teacher,q['id'],u.get('day',0))):
            continue
        step=learning.missing_step(q,goal['tech'])
        if step and skills.can_teach(teacher,step):
            return {'student':q['id'],'tech':step,'desired':goal['tech'],
                    'until_part':u.get('parts',0)+1}
    return None


def study_target(u: dict, p: dict, note: dict) -> tuple:
    """Go beside the last sighting; a remembered person is not remotely tracked."""
    from engine import terrain_of, dry_neighbors
    x,y=note['x'],note['y']
    if (x-p['x'])**2+(y-p['y'])**2 <= (CONTACT_RADIUS-1)**2:
        return p['x'],p['y']
    if u.get('kind') == 'LAGOON':
        choices=list(dry_neighbors(terrain_of(u),x,y))
        if choices:
            return min(choices,key=lambda pos:((pos[0]-p['x'])**2+(pos[1]-p['y'])**2,pos))
    return x,y


def update_learning(u: dict, p: dict) -> None:
    """Refresh only local sightings; needs and failed searches can end a pursuit."""
    import minds
    goal=p.get('learning')
    teaching=p.get('teaching')
    notes=p.get('experience',{}).get('mentors',[])
    awake=(not p.get('w') and not p.get('ab')
           and p.get('a') not in (minds.A_SLEEP,minds.A_BIRTH,minds.A_MATE,minds.A_FIGHT))
    visible=_visible_people(u,p) if awake and (notes or goal or teaching) else []
    for q in visible:
        learning.seen_person(p,q['id'],q['x'],q['y'],u.get('day',0))
    if goal:
        stop=False
        if p.get('a') != minds.A_TALK or not ready_for_instruction(u,p):
            learning.interrupt(p);stop=True
        elif skills.knows(p,goal['tech']):
            learning.interrupt(p);stop=True
        elif u.get('parts',0) >= goal['until_part']:
            learning.fail(p,u.get('day',0));stop=True
        else:
            seen=next((q for q in visible if q['id'] == goal['teacher']),None)
            if seen is not None:
                goal.update(x=seen['x'],y=seen['y'])
                p['tx'],p['ty']=study_target(u,p,goal)
            elif (p['x'],p['y']) == (p.get('tx'),p.get('ty')):
                learning.fail(p,u.get('day',0));stop=True
        if stop and p.get('a') == minds.A_TALK:
            p['ad']=0;p['tx'],p['ty']=p['x'],p['y']
    if teaching:
        pupil=next((q for q in visible if q['id'] == teaching['student']
                    and _request_matches(u,p,q,teaching['desired'])),None)
        # An offer covers its chosen TALK part and the following part, inclusive.
        if (p.get('a') != minds.A_TALK or not ready_for_instruction(u,p) or pupil is None
                or u.get('parts',0) > teaching['until_part']):
            p['teaching']=None
    # A request is a reason to reconsider one's own nonurgent activity. It
    # never assigns an activity or destination to the other participant.
    if (p.get('a') in (minds.A_REST,minds.A_WATCH,minds.A_TALK)
            and not p.get('learning') and not p.get('teaching')
            and instruction_request(u,p) is not None):
        p['ad']=0;p['tx'],p['ty']=p['x'],p['y']


def instruction_state(u: dict, p: dict) -> Optional[dict]:
    """Observer labels describe an active intention, never acquired competence."""
    import minds
    if (p.get('a') != minds.A_TALK or not ready_for_instruction(u,p)):
        return None
    goal=p.get('learning')
    if goal and u.get('parts',0) < goal['until_part']:
        return {'role':'seeking','tech':goal['tech'],'other':goal['teacher']}
    offer=p.get('teaching')
    if (offer and u.get('parts',0) <= offer['until_part']
            and (p['x'],p['y']) == (p.get('tx'),p.get('ty'))
            and any(q['id'] == offer['student'] and _request_matches(u,p,q,offer['desired'])
                    for q in _visible_people(u,p))):
        return {'role':'teaching','tech':offer['tech'],'other':offer['student']}
    return None
