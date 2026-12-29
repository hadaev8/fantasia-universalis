"""Would the gods be able to pay? A model of power and favour on the countries of 1337, 500 years. Not the game.

    python experiments/rewards/balance.py [--seed 1]

People and patrons stay as they are in 1337. How well a country behaves is drawn once for it. 
  now   SPEC 5: the patron takes half of what a country gives, the others share the rest; favour +3 for everybody
  new   each god of the pantheon has one part, its head one more, the favourite of the country two more;
        favour grows by the same share of the favourite
The price of a ritual may grow with the people of the country that asks: 40 power for a country of a million, times
people ** weight. Weight 0: one price for all. Weight 1: ten times the people, ten times the price.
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

PRICE = 40                                                                # power for a ritual of 40 favour, for a million people
SMALLEST = 0.01                                                           # nobody pays less than a country of 10,000 people


def read(seed):
    """(power of each god for a million believers, [(tag, millions of people, patron, gods, head, favour in 1337)])"""
    data = json.loads((ROOT / f"worlds/{seed}/export/world.json").read_text(encoding="utf-8"))
    world = simworld.load(seed)[0]
    faiths = {f["id"]: f for f in world["faiths"]}
    people = Counter()
    for v in data["locations"].values():
        if "owner" in v:
            people[v["owner"]] += sum(x[1] for x in v["pops"]) / 1000
    out = []
    for tag, c in data["countries"].items():
        faith = faiths.get(c["faith"])
        if faith and c.get("patron") in faith["gods"]:
            out.append((tag, people[tag], c["patron"], faith["gods"], faith["head"], c["currencies"].get("religious_influence", 0)))
    return {g["id"]: g["audience"] for g in world["gods"]}, out


def share_now(god, patron, gods, head):
    return 1 if len(gods) == 1 else 0.5 if god == patron else 0.5 / (len(gods) - 1)


def share_new(god, patron, gods, head):
    return (1 + (god == head) + 2 * (god == patron)) / (len(gods) + 3)


def income(audience, countries, share):
    out = Counter()
    for _, people, patron, gods, head, _ in countries:
        for g in gods:
            out[g] += people * audience[g] * share(g, patron, gods, head)
    return out


def economy(audience, countries, share, gain, scale, weight=0, seed=1, years=500):
    """The country with the most favour is heard first. gain = favour a year for the worst and the best country with one god."""
    rng = random.Random(seed)
    each = Counter({g: n * scale for g, n in income(audience, countries, share).items()})
    part = {c[0]: 1 if share is share_now else share(c[2], *c[2:5]) for c in countries}
    pace = {tag: rng.uniform(*gain) * n for tag, n in part.items()}
    favour = {c[0]: min(50, c[5]) for c in countries}
    power = {g: 5 * each[g] for g in audience}
    cost = {c[0]: PRICE * max(SMALLEST, c[1]) ** weight for c in countries}
    asked, given, spent, by_god = Counter(), Counter(), Counter(), defaultdict(Counter)
    clients = defaultdict(list)
    for c in countries:
        clients[c[2]].append(c)
    for _ in range(years):
        for g, mine in clients.items():
            power[g] = min(10 * each[g], power[g] + each[g])
            for tag, *_ in mine:
                favour[tag] = min(100, favour[tag] + pace[tag])
            for tag, *_ in sorted(mine, key=lambda c: -favour[c[0]]):
                if favour[tag] >= 40 and rng.random() < 0.2:            # a need comes every five years
                    asked[tag] += 1
                    by_god[g]["asked"] += 1
                    if power[g] >= cost[tag]:
                        power[g] -= cost[tag]
                        spent[tag] += cost[tag]
                        favour[tag] -= 40
                        given[tag] += 1
                        by_god[g]["given"] += 1
                    else:
                        favour[tag] -= 10

    def wait(group):
        group = list(group)
        return f"{years / max(0.5, mean(given[c[0]] for c in group)):.0f}" if group else "-"
    order = sorted(countries, key=lambda c: c[1])
    fourth = len(order) // 4
    shares = [v["given"] / v["asked"] for v in by_god.values() if v["asked"]]
    small = sum(spent[c[0]] for c in order[:len(order) // 2]) / sum(spent.values())
    print(f"   weight {weight}, power x{scale}: granted {sum(given.values()) / sum(asked.values()):4.0%} (gods {min(shares):.0%} to {max(shares):.0%}), "
          f"{sum(given.values()) / years:.0f} a year in the world; the smaller half of the countries uses {small:.0%} of the power. Years between two rituals of a country: by size "
          + " ".join(wait(order[i * fourth:(i + 1) * fourth]) for i in range(4)) + "; with 1, 2, 3 gods "
          + " ".join(wait(c for c in countries if len(c[3]) == n) for n in (1, 2, 3))
          + f"; two and more, favourite is the head {wait(c for c in countries if len(c[3]) > 1 and c[2] == c[4])}, another "
          f"{wait(c for c in countries if len(c[3]) > 1 and c[2] != c[4])}")


def race(countries, gain, mode, player, runs=300, seed=2):
    """One age. Everybody begins with 25 to 50 favour. mode: all = everybody runs; chosen = each god picks one country at its beginning.
    player: his share of a god; he always behaves as well as the best."""
    rng = random.Random(seed)
    clients = defaultdict(list)
    for c in countries:
        clients[c[2]].append((share_new(c[2], *c[2:5]), len(c[3])))
    first, mine, winners = [], 0, Counter()
    for _ in range(runs):
        def arrival(speed):
            return (100 - rng.uniform(25, 50)) / speed * rng.uniform(0.9, 1.1)
        field = [rng.choice(v) for v in clients.values()] if mode == "chosen" else [x for v in clients.values() for x in v]
        others = min((arrival(rng.uniform(*gain) * part), n) for part, n in field)
        me = arrival(gain[1] * player)
        first.append(min(others[0], me))
        mine += me < others[0]
        winners[others[1]] += 1
    print(f"   {mode:6} {len(field):4} rivals, player with {player:4.0%} of his god: wins {mine / runs:4.0%}, won after {median(first):.0f} years; "
          "other winners have one god " + f"{winners[1] / runs:.0%}, two {winners[2] / runs:.0%}, three {winners[3] / runs:.0%}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", default="1")
    audience, countries = read(p.parse_args().seed)
    print(f"{len(countries)} countries with a patron, {sum(c[1] for c in countries):.0f} million people; with one god",
          sum(len(c[3]) == 1 for c in countries))
    order = sorted(countries, key=lambda c: c[1])
    print(f"the smaller half of the countries has {sum(c[1] for c in order[:len(order) // 2]) / sum(c[1] for c in order):.0%} of the people, "
          f"the largest tenth {sum(c[1] for c in order[-len(order) // 10:]) / sum(c[1] for c in order):.0%}")
    for name, share in (("now", share_now), ("new", share_new)):
        each = income(audience, countries, share)
        print(f"power a year, {name}:", ", ".join(f"{g[4:]} {n:.0f}" for g, n in each.most_common()), f"| all {sum(each.values()):.0f}")
    print("\nnow")
    economy(audience, countries, share_now, (3, 3), 1)
    gain = (1, 4.5)
    print("new, favour", gain, "a year for a country with one god")
    for weight, scales in ((0, (1, 7, 20)), (0.5, (5, 7)), (1, (3,))):
        for scale in scales:
            economy(audience, countries, share_new, gain, scale, weight)
    print("\nthe race of an age")
    for mode in ("all", "chosen"):
        for player in (1, 0.8, 0.67, 0.5):
            race(countries, gain, mode, player)


if __name__ == "__main__":
    main()
