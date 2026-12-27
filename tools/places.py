"""Land that is better than the rest: rich deposits and the eleven unique places of data/places.yaml.

    python tools/places.py --seed 1
"""
import argparse
import sys
from functools import cache

import content
import mapdata
import raw_goods
from blocks import block, join, loc_file, static_modifiers
from rng import Rng


def around(start, steps, land):
    """Locations within so many steps from neighbour to neighbour."""
    seen, edge = {start}, {start}
    for _ in range(steps):
        edge = {n for k in edge for n in land[k]["neighbours"] if n in land} - seen
        seen |= edge
    return seen


def fits(loc, rule, land, goods):
    p, links = land[loc], rule.get("links", [1, 99])
    return (all(p[k] in values for k, values in rule.get("where", {}).items())
            and ("good" not in rule or goods[loc] in rule["good"])
            and ("coast" not in rule or p["coast"] == rule["coast"])
            and links[0] <= len(p["neighbours"]) <= links[1])


def neighbours(loc, near, land, goods):
    """Those neighbours of a place that feel it."""
    found = [n for n in sorted(land[loc]["neighbours"]) if n in land and ("good" not in near or goods[n] in near["good"])]
    if near.get("side") == "east":                                   # the map wraps round
        found = [n for n in found if 0 < (land[n]["x"] - land[loc]["x"]) % mapdata.WIDTH < mapdata.WIDTH / 2]
    return found


def grow(rng, start, size, rule, land, goods, closed):
    """So many locations side by side, or None."""
    chosen = [start]
    while len(chosen) < size:
        edge = sorted({n for k in chosen for n in land[k]["neighbours"] if n in land and n not in chosen
                       and n not in closed and fits(n, rule, land, goods)})
        if not edge:
            return None
        chosen.append(rng.pick(edge))
    return chosen


def draw(seed, land, goods, taken=()):
    """({place: [locations]}, {place: [neighbours that feel it]}). goods: {location: good}, only read."""
    data, closed = content.load("places"), set(taken)
    out, near = {}, {}
    for name, rule in data["places"].items():
        rng = Rng(seed, "unique places", name)
        size = rng.integer(*rule["size"])
        sites = [k for k in sorted(land) if k not in closed and fits(k, rule, land, goods)]
        sites.sort(key=lambda _: rng.random())
        for site in sites:
            found = grow(rng, site, size, rule, land, goods, closed)
            felt = sorted({n for k in found or [] for n in neighbours(k, rule["near"], land, goods)} - set(found or [])
                          ) if "near" in rule else []
            if found and (felt or "near" not in rule):
                out[name], near[name] = found, felt
                closed |= {n for k in found for n in around(k, data["gap"], land)}
                break
        else:
            raise ValueError(f"no room for {name}")
    return out, near


@cache
def of_world(seed):
    """The unique places of a world: ({place: [locations]}, {place: [neighbours that feel it]})."""
    goods, marked = raw_goods.natural(seed)
    return draw(seed, mapdata.locations(), goods, marked)


@cache
def deposits(seed):
    """{location: number of its deposit}. A place that is special already gets none."""
    places, near = of_world(seed)
    special = {k for part in (places, near) for v in part.values() for k in v} | set(raw_goods.anomalies_of(seed)) | set(raw_goods.found_in(seed))
    levels = [d["above"] for d in content.load("places")["deposits"]]
    rng, out = Rng(seed, "rich deposits"), {}
    for loc in sorted(mapdata.locations()):
        luck = rng.normal(0, 1)
        if luck >= levels[0] and loc not in special:
            out[loc] = sum(luck >= x for x in levels) - 1
    return out


def modifiers():
    """{key: (category, name, desc, effects)}"""
    def entry(words, effects):
        return "location", words["name"], words["desc"], effects

    data = content.load("places")
    out = {f"fu_deposit_{i}": entry(d, {"local_raw_material_output": d["bonus"]}) for i, d in enumerate(data["deposits"])}
    for k, p in data["places"].items():
        out[f"fu_place_{k}"] = entry(p, p["effects"])
        if "near" in p:
            out[f"fu_near_{k}"] = entry(p["near"], p["near"]["effects"])
    return out


def of_locations(seed):
    """{location: [keys of its modifiers]}"""
    places, near = of_world(seed)
    out = {loc: [f"fu_deposit_{i}"] for loc, i in deposits(seed).items()}
    for prefix, part in [("fu_place", places), ("fu_near", near)]:
        for name, locs in part.items():
            for loc in locs:
                out.setdefault(loc, []).append(f"{prefix}_{name}")
    return dict(sorted(out.items()))


def generate(seed=1):
    lines = [f"location:{loc} = {{ add_location_modifier = {{ modifier = {k} years = -1 mode = replace }} }}"
             for loc, keys in of_locations(seed).items() for k in keys]
    script, texts = static_modifiers(modifiers())
    return {
        "in_game/common/on_action/fu_places.txt": join([
            "# Generated by tools/places.py from data/places.yaml.", "on_game_start = { on_actions = { fu_places_start } }",
            block("fu_places_start", block("effect", *lines))]),
        "main_menu/common/static_modifiers/fu_places.txt": script,
        **loc_file("fu_places", texts)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=1)
    seed = p.parse_args().seed
    sys.stdout.reconfigure(encoding="utf-8")
    goods, (places, near), rich = raw_goods.of_world(seed), of_world(seed), deposits(seed)
    for k, locs in places.items():
        print(f"{k}: {', '.join(f'{x} ({goods[x]})' for x in locs)}; {mapdata.locations()[locs[0]]['region']}"
              + (f"; felt by {len(near[k])}" if near[k] else ""))
    print("rich deposits:", [list(rich.values()).count(i) for i in range(len(content.load("places")["deposits"]))])
