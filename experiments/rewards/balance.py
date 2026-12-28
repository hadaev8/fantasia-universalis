"""Would the gods be able to pay? A model of power and favour on the countries of 1337, 500 years. Not the game.

    python experiments/rewards/balance.py [--seed 1]

People and patrons stay as they are in 1337. What a country does (its yearly favour, its temples) is drawn once for it.
  now   SPEC 5: a miracle costs the god 10, 40 or 150, whoever gets it
  new   a ritual costs the god so much for each million people of the country that asks
"""
import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import simworld  # noqa: E402

AGES = [1342, 1437, 1537, 1637, 1737, 1837]


def read(seed):
    data = json.loads((ROOT / f"worlds/{seed}/export/world.json").read_text(encoding="utf-8"))
    world = simworld.load(seed)[0]
    audience = {g["id"]: g["audience"] for g in world["gods"]}
    faiths = {f["id"]: f["gods"] for f in world["faiths"]}
    people = Counter()
    for v in data["locations"].values():
        if "owner" in v:
            people[v["owner"]] += sum(x[1] for x in v["pops"]) / 1000
    out = []
    for tag, c in data["countries"].items():
        gods = faiths.get(c["faith"].removesuffix("_a").removesuffix("_b").removesuffix("_h"), [])
        if c.get("patron"):
            out.append((tag, people[tag], c["patron"], [g for g in gods if g != c["patron"]],
                        c["currencies"].get("religious_influence", 0)))
    return audience, out


def income(audience, countries, rng):
    """Power a year for each god, by SPEC 5.1."""
    out = Counter()
    for _, people, patron, others, _ in countries:
        gift = people * (1 + rng.uniform(0, 0.3) + rng.uniform(-0.3, 0.3))
        out[patron] += gift * audience[patron] * (0.5 if others else 1)
        for g in others:
            out[g] += gift * audience[g] * 0.5 / len(others)
    return out


def economy(audience, countries, price, gain, seed=1, years=500):
    """price(people) = power for a ritual of 40 favour. The country with the most favour is heard first."""
    rng = random.Random(seed)
    each = income(audience, countries, rng)
    pace = {c[0]: rng.uniform(*gain) for c in countries}
    favour = {c[0]: min(50, c[4]) for c in countries}
    power = {g: 5 * each[g] for g in audience}
    asked, given, stock, by_god = Counter(), Counter(), [], defaultdict(Counter)
    clients = defaultdict(list)
    for c in countries:
        clients[c[2]].append(c)
    for _ in range(years):
        for g, mine in clients.items():
            power[g] = min(10 * each[g], power[g] + each[g])
            for tag, *_ in mine:
                favour[tag] = min(100, favour[tag] + pace[tag])
            for tag, people, *_ in sorted(mine, key=lambda c: -favour[c[0]]):
                if favour[tag] >= 40 and rng.random() < 0.2:            # a need comes every five years
                    asked[tag] += 1
                    by_god[g]["asked"] += 1
                    cost = price(people)
                    if power[g] >= cost:
                        power[g] -= cost
                        favour[tag] -= 40
                        given[tag] += 1
                        by_god[g]["given"] += 1
                    else:
                        favour[tag] -= 10
            stock.append(power[g] / each[g] if each[g] else 0)
    order = sorted(countries, key=lambda c: c[1])
    fourth = len(order) // 4
    wait = [years / max(0.5, mean(given[c[0]] for c in order[i * fourth:(i + 1) * fourth])) for i in range(4)]
    shares = [v["given"] / v["asked"] for v in by_god.values() if v["asked"]]
    print(f"   granted {sum(given.values()) / sum(asked.values()):4.0%} (gods from {min(shares):.0%} to {max(shares):.0%}); "
          f"in the world {sum(given.values()) / years:.0f} a year; years from one ritual to the next, small to large countries: "
          + " ".join(f"{w:.0f}" for w in wait) + f"; a god holds {median(stock):.1f} years of income")


def race(rivals, pace, limit, good, runs=500, seed=2):
    """One age. rivals run for 100 favour from at most `limit`; how soon is it won, how often by a player with `good` a year?"""
    rng = random.Random(seed)
    first, mine = [], 0
    for _ in range(runs):
        def arrival(speed):
            have, year = rng.uniform(limit / 2, limit), 0
            while have < 100:
                year += 1
                have += speed + rng.uniform(-2, 2)                    # events of single years
            return year + rng.random()
        others = min(arrival(rng.uniform(*pace)) for _ in range(rivals))
        me = arrival(good)
        first.append(min(others, me))
        mine += me < others
    print(f"   {rivals:4} rivals: won after {median(first):3.0f} years; a player with {good} favour a year wins {mine / runs:4.0%}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", default="1")
    audience, countries = read(p.parse_args().seed)
    each = income(audience, countries, random.Random(1))
    print(f"{len(countries)} countries with a patron, {sum(c[1] for c in countries):.0f} million people")
    print("power a year, from all believers:", ", ".join(f"{g} {n:.0f}" for g, n in each.most_common()), f"| all {sum(each.values()):.0f}")
    sizes = sorted(c[1] for c in countries)
    print("\nnow: flat price, favour +3 a year")
    economy(audience, countries, lambda n: 40, (3, 3))
    for k in (5, 10, 20, 30):
        print(f"new: {k} power for a million people, at least that of {sizes[len(sizes) // 4]:.3f} million; favour +0.5 to +3.5 a year")
        economy(audience, countries, lambda n, k=k: k * max(n, sizes[len(sizes) // 4]), (0.5, 3.5))
    print("\nthe race of an age, everybody begins it with 25 to 50 favour")
    for rivals in (14, 40, 170):
        for good in (2.5, 3.5):
            race(rivals, (0.5, 3.5), 50, good)
    print("the same if favour is carried over the end of an age (half of the rivals wait at 100): won on the first day")


if __name__ == "__main__":
    main()
