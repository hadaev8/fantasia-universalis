"""The pools of the gods over the years, from the log of a run of fu_play: would another number keep them from being empty or full?

    python experiments/rewards/pools.py [--name balance] [--years 100] [--scale 1 0.5 ...]

Each country keeps the patron, the favour of its first line and the pace (favour a year) that it had in the run. Each god keeps its income.
--scale multiplies the income of all gods (per_million in data/power.yaml). The first line, scale 1, shows how well the model meets the run.
"""
import argparse
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import content  # noqa: E402
import godcheck as g  # noqa: E402

TIERS = [(20, 10), (40, 40), (80, 150)]
WISHES = [45, 40, 15]


def read(name):
    log = g.rows(name)
    pools, seen, asked = defaultdict(dict), defaultdict(list), defaultdict(Counter)
    for date, god, power, income, gifts, own in log["POOL"]:
        pools[god][g.year(date)] = (float(power), float(income))
    for date, tag, god, deeds, weight, gain, favour, signs in log["FAVOUR"]:
        seen[tag].append((god, float(gain), float(favour)))
    for x in log["ANSWER"]:
        asked[g.year(x[0])][x[2]] += 1
    countries = [(tag, v[-1][0], v[0][2], mean(x[1] for x in v)) for tag, v in seen.items()]
    return pools, countries, asked


def run(pools, countries, scale, years, keep=1, start=5, finds=0.6, seed=1, brake=False):
    """keep = what is left of the favour of 1337; start = years of income in the pool on the first day;
    finds = how often a country finds something to ask for; brake = a gift adds the less, the fuller the pool is."""
    rng = random.Random(seed)
    income = {god: scale * mean(i for y, (_, i) in x.items() if y > 1338) for god, x in pools.items()}
    power = {god: start * i for god, i in income.items()}
    aim = lambda: rng.choices(range(3), WISHES)[0]  # noqa: E731
    state = [[god, favour * keep, pace, aim()] for _, god, favour, pace in countries if god in income]
    line, answers = {god: [] for god in income}, []
    for _ in range(years):
        rng.shuffle(state)
        count = Counter()
        for god in income:
            line[god].append(power[god] / max(100, 10 * income[god]))
            most = max(100, 10 * income[god])
            power[god] = min(most, power[god] + 0.9 * income[god] * (1 - power[god] / most if brake else 1))
        for c in state:
            c[1] = min(100, c[1] + c[2])
            price, cost = TIERS[c[3]]
            if c[1] >= price and rng.random() < finds:
                if power[c[0]] >= cost:
                    power[c[0]] -= cost
                    c[1] -= price
                    count["GRANTED"] += 1
                else:
                    c[1] -= price / 4
                    count["REFUSED"] += 1
                c[3] = aim()
        answers.append(count)
    return line, answers


def show(line, answers, years):
    low = {god: g.longest([p < 0.02 for p in x]) for god, x in line.items()}
    high = {god: g.longest([p > 0.98 for p in x]) for god, x in line.items()}
    tens = [f"{sum(a['GRANTED'] for a in answers[i:i + 10]) / 10:.0f}/{sum(a['REFUSED'] for a in answers[i:i + 10]) / 10:.0f}" for i in range(0, years, 10)]
    print("   granted/refused a year, by decade:", " ".join(tens))
    print("   full by, every 10 years:", " ".join(f"{100 * mean(x[i] for x in line.values()):.0f}" for i in range(0, years, 10)),
          "| gods 90 years on average", " ".join(f"{100 * mean(x[10:]):.0f}" for x in line.values()), "| longest empty", max(low.values()), "| longest full", max(high.values()), "| gods full 10 years or more", sum(n >= 10 for n in high.values()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", default="balance")
    p.add_argument("--years", type=int, default=100)
    p.add_argument("--scale", type=float, nargs="+", default=[1, 0.6, 0.5, 0.4, 0.3])
    p.add_argument("--keep", type=float, default=1, help="of the favour of 1337")
    p.add_argument("--brake", action="store_true", help="a gift adds the less, the fuller the pool is")
    a = p.parse_args()
    pools, countries, asked = read(a.name)
    last = max(asked)
    print("the run:", " ".join(f"{y}:{asked[y]['GRANTED']}/{asked[y]['REFUSED']}" for y in range(1338, last)))
    line, answers = run(pools, countries, 1, last - 1337)
    print("model:  ", " ".join(f"{1338 + i}:{x['GRANTED']}/{x['REFUSED']}" for i, x in enumerate(answers)))
    print("power per year of favour:", round(sum(c[3] for c in countries if c[1] in pools)), "favour a year in the world,",
          round(sum(x[max(x)][1] for x in pools.values())), "power a year")
    for s in a.scale:
        print("scale", s)
        show(*run(pools, countries, s, a.years, a.keep, brake=a.brake), a.years)


if __name__ == "__main__":
    main()
