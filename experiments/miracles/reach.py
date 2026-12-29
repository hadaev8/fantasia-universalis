"""How many foreign places a country could aim a miracle at, by rule, in world 1 in 1337.

    python experiments/miracles/reach.py
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import mapdata  # noqa: E402

HOLY = {"temple", "nobled_sponsored_temple", "local_shrine", "fu_order_house"}


def main():
    w = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))
    land = mapdata.locations()
    owner = {p: v.get("owner") for p, v in w["locations"].items() if p in land}
    mine, by = defaultdict(set), {k: defaultdict(set) for k in ("province", "area")}
    for p, o in owner.items():
        if o:
            mine[o].add(p)
        for k in by:
            by[k][land[p][k]].add(p)
    near = {p: set(land[p]["neighbours"]) | set(land[p]["straits"]) for p in owner}
    holy = defaultdict(set)
    for kind, o, at, _ in w["buildings"]:
        if kind in HOLY and at in owner:
            holy[o].add(at)
    rules = defaultdict(list)
    for o, own in mine.items():
        edge = {q for p in own for q in near[p] if q in owner} - own
        countries = {owner[q] for q in edge} - {None, o}
        around = {q for p in holy[o] for q in near[p] | {p} if q in owner} - own
        foreign = lambda places: {p for p in places if owner[p] not in (None, o)}  # noqa: E731
        rules["whole neighbouring countries"].append(len({p for c in countries for p in mine[c]}))
        rules["foreign places that touch own land"].append(len(foreign(edge)))
        rules["foreign provinces that touch own land"].append(len(foreign({x for p in edge for x in by["province"][land[p]["province"]]})))
        rules["foreign areas that touch own land"].append(len(foreign({x for p in edge for x in by["area"][land[p]["area"]]})))
        rules["next to a holy building at home"].append(len(foreign(around)))
        rules["provinces of holy buildings"].append(len(foreign({x for p in holy[o] for x in by["province"][land[p]["province"]]})))
        rules["areas of holy buildings"].append(len(foreign({x for p in holy[o] for x in by["area"][land[p]["area"]]})))
        rules["own places"].append(len(own))
    print(f"{len(mine)} countries with land; {sum(bool(holy[o]) for o in mine)} have a holy building; "
          f"provinces have {len(owner) / len(by['province']):.1f} places, areas {len(owner) / len(by['area']):.1f}")
    print(f"{'rule':42}{'none':>7}{'median':>8}{'9 in 10':>9}{'most':>7}")
    for name, n in rules.items():
        n = sorted(n)
        print(f"{name:42}{sum(x == 0 for x in n) / len(n):7.0%}{n[len(n) // 2]:8}{n[len(n) * 9 // 10]:9}{n[-1]:7}")
    houses = Counter(kind for kind, o, at, _ in w["buildings"] if kind in HOLY and owner.get(at) not in (None, o))
    print("holy buildings on foreign land:", dict(houses))


if __name__ == "__main__":
    main()
