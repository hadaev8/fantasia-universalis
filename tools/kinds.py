"""Countries that do not live by land, tribes and slaves in the world of 1337 (PLAN 5.9, SPEC 9.4a, data/kinds.yaml).

place(data) adds them to world.json after the history; export.load does it, so the build and every check see the same world:
  - peasants of empty land, of tribes and hordes and of the poorest countries become tribesmen, small poor countries get tribes;
  - countries whose people or gods take slaves have the first ones;
  - data["slavers"]: the peoples with the habit of taking slaves;
  - data["others"]: {tag: country} of the new countries: societies of pops, trade leagues, banks, orders, homeless hosts.
A camp of a host stands in "land" of its country, not in "owner" of the places. The countries of the history stay in data["countries"]; a horde that lives by its army only gets "kind": "army" there.
"""
import re
from collections import Counter, defaultdict
from functools import cache

import content
import mapdata
import naming
import peoples
import simworld
import spawns
import worldfiles
from blocks import block, loc_file, rgb, shade, static_modifier
from paths import GAME_DIR
from rng import Rng

ICONS = "main_menu/gfx/interface/icons"
AREA, REGION = 3, 2                                 # places of mapdata.hierarchy
HOUSES = ("league", "bank", "order")


def settings():
    return content.load("kinds")


def people(place):
    """{(race, number of the people): thousands}"""
    out = Counter()
    for _, n, race, _, _, slot in place["pops"]:
        out[race, slot] += n
    return out


def size(place):
    return sum(p[1] for p in place["pops"])


def main(counter):
    """The largest key; the first in the alphabet of equal ones."""
    return min(counter, key=lambda k: (-counter[k], str(k)))


def turn(place, kind, share, wanted=lambda p: True, old="peasants"):
    """Part of the peasants (or of another class) of a place becomes another class. Returns how many thousands."""
    made = defaultdict(float)
    for p in place["pops"]:
        if p[0] == old and wanted(p):
            n = p[1] * share
            made[tuple(p[2:])] += n
            p[1] -= n
    for key, n in made.items():
        same = next((p for p in place["pops"] if p[0] == kind and tuple(p[2:]) == key), None)
        if same:
            same[1] += n
        elif n:
            place["pops"].append([kind, n, *key])
    place["pops"] = [p for p in place["pops"] if p[1] > 0]
    return sum(made.values())


def believers(places):
    """{faith: thousands} of some places"""
    out = Counter()
    for v in places:
        for p in v["pops"]:
            out[p[3]] += p[1]
    return out


# --- slaves --------------------------------------------------------------------------------------

def views(seed):
    """{faith: what its gods say of slavery}. The godless have no gods to ask."""
    world = simworld.load(seed)[0]
    gods = {g["id"]: g for g in world["gods"]}
    return {f["id"]: worldfiles.slavery(f, gods) for f in world["faiths"]}


def victories(data):
    """{people, such as orc_2: wars won by its countries}"""
    lives, out = defaultdict(list), Counter()
    for one in (data.get("lives") or {}).values():
        lives[one["tag"]].append((one["born"], one.get("ended", [9999, 1, 1]), one["people"]))
    for e in data["events"]:
        if e[3] == "WAR_END":
            for born, ended, slot in lives[e[4]]:
                if born <= e[:3] <= ended:
                    out[slot] += 1
                    break
    return out


def slavers(data, seen):
    """About one living people in eight: at random, more often a victorious one, never one whose main faith forbids it."""
    s, faiths = settings()["slaves"], defaultdict(Counter)
    for v in data["locations"].values():
        for _, n, race, faith, _, slot in v["pops"]:
            faiths[f"{race}_{slot}"][faith] += n
    won = victories(data)
    weights = {k: 1 + s["won_war"] * won[k] for k in sorted(faiths)
               if sum(faiths[k].values()) >= 1 and not seen.get(main(faiths[k]), {}).get("slavery_blocked")}
    rng, out = Rng(data["seed"], "peoples that take slaves"), []
    count = round(sum(sum(f.values()) >= 1 for f in faiths.values()) * s["slavers"])
    while weights and len(out) < count:
        out.append(rng.weighted(weights))
        del weights[out[-1]]
    return sorted(out)


def first_slaves(data, land, seen):
    """People of another faith, as the game asks; where one may be a slave of his own people, anybody."""
    s = settings()["slaves"]
    for tag, c in data["countries"].items():
        view = seen.get(c["faith"], {})
        if view.get("slavery_blocked"):
            continue
        share = max(s["first"]["slavers"] if f"{c['race']}_{c['people']}" in data["slavers"] else 0,
                    s["first"]["horde"] if c["government"]["type"] == "steppe_horde" else 0, s["first"]["gods"] if view else 0)
        own = view.get("any_pop_can_be_slave")
        wanted = lambda p: own or p[3] != c["faith"]
        there = sum(p[1] for v in land[tag] for p in v["pops"] if p[0] == "peasants" and wanted(p))
        if share and there:
            part = min(s["of_heathens"], share * sum(map(size, land[tag])) / there)
            for v in land[tag]:
                turn(v, "slaves", part, wanted)


# --- tribes --------------------------------------------------------------------------------------

def tribes(data, land):
    """Small poor monarchies become tribes, and part of the peasants tribesmen."""
    s, countries = settings()["tribes"], data["countries"]
    united = {t for u in data["unions"] for t in u["members"]} | {t for a in data["relations"]["subjects"] for t in a[:2]}
    wealth = {t: sum(v["development"] for v in places) / len(places) for t, places in land.items()}
    small = [t for t, c in countries.items() if c["government"]["type"] == "monarchy" and c["rank"] in (None, "rank_county")
             and len(land[t]) <= s["places"] and t not in united and c["faith"] not in content.load("outcasts")["faiths"]
             and all(v["rank"] == "rural_settlement" for v in land[t])]
    small.sort(key=lambda t: (wealth[t], t))
    for t in small[:round(len(countries) * s["countries"])]:
        g = countries[t]["government"]
        g["type"] = "tribe"
        g["heir_selection"] = simworld.WOMEN["steppe_horde"] if g["heir_selection"] == simworld.WOMEN["monarchy"] else simworld.HEIRS["steppe_horde"]
        g["privileges"] = [*(p for p in g["privileges"] if p not in s["lost_privileges"]),
                           *(p for p in s["privileges"] if p not in g["privileges"])]
    settled = sorted((t for t, c in countries.items() if c["government"]["type"] not in ("tribe", "steppe_horde")),
                     key=lambda t: (wealth[t], t))
    poor = set(settled[:round(len(settled) * s["poor"])])
    for t, places in land.items():
        kind = {"tribe": "tribe", "steppe_horde": "horde"}.get(countries[t]["government"]["type"], "poor" if t in poor else None)
        for v in places if kind else []:
            turn(v, "tribesmen", s["tribesmen"][kind])
    for v in data["locations"].values():
        if "owner" not in v:
            turn(v, "tribesmen", s["tribesmen"]["free"])


# --- new countries ---------------------------------------------------------------------------------

def heirs(race, s):
    """The witches let no man rule in these countries either."""
    kind = "steppe_horde" if s["government"] == "tribe" else s["government"]
    if content.load("races")["races"][race].get("rulers") == "women":
        return simworld.WOMEN[kind]
    return s.get("heir_selection") or simworld.HEIRS[kind]


def country(kind, capital, race, slot, faith, s, areas, **more):
    return {"kind": kind, "capital": capital, "race": race, "people": slot, "faith": faith, "government": s["government"],
            "heir_selection": heirs(race, s), "values": s["values"],
            "privileges": s["privileges"], "reform": s.get("reform"), "rank": s.get("rank"), "gold": s.get("gold", 0),
            "areas": sorted(areas), **more}


def societies(data):
    """One for each people that lives side by side on land without an owner."""
    s, tree, land = settings()["societies"], mapdata.hierarchy(), data["locations"]
    groups = defaultdict(list)
    for loc, v in land.items():
        if "owner" not in v and "camp" not in v and v["pops"]:
            groups[main(people(v)), tree[loc][REGION]].append(loc)
    parts = []
    for (who, _), locs in groups.items():
        if len(locs) <= s["largest"]:
            parts.append((who, locs))
            continue
        areas = defaultdict(list)
        for loc in locs:
            areas[tree[loc][AREA]].append(loc)
        parts += [(who, x) for x in areas.values()]
    weight = lambda locs: sum(size(land[x]) for x in locs)
    parts = [(who, x) for who, x in parts if len(x) >= s["least_places"] and weight(x) >= s["least_people"]]
    parts.sort(key=lambda p: (-weight(p[1]), p[1]))
    out = []
    for (race, slot), locs in parts[:s["most"]]:
        faith = main(believers(land[x] for x in locs))
        near = {tree[x][REGION] for x in locs}
        out.append(country("pop", max(locs, key=lambda x: (size(land[x]), x)), race, slot, faith, s,
                           {k[AREA] for k in tree.values() if k[REGION] in near}, places=sorted(locs)))
    return out


def houses_of(kind, data, taken):
    """Leagues around great markets, banks around great towns, orders around the places of a faith."""
    s, tree, land, where = settings()["buildings"][kind], mapdata.hierarchy(), data["locations"], mapdata.locations()
    owned = {k: v for k, v in land.items() if "owner" in v and v["pops"]}
    people_of = {k: size(v) for k, v in owned.items()}
    largest = lambda keys: sorted(keys, key=lambda k: (-people_of[k], k))
    if kind == "league":
        area = Counter()
        for k, n in people_of.items():
            area[tree[k][AREA]] += n
        starts = sorted((k for k in data["markets"] if k in owned), key=lambda k: (-area[tree[k][AREA]], k))
        fit = largest({*starts, *largest(owned)[:400]})
    elif kind == "bank":
        fit = starts = largest(k for k, v in owned.items() if v["rank"] != "rural_settlement")
    else:
        styles = {f["id"]: f["lifestyle"] for f in simworld.load(data["seed"])[0]["faiths"]}
        holy, best = believers(owned.values()), {}
        for k in largest(owned):
            best.setdefault(main(believers([owned[k]])), []).append(k)
        ranked = sorted((f for f in best if f in styles), key=lambda f: (styles[f] not in ("temple", "warriors"), -holy[f], f))
        starts = [best[f][0] for f in ranked]
    out, regions = [], set()
    for start in starts:
        if len(out) == s["count"]:
            break
        if start in taken or tree[start][REGION] in regions:
            continue
        if kind == "order":
            fit = best[main(believers([owned[start]]))]
        # Not two houses in one area, and the nearest of the great places.
        chosen, areas = [start], {tree[start][AREA]}
        for k in sorted(fit, key=lambda k: (mapdata.distance(where[start], where[k]), k)):
            if len(chosen) < s["houses"] and tree[k][AREA] not in areas:
                chosen.append(k)
                areas.add(tree[k][AREA])
        if len(chosen) < 4:
            continue
        taken.add(start)
        regions.add(tree[start][REGION])
        race, slot = main(people(owned[start]))
        faith = main(believers([owned[start]])) if kind == "order" else data["countries"][owned[start]["owner"]]["faith"]
        out.append(country(kind, start, race, slot, faith, s, areas, houses=chosen))
    return out


@cache
def needed(advance):
    """An advance of the game and all that has to be known before it."""
    before = {}
    for f in (GAME_DIR / "in_game/common/advances").glob("*.txt"):
        for key, body in re.findall(r"^(\w+)\s*=\s*\{(.*?)^\}", mapdata.strip_comments(f.read_text(encoding="utf-8-sig")), re.M | re.S):
            before[key] = re.findall(r"^\s*requires\s*=\s*(\w+)", body, re.M)
    out, ask = set(), [advance]
    while ask:
        a = ask.pop()
        if a not in out:
            out.add(a)
            ask += before[a]
    return sorted(out)


def follow(camp, home, race, slot, count):
    """Peasants of the old land who went with their army. They live as tribesmen now."""
    own = [p for v in home for p in v["pops"] if p[0] == "peasants" and p[2] == race and p[5] == slot]
    total = sum(p[1] for p in own)
    share, came = min(0.5, count / total) if total else 0, defaultdict(float)
    for p in own:
        came[p[3], p[4]] += p[1] * share
        p[1] *= 1 - share
    camp["pops"] += [["tribesmen", n, race, faith, literacy, slot] for (faith, literacy), n in came.items() if n]


def hosts(data, taken):
    """The last armies of the largest countries that fell in the last years of the history. They camp on the nearest empty land."""
    s, land, where, tree = settings()["armies"], data["locations"], mapdata.locations(), mapdata.hierarchy()
    last = [int(x) for x in data["save_date"].split(".")][0]
    alive = {f"{r}_{n}" for v in land.values() for r, n in people(v)}
    fallen = [one for one in (data.get("lives") or {}).values() if "ended" in one and one["ended"][0] > last - s["fell_within"]
              and one["most"] >= s["fell_from"] and one["last_people"] in alive and one["last_capital"] in land
              and one["how"] in ("military", "civil_war")]
    fallen.sort(key=lambda one: (-one["most"], one["ended"], one["tag"]))
    free, out, used = [k for k, v in land.items() if "owner" not in v and k in where], [], set()
    for one in fallen:
        old = one["last_capital"]
        if len(out) == s["homeless"] or one["last_people"] in used or old in taken:
            continue
        used.add(one["last_people"])
        taken.add(old)
        if not free:
            break
        race, slot = one["last_people"].rsplit("_", 1)
        camp = min(free, key=lambda k: (mapdata.distance(where[old], where[k]), k))
        places = sorted((k for k in free if tree[k][REGION] == tree[camp][REGION]),
                        key=lambda k: (mapdata.distance(where[camp], where[k]), k))[:s["camp"]]
        free = [k for k in free if k not in places]
        follow(land[camp], [v for k, v in land.items() if tree[k][AREA] == tree[old][AREA] and "owner" in v], race, int(slot), s["followers"])
        lost = [k for k, v in land.items() if tree[k][AREA + 1] == tree[old][AREA + 1] and "owner" in v]
        faith = one["faith"] if one["faith"] in believers(land.values()) else main(believers([land[old]]))
        for k in places:
            land[k]["camp"] = True
        out.append(country("army", camp, race, int(slot), faith,
                           {"government": "steppe_horde", "values": s["values"], "privileges": [], "reform": "fu_homeless_host", "gold": s["gold"]},
                           {tree[camp][AREA], tree[old][AREA]}, old=old, land=places, advances=needed(s["advance"]), lost=lost, most=one["most"], fell=one["ended"][0] + data["years"]))
    return out


def faith_of(data, slot):
    """The main faith of a living people such as orc_2, None if nobody is left."""
    out = Counter()
    for v in data["locations"].values():
        for _, n, race, faith, _, number in v["pops"]:
            if f"{race}_{number}" == slot:
                out[faith] += n
    return main(out) if out else None


def largest(places):
    """(race, number of the people, faith) of the largest group in some places"""
    count = Counter()
    for v in places:
        for p in v["pops"]:
            count[p[2], p[5], p[3]] += p[1]
    return max(sorted(count), key=count.get, default=None)


def from_history(data):
    """The houses and armies of a save (export.Extract.others). The societies are made anew from the people on empty land: a history
    can have a thousand and more, half of them with a few hundred people, because each cataclysm leaves some in every area."""
    s, tree, land, out = settings(), mapdata.hierarchy(), data["locations"], []
    alive = {(p[2], p[5]) for v in land.values() for p in v["pops"]}
    for o in data["others"]:
        if o["kind"] == "pop":
            continue
        who = o["race"], o["people"], o["faith"]
        if who[:2] not in alive:                        # its people was taken into another one, which it now belongs to
            who = largest(land[k] for k in o["houses"]) or who
        out.append(country(o["kind"], o["capital"], *who, s["buildings"][o["kind"]], {tree[x][AREA] for x in o["houses"]}, houses=o["houses"]))
    return out + societies(data)


def place(data):
    """The world of 1337 with everything of data/kinds.yaml. Changes data."""
    s, land, seen = settings(), defaultdict(list), views(data["seed"])
    for v in data["locations"].values():
        if "owner" in v:
            land[v["owner"]].append(v)
    if known := isinstance(data.get("others"), list):               # the history had them itself
        data["slavers"] = [k for k in data["slavers"] if (f := faith_of(data, k)) and not seen.get(f, {}).get("slavery_blocked")]
        for v in data["locations"].values():
            if "owner" not in v:
                turn(v, "tribesmen", 1)
            elif v["status"] == "core" and data["countries"][v["owner"]]["government"]["type"] not in ("tribe", "steppe_horde"):
                turn(v, "peasants", s["tribes"]["settled"], old="tribesmen")
    else:
        tribes(data, land)
        data["slavers"] = slavers(data, seen)
        first_slaves(data, land, seen)
    hordes = [t for t, c in data["countries"].items() if c["government"]["type"] == "steppe_horde" and len(land[t]) >= s["armies"]["least_places"]]
    hordes = [t for t, c in data["countries"].items() if c.get("kind") == "army"] if known else sorted(
        hordes, key=lambda t: (-len(land[t]), t))[:s["armies"]["hordes"]]
    for t in hordes:
        c = data["countries"][t]
        c["kind"], c["advances"] = "army", sorted({*c["advances"], *needed(s["armies"]["advance"])})
    taken = set()
    if known:
        others = from_history(data)
    else:
        last = hosts(data, taken)                   # before the societies, which get the rest of the empty land
        others = societies(data)
        for kind in HOUSES:
            others += houses_of(kind, data, taken)
        others += last
    for v in data["locations"].values():
        v.pop("camp", None)
    for o in others:                                # somebody has to work in the houses
        for k in o.get("houses", []):
            v, rule = data["locations"][k], s["buildings"][o["kind"]]
            have = sum(p[1] for p in v["pops"] if p[0] == "peasants")
            turn(v, rule["worker"], min(0.2, 0.2 / have) if have else 0)
    free = [t for t in reversed(spawns.free_tags()) if t not in data["countries"]]
    data["others"] = dict(zip(free, others))
    return data


# --- names ---------------------------------------------------------------------------------------

def names(data, named, places):
    """{tag: a name as those of tools/naming.py}. named: worldnames.make, places: {location: {en, ru}}"""
    s, out, turn_of = settings(), {}, Counter()
    words, firsts = s["societies"]["words"], s["societies"]["firsts"]
    for tag, o in data["others"].items():
        slot = f"{o['race']}_{o['people']}"
        if o["kind"] == "pop":
            n, own = turn_of[slot], named["peoples"][slot]
            turn_of[slot] += 1
            word, first = words[n % len(words)], firsts[n // len(words) % len(firsts)]
            ru = naming.two(naming.adjective_cases(naming.capital(own["stem"]) + "ие"), word["ru"])
            if first:
                ru = naming.two(naming.adjective_cases(first["ru"]), ru)
            out[tag] = {"en": f"{first['en'] + ' ' if first else ''}{word['en']} of the {own['en']}", "ru": ru, "gender": "pl",
                        "adjective": own["adjective"], "stem": own["stem"], "reason": s["societies"]["desc"]}
            continue
        rule = s["armies"] if o["kind"] == "army" else s["buildings"][o["kind"]]
        town = places[o.get("old", o["capital"])]
        reason = {lang: rule["desc"][lang].format(n=o.get("most") or len(o["houses"]), year=o.get("fell")) for lang in content.LANGUAGES}
        out[tag] = {"en": f"{rule['name']['en']} of {town['en']}", "ru": [f"{x} {town['ru']}" for x in rule["name"]["ru"]],
                    "gender": rule["name"]["gender"], "adjective": town["en"], "stem": naming.town_stem(town["ru"]) or town["ru"].lower() + "ск",
                    "reason": reason}
    return out


# --- files of the setup -----------------------------------------------------------------------------

def setup(data):
    """Blocks of 10_countries.txt."""
    out = []
    for tag, o in data["others"].items():
        kind = {"pop": "pop", "army": "army"}.get(o["kind"], "building")
        laws = simworld.LAWS.get(o["government"], simworld.LAWS["monarchy"])
        out.append(block(
            tag, f"type = {kind}", f"add_pops_from_locations = {{ {' '.join(o['places'])} }}" if kind == "pop" else "",
            f"own_control_core = {{ {' '.join(o['land'])} }}" if o.get("land") else "",
            f"our_cores_conquered_by_others = {{ {' '.join(o['lost'])} }}" if o.get("lost") else "",
            f"capital = {o['capital']}", f"country_rank = {o['rank']}" if o["rank"] else "", "starting_technology_level = 0",
            f"researched_advances = {{ {' '.join(f'{a} = yes' for a in o['advances'])} }}" if o.get("advances") else "",
            block("government", f"type = {o['government']}", f"heir_selection = {o['heir_selection']}", "ruler = random",
                  f"laws = {{ {' '.join(f'{k} = {v}' for k, v in laws.items())} }}",
                  f"reforms = {{ {o['reform']} }}" if o["reform"] else "",
                  f"privilege = {{ {' '.join(o['privileges'])} }}" if o["privileges"] else "", *(f"{k} = {v}" for k, v in o["values"].items()),
                  "parliament = { parliament_type = assembly }"),
            f"currency_data = {{ gold = {o['gold']} }}" if o["gold"] else "",
            f"discovered_areas = {{ {' '.join(o['areas'])} }}"))
    return out


def buildings(data):
    """[building, tag, location, level] as in world.json"""
    s = settings()["buildings"]
    return [[s[o["kind"]]["building"], tag, k, 1] for tag, o in data["others"].items() for k in o.get("houses", [])]


def armies(data):
    s, land = settings()["armies"], Counter(v["owner"] for v in data["locations"].values() if "owner" in v)
    every = [(tag, c["capital"], {"a_horsemen": max(2, min(s["most_units"], land[tag] // s["places_of_unit"]))})
             for tag, c in data["countries"].items() if c.get("kind") == "army"]
    every += [(tag, o["capital"], s["units"]) for tag, o in data["others"].items() if o["kind"] == "army"]
    return block("unit_manager", *(block(
        "army", f"country = {tag}", f"location = {place}", block("sub_units", *(
            f"{kind} = {{ strength = 1 }}" for kind, n in units.items() for _ in range(n))), "morale = 1") for tag, place, units in every)) + "\n"


def definitions(data):
    """Blocks of in_game/setup/countries."""
    n = max(1, len(data["others"]))
    return [block(tag, f"color = {rgb(shade(i, n, 3))}", f"color2 = {rgb(shade(i + 7, n, 5))}",
                  f"culture_definition = {peoples.key(o['race'], o['people'])}", f"religion_definition = fu_{o['faith']}")
            for i, (tag, o) in enumerate(data["others"].items())]


# --- the history ---------------------------------------------------------------------------------------

def of_year_1(countries, seed):
    """Peoples of year 1 with the habit of taking slaves. Nobody has won a war yet, so the way of life stands for it."""
    s, world, seen = settings(), simworld.load(seed)[0], views(seed)
    styles, of, faiths = simworld.style_of(world), peoples.of_countries(countries), defaultdict(Counter)
    for c in countries:
        faiths[of[c["tag"]]][c["faith"]] += 1
    weights = {k: s["history"]["warlike"].get(styles[main(f)], 1) for k, f in sorted(faiths.items())
               if not seen.get(main(f), {}).get("slavery_blocked")}
    rng, out = Rng(seed, "peoples that take slaves in year 1"), []
    while weights and len(out) < round(len(faiths) * s["slaves"]["slavers"]):
        out.append(rng.weighted(weights))
        del weights[out[-1]]
    return sorted(out)


def wild(countries, seed):
    """{place: thousands} on empty land in year 1: groups of neighbouring places."""
    s, land, homes = settings()["history"]["wild"], mapdata.locations(), {c["location"] for c in countries}
    rng, out, places = Rng(seed, "wild people"), {}, sorted(k for k, p in land.items() if p["size"])
    for _ in range(s["groups"]):
        group = [rng.pick(places)]
        for k in group:                             # grows while it is read
            group += [n for n in sorted(land[k]["neighbours"]) if n not in group and n in land and land[n]["size"]]
            if len(group) >= s["places"]:
                break
        for k in group[:s["places"]]:
            if k not in homes and k not in out:
                out[k] = round(s["people"][0] + (s["people"][1] - s["people"][0]) * rng.integer(0, 100) / 100, 3)
    return out


def numbers(quick=False):
    s = settings()["history"]
    rates = s["rates"] | (s["quick"] if quick else {})
    return {"in_game/common/script_values/fu_kinds.txt": "\n".join(f"fu_{k} = {v:g}" for k, v in rates.items()) + "\n"}


def of_history():
    """Files of the history only: its numbers, and the habit of taking slaves as a modifier of a country."""
    return {**numbers(), "main_menu/common/static_modifiers/fu_kinds.txt": static_modifier("fu_slavers", "country", settings()["slaves"]["habit"])}


def common_files():
    """Texts and borrowed pictures of our reforms and buildings, and the numbers that play shares with the history."""
    s = settings()
    pictures = {f"{ICONS}/{folder}/{ours}.dds": (GAME_DIR / f"{ICONS}/{folder}/{theirs}.dds").read_bytes()
                for folder, pairs in s["pictures"].items() for ours, theirs in pairs.items()}
    return {**loc_file("fu_kinds", s["texts"]), **pictures,
            "in_game/common/script_values/fu_houses.txt": "\n".join(f"fu_{k} = {v:g}" for k, v in s["history"]["shared"].items()) + "\n"}
