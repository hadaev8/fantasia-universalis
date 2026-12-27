"""Peoples inside the races (SPEC 3.2): a race is a culture group of the game, a people is a culture in it.

Cultures cannot be made in a running game, so each race gets a number of slots, fu_orc_1, fu_orc_2 and so on. The first
ones live in year 1, each around a home of its own; the others wait for peoples that are born in the history.
"""
import re
from collections import Counter, defaultdict
from functools import cache

import content
import mapdata
from blocks import block, join


def key(race, number):
    return f"fu_{race}_{number}"


def group(race):
    return f"fu_{race}_group"


def is_of(race):
    """A condition on a culture: root.culture = <this>"""
    return f"{{ has_culture_group = culture_group:{group(race)} }}"


def race_of(culture):
    """The race of a culture of the game, with or without fu_. Saves made before the peoples have the race itself there."""
    return re.sub(r"_\d+$", "", culture.removeprefix("fu_"))


def number_of(culture):
    m = re.search(r"_(\d+)$", culture)
    return int(m[1]) if m else 1


@cache
def slots():
    """{race: number of its cultures}, in proportion to the share of the race."""
    data, races = content.load("peoples"), content.load("races")["races"]
    total = sum(r["share"] for r in races.values())
    parts = {k: max(1, round(data["parts"] * r["share"] / total)) for k, r in races.items()}
    return {k: 1 if k in data["one_people"] else max(data["least_slots"], n * data["slots_of_a_part"]) for k, n in parts.items()}


def heart(places):
    """The place nearest to all the others."""
    land = mapdata.locations()
    return min(sorted(places), key=lambda p: sum(mapdata.distance(land[p], land[q]) for q in places))


def homelands(places):
    """{place: number of its people}, with as few peoples as it takes for nobody to live too far from the heart of their own."""
    land, reach = mapdata.locations(), content.load("peoples")["homeland"]
    for count in range(1, len(places) + 1):
        out, mine = homes(places, count), defaultdict(list)
        for p, n in out.items():
            mine[n].append(p)
        if all(mapdata.distance(land[p], land[middle]) <= reach for v in mine.values() for middle in [heart(v)] for p in v):
            return out
    return {}


def homes(places, count):
    """{place: number of its people from 1 to count}. The homes of the peoples lie as far from each other as they can, and
    every place belongs to the nearest one, so a people is a region and not a scattering."""
    land = mapdata.locations()
    places = sorted(places)
    count = min(count, len(places))
    chosen = places[:1]
    if not chosen:
        return {}
    gap = {p: mapdata.distance(land[p], land[chosen[0]]) for p in places}
    chosen = [max(places, key=lambda p: (gap[p], p))]           # begin at an edge, not at the first letter
    gap = {p: mapdata.distance(land[p], land[chosen[0]]) for p in places}
    while len(chosen) < count:
        chosen.append(max(places, key=lambda p: (gap[p], p)))
        gap = {p: min(gap[p], mapdata.distance(land[p], land[chosen[-1]])) for p in places}
    return {p: 1 + min(range(count), key=lambda i: (mapdata.distance(land[p], land[chosen[i]]), i)) for p in places}


def of_countries(countries):
    """{tag: culture} for the countries of year 1."""
    out, one = {}, content.load("peoples")["one_people"]
    for race in slots():
        mine = {c["location"]: c["tag"] for c in countries if c["race"] == race}
        out |= {mine[place]: key(race, n) for place, n in (homes(mine, 1) if race in one else homelands(mine)).items()}
    return out


def first_homes(countries):
    """{culture: place} of year 1: the place nearest to all the others of its people."""
    of = of_countries(countries)
    places = {}
    for c in countries:
        places.setdefault(of[c["tag"]], []).append(c["location"])
    return {culture: heart(mine) for culture, mine in sorted(places.items())}


def specialties(locations):
    """One raw good per living people, from the places where its members live at export. Prefer places where the
    people is largest: the game applies a culture’s location_modifier only there. A minority still keeps a trade."""
    here, dominant = defaultdict(Counter), defaultdict(Counter)
    steppe = content.load("raw_goods")["province_types"]["steppe"]["where"]
    land = mapdata.locations()
    for place in sorted(locations):
        loc = locations[place]
        good = loc["good"]
        if not good or not loc["pops"]:
            continue
        size = Counter()
        for _, people, race, _, _, n in loc["pops"]:
            size[key(race, n)] += people
        terrain = land[place]
        favoured = (good == "iron" and terrain["topography"] == "mountains" or
                    good == "horses" and all(terrain[k] in values for k, values in steppe.items()))
        largest = max(size.values())
        for culture, count in size.items():
            weight = count * (2 if favoured else 1)
            here[culture][good] += weight
            if count == largest:
                dominant[culture][good] += weight
    out = {}
    for culture, goods in here.items():
        scores = dominant.get(culture, goods)
        best = max(sorted(scores), key=scores.get)
        out[culture] = {f"local_{best}_output_modifier": 0.1}
    return out


def start_effects(countries, slavers=()):
    """The slots of year 1 are in use from the first day. slavers: cultures with the habit of taking slaves."""
    lines = [f"culture:{key(r, n)} = {{ set_variable = {{ name = fu_id value = flag:{r}_{n} }} }}"
             for r, count in slots().items() for n in range(1, count + 1)]
    lines += [f"culture:{culture} = {{ set_variable = {{ name = fu_home value = location:{home} }} }}"
              for culture, home in first_homes(countries).items()]
    lines += [f"culture:{culture} = {{ set_variable = {{ name = fu_slavers value = yes }} }}" for culture in slavers]
    return {"in_game/common/scripted_effects/fu_slots.txt": join([block("fu_prepare_peoples", *lines)])}


def assimilation(excluded):
    """A shared group alone gave no measurable advantage in paired minorities. Keep the engine for slow drift."""
    share = content.load("peoples")["assimilation"]["annual"]
    return block("fu_mix_peoples", block("if", block("limit", excluded),
        block("every_owned_location", "limit = { any_pop = { culture = root.culture } }",
              block("every_pop", block("limit", "pop_size > 0.1", "NOT = { culture = root.culture }",
                    "culture = { has_shared_culture_group = root.culture }"),
                    f"split_pop = {{ fraction = {share} culture = root.culture }}"))))


def defines():
    """How much a shared race speeds assimilation up; in the history and in play."""
    return (f"NCulture = {{\n\tASSIMILATION_SHARED_CULTURE_GROUPS_MODIFIER = "
            f"{content.load('peoples')['assimilation']['shared_race']}\n}}\n")
