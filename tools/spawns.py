"""Place the countries of year 1 on the map (SPEC 9.1): where, which race, which faith, which government.

make_countries(world) is called by worldgen.py; the result is worlds/<seed>/countries.yaml.
"""
import re
from collections import Counter, defaultdict, deque
from functools import cache

import content
import mapdata
import names
import raw_goods
from paths import GAME_DIR
from rng import Rng

COUNTRIES = 400
MIN_PER_RACE = 3
SPACING = 45                                    # pixels between two capitals ...
HOPS = 3                                        # ... and steps from one to the other: two empty locations between
NEAR = 1                                        # steps from an anomaly to the country that starts beside it
ROOM = 5                                        # locations that can be reached by land or strait from the start
ISLAND = 60                                     # a landmass of at most so many locations is a small island
CANDIDATES = 120                                # places compared for each country
SMALL = 10                                      # a race with at most so many countries has one homeland: it looks at more ...
SMALL_CANDIDATES = 300                          # ... places and rarely settles far from its own
FREE_SHARE = 0.2                                # countries that are not monarchies (SPEC 2)
BLOOD_COVENANT = "faith_blood"      # the same in every world, see data/outcasts.yaml


def fits(place, wants):
    """How well a location suits a race or a way of life, from 0 to 1."""
    wants, bonus = dict(wants), False
    if wants.pop("island", False):
        bonus = place["landmass"] <= ISLAND
    other = wants.pop("or", None)
    score = 0.2 if wants.pop("by_sea", False) and not place["coast"] else 1.0
    if wants.pop("coast", False):
        bonus = place["coast"]
        if not bonus and not wants:
            return 0.2
    if bonus:
        return 1.0
    for key, values in wants.items():
        if place[key] not in values:
            score *= 0.2
    return max(score, fits(place, other)) if other else score


@cache
def places():
    """Locations where a country may start, in file order."""
    land, room = mapdata.locations(), {}
    for start in land:
        if start not in room:
            group, todo = {start}, [start]
            while todo:
                here = todo.pop()
                for other in land[here]["neighbours"] + land[here]["straits"]:
                    if other not in group:
                        group.add(other)
                        todo.append(other)
            room.update(dict.fromkeys(group, len(group)))
    return {k: v for k, v in land.items()
            if room[k] >= ROOM and "wasteland" not in v["topography"] and not v["continent"].endswith("ocean_continent")}


def around(start, hops):
    """Locations at most so many steps away."""
    land, seen, todo = mapdata.locations(), {start: 0}, deque([start])
    while todo:
        here = todo.popleft()
        if seen[here] < hops:
            for other in land[here]["neighbours"] + land[here]["straits"]:
                if other not in seen:
                    seen[other] = seen[here] + 1
                    todo.append(other)
    return seen


def nearest(place, others, default):
    """The least mapdata.distance to one of the others. One root for all of them, because this runs a million times for a world."""
    x, y, width = place["x"], place["y"], mapdata.WIDTH
    squares = [min(dx := abs(x - o["x"]), width - dx) ** 2 + (y - o["y"]) ** 2 for o in others]
    return min(squares) ** 0.5 if squares else default


def race_counts():
    """Countries of each living race: the shares of SPEC 6.1, at least MIN_PER_RACE."""
    shares = {k: r["share"] for k, r in content.load("races")["races"].items() if r["share"]}
    exact = {k: COUNTRIES * s / 100 for k, s in shares.items()}
    out = {k: max(MIN_PER_RACE, int(v)) for k, v in exact.items()}
    for k in sorted(shares, key=lambda k: out[k] - exact[k]):
        if sum(out.values()) < COUNTRIES:
            out[k] += 1
    return out


def shuffled(rng, items):
    return [x for _, _, x in sorted((rng.random(), i, x) for i, x in enumerate(items))]


def beside(rng, sites, races):
    """{location: race} for a country near each anomaly, or an anomaly would lie undiscovered for centuries."""
    out = {}
    for site in sites:
        for hops in range(NEAR, 12):                                # the coast of an empty land may be far from any place
            here = [k for k in around(site, hops) if k in places() and k != site and k not in out]
            if here:
                break
        else:
            continue
        loc = max(here, key=lambda k: (places()[k]["climate"] != "arctic", rng.random()))
        out[loc] = rng.weighted({r: 0.01 + fits(places()[loc], races[r]["prefers"]) ** 2
                                 for r in races if races[r]["share"] and not races[r].get("outcast")})
    return out


def place_races(rng, first=None):
    """[(location, race)]. A subcontinent that is behind its part of the land attracts more.

    first: {location: race} of countries that are placed before all others.
    """
    land, races = places(), content.load("races")["races"]
    part, started = Counter(p["subcontinent"] for p in land.values()), Counter()
    free, taken = list(land), []
    blocked, by_cell, columns = set(), defaultdict(list), mapdata.WIDTH // SPACING + 1
    for name, p in land.items():
        by_cell[p["x"] // SPACING, p["y"] // SPACING].append(name)

    def settle(name, race):
        p = land[name]
        taken.append((name, race))
        started[p["subcontinent"]] += 1
        blocked.update(around(name, HOPS - 1))
        cx, cy = p["x"] // SPACING, p["y"] // SPACING
        blocked.update(o for dx in (-1, 0, 1) for dy in (-1, 0, 1) for o in by_cell.get(((cx + dx) % columns, cy + dy), [])
                       if mapdata.distance(p, land[o]) < SPACING)

    counts = race_counts()
    for name, race in (first or {}).items():
        counts[race] -= 1
        settle(name, race)
    small = {r for r, n in race_counts().items() if n <= SMALL}
    for race in shuffled(rng, [r for r, n in counts.items() for _ in range(n)]):
        own = [land[loc] for loc, r in taken if r == race]
        found, tries = {}, 0
        while len(found) < (SMALL_CANDIDATES if race in small else CANDIDATES) and tries < 20000:
            tries += 1
            name = rng.pick(free)
            if name in found or name in blocked:
                continue
            place = land[name]
            near = nearest(place, own, 0)
            kin = 1 / (1 + (near / 800) ** 2)                       # a race keeps together, but not in one lump
            harsh = 0.3 if place["climate"] == "arctic" and "arctic" not in races[race]["prefers"].get("climate", []) else 1
            here = place["subcontinent"]
            behind = max(0.1, 1 - started[here] / (COUNTRIES * part[here] / len(land)))
            found[name] = (fits(place, races[race]["prefers"]) ** 2 * ((0.05 if race in small else 0.3) + kin) * harsh * behind) ** 2
        if not found:
            raise ValueError("no free place for another country")
        settle(rng.weighted(found), race)
    order = {k: i for i, k in enumerate(land)}
    return sorted(taken, key=lambda t: order[t[0]])


def spread_faiths(rng, faiths, spots, goods):
    """{location: faith}. Each faith starts in a place that suits it and grows from there."""
    land = {loc: places()[loc] | {"goods": goods[loc]} for loc, _ in spots}
    races, styles = content.load("races")["races"], content.load("lifestyles")["lifestyles"]
    out = {loc: BLOOD_COVENANT for loc, race in spots if races[race].get("outcast")}
    left = {loc: race for loc, race in spots if loc not in out}

    def suits(faith, loc):
        style = faith["lifestyle"]
        return (0.1 + fits(land[loc], styles[style]["places"])) * races[left[loc]].get("lifestyles", {}).get(style, 1)

    size = {f["id"]: 0.6 + 0.8 * rng.random() for f in faiths}      # some faiths are greater than others
    total, target = sum(size.values()), len(left)
    size = {k: v / total * target for k, v in size.items()}
    # What a location thinks of each faith is worked out once; the nearest believers change as faiths grow.
    liking = {f["id"]: {loc: suits(f, loc) for loc in left} for f in faiths}
    kin = {f["id"]: dict.fromkeys(left, 0.0) for f in faiths}
    count, cradles = Counter(), []

    def join(faith, loc):
        out[loc] = faith
        race = left.pop(loc)
        count[faith] += 1
        for other, other_race in left.items():
            closeness = 1 / (1 + (mapdata.distance(land[loc], land[other]) / 250) ** 2)
            kin[faith][other] = max(kin[faith][other], closeness * (1 if race == other_race else 0.4))

    for f in faiths:                                                # cradles lie far apart
        def apart(loc):
            near = nearest(land[loc], [land[c] for c in cradles], 2000)
            return min(near / 1000, 1) ** 2
        loc = rng.weighted({loc: (liking[f["id"]][loc] * apart(loc)) ** 2 for loc in left})
        cradles.append(loc)
        join(f["id"], loc)
    while left:
        faith = min(size, key=lambda k: count[k] / size[k])
        join(faith, max(left, key=lambda loc: (0.02 + kin[faith][loc]) * liking[faith][loc] ** 0.5))
    return out


def choose_governments(rng, spots, faith_of, faiths):
    """{location: government type}. Every fifth country is something other than a monarchy."""
    styles = content.load("lifestyles")["lifestyles"]
    style = {f["id"]: f["lifestyle"] for f in faiths}
    weights = {loc: styles[style[faith_of[loc]]]["free"] for loc, _ in spots if faith_of[loc] in style}
    out = {loc: "monarchy" for loc, _ in spots}
    for _ in range(min(round(COUNTRIES * FREE_SHARE), sum(w > 0 for w in weights.values()))):
        loc = rng.weighted(weights)
        weights[loc] = 0
        out[loc] = next(g for g in styles[style[faith_of[loc]]]["governments"] if g != "monarchy")
    return out


@cache
def free_tags():
    """Tags that the game does not use: letter, digit, letter."""
    used = set()
    for f in (GAME_DIR / "in_game/setup/countries").glob("*.txt"):
        used.update(re.findall(r"^\s*([A-Z][A-Z0-9]{2})\s*=", f.read_text(encoding="utf-8-sig"), re.M))
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return [t for a in letters for d in "0123456789" for b in letters if (t := a + d + b) not in used]


def make_countries(world):
    seed = world["seed"]
    faiths = [f for f in world["faiths"] if f["kind"] == "active"]
    first = beside(Rng(seed, "spawns beside anomalies"), raw_goods.anomalies_of(seed), content.load("races")["races"])
    spots = place_races(Rng(seed, "spawn points"), first)
    faith_of = spread_faiths(Rng(seed, "spawn faiths"), faiths, spots, raw_goods.of_world(seed))
    government = choose_governments(Rng(seed, "spawn governments"), spots, faith_of, faiths)
    name_rng, generators = Rng(seed, "country names"), content.load("names")["races"]
    taken, out = set(), []
    for tag, (loc, race) in zip(free_tags(), spots):
        while (name := names.make(name_rng, generators[race], "place", taken))["ru"] in taken:
            pass                                # different in English, the same in Russian letters
        taken |= set(name.values())
        out.append({"tag": tag, "name": name, "location": loc, "race": race, "faith": faith_of[loc],
                    "government": government[loc]})
    return out


if __name__ == "__main__":
    import time
    import worldgen
    for s in range(1, 4):
        w, t = worldgen.make_world(s), time.time()
        c = make_countries(w)
        land, races = places(), content.load("races")["races"]
        print(s, f"{time.time() - t:.1f} s", dict(Counter(land[x["location"]]["continent"] for x in c)))
        print("  suits", {r: round(sum(fits(land[x["location"]], races[r]["prefers"]) == 1 for x in c if x["race"] == r)
                                   / n, 2) for r, n in race_counts().items()})
        print("  faiths", sorted(Counter(x["faith"] for x in c).values()), dict(Counter(x["government"] for x in c)))
