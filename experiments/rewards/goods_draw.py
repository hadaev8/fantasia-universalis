"""What if the good of a people is drawn, and is not always the one it produces most? Counts on world 1.

    python experiments/rewards/goods_draw.py [--seed 1]

A good is drawn with the weight share ** (1 / T): T = 0 is the rule of today (the largest), T = 1 draws by the shares themselves,
more than 1 makes them more equal. `rare` divides the share by the part of all peoples that produce the good at all.
"""
import argparse
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import content  # noqa: E402
import mapdata  # noqa: E402
from peoples import key  # noqa: E402

EVERYDAY = {"livestock", "lumber", "fish", "wheat", "wild_game", "rice"}


def scores(locations):
    """{people: {good: weight}} by the rule of tools/peoples.py specialties()."""
    here, dominant = defaultdict(Counter), defaultdict(Counter)
    steppe, land = content.load("raw_goods")["province_types"]["steppe"]["where"], mapdata.locations()
    for place, loc in sorted(locations.items()):
        if not loc["good"] or not loc["pops"]:
            continue
        size = Counter()
        for _, people, race, _, _, n in loc["pops"]:
            size[key(race, n)] += people
        terrain = land[place]
        twice = (loc["good"] == "iron" and terrain["topography"] == "mountains"
                 or loc["good"] == "horses" and all(terrain[k] in v for k, v in steppe.items()))
        for people, count in size.items():
            here[people][loc["good"]] += count * (1 + twice)
            if count == max(size.values()):
                dominant[people][loc["good"]] += count * (1 + twice)
    return {people: dict(dominant.get(people, goods)) for people, goods in here.items()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", default="1")
    data = json.loads((ROOT / f"worlds/{p.parse_args().seed}/export/world.json").read_text(encoding="utf-8"))
    table = scores(data["locations"])
    makers = Counter(g for goods in table.values() for g in goods)
    print(len(table), "peoples; with one good only:", sum(len(v) == 1 for v in table.values()),
          "; with up to three:", sum(len(v) <= 3 for v in table.values()))
    print(f"{'rule':14}{'everyday six':>14}{'kinds of goods':>16}{'the commonest':>24}{'share of the good in its people':>34}")
    for rare in (False, True):
        for t in (0, 0.5, 1, 1.5, 2, 3):
            kinds, six, common, share = [], [], Counter(), []
            for seed in range(20):
                rng, got = random.Random(seed), Counter()
                for people, goods in sorted(table.items()):
                    total = sum(goods.values())
                    weight = {g: n / total / (makers[g] / len(table) if rare else 1) for g, n in goods.items()}
                    names = sorted(weight)
                    one = (max(names, key=weight.get) if t == 0 else
                           rng.choices(names, [math.exp(math.log(max(weight[g], 1e-12)) / t) for g in names])[0])
                    got[one] += 1
                    share.append(goods[one] / total)
                kinds.append(len(got))
                six.append(sum(got[g] for g in EVERYDAY) / sum(got.values()))
                common += got
            top, n = common.most_common(1)[0]
            print(f"{'T = ' + str(t) + (' rare' if rare else ''):14}{mean(six):14.0%}{mean(kinds):16.0f}{top + f' {n / sum(common.values()):.0%}':>24}{mean(share):34.0%}")


if __name__ == "__main__":
    main()
