"""Check the design of the religions and make a page to read, .run/religion.md.

    python tools/religion.py [--seed 1] [--worlds 200]

Reads data/religious_modifiers.yaml and mighty.yaml. Needs no run of the game; with .run/docs it also looks up the modifiers and commands.
"""
import argparse
import json
import re
from collections import Counter

import yaml

from miracles import LONGEST, SCRIPT, TITLES, VAGUE
from paths import ROOT, RUN_DIR

PRICES = {1: 1, 2: 0.8, 3: 0.6, 4: 0.45, 5: 0.25}  # of an aspect, by its group (SPEC 4.1)
# The pairs of societal values that are open from the first day. The others open in ages 3 to 5.
PAIRS = [("centralization", "decentralization"), ("traditionalist", "innovative"), ("spiritualist", "humanist"), ("aristocracy", "plutocracy"),
         ("serfdom", "free_subjects"), ("belligerent", "conciliatory"), ("quality", "quantity"), ("offensive", "defensive"), ("land", "naval"),
         ("capital_economy", "traditional_economy"), ("individualism", "communalism")]
OPPOSITE = {**dict(PAIRS), **{b: a for a, b in PAIRS}}


def load(name):
    return yaml.safe_load((ROOT / f"data/{name}.yaml").read_text(encoding="utf-8"))


def aspects():
    return {a["id"]: a for a in load("aspects")["aspects"]}


def names(log, start):
    """Names of the modifiers, effects or triggers that the game knows, or None without its lists."""
    path = RUN_DIR / "docs" / f"{log}.log"
    return set(re.findall(rf"(?m)^{start}(\w+)", path.read_text(encoding="utf-8-sig"))) if path.exists() else None


# ---------------------------------------------------------------- religious modifiers

def weights(god_aspects, known):
    """[(sphere, weight)] of a god, the heaviest first."""
    total, first = Counter(), {}
    for a in god_aspects:
        sphere = known[a]["sphere"]
        total[sphere] += PRICES[known[a]["group"]]
        first[sphere] = min(first.get(sphere, 999), known[a]["number"])
    return sorted(((s, round(w, 2)) for s, w in total.items()), key=lambda x: (-x[1], first[x[0]]))


def two_spheres(god_aspects, known):
    """The sphere of the number and that of the pull."""
    order = [s for s, _ in weights(god_aspects, known)]
    return order[0], order[1] if len(order) > 1 else order[0]


def modifier(god_aspects, known, data):
    number, pull = two_spheres(god_aspects, known)
    (name, size), towards = data["spheres"][number]["number"], data["spheres"][pull]["towards"]
    return {name: size, f"monthly_towards_{towards}": data["pull"]}


def of_country(head, patron, known, data):
    """All that a country gets from its gods. head, patron: lists of aspects."""
    out = Counter()
    for god in (head, patron):
        out.update(modifier(god, known, data))
    for a, b in PAIRS:  # what pulls to both sides comes to nothing
        a, b = f"monthly_towards_{a}", f"monthly_towards_{b}"
        both = min(out[a], out[b])
        out[a] -= both
        out[b] -= both
    return {k: round(v, 4) for k, v in out.items() if v}


def modifier_problems(data, known_modifiers=None):
    out, spheres = [], data["spheres"]
    out += [f"{s}: no religious modifier" for s in TITLES if s not in spheres]
    for what, values in (("number", [x["number"][0] for x in spheres.values()]), ("pull", [x["towards"] for x in spheres.values()])):
        out += [f"the {what} {v} stands {c} times" for v, c in Counter(values).items() if c > 1]
    for s, x in spheres.items():
        if x["towards"] not in OPPOSITE:
            out.append(f"{s}: {x['towards']} is not open from the start")
        if known_modifiers:
            out += [f"{s}: no modifier {m}" for m in (x["number"][0], f"monthly_towards_{x['towards']}") if m not in known_modifiers]
    return out


def world(seed):
    """(gods {id: god}, faiths {id: faith}, countries {tag: country}) of an exported world."""
    import simworld
    made, _ = simworld.load(seed)
    countries = json.loads((ROOT / f"worlds/{seed}/export/world.json").read_text(encoding="utf-8"))["countries"]
    return {g["id"]: g for g in made["gods"]}, {f["id"]: f for f in made["faiths"]}, countries


def modifier_report(seed, worlds, known, data):
    import worldgen
    lists = [[g["aspects"] for g in worldgen.make_gods(s) if not g["esoteric"]] for s in range(1, worlds + 1)]
    n = sum(map(len, lists))
    pairs = [[two_spheres(a, known) for a in w] for w in lists]
    print(f"religious modifiers of {n} gods of {worlds} worlds")
    print("  number:", ", ".join(f"{s} {c / n:.0%}" for s, c in Counter(p[0] for w in pairs for p in w).most_common()))
    print("  pull:  ", ", ".join(f"{s} {c / n:.0%}" for s, c in Counter(p[1] for w in pairs for p in w).most_common()))
    print(f"  both lines the same as another god of the world: {sum(c for w in pairs for c in Counter(w).values() if c > 1) / n:.0%}")
    if not (ROOT / f"worlds/{seed}/export/world.json").exists():
        return
    gods, faiths, countries = world(seed)
    kinds = Counter()
    for c in countries.values():
        head = faiths.get(c["faith"], {}).get("head")  # necromancers and vampires have no gods
        if head and c.get("patron"):
            got = of_country(gods[head]["aspects"], gods[c["patron"]]["aspects"], known, data)
            kinds["doubled" if head == c["patron"] else "two gods, a pull lost" if sum(k.startswith("monthly_towards") for k in got) == 0 else "two gods"] += 1
        else:
            kinds["without a patron"] += 1
    print(f"  world {seed}:", dict(kinds))


def size(modifier_name, value):
    if modifier_name.endswith("max_literacy"):  # the game counts it in percent already
        return f"{value:+g}%"
    return f"{value:+g}" if abs(value) >= 0.5 or modifier_name.startswith("monthly_") else f"{value * 100:+g}%"


def modifier_page(seed, known, data):
    out = ["## Religious modifiers", "",
           "Each god has one, with two lines: the number of its heaviest sphere and the pull of the second heaviest. "
           "The head of the pantheon gives it to every country of the faith, the patron to his own; patron = head gives the double.", "",
           "| Sphere | Number | Doubled | Pull | Why |", "|---|---|---|---|---|"]
    for s, x in data["spheres"].items():
        m, v = x["number"]
        out.append(f"| {TITLES[s]} | `{m}` {size(m, v)} | {size(m, 2 * v)} | {x['towards']} | {x['why']} |")
    out += ["", f"A pull moves the value by {data['pull']} a month, {data['pull'] * 12:g} a year, on the scale from -100 to 100; doubled by {data['pull'] * 24:g}."]
    if (ROOT / f"worlds/{seed}/export/world.json").exists():
        gods, _, countries = world(seed)
        patrons = Counter(c.get("patron") for c in countries.values())
        out += ["", f"The gods of world {seed}:", "", "| God | Spheres by weight | Number | Pull | Patron of |", "|---|---|---|---|---|"]
        for g in gods.values():
            (m, v), (pull, _) = modifier(g["aspects"], known, data).items()
            out.append(f"| {g['name']['en']} | {', '.join(f'{TITLES[s]} {w:g}' for s, w in weights(g['aspects'], known))} | `{m}` {size(m, v)} | "
                       f"{pull.removeprefix('monthly_towards_')} | {patrons[g['id']]} |")
    return out


# ---------------------------------------------------------------- mighty miracles

def vague(key, entry, parts):
    """Instructions that are too vague or too long."""
    out = []
    for part in parts:
        text = str(entry.get(part, ""))
        if word := VAGUE.search(text):
            out.append(f"{key}: {part} is vague: {word[0]}")
        if len(text) > LONGEST:
            out.append(f"{key}: {part} is longer than {LONGEST} signs")
    return out


def mighty_problems(data, known, miracles, commands=None):
    out, spheres = [], data["spheres"]
    out += [f"{s}: no mighty miracle" for s in TITLES if s not in spheres]
    out += [f"{a}: no twist" for a in known if a not in data["aspects"]] + [f"{a}: no such aspect" for a in data["aspects"] if a not in known]
    out += [f"{a}: unknown twist {t}" for a, t in data["aspects"].items() if t not in data["twists"]]
    out += [f"twist {t} is not used" for t in data["twists"] if t not in data["aspects"].values()]
    twice = Counter((known[a]["sphere"], t) for a, t in data["aspects"].items() if a in known)
    out += [f"twist {t} twice in {s}" for (s, t), c in twice.items() if c > 1]
    for t, x in data["twists"].items():
        out += vague(f"twist {t}", x, ["does"])
    main = {s: set() for s in TITLES}  # commands of the main effects of the plain miracles
    for a, m in miracles["miracles"].items():
        main[known[a]["sphere"]] |= {tuple(miracles["effects"][m["effects"][0]]["commands"])}
    for s, x in spheres.items():
        out += vague(s, x, ["does", "needs", "ai"])
        if len(x["sizes"]) != len(data["ages"]) or "{size}" not in x["does"]:
            out.append(f"{s}: a size for each age is missing")
        if any(set(c) & set(x["commands"]) for c in main[s]) and "differs" not in x:
            out.append(f"{s}: a bigger copy of a plain miracle of the sphere")
        if commands:
            out += [f"{s}: no command {c}" for c in x["commands"] if c not in commands | SCRIPT]
    titles = Counter(x["name"]["en"] for x in [*spheres.values(), *miracles["miracles"].values(), *miracles["common"].values()])
    out += [f"the name {n} stands {c} times" for n, c in titles.items() if c > 1]
    return out


def mighty_page(known, data):
    out = ["", "## Mighty miracles", "",
           "100 favour, one winner in the world in each age. The sphere says what happens, the age how large it is, the aspect what it costs. "
           "The winner picks one aspect of its patron. No reach is needed.", ""]
    for s, x in data["spheres"].items():
        out += [f"### {TITLES[s]}: {x['name']['en']} ({x['name']['ru']})", "", f"{x['does'].replace('{size}', '**[size]**')}.", "",
                "| " + " | ".join(map(str, data["ages"])) + " |", "|" + "---|" * len(data["ages"]), "| " + " | ".join(x["sizes"]) + " |", "",
                f"- **Needs:** {x['needs']}.", f"- **Computer:** {x['ai']}.",
                "- **Aspects:** " + "; ".join(f"{known[a]['name']['en']}: *{data['twists'][t]['name']['en']}*" for a, t in data["aspects"].items() if known[a]["sphere"] == s) + ".", ""]
    out += ["### The 15 twists", "", "| Twist | Kind | What it means | Aspects |", "|---|---|---|---|"]
    count = Counter(data["aspects"].values())
    out += [f"| **{x['name']['en']}**<br>{x['name']['ru']} | {x['kind']} | {x['does']}. | {count[t]} |" for t, x in data["twists"].items()]
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--worlds", type=int, default=200)
    args = p.parse_args()
    known, modifiers = aspects(), names("modifiers", "Tag: ")
    religious = load("religious_modifiers")
    mighty = load("mighty")
    wrong = modifier_problems(religious, modifiers) + mighty_problems(mighty, known, load("miracles"), names("effects", "## "))
    print("\n".join(wrong) or "the files are in order")
    modifier_report(args.seed, args.worlds, known, religious)
    out = RUN_DIR / "religion.md"
    page = ["# Religion: the rules in numbers", "", "Made by `tools/religion.py` from the files in `data/`; changes belong there. A proposal, nothing is in the game yet.", "",
            *modifier_page(args.seed, known, religious), *mighty_page(known, mighty)]
    out.write_text("\n".join(page) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
