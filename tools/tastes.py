"""Tastes of races and faiths: who buys more of which good (data/tastes.yaml, SPEC 5.12, PLAN 6.9b). For play only.

    python tools/tastes.py             # what every race and faith of world 1 wants, and how much more of each good the world buys
"""
import argparse
import re
from collections import Counter, defaultdict
from functools import cache

import content
from paths import GAME_DIR

UPPER = {"nobles", "clergy", "burghers"}        # whom the game means by `upper` in the demand of a good
CLASSES = ("nobles", "clergy", "burghers", "laborers", "soldiers", "peasants", "slaves", "tribesmen")


def table():
    return content.load("tastes")


@cache
def household():
    """{good: {class: how much 1000 people buy}} for the goods of the game."""
    def numbers(text):
        return {k: float(v) for k, v in re.findall(r"(\w+)\s*=\s*([\d.]+)", text)}
    wanted = (GAME_DIR / "in_game/common/goods_demand/pop_demands.txt").read_text(encoding="utf-8-sig")
    share = numbers(re.sub(r"#.*", "", re.search(r"^pop_demand = \{(.*?)^\}", wanted, re.M | re.S)[1]))
    out = {}
    for file in sorted((GAME_DIR / "in_game/common/goods").glob("*.txt")):
        text = re.sub(r"#.*", "", file.read_text(encoding="utf-8-sig"))
        for name, body in re.findall(r"^(\w+)\s*=\s*\{(.*?)^\}", text, re.M | re.S):
            add, times = ({k: v for x in re.findall(rf"demand_{kind}\s*=\s*\{{(.*?)\}}", body, re.S) for k, v in numbers(x).items()} for kind in ("add", "multiply"))
            if add and name in share:
                out[name] = {c: share[name] * sum(add.get(k, 0) for k in words(c)) * product(times.get(k, 1) for k in words(c)) for c in CLASSES}
    return out


@cache
def prices():
    """{good: its base price}"""
    found = {}
    for file in sorted((GAME_DIR / "in_game/common/goods").glob("*.txt")):
        text = re.sub(r"#.*", "", file.read_text(encoding="utf-8-sig"))
        found |= {k: float(re.search(r"default_market_price\s*=\s*([\d.]+)", body + " default_market_price = 1")[1]) for k, body in re.findall(r"^(\w+)\s*=\s*\{(.*?)^\}", text, re.M | re.S)}
    return found


def words(cls):
    return ("all", "upper", cls) if cls in UPPER else ("all", cls)


def product(values):
    out = 1
    for v in values:
        out *= v
    return out


def favourites(world, kind):
    """{faith: its one good}. kind: believers or clergy."""
    goods, aspects, behind = table()[kind], {g["id"]: g["aspects"] for g in world["gods"]}, {}
    for f in world["faiths"]:
        behind[f["id"]] = Counter(goods[a] for g in f["gods"] for a in aspects[g] if a in goods)
    common = Counter(good for found in behind.values() for good in found)
    return {f: min(found, key=lambda good: (-found[good], common[good], good)) for f, found in behind.items() if found}


def wishes(world):
    """What everybody would like: ({race: {good: times}}, {faith: {good: times}}, {faith: {good: times} for its clergy})."""
    data, rules = table(), table()["rules"]
    return ({race: dict(r["goods"]) for race, r in data["races"].items()},
            {f: {good: rules["dear" if good in data["dear"] else "common"]} for f, good in favourites(world, "believers").items()},
            {f: {good: rules["clergy"]} for f, good in favourites(world, "clergy").items()})


def people(locations):
    """{(class, race, faith): thousands of people}"""
    out = Counter()
    for place in locations.values():
        for pop in place.get("pops", []):
            out[tuple(pop[i] for i in (0, 2, 3))] += pop[1]
    return out


def extra(good, wanted, folk):
    """By which share the world buys more of a good because of the tastes, if race, faith and clergy multiply."""
    races, faiths, clergy = wanted
    before = after = 0
    for (cls, race, faith), n in folk.items():
        base = n * household()[good].get(cls, 0)
        before += base
        after += base * races.get(race, {}).get(good, 1) * faiths.get(faith, {}).get(good, 1) * (clergy.get(faith, {}).get(good, 1) if cls == "clergy" else 1)
    return after / before - 1 if before else 0


def shrunk(good, wanted, part):
    """The same tastes with only a part of what they add for this good, in steps of 0.05. Less stays less."""
    return tuple({who: {g: max(1.05, int((1 + (x - 1) * part) * 20 + 1e-6) / 20) if g == good and x > 1 else x for g, x in goods.items()}
                  for who, goods in group.items()} for group in wanted)


def of_world(world, locations):
    """The wishes, each lowered as far as the limit of the whole world asks for it."""
    wanted, folk, limit = wishes(world), people(locations), table()["rules"]["limit"]
    for good in sorted({g for group in wanted for goods in group.values() for g in goods}):
        full = wanted
        for step in range(20, 0, -1):
            wanted = shrunk(good, full, step / 20) if step < 20 else full
            if extra(good, wanted, folk) <= limit:
                break
    return wanted


def times(x):
    return f"×{x:g}"


def told(goods, clergy=None, why=None):
    """A line for the description of a race or a faith, in both languages."""
    def listed(chosen, lang):
        return ", ".join(f"${g}$ {times(x).replace('.', ',') if lang == 'ru' else times(x)}" for g, x in chosen.items())
    out = {}
    for lang, people_buy, clergy_buy in (("en", "Demand for goods", "Demand of the clergy"), ("ru", "Спрос на товары", "Спрос духовенства")):
        parts = [f"{people_buy}: {listed(goods, lang)}."] if goods else []
        parts += [f"{clergy_buy}: {listed(clergy, lang)}."] if clergy else []
        out[lang] = " ".join(parts + ([why[lang]] if why else []))
    return out


def problems():
    """Mistakes in the table, by name."""
    data, aspects, races, buys = table(), content.aspects(), content.load("races")["races"], household()
    out = [f"unknown race {r}" for r in data["races"] if r not in races]
    out += [f"unknown aspect {a}" for k in ("believers", "clergy") for a in data[k] if a not in aspects]
    out += [f"{a} gives a taste to all believers and to the clergy" for a in data["believers"] if a in data["clergy"]]
    named = defaultdict(set)
    for race, r in data["races"].items():
        for good, x in r["goods"].items():
            named[good].add(race)
            out += [f"{race}: {good} ×{x} is outside 0.5 to 2"] if not 0.5 <= x <= 2 or x == 1 else []
        out += [f"{race}: wants more of {n} goods, not one" for n in [sum(x > 1 for x in r["goods"].values())] if n != 1]
    for kind in ("believers", "clergy"):
        for aspect, good in data[kind].items():
            named[good].add(aspect)
            if kind == "clergy" and good in buys and not buys[good]["clergy"]:
                out.append(f"{aspect}: the clergy buys no {good}")
    out += [f"{', '.join(sorted(who))}: nobody buys {good} for the household" for good, who in named.items() if not any(buys.get(good, {}).values())]
    return out + [f"{good} is dear, but nobody has a taste for it" for good in data["dear"] if good not in set(data["believers"].values())]


def report(world, data):
    full, wanted, folk = wishes(world), of_world(world, data["locations"]), people(data["locations"])
    print("\n".join(problems()) or "The table has no mistakes.")
    for title, group in zip(("Races", "Faiths", "Clergy"), wanted):
        print(f"\n{title}: " + "; ".join(f"{who} {', '.join(f'{g} {times(x)}' for g, x in goods.items())}" for who, goods in group.items()))
    print("\nThe world buys more or less, as the table says -> after the limit:")
    for good in sorted({g for group in full for goods in group.values() for g in goods}, key=lambda g: -extra(g, full, folk)):
        print(f"  {good:12} {extra(good, full, folk):+7.1%} -> {extra(good, wanted, folk):+7.1%}")


if __name__ == "__main__":
    import export                       # here and not above: the build of the history knows nothing of an export (build.tools_of)
    import simworld
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    chosen = parser.parse_args().seed
    report(simworld.load(chosen)[0], export.load(chosen))
