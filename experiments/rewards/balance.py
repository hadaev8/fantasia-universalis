"""Would the gods be able to pay? A model of power and favour on the countries of 1337, 500 years. Not the game.

    python experiments/rewards/balance.py [--seed 1]

People and patrons stay as they are in 1337. How well a country behaves is drawn once for it. 
  now   SPEC 5: the patron takes half of what a country gives, the others share the rest; favour +3 for everybody
  new   each god of the pantheon has one part, its head one more, the favourite of the country two more;
        favour grows by the same share of the favourite
Two ways to let the people of a country count, both by the square root of its millions:
  price   a large country pays more power for a miracle. Minors ask as often as anybody
  favour  a small country gains favour more slowly. One price for all, minors ask seldom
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

PRICE = 40                                                                # power for a miracle of 40 favour
TIERS = {"minor": (20, 10), "medium": (40, 40), "great": (80, 150)}       # favour, power (SPEC 5.3)
WISHES = {"minor": 0.45, "medium": 0.4, "great": 0.15}                     # what a country saves for
UNASKED = 0.1                                                             # part of its power a god spends without being asked
BANDS = [(0, 0.03), (0.03, 0.1), (0.1, 0.3), (0.3, 1), (1, 9999)]          # millions of people


def size(people):
    """From a tenth (10,000 people and fewer) to one (a million and more)."""
    return max(0.1, min(1, people ** 0.5))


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


def economy(audience, countries, share, gain, scale, weight=None, seed=1, years=500):
    """The country with the most favour is heard first. gain = favour a year for the worst and the best country with one god."""
    rng = random.Random(seed)
    each = Counter({g: n * scale for g, n in income(audience, countries, share).items()})
    part = {c[0]: 1 if share is share_now else share(c[2], *c[2:5]) for c in countries}
    pace = {c[0]: rng.uniform(*gain) * part[c[0]] * (size(c[1]) if weight == "favour" else 1) for c in countries}
    favour = {c[0]: min(50, c[5]) for c in countries}
    power = {g: 5 * each[g] for g in audience}
    cost = {c[0]: PRICE * (max(0.01, c[1]) ** 0.5 if weight == "price" else 1) for c in countries}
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
    shares = [v["given"] / v["asked"] for v in by_god.values() if v["asked"]]
    small = [c[0] for c in order[:len(order) // 2]]
    print(f"   by people: {weight or 'no':6} power x{scale:<2} granted {sum(given.values()) / sum(asked.values()):4.0%} (gods {min(shares):.0%} to "
          f"{max(shares):.0%}), {sum(given.values()) / years:3.0f} a year in the world. The smaller half: {sum(given[t] for t in small) / sum(given.values()):.0%} "
          f"of the miracles, {sum(spent[t] for t in small) / sum(spent.values()):.0%} of the power. Years between two miracles: up to 30, 100, 300 "
          "thousand, a million people, more: " + " ".join(wait(c for c in countries if lo <= c[1] < hi) for lo, hi in BANDS)
          + "; the last two with 1, 2, 3 gods " + " ".join(wait(c for c in countries if len(c[3]) == n and c[1] >= 0.3) for n in (1, 2, 3)))


def tiers(audience, countries, scale, unasked=UNASKED, gain=(1, 4.5), seed=1, years=500):
    """The same with three sizes of miracles. A country saves for one size at a time; a refusal costs a quarter of the favour.
    unasked = part of the income that the god keeps for miracles of its own."""
    rng = random.Random(seed)
    each = Counter({g: n * scale for g, n in income(audience, countries, share_new).items()})
    pace = {c[0]: rng.uniform(*gain) * share_new(c[2], *c[2:5]) * size(c[1]) for c in countries}
    favour = {c[0]: min(50, c[5]) for c in countries}
    power = {g: 5 * each[g] for g in audience}
    own = Counter()
    aim = lambda: rng.choices(list(WISHES), list(WISHES.values()))[0]  # noqa: E731
    wish = {c[0]: aim() for c in countries}
    asked, given, got, spent, clients = Counter(), Counter(), Counter(), Counter(), defaultdict(list)
    for c in countries:
        clients[c[2]].append(c)
    for _ in range(years):
        for g, mine in clients.items():
            power[g] = min(10 * each[g], power[g] + each[g] * (1 - unasked))
            own[g] += each[g] * unasked
            for tag, *_ in mine:
                favour[tag] = min(100, favour[tag] + pace[tag])
            for tag, *_ in sorted(mine, key=lambda c: -favour[c[0]]):
                tier = wish[tag]
                price, cost = TIERS[tier]
                if favour[tag] >= price and rng.random() < 0.2:
                    asked[tier] += 1
                    if power[g] >= cost:
                        power[g] -= cost
                        spent[tier] += cost
                        favour[tag] -= price
                        given[tier] += 1
                        got[tag] += 1
                        wish[tag] = aim()
                    else:
                        favour[tag] -= price / 4
    order = sorted(countries, key=lambda c: c[1])
    bands = [[c[0] for c in countries if lo <= c[1] < hi] for lo, hi in BANDS]
    print(f"   power x{scale:<2} granted {sum(given.values()) / sum(asked.values()):4.0%}: "
          + ", ".join(f"{t} {given[t] / max(1, asked[t]):.0%} ({given[t] / years:.0f} a year, {spent[t] / sum(spent.values()):.0%} of the power)" for t in TIERS)
          + f"; {sum(given.values()) / years:.0f} a year, the smaller half {sum(got[c[0]] for c in order[:len(order) // 2]) / sum(given.values()):.0%}; "
          "years between two, by people: " + " ".join(f"{years / max(0.5, mean(got[t] for t in b)):.0f}" for b in bands)
          + f"; unasked: enough for {sum(own.values()) / years / 40:.0f} medium ones a year, by god "
          + f"{min(own[g] for g in clients) / years / 40:.1f} to {max(own.values()) / years / 40:.1f}")


def race(countries, gain, mode, player, runs=300, seed=2):
    """One age. Everybody begins with 25 to 50 favour. mode: all = everybody runs; chosen = each god picks one country at its beginning,
    more often one that gains favour fast.
    player: his share of a god times the weight of his people; he always behaves as well as the best."""
    rng = random.Random(seed)
    clients = defaultdict(list)
    for c in countries:
        clients[c[2]].append((share_new(c[2], *c[2:5]) * size(c[1]), len(c[3])))
    first, mine, winners = [], 0, Counter()
    for _ in range(runs):
        def arrival(speed):
            return (100 - rng.uniform(25, 50)) / speed * rng.uniform(0.9, 1.1)
        field = [rng.choices(v, [x[0] for x in v])[0] for v in clients.values()] if mode == "chosen" else [x for v in clients.values() for x in v]
        others = min((arrival(rng.uniform(*gain) * part), n) for part, n in field)
        me = arrival(gain[1] * player)
        first.append(min(others[0], me))
        mine += me < others[0]
        winners[others[1]] += 1
    print(f"   {mode:6} {len(field):4} rivals, player with {player:4.0%} of the full favour: wins {mine / runs:4.0%}, won after {median(first):.0f} years; "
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
    for weight, scale in ((None, 1), (None, 20), ("price", 7), ("favour", 1), ("favour", 5), ("favour", 8)):
        economy(audience, countries, share_new, gain, scale, weight)
    print("countries by people:", [sum(lo <= c[1] < hi for c in countries) for lo, hi in BANDS])
    print("\nthree sizes: " + ", ".join(f"{t} {f} favour {n} power" for t, (f, n) in TIERS.items()), f"| a god spends {UNASKED:.0%} unasked")
    for scale in (8, 10, 12):
        tiers(audience, countries, scale)
    print("\nthe race of an age")
    for mode in ("all", "chosen"):
        for player in (1, 0.8, 0.67, 0.5, 0.2):
            race(countries, gain, mode, player)


if __name__ == "__main__":
    main()
