"""Holy sites (SPEC 5.8, PLAN 6.5d): what the history left in 1337, the kinds of sites and what stands there.

files(data, world) returns {path in the mod: text}, first_day(data, world) the effects of the first day. The rules are by hand in mod_src/play (fu_sites.txt).
Each place with a site has the variables fu_site_god and fu_site_worth (its importance), and stands in the global list fu_holy_places.
"""
from collections import Counter, defaultdict

import content
import godplay
import mapdata
import religion
from blocks import block, chain, join, loc_file, modifiers

EARLY = 100                               # a town is among the oldest of a faith if it was a capital in its first so many years
LEAST = 10                                # countries that a faith needs for a site of its own


def rules():
    return content.load("holy_places")["sites"]


def sphere(god, known):
    return religion.two_spheres(god["aspects"], known)[0]


def of_history(data, world):
    """[{place, god, worth, why, faith}] for 1337: the oldest town of each larger faith, and the place where each god worked most miracles."""
    land, tree = data["locations"], mapdata.hierarchy()
    faiths = {f["id"]: f for f in world["faiths"]}
    owned = {p for p, v in land.items() if "owner" in v}
    countries = Counter(c["faith"] for c in data["countries"].values())

    def believers(place, faith):
        n = Counter()
        for p in land[place]["pops"]:
            n[p[3]] += p[1]
        return n[faith] / (sum(n.values()) or 1)

    born, capitals = {}, defaultdict(dict)
    for v in data["lives"].values():
        f, date = v["faith"], tuple(v["born"])
        born[f] = min(born.get(f, date), date)
        for since, place in v["capitals"]:
            if place in owned:
                capitals[f][place] = min(capitals[f].get(place, (9999,)), tuple(since))
    out = {}
    source = {"town": rules()["sources"][0]["importance"], "miracles": rules()["sources"][1]["importance"]}
    for f, n in sorted(countries.items()):
        if n < LEAST or f not in faiths:
            continue
        old = {p: d for p, d in capitals[f].items() if d[0] <= born[f][0] + EARLY} or capitals[f]
        still = {p for p in old if believers(p, f) > 0.5} or set(old)
        towns = {p for p in still if land[p]["rank"] != "rural_settlement"} or still
        if towns:
            place = max(towns, key=lambda p: (sum(x[1] for x in land[p]["pops"]), p))
            put(out, place, faiths[f]["head"], source["town"], "town", f)
    most = defaultdict(Counter)
    for e in data["events"]:
        if e[3] == "MIRACLE" and e[6] in owned:
            most[e[5]][e[6]] += 1
    for g, places in sorted(most.items()):
        place = max(places, key=lambda p: (places[p], p))
        put(out, place, g, source["miracles"], "miracles", None)
    # At most one site of a faith in a province: the more important one stays
    provinces, kept = defaultdict(list), []
    for one in sorted(out.values(), key=lambda s: (-s["worth"], s["place"])):
        holy = {f["id"] for f in world["faiths"] if one["god"] in f["gods"]}
        if all(not (holy & h) for h in provinces[tuple(tree[one["place"]])]):
            provinces[tuple(tree[one["place"]])].append(holy)
            kept.append(one)
    return kept


def put(out, place, god, worth, why, faith):
    if place not in out or out[place]["worth"] < worth:
        out[place] = {"place": place, "god": god, "worth": worth, "why": why, "faith": faith}


def holy_to(god, world):
    """All faiths of the pantheons with this god, their schisms and heresies too."""
    return [f"fu_{f['id']}" for f in world["faiths"] if god in f["gods"]]


def key(one):
    return f"fu_site_at_{one['place']}"


def first_day(data, world):
    out = []
    for one in of_history(data, world):
        out.append(f"location:{one['place']} = {{ fu_note_site = {{ god = {godplay.key(one['god'])} worth = {one['worth']} }} }}")
    return out


def files(data, world):
    known, gods = religion.aspects(), {g["id"]: g for g in world["gods"]}
    r, opens = rules(), rules()["opens"]
    head = "# Written by tools/sites.py from the history of the world and data/holy_places.yaml."
    places, numbers = r["types"], content.load("religious_modifiers")["spheres"]
    types = [head] + [block(f"fu_site_{s}", modifiers("location_modifier", {places[s][0]: places[s][1]}) if s in places else "",
                            modifiers("country_modifier", {numbers[s]["number"][0]: round(numbers[s]["number"][1] / 2, 4)})) for s in numbers]
    sites, words, made = [head], {}, of_history(data, world)
    title = {"town": {"en": "Where {} Began", "ru": "Где всё началось: {}"}, "miracles": {"en": "Where It Happened Most Often: {}", "ru": "Где это бывало чаще всего: {}"}}
    for one in made:
        s = sphere(gods[one["god"]], known)
        sites.append(block(key(one), f"location = {one['place']}", f"type = fu_site_{s}", f"importance = {one['worth']}", f"god = fu_{one['god']}",
                           f"religions = {{ {' '.join(holy_to(one['god'], world))} }}"))
        words[key(one)] = {lang: title[one["why"]][lang].format(gods[one["god"]]["name"][lang] if isinstance(gods[one["god"]]["name"], dict) else gods[one["god"]]["name"])
                           for lang in ("en", "ru")}
        words[key(one) + "_desc"] = {"en": "By the history this is the place.", "ru": "По истории это было здесь."}
    kind = lambda s: block("OR", *(f"var:fu_site_god ?= {godplay.key(g)}" for g, x in gods.items() if sphere(x, known) == s))  # noqa: E731
    present = {sphere(x, known) for x in gods.values()}
    triggers = [head, "# this = location with a site"] + [block(f"fu_site_is_{s}", "has_variable = fu_site_god", kind(s)) if s in present else
                                                          block(f"fu_site_is_{s}", "always = no") for s in opens]
    faith_of = [block("AND", f"scope:fu_site_of = {godplay.key(g)}", block("OR", *(f"religion ?= religion:{f}" for f in holy_to(g, world)))) for g in gods]
    triggers += ["# this = country, scope:fu_site_of = a god: is the god in the pantheon of the country?", block("fu_has_this_god", block("OR", *faith_of))]
    rows = []
    for g, god in gods.items():
        s = sphere(god, known)
        rows.append(block("if", f"limit = {{ scope:fu_god = {godplay.key(g)} }}", block(
            "create_holy_site", f"name = fu_site_of_{s}", f"type = fu_site_{s}", "importance = $importance$", "location = $place$",
            f"religions = {{ {' '.join('religion:' + f for f in holy_to(g, world))} }}")))
    effects = [head, "# $place$ becomes a holy site of the god in scope:fu_god, holy to every faith with this god. A place has one site: the more important one stays.",
               block("fu_make_site", "$place$ = { save_scope_as = fu_new_site }", block(
                   "if", "limit = { fu_worth_a_site = { worth = $importance$ } }", "scope:fu_new_site = { fu_take_stones_away = yes }", *chain(rows),
                   "scope:fu_new_site = { fu_note_site = { god = scope:fu_god worth = $importance$ } }"))]
    c = "in_game/common"
    return {f"{c}/holy_site_types/fu_sites.txt": join(types), f"{c}/holy_sites/fu_sites.txt": join(sites), f"{c}/scripted_effects/fu_sites_world.txt": join(effects),
            f"{c}/scripted_triggers/fu_sites_world.txt": join(triggers), **loc_file("fu_sites", words)}


def report(data, world):
    for one in of_history(data, world):
        print(one["place"], one["god"], one["worth"], one["why"], one["faith"] or "")
