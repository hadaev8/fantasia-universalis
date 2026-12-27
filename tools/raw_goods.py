"""Choose raw materials before placing countries, without changing mapdata.locations().

    python tools/raw_goods.py --seed 1
"""
import argparse
import math
from collections import Counter, defaultdict
from functools import cache
from heapq import nsmallest

import content
import mapdata
from rng import Rng

FIELDS = ("topography", "vegetation", "climate")


def weight(rule, place, penalty):
    """Multiply terrain preferences, reserving zero for impossible habitats."""
    if any(place[k] not in vs for k, vs in rule.get("only", {}).items()):
        return 0
    if any(place[k] in vs for k, vs in rule.get("exclude", {}).items()):
        return 0
    misses = sum(place[k] not in vs for k, vs in rule.get("prefer", {}).items())
    misses += sum(place[k] in vs for k, vs in rule.get("avoid", {}).items())
    w = penalty ** misses
    if place["coast"]:
        w *= rule["coast"]
    for field in FIELDS:
        w *= rule[field].get(place[field], 1)
    if not 0 < w < math.inf:
        raise ValueError("use positive base weights and only/exclude for limits")
    return w


def _matches(place, where):
    return all(place[k] in values for k, values in where.items())


def _scores(data, place, goods):
    scores = {g: weight(data["goods"][g], place, data["outside_weight"]) for g in goods}
    for province in data["province_types"].values():
        if _matches(place, province["where"]):
            for g, factor in province["goods"].items():
                if g not in data["goods"] or not 0 <= factor < math.inf:
                    raise ValueError(f"invalid province multiplier for {g}")
                if g in scores:
                    scores[g] *= factor
    return scores


def _vanilla_targets(land, data):
    rules = {g: r for g, r in data["goods"].items() if not r.get("new")}
    vanilla = Counter(p["goods"] for p in land.values())
    unknown = vanilla.keys() - rules.keys()
    if unknown:
        raise ValueError(f"unknown raw goods: {sorted(unknown)}")
    # A test map or a piece of the world has its own mix of goods.
    if len(land) != data["reference_size"]:
        return Counter({g: vanilla[g] for g in rules if g in vanilla})
    counts = {g: r["count"] for g, r in rules.items()}
    if any(n < 0 for n in counts.values()) or not sum(counts.values()):
        raise ValueError("raw goods counts must be non-negative with a positive sum")
    # Largest remainders let a modder tune one count without balancing the others.
    total = sum(counts.values())
    shares = {g: n * len(land) / total for g, n in counts.items()}
    targets = {g: int(n) for g, n in shares.items()}
    left = len(land) - sum(targets.values())
    for g in sorted(targets, key=lambda g: targets[g] - shares[g])[:left]:
        targets[g] += 1
    return +Counter(targets)


def _targets(land, data, include_new):
    counts = _vanilla_targets(land, data)
    if include_new:
        for good, rule in data["goods"].items():
            if not rule.get("new"):
                continue
            # On a small map there may be fewer suitable places than requested.
            room = sum(rule["take_from"].values())
            if len(land) != data["reference_size"]:
                room = sum(_scores(data, p, [good])[good] > 0 for p in land.values())
            for source, n in rule["take_from"].items():
                if data["goods"][source].get("new") or not isinstance(n, int) or n < 0:
                    raise ValueError(f"invalid transfer from {source} to {good}")
                moved = min(counts[source], n, room)
                room -= moved
                counts[source] -= moved
                counts[good] += moved
    return +counts


def _apart(a, b):
    """Squared distance of two places. The map wraps round."""
    dx = abs(a["x"] - b["x"])
    dx = min(dx, mapdata.WIDTH - dx)
    return dx * dx + (a["y"] - b["y"]) ** 2


def _draw_homes(seed, land, counts, weights, data):
    """{special good: [home, ...]}. A home is a list of locations, the one in its middle first.

    A home is the well suited land around a point, also across a border or a strait.
    """
    out, drawn = {}, []                         # drawn: middle and squared radius of every home
    special = data["special"]
    # Without coordinates there is no near and far, so nothing has a home.
    if any("x" not in land[k] for k in weights):
        return out
    for good, own in special["goods"].items():
        if good not in data["goods"]:
            raise ValueError(f"unknown special good: {good}")
        rule = {**special["defaults"], **(own or {})}
        if not (1 <= rule["homes"][0] <= rule["homes"][1] and 0 <= rule["outside"] <= 1
                and 1 <= rule["room"] <= rule["choice"]):
            raise ValueError(f"invalid homes of {good}")
        fit = sorted((w[good] for w in weights.values() if w.get(good)), reverse=True)
        if not fit:
            continue
        rng = Rng(seed, "homes of raw goods", good)
        homes = rng.integer(*rule["homes"])
        inside = counts[good] * (1 - rule["outside"])
        size = math.ceil(inside * rule["room"] / homes)
        # The best land for this good, wherever it lies. The seed chooses between its parts.
        least = fit[min(len(fit), math.ceil(counts[good] * rule["choice"])) - 1]
        free = [k for k in weights if weights[k][good] >= least]
        out[good] = []
        for _ in range(homes):
            if not free or not size:
                break
            tries = {}
            for middle in sorted({rng.pick(free) for _ in range(special["tries"])}):
                here = land[middle]
                near = nsmallest(size, ((_apart(here, land[k]), k) for k in free))
                radius = near[-1][0] + 1
                # Prefer good land, compact homes, and those that leave the homes drawn before alone.
                chance = weights[middle][good] / radius
                for other, r in drawn:
                    chance *= min(1, _apart(here, land[other]) / (2 * (radius + r)) + 0.01)
                tries[middle] = chance, radius, [k for _, k in near]
            middle = rng.weighted({k: v[0] for k, v in tries.items()})
            _, radius, home = tries[middle]
            drawn.append((middle, radius))
            out[good].append(home)
            taken = set(home)
            free = [k for k in free if k not in taken]
    return out


def _settle(counts, weights, homes, data):
    """Split each special good in two: one part legal only in its homes, the other only elsewhere.

    So every later step keeps the shares by itself. Returns new counts and weights and {name of a part: good}.
    """
    counts, living, parts = Counter(counts), defaultdict(tuple), {}
    for good, places in homes.items():
        inner = {k for home in places for k in home}
        elsewhere = sum(k not in inner and w[good] > 0 for k, w in weights.items())
        share = {**data["special"]["defaults"], **(data["special"]["goods"][good] or {})}["outside"]
        n = counts[good]
        strays = min(int(n * share + 0.5), elsewhere)
        if not inner or n - strays > len(inner):
            continue                            # a small map without room for homes
        counts[good], counts[good + " astray"] = n - strays, strays
        parts[good] = parts[good + " astray"] = good
        for k in inner:
            living[k] += (good,)
    tables, out = {}, {}
    for loc, scores in weights.items():
        key = id(scores), living.get(loc, ())   # many locations share one table
        if key not in tables:
            table = tables[key] = dict(scores)
            for part, good in parts.items():
                table[part] = scores[good] if (part == good) == (good in key[1]) else 0
        out[loc] = tables[key]
    return +counts, out, parts


def _make_room(good, weights, out, seen):
    """Move a previously placed good, possibly along a chain, to free a legal spot."""
    seen.add(good)
    for loc, w in weights.items():
        if loc not in out and w[good]:
            out[loc] = good
            return True
    for loc, other in out.items():
        if other not in seen and weights[loc][good] and _make_room(other, weights, out, seen):
            out[loc] = good
            return True
    return False


def _place(rng, counts, weights):
    """Weighted sampling without replacement, giving the tightest limits first pick."""
    out = {}

    def priority(g):
        scores = [w[g] for w in weights.values() if w[g]]
        available = len(scores)
        if available < counts[g]:
            raise ValueError(f"{g} needs {counts[g]} places, only {available} are legal")
        if available == len(weights):
            # Among unrestricted goods, favour narrow habitats (e.g. fish).
            return (1, math.fsum(scores) / max(scores))
        return (0, available / counts[g])

    for g in sorted(counts, key=priority):
        # Independent exponential waiting times. The faster a place's clock, the
        # more likely it is to be among the first count[g] to ring.
        ranked = ((-math.log1p(-rng.random()) / w[g], loc)
                  for loc, w in weights.items() if loc not in out and w[g])
        chosen = nsmallest(counts[g], ranked)
        for _, loc in chosen:
            out[loc] = g
        for _ in range(counts[g] - len(chosen)):
            if not _make_room(g, weights, out, set()):
                raise ValueError(f"no legal assignment for {g} with these counts")
    return out


def _mix(rng, land, weights, out, bonus):
    """Trade pairs, keeping totals exact while making small districts."""
    names = list(weights)
    near = {k: [n for n in land[k]["neighbours"] if n in out] for k in names}

    def gain(a, b, old, new):
        # A shared border between the two being swapped cannot change.
        goods = [out[n] for n in near[a] if n != b]
        return goods.count(new) - goods.count(old)

    for _ in range(6 * len(names)):
        a, b = rng.pick(names), rng.pick(names)
        x, y = out[a], out[b]
        if x == y or not weights[a][y] or not weights[b][x]:
            continue
        # Metropolis step: give a small bonus for each extra matching border.
        ratio = weights[a][y] * weights[b][x] / (weights[a][x] * weights[b][y])
        if rng.chance(ratio * bonus ** (gain(a, b, x, y) + gain(b, a, y, x))):
            out[a], out[b] = y, x


def _feed_regions(rng, land, weights, out, food):
    """Trade for food only from regions that can spare it. Round half up."""
    regions = defaultdict(list)
    for loc in weights:
        regions[land[loc]["region"]].append(loc)
    surplus = {}
    for region, places in regions.items():
        before = sum(land[k]["goods"] in food for k in places)
        floor = (before + 1) // 2 if len(places) >= 30 else 0
        surplus[region] = sum(out[k] in food for k in places) - floor
    if all(n >= 0 for n in surplus.values()):
        return surplus
    donors = sorted((k for k in weights if out[k] in food), key=lambda k: rng.random())
    for region, places in regions.items():
        if surplus[region] >= 0:
            continue
        for a in sorted(places, key=lambda k: rng.random()):
            if out[a] in food:
                continue
            for b in donors:
                source = land[b]["region"]
                if surplus[source] <= 0 or out[b] not in food or not weights[a][out[b]]:
                    continue
                displaced = out[a]
                out[a] = out.pop(b)
                if weights[b][displaced]:
                    out[b] = displaced
                # A donor may be unsuitable for the outgoing good. Try a chain
                # of non-food trades, so no other region loses food in the process.
                elif not _make_room(displaced, weights, out, food.copy()):
                    out[b], out[a] = out[a], displaced
                    continue
                surplus[source] -= 1
                surplus[region] += 1
                break
            if surplus[region] == 0:
                break
        if surplus[region] < 0:
            raise ValueError(f"cannot meet food floor in {region} with legal swaps")
    return surplus


def _vary_regions(rng, land, weights, out, surplus, food, fixed, least):
    """Trade common goods until every region of 30 or more locations has enough different ones, if it can be done.

    fixed: goods and locations that stay as they are.
    """
    regions = defaultdict(list)
    for loc in weights:
        regions[land[loc]["region"]].append(loc)
    have = {r: Counter(out[k] for k in places) for r, places in regions.items()}
    big = {r for r, places in regions.items() if len(places) >= 30}
    for region in regions:
        if region not in big or len(have[region]) >= least:
            continue
        donors = sorted(weights, key=lambda _: rng.random())
        for a in sorted(regions[region], key=lambda _: rng.random()):
            x = out[a]
            if x in fixed or a in fixed or have[region][x] < 2:
                continue
            best = 0
            for b in donors:
                y, source = out[b], land[b]["region"]
                if y in fixed or b in fixed or y in have[region] or not weights[a][y] or not weights[b][x]:
                    continue
                gain = int(y in food) - int(x in food)
                if surplus[region] < -gain or surplus[source] < gain:
                    continue
                if source in big and have[source][y] < 2 and x in have[source] and len(have[source]) <= least:
                    continue
                fit = weights[a][y] * weights[b][x] / (weights[a][x] * weights[b][y])
                if fit > best:
                    best, donor = fit, b
            if not best:
                continue
            y, source = out[donor], land[donor]["region"]
            out[a], out[donor] = y, x
            gain = int(y in food) - int(x in food)
            surplus[region] += gain
            surplus[source] -= gain
            have[region] += Counter({y: 1})
            have[region] -= Counter({x: 1})
            have[source] += Counter({x: 1})
            have[source] -= Counter({y: 1})
            if len(have[region]) >= least:
                break


def _add_anomalies(seed, land, weights, out, surplus, data):
    """Swap in exceptions last. Only the marked end of a swap ignores habitat."""
    marked = {}
    used_regions = set()
    food = set(data["food"])
    for name, rule in data.get("anomalies", {}).items():
        rng = Rng(seed, "raw goods anomalies", name)
        good = rule["good"]
        low, high = rule["count"]
        wanted = rng.integer(low, high)
        # weights has a stable location order, even if the input map was reordered.
        donors = [k for k in weights if out[k] == good and k not in marked]
        sites = [k for k in weights if out[k] != good and _matches(land[k], rule["where"])]
        donors.sort(key=lambda _: rng.random())
        sites.sort(key=lambda _: rng.random())
        placed = 0
        for site in sites:
            if placed == wanted:
                break
            region = land[site]["region"]
            if region in used_regions:
                continue
            displaced = out[site]
            gain = int(good in food) - int(displaced in food)
            for donor in donors:
                if out[donor] != good or not weights[donor][displaced]:
                    continue
                source = land[donor]["region"]
                if source != region and (surplus[source] < gain or surplus[region] < -gain):
                    continue
                out[site], out[donor] = good, displaced
                surplus[region] += gain
                surplus[source] -= gain
                marked[site] = name
                used_regions.add(region)
                placed += 1
                break
        # Subsets and test maps may have no suitable terrain or no donor at all.
        if placed < low and len(land) == data["reference_size"]:
            raise ValueError(f"{name} needs at least {low} sites, only {placed} swaps possible")
    return marked


def assign(seed, land, *, include_new=False):
    """Return just the goods, including any anomalies, without changing the input."""
    return assign_with_anomalies(seed, land, include_new=include_new)[0]


@cache
def natural(seed):
    """({location: good}, {location: anomaly id}) before the unique places change anything."""
    return assign_with_anomalies(seed, mapdata.locations(), include_new=True)


@cache
def _world(seed):
    import places
    (goods, marked), land, data = natural(seed), mapdata.locations(), content.load("raw_goods")
    out, food = dict(goods), set(data["food"])
    for name, locs in places.of_world(seed)[0].items():
        gives = content.load("places")["places"][name].get("gives")
        if gives:                                   # one of these takes the place of what grew here
            rng = Rng(seed, "goods of unique places", name)
            wanted = rng.pick([g for g in gives if g not in food])
            for loc in locs:                        # it comes from a warm location, if possible one fit for the old good
                donors = [k for k in sorted(land) if out[k] == wanted and k not in locs]
                fit = [k for k in donors if _scores(data, land[k], [out[loc]])[out[loc]]]
                donor = rng.pick(fit or donors)
                out[loc], out[donor] = out[donor], out[loc]
    closed = {k for v in places.of_world(seed)[0].values() for k in v}
    found = find(seed, land, {k: g for k, g in out.items() if g not in food and k not in marked}, data["found"], closed)
    return out | {k: data["found"][name]["good"] for k, name in found.items()}, marked, found


def find(seed, land, goods, rules, closed=()):
    """{location: key of "found"}. goods: the places that may be taken. Drawn last and with a chance of its own, so nothing else moves."""
    out = {}
    for name, rule in rules.items():
        rng = Rng(seed, "goods found ready", name)
        sites = [k for k in sorted(goods) if k not in closed]
        sites.sort(key=lambda _: rng.random())
        wanted, regions = rng.integer(*rule["count"]), {land[k]["region"] for k in out}
        for site in sites:
            if wanted and land[site]["region"] not in regions:
                out[site] = name
                regions.add(land[site]["region"])
                wanted -= 1
    return out


@cache
def of_world(seed):
    """{location: good} with the names of the game: our own goods (tools/goods.py) begin with fu_."""
    rules = content.load("raw_goods")["goods"]
    return {k: f"fu_{g}" if rules.get(g, {}).get("new") else g for k, g in _world(seed)[0].items()}


def anomalies_of(seed):
    """{location: anomaly id}"""
    return _world(seed)[1]


def found_in(seed):
    """{location: key of "found"}: goods that other places only make in buildings."""
    return _world(seed)[2]


def _start(seed, land, include_new):
    """What the terrain and the seed decide first: the YAML, counts, weights and homes."""
    data = content.load("raw_goods")
    counts = _targets(land, data, include_new)
    # The same terrain occurs many times. Share its score table between locations.
    scores, weights = {}, {}
    for name in sorted(land):
        p = land[name]
        key = (p["topography"], p["vegetation"], p["climate"], p["coast"])
        if key not in scores:
            scores[key] = _scores(data, p, counts)
        weights[name] = scores[key]
    return data, counts, weights, _draw_homes(seed, land, counts, weights, data)


def homes_of(seed, land, *, include_new=False):
    """{special good: [[location in the middle of the home, its other locations...], ...]}"""
    return _start(seed, land, include_new)[3]


def assign_with_anomalies(seed, land, *, include_new=False):
    """Return ({location: good}, {exceptional location: anomaly id}).

    include_new adds the goods marked "new" in the YAML. The mod defines them in data/goods.yaml.
    """
    data, counts, weights, homes = _start(seed, land, include_new)
    rng, food = Rng(seed, "raw goods"), set(data["food"])
    counts, split, parts = _settle(counts, weights, homes, data)
    eaten = food | {part for part, good in parts.items() if good in food}
    out = _place(rng, counts, split)
    _mix(rng, land, split, out, data["neighbour_bonus"])
    surplus = _feed_regions(rng, land, split, out, eaten)
    out = {k: parts.get(out[k], out[k]) for k in weights}
    marked = _add_anomalies(seed, land, weights, out, surplus, data)
    _vary_regions(rng, land, weights, out, surplus, food, marked.keys() | set(parts.values()), data["least_goods"])
    return out, marked


def spread(land, made):
    """{good: (% of all land in regions without it, % of its sources in its three biggest regions)}"""
    size, found = Counter(p["region"] for p in land.values()), defaultdict(Counter)
    for k, good in made.items():
        found[good][land[k]["region"]] += 1
    return {good: (100 * sum(n for r, n in size.items() if r not in regions) / len(land),
                   100 * sum(n for _, n in regions.most_common(3)) / sum(regions.values()))
            for good, regions in found.items()}


def report_homes(land, made, homes):
    """How rare the special goods are, next to vanilla, and where their homes lie."""
    vanilla = {k: p["goods"] for k, p in land.items()}
    before, after, totals = spread(land, vanilla), spread(land, made), Counter(made.values())
    lines = ["SPECIAL GOODS (generated / vanilla)",
             f"  {'':10} {'number':>6} {'% of land without':>18} {'% in top 3 regions':>19} {'% at home':>10}  homes"]
    mean = []
    for good, places in homes.items():
        if not totals[good]:
            continue
        old = [f"{x:.0f}" for x in before[good]] if good in before else ["-", "-"]
        inner = [[k for k in home if made[k] == good] for home in places]
        names = []
        for home in inner:
            # The largest region, and any other that holds at least a fifth of the home.
            top = Counter(land[k]["region"] for k in home).most_common()
            names.append("+".join(r.replace("_region", "") for r, n in top if n >= min(top[0][1], len(home) / 5))
                         + f" {len(home)}")
        if good in before:
            mean.append((after[good][0], before[good][0]))
        lines.append(f"  {good:10} {totals[good]:6} {f'{after[good][0]:.0f} / {old[0]}':>18} "
                     f"{f'{after[good][1]:.0f} / {old[1]}':>19} "
                     f"{100 * sum(map(len, inner)) / totals[good]:10.0f}  " + ", ".join(names))
    if mean:
        new, old = (sum(x) / len(mean) for x in zip(*mean))
        lines.append(f"  mean of the goods of vanilla: {new:.0f} / {old:.0f} % of land without")
    if all("continent" in p for p in land.values()):
        where = defaultdict(set)
        for good, places in homes.items():
            for home in places:
                where[land[home[0]]["continent"]].add(good)
        for continent, n in Counter(p["continent"] for p in land.values()).most_common():
            lines.append(f"  {continent} ({n}): " + (", ".join(sorted(where[continent])) or "no home"))
    kinds = defaultdict(set)
    for k, good in made.items():
        kinds[land[k]["region"]].add(good)
    size = Counter(p["region"] for p in land.values())
    if few := {r: len(v) for r, v in kinds.items() if size[r] >= 30}:
        poorest = min(sorted(few), key=few.get)
        lines.append(f"  different goods in a region of 30 or more: mean {sum(few.values()) / len(few):.1f}, "
                     f"least {few[poorest]} ({poorest})")
    return "\n".join(lines)


def report(land, made, *, all_goods=False):
    """Show the leading goods plus gold and wool, as shares of each terrain or climate."""
    lines = ["Shares in % (generated / vanilla)" + ("" if all_goods else ", top three plus gold and wool")]
    fauna = ("ivory", "elephants", "mammoths")
    totals = Counter(made.values())
    lines.append("Locations: " + "  ".join(f"{g} {totals[g]}" for g in fauna))
    for field in ("topography", "climate"):
        lines.append(field.upper())
        groups = defaultdict(list)
        for k, p in land.items():
            groups[p[field]].append(k)
        for value, keys in sorted(groups.items()):
            n = len(keys)
            before = Counter(land[k]["goods"] for k in keys)
            after = Counter(made[k] for k in keys)
            if all_goods:
                goods = sorted(before.keys() | after.keys())
            else:
                goods = [g for g, _ in after.most_common(3)]
                goods += [g for g in ("goods_gold", "wool") if g not in goods]
            row = "  ".join(f"{g} {100*after[g]/n:.1f}/{100*before[g]/n:.1f}" for g in goods)
            if field == "climate" and not all_goods:
                row += "  | counts: " + "  ".join(f"{g} {after[g]}" for g in fauna)
            lines.append(f"  {value} ({n})  {row}")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--all", action="store_true", help="compare every good in each group")
    parser.add_argument("--include-new", action="store_true", help="include optional goods such as mammoths")
    args = parser.parse_args()
    land = mapdata.locations()
    made, anomalies = assign_with_anomalies(args.seed, land, include_new=args.include_new)
    print(report(land, made, all_goods=args.all))
    print(report_homes(land, made, homes_of(args.seed, land, include_new=args.include_new)))
    for loc, anomaly in anomalies.items():
        print(f"{anomaly}: {loc} ({land[loc]['region']})")
