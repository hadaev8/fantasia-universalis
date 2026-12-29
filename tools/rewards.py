"""Check the features of races, the gifts of peoples and the bonuses from history, count them on a world, and make a page to read, .run/rewards.md.

    python tools/rewards.py [--seed 1] [--no-world]

Reads race_features.yaml, people_gifts.yaml, past_gifts.yaml and kinds_of_rewards.yaml in data/. The counts need worlds/<seed>/export/world.json and the map
of the game; --no-world leaves them out. With .run/docs it also looks up the modifiers and commands.
"""
import argparse
import json
import random
import re
from collections import Counter, defaultdict

from paths import ROOT, RUN_DIR
from religion import load, names, opens_problems, vague

START = 1337  # first year of play
MOST_OF_A_KIND = 0.25  # of a table may have the same main kind
FIELDS = {"topography", "vegetation", "climate", "coast"}  # of the map, in `where`
LIVES = {"farmers", "horde", "artisans", "traders", "warriors", "temple"}
OTHER_FIELDS = {"life", "least", "ruled_by_few", "landless"}
UNIT = {"morale_damage_done", "morale_damage_taken", "strength_damage_done", "strength_damage_taken", "secure_flanks_defense", "flanking_ability", "combat_power",
        "movement_speed"}  # lines of a unit in its own file, not modifiers
COUNTRY = {"famines", "bad_harvests", "civil_wars", "epidemics", "magic_storms", "long_winters", "battles_won", "conquests", "craft_bad", "converted", "miracles",
           "insights", "lost_for_each_held", "lost_lately", "freed", "capital_came_back", "heir_of_the_dead", "subject_years", "capital_taken", "nothing"}
EVERYDAY = {"livestock", "lumber", "fish", "wheat", "wild_game", "rice"}  # such a people has twice the chance of a gift
PLACE = {"town_taken", "dead_here", "floods_here"}


# ---------------------------------------------------------------- checks

def entry_problems(key, x, kinds, modifiers=None, effects=None):
    """What holds for one line of each of the three tables."""
    out = [f"{key}: no name in {tongue}" for tongue in ("en", "ru") if not x.get("name", {}).get(tongue)]
    kind = x.get("kind") or x["kinds"][0]
    out += [f"{key}: unknown kind of reward {k}" for k in x.get("kinds", []) if k not in kinds and k != kind]
    if x.get("exists"):
        out += vague(key, x, ["does", "ai"])
    else:
        out += opens_problems(key, {"kind": kind, "does": x["does"], "ai": x["ai"]}, kinds)
    out += vague(key, x, ["brake"])
    if modifiers:
        out += [f"{key}: no modifier {m}" for m in re.findall(r"(?<!data/)\b[a-z]+(?:_[a-z]+)+\b", x["does"] + " " + x.get("brake", "")) if m not in modifiers | UNIT]
    if effects:
        out += [f"{key}: no command {c}" for c in x.get("commands", []) if c not in effects]
    return out


def mix_problems(title, table):
    count = Counter(x.get("kind") or x["kinds"][0] for x in table.values())
    return [f"{title}: {n} of {len(table)} are of the kind {k}" for k, n in count.items() if n > max(2, MOST_OF_A_KIND * len(table))]


def twice_named(tables):
    count = Counter(x["name"][tongue] for t in tables for x in t.values() for tongue in ("en", "ru") if "name" in x and tongue in x["name"])
    return [f"the name {n} stands twice" for n, c in count.items() if c > 1]


def race_problems(data, races, kinds, modifiers=None, effects=None):
    table = data["races"]
    out = [f"{r}: no feature" for r in races if r not in table] + [f"{r}: no such race" for r in table if r not in races]
    for key, x in table.items():
        out += entry_problems(key, x, kinds, modifiers, effects)
        if "brake" not in x:
            out.append(f"{key}: nothing keeps it from filling the world")
        if "casus_belli" in x["kinds"] and key != "dwarf":
            out.append(f"{key}: only the dwarves get a reason for war")
    return out + mix_problems("races", table)


def people_problems(data, kinds, modifiers=None):
    out = []
    for key, x in data["gifts"].items():
        out += entry_problems(key, x, kinds, modifiers)
        where = x["where"]
        out += [f"{key}: unknown condition {f}" for f in where if f not in FIELDS | OTHER_FIELDS]
        if "life" in where and where["life"] not in LIVES:
            out.append(f"{key}: unknown way of life {where['life']}")
        if (FIELDS | {"life"}) & set(where) and not 0 < where.get("least", 0) <= 1:
            out.append(f"{key}: `least` is missing")
    return out + mix_problems("peoples", data["gifts"])


def past_problems(data, kinds, modifiers=None):
    out = []
    for part, measures in (("countries", COUNTRY), ("places", PLACE)):
        for key, x in data[part].items():
            out += entry_problems(key, x, kinds, modifiers)
            measure, least, *line = x["test"]
            if measure not in measures:
                out.append(f"{key}: unknown measure {measure}")
            if least < 1 or line not in ([], ["line"]):
                out.append(f"{key}: the test is wrong")
            if not x.get("told") or set(re.findall(r"{(\w+)}", x["told"])) - {"n", "year"}:
                out.append(f"{key}: `told` has to say why, with {{n}} and {{year}} only")
    if "nothing" not in {x["test"][0] for x in data["countries"].values()}:
        out.append("past: nothing for those who fit nothing")
    return out + mix_problems("past", data["countries"])


# ---------------------------------------------------------------- history of a world

EVENTS = {("STRUCK", "famine"): "famines", ("STRUCK", "plague"): "epidemics", ("STRUCK", "pandemic"): "epidemics", ("WEATHER", "harvest_bad"): "bad_harvests",
          ("WEATHER", "magic_storm"): "magic_storms", ("WEATHER", "long_winter"): "long_winters", ("FORTUNE", "craft_bad"): "craft_bad",
          ("UPHEAVAL", "insight"): "insights"}
KINDS = {"CIVIL_WAR": "civil_wars", "BATTLE": "battles_won", "TAKEN": "conquests", "CONVERT": "converted", "MIRACLE": "miracles"}
OVERLORDS = {"vassal", "fiefdom", "tributary"}


def history(world):
    """({life: [(year, measure, place)]}, {place: [(year, measure, number)]}) A country is known by its number, because a tag is given again."""
    holder, dated, land = {}, defaultdict(list), defaultdict(list)
    for year, _, _, kind, who, whom, where, details in world["events"]:
        words = details.split()
        if kind == "SPAWN" and len(words) == 4:
            holder[who] = int(words[1])
        measure = EVENTS.get((kind, words[0] if words else "")) or KINDS.get(kind)
        if kind == "SUBJECT" and words[0] in OVERLORDS:
            measure = "freed"
        if measure and who in holder:
            dated[holder[who]].append((year, measure, where))
        if kind == "TAKEN":
            if whom in holder:
                dated[holder[whom]].append((year, "lost", where))
            land[where].append((year, "town_taken", 1))
        elif kind == "BATTLE" and where:
            land[where].append((year, "dead_here", sum(float(n) for n in words[1:3])))
        elif kind == "WEATHER" and words[0] == "flood":
            land[where].append((year, "floods_here", 1))
        if kind == "END":
            holder.pop(who, None)
    return dated, land


def line_of(life, lives):
    """[(life, the year up to which it counts)], from the country itself back through the ones it came from."""
    out, until, seen = [], START, set()
    while life and life in lives and life not in seen:
        seen.add(life)
        out.append((life, until))
        until = lives[life]["born"][0]
        life = int(lives[life].get("parent") or 0)
    return out


def measures_of(tag, world, dated, lives, owned, subjects, land=None):
    """{measure: (number, last year)} of one living country; with `line`, {(measure, "line"): …}."""
    life, out = world["countries"][tag]["life"], {}
    line, mine = line_of(life, lives), set(owned[tag])
    for ending, events in (((), dated[life]), (("line",), [e for n, until in line for e in dated[n] if e[0] <= until])):
        count, last = Counter(m for _, m, _ in events), {}
        for year, measure, _ in events:
            last[measure] = max(year, last.get(measure, 0))
        out |= {(m, *ending): (n, last[m]) for m, n in count.items() if m not in ("lost", "freed")}
        lost = {place: year for year, m, place in sorted(events) if m == "lost" and place not in mine}
        if lost:
            out[("lost_for_each_held", *ending)] = (len(lost) // max(1, len(mine)), max(lost.values()))
            late = Counter(world["locations"][p].get("owner") for p, year in lost.items() if year >= START - 100)
            late.pop(None, None)
            if late:
                out[("lost_lately", *ending)] = (max(late.values()), max(lost.values()))
        if count["freed"] and tag not in subjects:
            out[("freed", *ending)] = (count["freed"], last["freed"])
    seats = [place for _, place in lives[life]["capitals"]]
    if len(seats) > 1 and seats[-1] in seats[:-1]:
        out[("capital_came_back",)] = (len(seats) - 1, lives[life]["capitals"][-1][0][0])
    if tag in subjects:
        out[("subject_years",)] = (START - subjects[tag], subjects[tag])
    if taken := [year for year, m, _ in (land or {}).get(world["countries"][tag]["capital"], []) if m == "town_taken"]:
        out[("capital_taken",)] = (len(taken), max(taken))
    if len(line) > 1 and (parent := lives[line[1][0]]).get("ended"):
        out[("heir_of_the_dead",)] = (parent["most"], parent["ended"][0])
    return out


def past_draw(data, world):
    """({tag: [gift]}, {place: gift}, {gift: how many fit}) The two rarest for a country, the rarest for a place."""
    dated, land = history(world)
    lives, owned = {int(n): v for n, v in world["lives"].items()}, defaultdict(list)
    for place, v in world["locations"].items():
        if v.get("owner"):
            owned[v["owner"]].append(place)
    subjects, fit = {pair[1]: int(pair[3].split(".")[0]) for pair in world["relations"]["subjects"]}, defaultdict(list)
    for tag in world["countries"]:
        found = measures_of(tag, world, dated, lives, owned, subjects, land)
        for key, x in data["countries"].items():
            measure, least, *line = x["test"]
            if found.get((measure, *line), (0, 0))[0] >= least:
                fit[key].append(tag)
    some = {tag for tags in fit.values() for tag in tags}
    empty = next(k for k, x in data["countries"].items() if x["test"][0] == "nothing")
    fit[empty] = [tag for tag in world["countries"] if tag not in some]
    here = defaultdict(list)
    for place, events in land.items():
        total = Counter()
        for _, measure, n in events:
            total[measure] += n
        for key, x in data["places"].items():
            measure, least = x["test"][:2]
            towns = measure != "town_taken" or world["locations"].get(place, {}).get("rank") in ("town", "city")
            if place in world["locations"] and total[measure] >= least and towns:
                here[key].append(place)
    count = {k: len(fit[k]) for k in data["countries"]} | {k: len(here[k]) for k in data["places"]}
    of_country = defaultdict(list)
    for key in sorted(data["countries"], key=count.get):
        for tag in fit[key]:
            if len(of_country[tag]) < 2:
                of_country[tag].append(key)
    of_place = {}
    for key in sorted(data["places"], key=count.get):
        for place in here[key]:
            of_place.setdefault(place, key)
    return of_country, of_place, count


# ---------------------------------------------------------------- peoples of a world

def people_facts(world, land, life_of):
    """{people: {places, people, by_life, …}} of all living peoples; places are those where it is the largest."""
    out, main, small = {}, set(), set()
    at_home = defaultdict(Counter)
    for place, v in world["locations"].items():
        size = Counter()
        for _, n, race, faith, _, number in v["pops"]:
            people = f"{race}_{number}"
            size[people] += n
            fact = out.setdefault(people, {"places": [], "all": set(), "n": 0, "life": Counter()})
            fact["n"] += n
            fact["all"].add(land[place]["province"])
            fact["life"][life_of.get(faith)] += n
        for people, n in size.items():
            at_home[v.get("owner")][people] += n
        if size:
            out[max(sorted(size), key=size.get)]["places"].append(place)
    for tag, c in world["countries"].items():
        people = f"{c['race']}_{c['people']}"
        main.add(people)
        if at_home[tag][people] < 0.2 * sum(at_home[tag].values()):
            small.add(people)
    ended = defaultdict(int)
    for v in world["lives"].values():
        if v.get("ended"):
            ended[v["last_people"]] = max(ended[v["last_people"]], v["ended"][0])
    for people, fact in out.items():
        fact |= {"country": people in main, "few": people in small, "ended": ended[people]}
    return out


def fits_people(where, fact, land):
    if "landless" in where:
        return not fact["country"] and fact["ended"] >= START - where["landless"]
    if where.get("ruled_by_few"):
        return fact["few"]
    if "life" in where and fact["life"][where["life"]] < 0.5 * fact["n"]:
        return False
    fields = FIELDS & set(where)
    if not fields:
        return True
    good = sum(all(land[p][f] in where[f] if isinstance(where[f], list) else bool(land[p][f]) == where[f] for f in fields) for p in fact["places"])
    return bool(fact["places"]) and good >= where["least"] * len(fact["places"])


def people_draw(data, facts, land, seed, goods=None):
    """goods: {people: the good it makes most}. ({people: gift}, {gift: how many fit}) A third of the peoples; no two of one province have the same gift."""
    rng, gifts = random.Random(seed), data["gifts"]
    fit = {people: [k for k, x in gifts.items() if fits_people(x["where"], fact, land)] for people, fact in sorted(facts.items())}
    count = Counter(k for ks in fit.values() for k in ks)
    in_province, chosen = defaultdict(set), {}
    chance = {people: rng.random() ** (0.5 if (goods or {}).get(people) in EVERYDAY else 1) for people in fit if fit[people]}
    order = sorted(chance, key=chance.get, reverse=True)
    for people in order:
        if len(chosen) >= data["share"] * len(facts):
            break
        free = [k for k in fit[people] if not any(k in in_province[p] for p in facts[people]["all"])]
        if free:
            chosen[people] = rng.choices(free, [count[k] ** -data["temperature"] for k in free])[0]
            for p in facts[people]["all"]:
                in_province[p].add(chosen[people])
    return chosen, {k: count[k] for k in gifts}


# ---------------------------------------------------------------- page

def cell(x, kinds):
    of = " + ".join(kinds[k]["title"] for k in ([x["kind"]] if "kind" in x else x["kinds"]))
    return f"**{x['name']['en']}**<br>{x['name']['ru']}<br>{of}" + ("<br>*built already in part*" if x.get("exists") else "")


def page(races, peoples, past, kinds, counts):
    out = ["# Races, peoples and history: what they open", "", "Made by `tools/rewards.py` from the files in `data/`; changes belong there. A proposal, nothing is in the game yet.", ""]
    used = [Counter(x.get("kind") or x["kinds"][0] for x in t.values()) for t in (races["races"], peoples["gifts"], past["countries"] | past["places"])]
    out += ["## What kinds of things", "", "| Kind | Races | Peoples | History | The computer |", "|---|---|---|---|---|"]
    says = {"takes": "takes it by itself", "war": "only in war", "script": "the script hands it out", "event": "a script or an event does it"}
    out += [f"| {k['title']} | {used[0][n] or '—'} | {used[1][n] or '—'} | {used[2][n] or '—'} | {says[k['computer']]} |" for n, k in kinds.items() if any(u[n] for u in used)]
    out += ["", "## Races: one thing that no other race does", "", *(f"- {r}." for r in races["rules"].values()), "",
            "| Race | What | Exactly | What limits it | Computer |", "|---|---|---|---|---|"]
    out += [f"| {r} | {cell(x, kinds)} | {x['does']}. | {x['brake']}. | {x['ai']}. |" for r, x in races["races"].items()]

    def rows(table):
        for key, x in table.items():
            n = counts.get(key)
            limit = f" *Limit: {x['brake']}.*" if "brake" in x else ""
            yield x, limit, "—" if n is None else f"{n[0]} fit, {n[1]} get it"
    out += ["", "## Peoples: a gift beside the +10% of a good", "", *(f"- {r}." for r in peoples["rules"].values()), "",
            "| Gift | For whom | Exactly | Computer | World 1 |", "|---|---|---|---|---|"]
    out += [f"| {cell(x, kinds)} | {who(x['where'])} | {x['does']}.{limit} | {x['ai']}. | {n} |" for x, limit, n in rows(peoples["gifts"])]
    for part, title in (("countries", "History of a country"), ("places", "History of a place")):
        out += ["", f"## {title}", "", *([f"- {r}." for r in past["rules"].values()] if part == "countries" else []), "",
                "| Gift | Test | Exactly | Computer | World 1 |", "|---|---|---|---|---|"]
        out += [f"| {cell(x, kinds)} | {x['test'][0].replace('_', ' ')}, at least {x['test'][1]:,}{', with the line' if len(x['test']) > 2 else ''}<br>“{x['told']}” |"
                f" {x['does']}.{limit} | {x['ai']}. | {n} |" for x, limit, n in rows(past[part])]
    return out


def who(where):
    if "landless" in where:
        return f"lost its last country within {where['landless']} years"
    if where.get("ruled_by_few"):
        return "rules a country in which it is under 20%"
    parts = ["coast" if f == "coast" else " or ".join(where[f]) for f in ("coast", "topography", "vegetation", "climate") if f in where]
    land = f"{where['least']:.0%} of its places: {', '.join(parts)}" if parts else ""
    return "; ".join(x for x in (land, f"way of life: {where['life']}" if "life" in where else "") if x)


def drawn(seed, peoples, past):
    """All that the export would hand out in one world: people and past of each country, and what the draws need."""
    import mapdata
    import simworld
    from peoples import specialties
    world = json.loads((ROOT / f"worlds/{seed}/export/world.json").read_text(encoding="utf-8"))
    made, _ = simworld.load(seed)
    lives = {f["id"]: f["lifestyle"] for f in made["faiths"]}
    faiths = {pop[3] for v in world["locations"].values() for pop in v["pops"]}
    life_of = {f: lives.get(f) or lives.get(re.sub(r"_[a-z]+$", "", f)) for f in faiths}
    land = mapdata.locations()
    facts = people_facts(world, land, life_of)
    goods = {people.removeprefix("fu_"): re.fullmatch(r"local_(\w+)_output_modifier", next(iter(m)))[1] for people, m in specialties(world["locations"]).items()}
    if not set(facts) <= set(goods):
        raise SystemExit(f"no good for {sorted(set(facts) - set(goods))[:5]}")
    chosen, fit = people_draw(peoples, facts, land, seed, goods)
    of_country, of_place, past_fit = past_draw(past, world)
    return {"world": world, "made": made, "land": land, "facts": facts, "goods": goods, "life_of": life_of, "chosen": chosen, "fit": fit | past_fit,
            "of_country": of_country, "of_place": of_place}


def counted(seed, peoples, past):
    """{gift: (fit, get)} on one world, and lines that say how it spreads."""
    d = drawn(seed, peoples, past)
    world, land, facts, chosen, of_country, of_place = (d[k] for k in ("world", "land", "facts", "chosen", "of_country", "of_place"))
    got = Counter(chosen.values()) + Counter(k for ks in of_country.values() for k in ks) + Counter(of_place.values())
    n = len(world["countries"])
    owned = Counter(v["owner"] for v in world["locations"].values() if v.get("owner"))
    lines = [f"{len(chosen)} of {len(facts)} peoples have a gift; {sum(not any(fits_people(x['where'], f, land) for x in peoples['gifts'].values()) for f in facts.values())} fit none",
             f"countries with 0/1/2 gifts of history: {'/'.join(str(sum(len(of_country.get(t, [])) == i for t in world['countries'])) for i in range(3))} of {n}",
             f"places with a gift: {len(of_place)}; places with an owner: {sum(owned.values())}"]
    return {k: (v, got[k]) for k, v in d["fit"].items()}, lines


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--no-world", action="store_true")
    args = p.parse_args()
    races, peoples, past, kinds = load("race_features"), load("people_gifts"), load("past_gifts"), load("kinds_of_rewards")
    modifiers, effects = names("modifiers", "Tag: "), names("effects", "## ")
    wrong = (race_problems(races, load("races")["races"], kinds, modifiers, effects) + people_problems(peoples, kinds, modifiers)
             + past_problems(past, kinds, modifiers) + twice_named([races["races"], peoples["gifts"], past["countries"], past["places"]]))
    print("\n".join(wrong) or "the files are in order")
    counts, lines = ({}, []) if args.no_world else counted(args.seed, peoples, past)
    print(*lines, *(f"  {k:24}{fit:6} fit {got:6} get it" for k, (fit, got) in counts.items()), sep="\n")
    out = RUN_DIR / "rewards.md"
    out.write_text("\n".join(page(races, peoples, past, kinds, counts)) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
