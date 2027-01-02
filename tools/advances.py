"""Check the advances of our own, count them and the sums of all rewards on a world, and make a page to read, .run/advances.md.

    python tools/advances.py [--seed 1] [--no-world]

Reads data/advances.yaml and the tables whose features they make grow. --no-world leaves out the counts.
"""
import argparse
import random
import re
from collections import Counter, defaultdict

import religion
import rewards
from paths import RUN_DIR
from religion import CEILINGS, TITLES, load, names, vague

AGES = {2: 1342, 3: 1437, 4: 1537, 5: 1637, 6: 1737}
WHEN = {"races": {3, 5}, "peoples": {4}, "goods": {4}, "past": {2}, "deeds": {3, 4, 5, 6}, "lives": {2, 6}, "spheres": {4}, "customs": {3, 5}}  # rules.calendar
SOURCES = {"races": "Race", "peoples": "People: its gift grows", "goods": "People without a gift: by its good", "past": "History before 1337", "deeds": "History in play: deeds",
           "lives": "Religion: way of life", "spheres": "Religion: heaviest sphere of the head of the pantheon", "customs": "Customs, by the value to which they pull first"}
PLAIN = 0.1  # of all may be plain numbers
ALL_SOURCES = 0.25  # food, taxes, production: the most that all sources together may give, against 0.15 from religion alone


def entries(data):
    """[(source, key, advance)]"""
    return [(source, key, x) for source in SOURCES for key, v in data[source].items() for x in (v if isinstance(v, list) else [v])]


def keys(races, peoples, past, religious, customs):
    """{source: the keys that must be there}"""
    return {"races": set(races), "peoples": set(peoples["gifts"]), "past": set(past["countries"]), "lives": rewards.LIVES, "spheres": set(religious["spheres"]),
            "customs": {c["pulls"][0] for c in customs["customs"].values()}}


def problems(data, needed, kinds, modifiers=None, raw_goods=()):
    out = []
    for source, want in needed.items():
        out += [f"{source}: no advance for {k}" for k in sorted(want - set(data[source]))] + [f"{source}: {k} is unknown" for k in sorted(set(data[source]) - want)]
    all_of_them = entries(data)
    for source, key, x in all_of_them:
        label = f"{source} {key} {x['age']}"
        out += [f"{label}: no name in {tongue}" for tongue in ("en", "ru") if not x["name"].get(tongue)]
        out += vague(label, x, ["does", "when"])
        if x["age"] not in WHEN[source]:
            out.append(f"{label}: not in this age")
        if x["kind"] not in kinds:
            out.append(f"{label}: unknown kind of reward {x['kind']}")
        if modifiers:
            out += [f"{label}: no modifier {m}" for m in re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", x["does"]) if m not in modifiers | rewards.UNIT and m not in RAW]
        out += [f"{label}: {m} has a ceiling for all sources, no advance may add to it" for m, v in numbers(x["does"]).items() if m in CEILINGS and v > 0 and x["kind"] == "number"]
    for source in ("races", "lives"):
        out += [f"{source} {k}: not one advance in each of the ages {sorted(WHEN[source])}" for k, v in data[source].items() if {x["age"] for x in v} != WHEN[source] or len(v) != 2]
    out += [f"deeds {k}: no `when`" for k, x in data["deeds"].items() if "when" not in x]
    count = Counter(x["name"][t] for _, _, x in all_of_them for t in ("en", "ru") if t in x["name"])
    out += [f"the name {n} stands twice" for n, c in count.items() if c > 1]
    good = Counter(g for x in data["goods"].values() for g in x["goods"])
    out += [f"the good {g} stands {good[g]} times, not once" for g in sorted(set(raw_goods) | set(good)) if good[g] != 1]
    plain = sum(x["kind"] == "number" for _, _, x in all_of_them)
    if plain > PLAIN * len(all_of_them):
        out.append(f"{plain} of {len(all_of_them)} are plain numbers")
    return out


RAW = {"wild_game", "goods_gold", "fiber_crops", "naval_supplies"}  # goods with a line in the name


def numbers(text):
    """{modifier: value} of `name +10%` in a text."""
    return {m: float(v.replace("−", "-")) / (100 if p else 1) for m, v, p in re.findall(r"\b([a-z]+(?:_[a-z]+)+) ([+−]\d+(?:\.\d+)?)(%?)", text)}


# ---------------------------------------------------------------- counts on a world

def of_countries(data, d, customs, religious, seed):
    """({tag: [(age, source, key)]}, {tag: Counter of the plain numbers of all sources in 1337}) without deeds, which are not known."""
    rng, known = random.Random(seed), religion.aspects()
    gods, faiths = {g["id"]: g for g in d["made"]["gods"]}, {f["id"]: f for f in d["made"]["faiths"]}
    group = {g: k for k, x in data["goods"].items() for g in x["goods"]}
    past, lives, races = load("past_gifts")["countries"], load("lifestyles")["lifestyles"], load("races")["races"]
    got, sums = {}, {}
    for tag, c in d["world"]["countries"].items():
        people, life = f"{c['race']}_{c['people']}", d["life_of"].get(c["faith"])
        faith = faiths.get(c["faith"]) or faiths.get(re.sub(r"_[a-z]+$", "", c["faith"]), {})
        head, patron, mine, total = faith.get("head"), c.get("patron"), [], Counter(races[c["race"]].get("modifiers", {}))
        mine += [(a, "races", c["race"]) for a in WHEN["races"]] + [(2, "past", k) for k in d["of_country"].get(tag, [])]
        if life:
            mine += [(a, "lives", life) for a in WHEN["lives"]]
            total.update(lives[life]["modifiers"])
        if people in d["chosen"]:
            mine.append((4, "peoples", d["chosen"][people]))
        elif d["goods"].get(people) in group:
            mine.append((4, "goods", group[d["goods"][people]]))
        if head:
            aspects = gods[head]["aspects"]
            mine.append((4, "spheres", religion.weights(aspects, known)[0][0]))
            total.update({k: v for k, v in religion.of_country(aspects, gods[patron or head]["aspects"], known, religious).items()} if patron else religion.modifier(aspects, known, religious))
            spheres = {s for g in faith["gods"] for s, _ in religion.weights(gods[g]["aspects"], known)}
            offered = defaultdict(list)
            for x in customs["customs"].values():
                if x["group"] in spheres | {life}:
                    offered[x["group"]].append(x["pulls"][0])
            sides = [rng.choice(offered[g]) for g in rng.sample(sorted(offered), min(3, len(offered)))]  # one custom from a sphere; the two latest slots are left out, for they may hold later customs
            mine += sorted({(data["customs"][s]["age"], "customs", s) for s in sides})
        for k in d["of_country"].get(tag, []):
            if past[k]["kind"] == "advance":
                total.update(numbers(past[k]["does"]))
        got[tag], sums[tag] = mine, total
    return got, sums


def report(got, sums):
    n, out = len(got), []
    many = sorted(len(v) for v in got.values())
    out.append(f"advances for a country from 2 to 6, without deeds: fewest {many[0]}, middle {many[n // 2]}, most {many[-1]}")
    for age, year in AGES.items():
        here = Counter(sum(a == age for a, _, _ in v) for v in got.values())
        out.append(f"  age {age} from {year}: " + ", ".join(f"{k} for {c / n:.0%}" for k, c in sorted(here.items())))
    out.append(f"different sets among the {n} countries: {len({tuple(sorted(v)) for v in got.values()})}")
    out.append("the sums in 1337 over all sources (race, way of life, two gods, past), without customs:")
    for m, limit in CEILINGS.items():
        values = [s.get(m, 0) for s in sums.values()]
        out.append(f"  {m:32} most {max(values):g}; above the {limit:g} for religion alone: {sum(v > limit + 1e-9 for v in values)}" +
                   (f"; above {ALL_SOURCES:g}: {sum(v > ALL_SOURCES + 1e-9 for v in values)}" if limit == 0.15 else ""))
    return out


# ---------------------------------------------------------------- page

def page(data, kinds, lines, got=None):
    all_of_them, count = entries(data), Counter((s, k) for v in (got or {}).values() for s, k in {(s, k) for _, s, k in v})
    out = ["# Advances of our own", "", "Made by `tools/advances.py` from `data/advances.yaml`; changes belong there. A proposal, nothing is in the game yet.", "",
           *(f"- {r}." for r in data["rules"].values()), "", "| Age | From | " + " | ".join(SOURCES.values()) + " |", "|" + "---|" * (len(SOURCES) + 2)]
    table = Counter((x["age"], s) for s, _, x in all_of_them)
    out += [f"| {a} | {y} | " + " | ".join(str(table[a, s] or "—") for s in SOURCES) + " |" for a, y in AGES.items()]
    used = Counter(x["kind"] for _, _, x in all_of_them)
    out += ["", f"{len(all_of_them)} in all: " + ", ".join(f"{kinds[k]['title'].lower()} {c}" for k, c in used.most_common()) + "."]
    if lines:
        out += ["", "Counted on world 1; the customs are drawn, since nobody has any yet:", "", "```", *lines, "```"]
    for source, title in SOURCES.items():
        when = source == "deeds"
        out += ["", f"## {title}", "", "| For | Age | Advance | Exactly |" + (" World 1 |" if got and not when else ""), "|---|---|---|---|" + ("---|" if got and not when else "")]
        for s, key, x in all_of_them:
            if s == source:
                label = x.get("when") or TITLES.get(key, key.replace("_", " ")) + (f": {', '.join(x['goods'])}" if "goods" in x else "")
                out.append(f"| {label} | {x['age']} | **{x['name']['en']}**<br>{x['name']['ru']}<br>{kinds[x['kind']]['title']} | {x['does']}. |" + (f" {count[s, key]} |" if got and not when else ""))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--no-world", action="store_true")
    args = p.parse_args()
    data, kinds, religious, customs = load("advances"), load("kinds_of_rewards"), load("religious_modifiers"), load("customs")
    peoples, past = load("people_gifts"), load("past_gifts")
    d = None if args.no_world else rewards.drawn(args.seed, peoples, past)
    needed = keys(load("race_features")["races"], peoples, past, religious, customs)
    raw = {v["good"] for v in d["world"]["locations"].values() if v["good"]} if d else ()
    print("\n".join(problems(data, needed, kinds, names("modifiers", "Tag: "), raw)) or "the file is in order")
    got, sums = of_countries(data, d, customs, religious, args.seed) if d else (None, None)
    lines = report(got, sums) if d else []
    print("\n".join(lines))
    out = RUN_DIR / "advances.md"
    out.write_text("\n".join(page(data, kinds, lines, got)) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
