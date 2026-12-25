"""Checks of the rules of the simulation (PLAN.md, M3) against what a run left: its log and its saves."""
import re
from collections import Counter

import accept
import content
import eventlog
import mapdata
import simscript
from paths import RESULTS
from worldread import World

QUICK, TRIAL = "quick", "trial"            # names of runs in .run/results; a finished world is world_<seed>
KINDS = {"plague", "pandemic", "famine", "eruption", "cataclysm", "doom"}


def year_of(file):
    return int(re.search(r"_(\d+)_\d\d_\d\d\.eu5$", file.name)[1])


def saves(name):
    return sorted((RESULTS / name).glob("*.eu5"), key=year_of)


def ends(name):
    """The first and the last save."""
    files = saves(name)
    if not files:
        raise SystemExit(f"no saves in the run {name}")
    return World(files[0]), World(files[-1])


def millions(world):
    return sum(p.get("size", 0) for p in world.pops.values()) / 1000


def people_by_region(world):
    """{region: thousands in owned locations}"""
    land, out = mapdata.locations(), Counter()
    for loc in (loc for locs in world.owned().values() for loc in locs):
        out[land[world.keys[int(loc) - 1]]["region"]] += sum(p.get("size", 0) for p in world.location_pops(loc))
    return out


def check_events(name, types):
    """The events happened, and the save shows what they should have changed."""
    events, bad = eventlog.of_run(name)
    errors = [f"unreadable line: {b}" for b in bad[:3]]
    count = Counter(e.type for e in events)
    errors += [f"no {t} events" for t in types if not count[t]]
    first, last = ends(name)
    of = {t: [e for e in events if e.type == t] for t in types}
    facts = [f"{t} {count[t]}" for t in types]
    if "EXPAND" in types:
        land = sum(map(len, last.owned().values()))
        grew = len({e.who for e in of["EXPAND"]})
        errors += [f"only {grew} countries settled new land"] if grew < 100 else []
        errors += [f"{land} locations are owned"] if land < 1.2 * 600 else []
        facts.append(f"{grew} countries settled land, {land} locations owned in {last.date}")
    if "COLLAPSE" in types:
        born = Counter(e.whom for e in events if e.type == "SPAWN" and e.details == "collapse")
        fell = {e.who for e in of["COLLAPSE"]}
        errors += [] if fell & set(born) else ["no country was born in a collapse"]
        small, large = collapse_rates(name, events)
        errors += [f"large countries collapse in {large:.0%} of cases, small ones in {small:.0%}"] if large <= small else []
        facts.append(f"{large:.0%} of the larger half collapsed, {small:.0%} of the smaller")
        facts.append(f"{sum(born.values())} countries born in collapses")
    if "DISASTER" in types:
        kinds = {e.details for e in of["DISASTER"]}
        errors += [f"never happened: {k}" for k in sorted(KINDS - kinds)]
        before, after = millions(first), millions(last)
        errors += [f"people fell from {before:.1f} to {after:.1f} million"] if after < 0.5 * before else []
        facts.append(f"{before:.1f} to {after:.1f} million people")
    if "GOD_REL" in types or "MIRACLE" in types:
        a, b = pools(first), pools(last)
        errors += [] if any(b) and a != b else ["the pools of the gods do not change"]
        facts.append(f"power of the gods {min(b, default=0):.0f} to {max(b, default=0):.0f}")
    if "SCHISM" in types or "HERESY" in types:
        errors += check_reserve(last, facts)
    return errors, ", ".join(facts)


def collapse_rates(name, events):
    """Of the countries in the middle save, the parts of the smaller and of the larger half that collapsed later."""
    files = saves(name)
    world = World(files[(len(files) - 1) // 2])
    fell = {e.who for e in events if e.type == "COLLAPSE" and e.date > tuple(map(int, world.date.split(".")))}
    own = sorted(world.owned().items(), key=lambda x: len(x[1]))
    hit = [world.tags.get(c) in fell for c, _ in own]
    half = len(hit) // 2
    return sum(hit[:half]) / max(half, 1), sum(hit[half:]) / max(len(hit) - half, 1)


def pools(world):
    """The power of each god, from the global map of the save, which keeps numbers times 100,000."""
    text = world.save.raw("variables") if "variables" in world.save.sections else ""
    m = re.search(r"\bfu_power\b(.*?)(?=\bflag=|\bname=|\Z)", text, re.S)
    return [int(x) / 100000 for x in re.findall(r"type=value\s+identity=(-?\d+)", m[1])] if m else []


def check_reserve(world, facts):
    """Dormant faiths woke up and have followers; at least half of them sleep on."""
    seed = 1
    import simworld
    made = simworld.load(seed)[0]
    asleep = [f["id"] for f in made["faiths"] if f["kind"] != "active"]
    people = accept.measure(world).faiths
    awake = [f for f in asleep if people.get(f, 0) > 0]
    facts.append(f"{len(awake)} of {len(asleep)} dormant faiths have followers")
    return ([] if awake else ["no dormant faith has followers"]) + (
        [f"{len(awake)} of {len(asleep)} dormant faiths are awake, more than half"] if len(awake) > len(asleep) / 2 else [])


def check_outcasts(name):
    """Five republics of necromancers came to be, the undead are there, two are left; vampires live."""
    events, _ = eventlog.of_run(name)
    made = [e for e in events if e.type == "CONVERT" and e.whom == "faith_apostate"]
    world = ends(name)[1]
    f = accept.measure(world)
    errors = [f"{len(made)} republics appeared"] if len(made) < 5 else []
    errors += [f"{f.necromancers} republics are left"] if f.necromancers < 2 else []
    kinds = {world.countries[c]["government"]["type"] for c in world.owned()
             if world.religions.get(world.countries[c].get("primary_religion")) == "fu_faith_apostate"}
    errors += [f"governments of necromancers: {sorted(kinds)}"] if kinds - {"republic"} else []
    errors += [f"no people of the race {r}" for r in ["undead", "vampire"] if f.races.get(r, 0) < 1]
    return errors, (f"{len(made)} republics appeared, {f.necromancers} left in {world.date}, "
                    f"undead {f.races.get('undead', 0):.1f} thousand, vampires {f.races.get('vampire', 0):.1f} thousand")


def check_tech(name):
    """The advances known in 1337, continued from the pace of the second half of the run; nothing of later ages."""
    facts = [accept.measure(World(f)) for f in saves(name)]
    if len(facts) < 3:
        return [f"{name}: the pace needs at least three saves"], name
    vanilla, reachable = content.load("start_advances")["median"], len(simscript.open_advances("monarchy"))
    middle, last = facts[(len(facts) - 1) // 2], facts[-1]
    pace = (last.tech - middle.tech) / (last.year - middle.year)
    expected = last.tech if last.year >= 1337 else min(reachable, last.tech + pace * (1337 - last.year))
    errors = [f"later ages: {last.late_tech[:5]}"] if last.late_tech else []
    if not 0.9 * vanilla <= expected <= 1.1 * vanilla:
        errors.append(f"{expected:.1f} advances in 1337, a vanilla country starts with {vanilla}")
    when = f", all of them in about {last.year + (reachable - last.tech) / pace:.0f}" if pace > 0 else ""
    return errors, (f"median {middle.tech:g} in {middle.year}, {last.tech:g} in {last.year}, about {expected:.0f} in 1337 "
                    f"(vanilla {vanilla}){when}")


def seconds_per_year(name):
    """From the times at which the saves were written."""
    files = saves(name)
    return (files[-1].stat().st_mtime - files[0].stat().st_mtime) / max(year_of(files[-1]) - year_of(files[0]), 1)


def project(y0, v0, y1, v1, year=1337):
    """Steady growth from (y0, v0) to (y1, v1), continued."""
    return v1 * (v1 / v0) ** ((year - y1) / (y1 - y0)) if v0 > 0 and v1 > 0 else 0.0


# Measures that may be out of the limits early in the history: they are judged by where they are heading.
LATER = {"necromancer republics", "people, millions", "technology, median advances", "empty land, %"}


def check_trend(name):
    """A run of about a century: what must hold already holds, and people and land grow fast enough for 1337."""
    files = saves(name)
    if len(files) < 2:
        return [f"{name}: a trend needs at least two saves"], name
    worlds = [World(files[0]), World(files[(len(files) - 1) // 2]), World(files[-1])]
    first, middle, last = map(accept.measure, worlds)
    land = [sum(map(len, w.owned().values())) for w in worlds]
    errors = [accept.describe(*row) for row in accept.limits(last) if row[0] not in LATER and not accept.within(*row[1:])]
    low = next(row[2] for row in accept.limits(last) if row[0] == "people, millions")
    people = project(middle.year, middle.people, last.year, last.people)
    if people < low:
        errors.append(f"people grow too slowly: {middle.people:.1f} million in {middle.year}, {last.people:.1f} in {last.year}")
    if land[-1] <= land[0]:
        errors.append("countries do not take new land")
    pace = seconds_per_year(name)
    facts = [f"year {last.year}", f"{pace:.1f} s a year, {pace * 1336 / 3600:.1f} h to 1337",
             f"countries {first.countries} to {last.countries}", f"locations {land[0]} to {land[-1]}",
             f"people {first.people:.1f} to {last.people:.1f} million", f"advances {last.tech:g}",
             f"non-monarchies {100 * last.non_monarchies:.0f}%", f"living faiths {len(accept.living_faiths(last))}"]
    return errors, ", ".join(facts)


def check_world(name):
    """SPEC 9.5 for a finished world."""
    f = accept.measure(ends(name)[1])
    errors = [f"the last save is of the year {f.year}"] if f.year < 1337 else []
    return errors + accept.failures(f), "\n   ".join([f"year {f.year}", *(accept.describe(*row) for row in accept.limits(f))])
