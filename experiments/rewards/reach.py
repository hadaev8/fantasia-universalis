"""Which living countries of a world could use what: races, favour, spheres of the gods.

    python experiments/rewards/reach.py [--seed 1]
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import simworld  # noqa: E402

# Miracles that are proposed: a sphere, or aspects by their English names
MIRACLES = {
    "All the Lost Coins": ["Secrets", "Oblivion", "Darkness", "That which exists only while nobody is looking at it", "Lost things"],
    "The Mountain, The Soil": "elements",
    "The City Reads Itself Out": ["Knowledge and wisdom", "Curiosity", "Memory", "Riddles", "Names", "Light"],
    "The King Talks": ["Shame", "Second-hand embarrassment", "Dreams", "Relief after giving up a dream", "The moment between waking and becoming aware of oneself", "Gossip"],
    "All Roads Lead to Him": "paths",
    "If You Know the Tune": "concord",
    "Not a Scar": ["Life"],
    "Winter on Loan": ["Debt", "Trade", "Suspiciously good deals", "Petty revenge", "Casual dislike"],
    "Every Seventh": ["The number seven (and its feud with the number eight)", "Coincidences", "Luck and chance", "Inevitability"],
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", default="1")
    seed = p.parse_args().seed
    data = json.loads((ROOT / f"worlds/{seed}/export/world.json").read_text(encoding="utf-8"))
    world, _ = simworld.load(int(seed))
    aspects = yaml.safe_load((ROOT / "data/aspects.yaml").read_text(encoding="utf-8"))
    aspects = aspects.get("aspects", aspects)
    aspects = aspects if isinstance(aspects, dict) else {a["id"]: a for a in aspects}
    countries, n = data["countries"], len(data["countries"])
    size = Counter(v["owner"] for v in data["locations"].values() if "owner" in v)

    print("race: countries, share in 1337, share in year 1 (races.yaml), locations")
    races = yaml.safe_load((ROOT / "data/races.yaml").read_text(encoding="utf-8"))["races"]
    lands = defaultdict(int)
    for tag, c in countries.items():
        lands[c["race"]] += size[tag]
    count = Counter(c["race"] for c in countries.values())
    for race in sorted(races, key=lambda r: -count[r]):
        print(f"  {race:11}{count[race]:5}{count[race] / n:7.1%}{races[race]['share']:7}%{lands[race]:7}")

    favour = sorted(c["currencies"].get("religious_influence", 0) for c in countries.values())
    print("\nfavour on the first day:", {f">={k}": sum(f >= k - 0.1 for f in favour) for k in (20, 40, 60, 80, 100)}, "of", n)

    gods = {g["id"]: g["aspects"] for g in world["gods"]}
    faith = {f["id"]: f for f in world["faiths"]}
    name = lambda a: aspects[a]["name"]["en"]  # noqa: E731
    sphere = lambda a: aspects[a]["sphere"]  # noqa: E731
    known = {name(a).lower() for a in aspects}
    print("\nmiracle: countries whose patron can grant it, and those with such a god in the pantheon")
    tests = {**MIRACLES, **{f"[{s}]": s for s in sorted({sphere(a) for a in aspects})}}
    for miracle, need in tests.items():
        if isinstance(need, list) and (lost := [x for x in need if x.lower() not in known]):
            print("  not found among the aspects:", lost)
        fits = {g for g, has in gods.items() if any(sphere(a) == need if isinstance(need, str) else
                                                    name(a).lower() in {x.lower() for x in need} for a in has)}
        patron = sum(c.get("patron") in fits for c in countries.values())
        house = sum(bool(fits & set(faith.get(c["faith"], {}).get("gods", []))) for c in countries.values())
        print(f"  {miracle:28}{patron / n:6.0%}{house / n:6.0%}   gods: {len(fits)}")


if __name__ == "__main__":
    main()
