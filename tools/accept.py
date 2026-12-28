"""World acceptance (SPEC 9.5): what a save measures, and whether it is within the limits.

    python tools/accept.py SAVE
"""
import re
import statistics
import sys
from dataclasses import dataclass, field
from functools import cache

import content
import mapdata
from paths import GAME_DIR
from worldread import World, order

VANILLA_PEOPLE = 393.8          # millions, setup/1337/06_pops.txt
ALIVE = 10.0                    # thousands: a race or a faith with fewer people is as good as gone
UNDEAD_FAITH = "faith_apostate"


@dataclass
class Facts:
    """What a world has. Shares are of the world's people, from 0 to 1."""
    year: int = 0
    countries: int = 0
    people: float = 0.0                                 # millions
    races: dict = field(default_factory=dict)           # {race: thousands}
    faiths: dict = field(default_factory=dict)          # {faith: thousands}
    largest: float = 0.0                                # share of the largest country
    non_monarchies: float = 0.0                         # share of countries
    necromancers: int = 0                               # republics of the Apostate
    necromancer_people: float = 0.0                     # share
    tech: float = 0.0                                   # median number of advances
    late_tech: list = field(default_factory=list)       # advances of later ages that somebody knows
    empty: float = 0.0                                  # share of the land that nobody owns
    markets: int = 0


@cache
def advance_bodies():
    """{advance: its script}, of the game"""
    return {name: body for f in sorted((GAME_DIR / "in_game/common/advances").glob("*.txt"))
            for name, body in re.findall(r"^(\w+)\s*=\s*\{(.*?)^\}", mapdata.strip_comments(f.read_text(encoding="utf-8-sig")), re.M | re.S)}


@cache
def advances():
    """{advance: its age}"""
    ages = {name: re.search(r"\bage\s*=\s*(\w+)", body) for name, body in advance_bodies().items()}
    return {name: age and age[1] for name, age in ages.items()}


def measure(world):
    owned = world.owned()
    people = {c: sum(p.get("size", 0) for loc in locs for p in world.location_pops(loc)) for c, locs in owned.items()}
    total = sum(p.get("size", 0) for p in world.pops.values()) or 1e-9
    races, faiths = {}, {}
    for p in world.pops.values():
        for out, key in [(races, world.races[p["culture"]]), (faiths, world.religions[p["religion"]])]:
            key = key.removeprefix("fu_")
            out[key] = out.get(key, 0) + p.get("size", 0)
    kinds = {c: (world.countries[c].get("government") or {}).get("type") for c in owned}
    dead = [c for c in owned if world.religions.get(world.countries[c].get("primary_religion")) == f"fu_{UNDEAD_FAITH}"]
    known = [world.countries[c].get("researched_advances") or {} for c in owned]
    later = {a for k in known for a in k if advances().get(a) not in (None, "age_1_traditions")}
    return Facts(
        year=order(world.date)[0], countries=len(owned), people=total / 1000, races=races, faiths=faiths,
        largest=max(people.values(), default=0) / total,
        non_monarchies=sum(k not in ("monarchy", "tribe") for k in kinds.values()) / max(len(kinds), 1),
        necromancers=len(dead), necromancer_people=sum(people[c] for c in dead) / total,
        tech=statistics.median(map(len, known)) if known else 0, late_tech=sorted(later),
        empty=1 - sum(map(len, owned.values())) / len(mapdata.locations()),
        markets=len(re.findall(r"^\s*center=", world.save.raw("market_manager"), re.M)))


def living_races(f):
    return sum(f.races.get(r, 0) >= ALIVE for r, d in content.load("races")["races"].items() if d["share"])


def living_faiths(f):
    """Faiths with gods; the two godless ones are not counted."""
    return {k: v for k, v in f.faiths.items() if k not in content.load("outcasts")["faiths"] and v >= ALIVE}


def limits(f):
    """[(measure, value, lowest, highest)]: every line of the table in SPEC 9.5; None means no limit."""
    faiths, total = living_faiths(f), sum(f.faiths.values()) or 1e-9
    vanilla = content.load("start_advances")["median"]
    return [("living races", living_races(f), 25, None),
            ("largest country, % of people", 100 * f.largest, None, 12),
            ("countries", f.countries, 300, 1800),
            ("non-monarchies, %", 100 * f.non_monarchies, 15, 25),
            ("living faiths", len(faiths), 10, None),
            ("largest faith, % of people", 100 * max(faiths.values(), default=0) / total, None, 35),
            ("necromancer republics", f.necromancers, 2, None),
            ("people of necromancers, %", 100 * f.necromancer_people, None, 15),
            ("people, millions", f.people, 0.5 * VANILLA_PEOPLE, 1.3 * VANILLA_PEOPLE),
            ("technology, median advances", f.tech, 0.9 * vanilla, 1.1 * vanilla),
            ("advances of later ages", len(f.late_tech), None, 0),
            ("empty land, %", 100 * f.empty, 20, 45),
            ("markets", f.markets, 50, 150)]


def within(value, low, high):
    return (low is None or value >= low) and (high is None or value <= high)


def describe(name, value, low, high):
    shown = f"{value:.4g}"
    limit = " to ".join(f"{x:.4g}" for x in (low, high) if x is not None)
    word = "" if None not in (low, high) else "at least " if high is None else "at most "
    return f"{name}: {shown} (limit {word}{limit})"


def failures(f):
    return [describe(*row) for row in limits(f) if not within(*row[1:])]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    facts = measure(World(sys.argv[1]))
    print(f"year {facts.year}")
    for row in limits(facts):
        print("ok  " if within(*row[1:]) else "FAIL", describe(*row))
    print("races, thousands:", {k: round(v) for k, v in sorted(facts.races.items(), key=lambda x: -x[1])})
    print("faiths, thousands:", {k: round(v) for k, v in sorted(facts.faiths.items(), key=lambda x: -x[1])})
