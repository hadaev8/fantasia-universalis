"""How many living countries would a bonus from the history fit? Counts on worlds/<seed>/export/world.json.

    python experiments/rewards/past.py [--seed 1]

A country is known by its number (`life`), because a tag is given again. Three ways to count one kind of event:
  own    it happened to the country itself, since its birth
  line   to the country or to the one it came from, and so on back (a parent counts up to the birth of the child)
  land   to the place that is its capital today, whoever held it then
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def kinds(e):
    """The names under which an event counts for the country in e[4], and for the one in e[5]."""
    kind, first = e[3], (e[7].split() or [""])[0]
    if kind in ("STRUCK", "WEATHER", "FORTUNE", "UPHEAVAL", "SUBJECT", "SIEGE", "CUSTOM", "MIRACLE"):
        name = f"{kind} {first}"
    elif kind == "WINDFALL":
        name = f"{kind} {first.split('_')[0]}"
    elif kind == "RANK":
        name = f"{kind} {first}"
    elif kind in ("CIVIL_WAR", "CAPITAL", "CONVERT", "PRIMARY", "WAR_START"):
        name = kind
    elif kind == "BATTLE":
        return "BATTLE won", "BATTLE lost"
    elif kind == "TAKEN":
        return "TAKEN gained", "TAKEN lost"
    else:
        return None, None
    return name, {"WAR_START": "WAR_START attacked", "SIEGE": f"SIEGE {first} lost",
                  "SUBJECT": "SUBJECT overlord"}.get(kind)


def lives_of(data):
    """{number: Counter} of own events, {number: [(year, name)]}, and {place: Counter} of what happened there."""
    holder, own, dated, land = {}, defaultdict(Counter), defaultdict(list), defaultdict(Counter)
    for e in data["events"]:
        kind, who, whom, where, details = e[3], e[4], e[5], e[6], e[7].split()
        if kind == "SPAWN" and len(details) == 4:
            holder[who] = int(details[1])
        a, b = kinds(e)
        for tag, name in ((who, a), (whom, b)):
            if name and tag in holder:
                own[holder[tag]][name] += 1
                dated[holder[tag]].append((e[0], name))
        if a and where:
            land[where][a] += 1
        if kind == "END":
            holder.pop(who, None)
    return own, dated, land


def fits(c):
    """Sixteen conditions of the ideas on the Counter of one country."""
    def total(*starts):
        return sum(n for name, n in c.items() if name.startswith(starts))
    return dict(famines=total("STRUCK famine") >= 3, epidemics=total("STRUCK plague", "STRUCK pandemic") >= 6,
                bad_harvests=c["WEATHER harvest_bad"] >= 5, floods=c["WEATHER flood"] >= 3,
                long_winters=c["WEATHER long_winter"] >= 3, magic_storms=c["WEATHER magic_storm"] >= 5,
                battles_won=c["BATTLE won"] >= 5, civil_wars=c["CIVIL_WAR"] >= 3, capital_moved=c["CAPITAL"] >= 3,
                craft_luck=total("FORTUNE craft") >= 3, trade_luck=total("FORTUNE trade") >= 3,
                insight=c["UPHEAVAL insight"] >= 1, miracles=total("MIRACLE") >= 5, converted=c["CONVERT"] >= 1,
                overlord=c["SUBJECT overlord"] >= 3, conquests=c["TAKEN gained"] >= 10)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", default="1")
    data = json.loads((ROOT / f"worlds/{p.parse_args().seed}/export/world.json").read_text(encoding="utf-8"))
    own, dated, land = lives_of(data)
    lives = {int(n): v for n, v in data["lives"].items()}
    now = {c["life"]: c for c in data["countries"].values()}
    line = {}
    for n in now:
        total, child, seen = Counter(own[n]), n, {n}
        while (parent := lives[child].get("parent")) and int(parent) not in seen and int(parent) in lives:
            parent, born = int(parent), lives[child]["born"][0]
            seen.add(parent)
            total.update(name for year, name in dated[parent] if year <= born)
            child = parent
        line[n] = total
    count, size = len(now), Counter(v["owner"] for v in data["locations"].values() if "owner" in v)
    ages = sorted(1337 - lives[n]["born"][0] for n in now)
    sizes = sorted(size[tag] for tag in data["countries"])
    print(f"{count} living countries; age: quarter {ages[count // 4]}, half {ages[count // 2]}, three quarters {ages[count * 3 // 4]}")
    print("older than 50/100/200/500 years:", *(f"{sum(a >= y for a in ages) / count:.0%}" for y in (50, 100, 200, 500)))
    print("locations: quarter, half, three quarters, most:", sizes[count // 4], sizes[count // 2], sizes[count * 3 // 4], sizes[-1])
    names = sorted({k for c in own.values() for k in c})
    print(f"\n{'share of living countries, at least N times':34}" + "".join(f"{h:>22}" for h in ("own 1/3/10", "line 1/3/10", "land 1/3/10")))
    for name in names:
        cells = []
        for table in ({n: own[n][name] for n in now}, {n: line[n][name] for n in now}, {n: land[c["capital"]][name] for n, c in now.items()}):
            cells.append("/".join(f"{sum(v >= k for v in table.values()) / count:.0%}" for k in (1, 3, 10)))
        print(f"{name:34}" + "".join(f"{c:>22}" for c in cells))
    for title, table in (("own", own), ("line", line)):
        found = [fits(table[n]) for n in now]
        many = [sum(f.values()) for f in found]
        print(f"\n16 conditions, {title}: none {sum(m == 0 for m in many) / count:.0%}, six or more {sum(m >= 6 for m in many) / count:.0%},"
              f" ten or more {sum(m >= 10 for m in many) / count:.0%}")
        print("  " + ", ".join(f"{k} {sum(f[k] for f in found) / count:.0%}" for k in found[0]))
    # Conditions of the ideas themselves
    capitals = {n: [c[1] for c in lives[n]["capitals"]] for n in now}
    was = Counter(p for v in lives.values() for p in {c[1] for c in v["capitals"]})
    owned = defaultdict(list)
    for place, v in data["locations"].items():
        if "owner" in v:
            owned[v["owner"]].append(place)
    years = {n: 1337 - lives[n]["born"][0] for n in now}
    under = {pair[1] for pair in data["relations"]["subjects"]}
    tests = {
        "capital came back to an old place": lambda n, c: any(p in capitals[n][:i - 1] for i, p in enumerate(capitals[n]) if i),
        "holds a place that was a capital of 3+ countries": lambda n, c: any(was[p] >= 3 for p in owned[c["tag"]]),
        "holds a place that was a capital of 10+ countries": lambda n, c: any(was[p] >= 10 for p in owned[c["tag"]]),
        "own capital was that of 5+ countries": lambda n, c: was[c["capital"]] >= 5,
        "a subject today": lambda n, c: c["tag"] in under,
        "had an overlord itself, now free": lambda n, c: c["tag"] not in under and any(own[n][f"SUBJECT {k}"] for k in ("vassal", "fiefdom", "tributary")),
        "had 2+ overlords (line)": lambda n, c: line[n]["SUBJECT vassal"] + line[n]["SUBJECT fiefdom"] + line[n]["SUBJECT tributary"] >= 2,
        "older than 100 years, no war begun, none suffered": lambda n, c: years[n] >= 100 and not own[n]["WAR_START"] + own[n]["WAR_START attacked"],
        "lost more places in peaces than it has now (line)": lambda n, c: line[n]["TAKEN lost"] >= max(1, size[c["tag"]]),
        "lost 4 times as many (line)": lambda n, c: line[n]["TAKEN lost"] >= 4 * max(1, size[c["tag"]]),
        "won 5+ great battles, own": lambda n, c: own[n]["BATTLE won"] >= 5,
        "lost more great battles than it won, 3+": lambda n, c: own[n]["BATTLE lost"] >= 3 and own[n]["BATTLE lost"] > own[n]["BATTLE won"],
        "nothing of the list, own": lambda n, c: not own[n],
    }
    print()
    for tag, c in data["countries"].items():
        c["tag"] = tag
    for name, test in tests.items():
        print(f"{sum(test(n, c) for n, c in now.items()) / count:5.0%}  {name}")
    holders = Counter(min(was[p], 10) for p in data["locations"] if was[p])
    print("places by how many countries had their capital there (10 = ten or more):", dict(sorted(holders.items())))


if __name__ == "__main__":
    main()
