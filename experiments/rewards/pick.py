"""Countries and places of world 1 for the trials, from its export."""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import mapdata  # noqa: E402


def pick():
    w = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))
    places, countries, land = w["locations"], w["countries"], mapdata.locations()
    own = {p: v["owner"] for p, v in places.items() if "owner" in v}
    mine = defaultdict(list)
    for p, o in own.items():
        mine[o].append(p)
    subjects = {t for a, b, *_ in w["relations"]["subjects"] for t in (a, b)}
    busy = {"B0M", "B5N", "A2U", "C1Z"} | subjects | {t for war in w["wars"] for side in war for t in side}
    near = {o: sorted({own[q] for p in mine[o] for q in land[p]["neighbours"] if own.get(q, o) != o}) for o in mine}
    size = lambda p: sum(x[1] for x in places[p]["pops"])  # noqa: E731
    race = lambda t: countries[t]["race"]  # noqa: E731
    slimes = next((a, b) for a in countries if race(a) == "slime" for b in near.get(a, []) if race(b) == "slime")
    lizard, hunter, tail = next((a, b, p) for a in countries if race(a) == "lizardfolk" and a not in busy and len(mine[a]) >= 2
                                for b in near[a] if b not in busy for p in sorted(mine[a]) if p != countries[a]["capital"])
    busy |= {*slimes, lizard, hunter}
    free = [t for t in countries if t not in busy and len(mine[t]) >= 3]
    town = next(p for t in free for p in mine[t] if places[p]["rank"] in ("town", "city") and size(p) > 5)
    dead = next(p for t in free if len(mine[t]) >= 6 for p in sorted(mine[t]) if p not in (countries[t]["capital"], town) and size(p) > 2)
    orc, other = next((a, b) for a in free if race(a) == "orc" for b in near[a] if race(b) not in ("orc",) and b not in busy)
    gold = next(p for t in free for p in mine[t] if places[p]["good"] in ("wheat", "livestock", "lumber") and p not in (town, dead))
    believers = [t for t in free if countries[t]["faith"] in ("faith_01", "faith_09")]
    orc_town, orphan_town = countries[orc]["capital"], max(mine[other], key=size)
    now = size(orc_town)
    out = {"slime_a": slimes[0], "slime_b": slimes[1], "slime_place": countries[slimes[1]]["capital"], "lizard": lizard,
           "hunter": hunter, "tail": tail, "town": town, "dead": dead, "dead_owner": own[dead], "gold": gold, "custom": believers[0], "cursed": believers[1],
           "faithful": believers[2:5], "orc_town": orc_town, "orphan_town": orphan_town, "rights": "lubeck_town_rights",
           "steps": sorted({round(now * k, 2) for k in (0.9, 1, 1.05, 1.1, 1.2, 1.4, 1.7, 2, 3)})}
    print(out, {"believers": len(believers), "orc town": round(now, 2), "from": round(size(orphan_town), 2)})
    return out
