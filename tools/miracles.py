"""Check data/miracles.yaml and make a page to read, .run/miracles.md.

    python tools/miracles.py [--seed 1] [--worlds 200]

What it counts: which miracles the gods of an exported world have, how often two aspects of one god do the same, and whether every
god has something that a small country can afford. Needs no run of the game; with .run/docs it also looks up the commands.
"""
import argparse
import json
import re
from collections import Counter

import yaml

from paths import ROOT, RUN_DIR

TIERS = {"minor": 20, "medium": 40, "great": 80}
KEYS = {"name", "tier", "target", "effects", "does", "needs", "ai", "unasked", "text", "price"}
VAGUE = re.compile(r"(?<!as )\b(some|somebody|somewhat|a little|a few|suddenly|nobody|almost|several|many|much|probably|usually|perhaps|very)\b", re.I)
LONGEST = 340  # an instruction, not a story
MOST = 3  # aspects that may share a main effect
SCRIPT = {"random_list"}  # part of the script language, not in the game's list of effects
TITLES = {"growth": "Growth", "death": "Death and decay", "elements": "Elements", "paths": "Paths", "order": "Order", "change": "Change and strife",
          "war": "War", "concord": "Concord", "prosperity": "Prosperity", "knowledge": "Knowledge", "secrecy": "Secrecy", "fate": "Fate",
          "feelings": "Feelings", "faith": "Faith"}


def read():
    aspects = yaml.safe_load((ROOT / "data/aspects.yaml").read_text(encoding="utf-8"))["aspects"]
    data = yaml.safe_load((ROOT / "data/miracles.yaml").read_text(encoding="utf-8"))
    return {a["id"]: a for a in aspects}, data


def problems(aspects, data, commands=None):
    """What is wrong with the file, as a list of sentences."""
    out, effects, miracles = [], data["effects"], data["miracles"]
    out += [f"{a}: no miracle" for a in aspects if a not in miracles] + [f"{m}: no such aspect" for m in miracles if m not in aspects]
    entries = {**data["common"], **miracles}
    for key, m in entries.items():
        if set(m) - KEYS or KEYS - {"price"} - set(m):
            out.append(f"{key}: wrong keys {sorted(set(m) ^ (KEYS - {'price'}))}")
            continue
        if m["tier"] not in TIERS:
            out.append(f"{key}: tier {m['tier']}")
        if m["unasked"] not in ("help", "harm", False):  # yaml reads a plain no as False
            out.append(f"{key}: unasked {m['unasked']}")
        if m["tier"] == "great" and m["unasked"]:
            out.append(f"{key}: a god does nothing great unasked (SPEC 5.6)")
        for part in ("does", "needs", "ai", "price"):
            if word := VAGUE.search(m.get(part, "")):
                out.append(f"{key}: {part} is vague: {word[0]}")
            if len(m.get(part, "")) > LONGEST:
                out.append(f"{key}: {part} is longer than {LONGEST} signs")
        out += [f"{key}: unknown effect {e}" for e in m["effects"] if e not in effects]
    for lang in ("en", "ru"):
        names = Counter(m["name"][lang] for m in entries.values())
        out += [f"the name {n} stands {c} times" for n, c in names.items() if c > 1]
    main = Counter(m["effects"][0] for m in entries.values())
    out += [f"{e} is the main effect of {c} miracles" for e, c in main.items() if c > MOST]
    in_sphere = Counter((aspects[a]["sphere"], m["effects"][0]) for a, m in miracles.items() if a in aspects)
    out += [f"{e} twice in {s}" for (s, e), c in in_sphere.items() if c > 1]
    used = {e for m in entries.values() for e in m["effects"]}
    out += [f"effect {e} is not used" for e in effects if e not in used]
    if commands:
        out += [f"effect {e}: no command {c}" for e, x in effects.items() for c in x["commands"] if c not in commands | SCRIPT]
    return out


def of_god(god_aspects, data):
    return [data["miracles"][a] for a in god_aspects]


def overlap(god_aspects, data):
    """Main effects that a god has more than once."""
    return [e for e, c in Counter(m["effects"][0] for m in of_god(god_aspects, data)).items() if c > 1]


def report(seed, worlds, aspects, data):
    import worldgen
    gods = [g for s in range(1, worlds + 1) for g in worldgen.make_gods(s)]
    lists = [g["aspects"] for g in gods]
    n = len(lists)
    print(f"{n} gods of {worlds} worlds")
    print(f"  the same main effect twice: {sum(bool(overlap(a, data)) for a in lists) / n:.1%}")
    for tiers, text in ((("minor",), "a minor miracle of its own"), (("minor", "medium"), "a minor or medium one"), (("great",), "a great one")):
        print(f"  {text}: {sum(any(m['tier'] in tiers for m in of_god(a, data)) for a in lists) / n:.0%}")
    for kind in ("help", "harm"):
        print(f"  can {kind} unasked: {sum(any(m['unasked'] == kind and m['tier'] != 'great' for m in of_god(a, data)) for a in lists) / n:.0%}")
    path = ROOT / f"worlds/{seed}/export/world.json"
    if not path.exists():
        return {}
    import simworld
    world, _ = simworld.load(seed)
    countries = json.loads(path.read_text(encoding="utf-8"))["countries"]
    gods = {g["id"]: g["aspects"] for g in world["gods"]}
    faiths = {f["id"]: f.get("gods", []) for f in world["faiths"]}
    reach = Counter(a for c in countries.values() for a in {a for g in faiths.get(c["faith"], []) for a in gods[g]})
    kinds = {f["id"]: {data["miracles"][a]["effects"][0] for g in f.get("gods", []) for a in gods[g]} for f in world["faiths"]}
    counts = sorted(len(kinds.get(c["faith"], ())) for c in countries.values() if kinds.get(c["faith"]))
    print(f"world {seed}: {len(reach)} of 114 miracles are in use; a country chooses among {counts[0]} to {counts[-1]}, usually {counts[len(counts) // 2]}, and the common ones")
    return {a: c / len(countries) for a, c in reach.items()}


def page(aspects, data, reach):
    count = Counter(m["tier"] for m in data["miracles"].values())
    out = ["# Miracles of the 114 aspects", "",
           "Made by `tools/miracles.py` from `data/miracles.yaml`; changes belong there. A proposal, nothing is in the game yet.", "",
           f"{count['minor']} minor (20 favour, 10 power), {count['medium']} medium (40, 40), {count['great']} great (80, 150). "
           f"{sum('price' in m for m in data['miracles'].values())} have a price besides favour.", "",
           "- **Needs:** without this it cannot be asked for, beside favour, power and reach.",
           "- **Computer:** when a computer country asks for it, or whom it chooses.",
           "- **Unasked:** the god may also do it by itself, as help or as harm.",
           "- **In reach:** own land and that of subjects, a foreign province that touches own land, the province of a temple or the area of a monastery (`data/holy_places.yaml`).",
           "- A star after the number of the aspect: a country of world 1 can ask for it.", ""]

    def entry(number, m, about):
        extra = f" **Price:** {m['price']}." if "price" in m else ""
        if any(data["effects"][e]["state"] == "open" for e in m["effects"]):
            extra += " **Not proven:** our trial of this effect gave no result yet."
        out.append(f"| {number} | **{m['name']['en']}**<br>{m['name']['ru']}<br>*{about}* | {m['tier']} | {m['target']} | {m['does']}.{extra} | "
                   f"{m['needs']} | {m['ai']} | {m['unasked'] or '—'} |")

    head = ["| No. | Miracle and aspect | Tier | Target | Effect | Needs | Computer | Unasked |", "|---|---|---|---|---|---|---|---|"]
    out += ["## Every god has these two", "", *head]
    for key, letter in zip(data["common"], "ab"):
        entry(letter, data["common"][key], "every god")
    for sphere, title in TITLES.items():
        out += ["", f"## {title}", "", *head]
        for a in aspects.values():
            if a["sphere"] == sphere:
                entry(f"{a['number']}{'★' if a['id'] in reach else ''}", data["miracles"][a["id"]], a["name"]["en"])
    out += ["", "## What a player can see", "", "*tried*: worked in our own trials. *game*: the plain game does it by script. *open*: tried, but no result yet. *ours*: a matter of our own gods.", "",
            "| Effect | Tried | Miracles |", "|---|---|---|"]
    for e, x in data["effects"].items():
        users = [m["name"]["en"] for m in {**data["common"], **data["miracles"]}.values() if e in m["effects"]]
        out.append(f"| {x['see']} | {x['state']} | {', '.join(users)} |")
    return "\n".join(out) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--worlds", type=int, default=200)
    args = p.parse_args()
    aspects, data = read()
    docs = RUN_DIR / "docs" / "effects.log"
    commands = {line[3:].strip() for line in docs.read_text(encoding="utf-8-sig").splitlines() if line.startswith("## ")} if docs.exists() else None
    wrong = problems(aspects, data, commands)
    print("\n".join(wrong) or "the file is in order")
    if any("no miracle" in w or "wrong keys" in w for w in wrong):
        return
    state = Counter(x["state"] for x in data["effects"].values())
    print(f"{len(data['effects'])} effects: {dict(state)}")
    print("tiers", dict(Counter(m["tier"] for m in data["miracles"].values())), "unasked", dict(Counter(str(m["unasked"]) for m in data["miracles"].values())))
    out = RUN_DIR / "miracles.md"
    out.write_text(page(aspects, data, report(args.seed, args.worlds, aspects, data)), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
