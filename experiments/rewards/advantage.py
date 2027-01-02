"""What a country is better at than others: its comparative advantage, counted on the export of a world.

    python experiments/rewards/advantage.py            the whole world: how large and how one-sided countries are
    python experiments/rewards/advantage.py A4E E7R    single countries

Goods: the share of a good among the labourers of the country, divided by its share among all labourers (1 = as everywhere).
Everything else: the place of the country among those of about the same size, 100 = the best of them.
"""
import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLASSES = ((30, "up to 30,000"), (100, "30,000 to 100,000"), (300, "100,000 to 300,000"), (1000, "300,000 to a million"), (10**9, "over a million"))
NAMES = {"nobles": "nobles", "clergy": "clergy", "burghers": "burghers", "soldiers": "soldiers", "slaves": "slaves", "literacy": "literacy", "development": "development",
         "towns": "places that are towns or cities", "buildings": "building levels for each 1,000 people", "peoples": "people who are not of the main race"}


def facts(data):
    """{tag: {people, places, goods, measures}} of all countries with land; goods are labourers by raw good."""
    out = defaultdict(lambda: {"people": 0.0, "places": 0, "goods": Counter(), "sum": Counter()})
    for place in data["locations"].values():
        tag = place.get("owner")
        if tag not in data["countries"]:
            continue
        c, race = out[tag], data["countries"][tag]["race"]
        c["places"] += 1
        c["sum"]["towns"] += place.get("rank") in ("town", "city", "megalopolis")
        c["sum"]["development"] += place.get("development", 0)
        for kind, size, who, _, literacy, *_ in place.get("pops", []):
            c["people"] += size
            c["sum"][kind] += size
            c["sum"]["literacy"] += size * literacy
            c["sum"]["peoples"] += size * (who != race)
            if kind == "laborers" and place.get("good"):
                c["goods"][place["good"]] += size
    for _, tag, _, levels in data["buildings"]:
        if tag in out:
            out[tag]["sum"]["buildings"] += levels
    for c in out.values():
        per = {"towns": c["places"], "development": c["places"]}
        c["measures"] = {m: c["sum"][m] / max(per.get(m, c["people"]), 1e-9) for m in NAMES}
    return dict(out)


def size_of(people):
    return next(name for most, name in CLASSES if people <= most)


def indices(goods, world):
    """{good: how many times its usual share}"""
    mine, everybody = sum(goods.values()), sum(world.values())
    return {g: (n / mine) / (world[g] / everybody) for g, n in goods.items() if mine and n}


def ranks(tag, all_facts):
    """{measure: 0 to 100} among the countries of the same size."""
    like = [c for c in all_facts.values() if size_of(c["people"]) == size_of(all_facts[tag]["people"])]
    mine = all_facts[tag]["measures"]
    return {m: 100 * sum(c["measures"][m] < mine[m] for c in like) / max(1, len(like) - 1) for m in NAMES}


def country(tag, data, all_facts, world):
    c, total = all_facts[tag], sum(all_facts[tag]["goods"].values())
    info = data["countries"][tag]
    lines = [f"{tag}: {info['race']}, {info['faith']}, {c['people']:.0f} thousand people in {c['places']} places ({size_of(c['people'])})"]
    best = sorted(indices(c["goods"], world).items(), key=lambda x: -x[1])[:3]
    lines += [f"  {g}: {c['goods'][g] / total:.0%} of its labourers, {n:.1f} times the usual share" for g, n in best]
    place = sorted(ranks(tag, all_facts).items(), key=lambda x: -x[1])
    lines.append("  ahead of its size: " + ", ".join(f"{NAMES[m]} {n:.0f}" for m, n in place[:3]))
    lines.append("  behind its size: " + ", ".join(f"{NAMES[m]} {n:.0f}" for m, n in place[-3:]))
    return "\n".join(lines)


def page(all_facts, world):
    n, lines = len(all_facts), []
    places = sorted(c["places"] for c in all_facts.values())
    lines.append(f"{n} countries with land; places: a quarter have {places[n // 4]} or fewer, half {places[n // 2]}, three quarters {places[3 * n // 4]}, the largest {places[-1]}")
    lines += ["", "| People | Countries | Share of all people | Middle country, thousand |", "|---|---|---|---|"]
    everybody = sum(c["people"] for c in all_facts.values())
    for _, name in CLASSES:
        of = [c["people"] for c in all_facts.values() if size_of(c["people"]) == name]
        lines.append(f"| {name} | {len(of)} | {sum(of) / everybody:.1%} | {statistics.median(of):.0f} |" if of else f"| {name} | 0 | | |")
    half = [c for c in all_facts.values() if c["goods"] and max(c["goods"].values()) >= sum(c["goods"].values()) / 2]
    large = [c for c in all_facts.values() if c["people"] > 300 and c["goods"]]
    strong = [c for c in large if any(x >= 3 and c["goods"][g] >= 0.1 * sum(c["goods"].values()) for g, x in indices(c["goods"], world).items())]
    lines += ["", f"one raw good employs half of the labourers or more: {len(half)} of {n} countries",
              f"over 300,000 people, with a good at 3 times the usual share that employs a tenth of the labourers: {len(strong)} of {len(large)}"]
    first = Counter(max((x, g) for g, x in indices(c["goods"], world).items())[1] for c in all_facts.values() if c["goods"])
    lines.append(f"{len(first)} different goods are somebody's best; most often " + ", ".join(f"{g} {k}" for g, k in first.most_common(6)))
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("tags", nargs="*")
    p.add_argument("--seed", default="1")
    a = p.parse_args()
    data = json.loads((ROOT / f"worlds/{a.seed}/export/world.json").read_text(encoding="utf-8"))
    all_facts = facts(data)
    world = sum((c["goods"] for c in all_facts.values()), Counter())
    print("\n".join(country(t, data, all_facts, world) for t in a.tags) if a.tags else page(all_facts, world))


if __name__ == "__main__":
    main()
