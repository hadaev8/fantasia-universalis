"""The world of year 1 as files of the "sim" build: countries, population, bookmark (SPEC 9, step 2).

generate(seed) reads worlds/<seed>/world.yaml and countries.yaml and returns {path in the mod: text}.
"""
import re
from functools import cache

import content
import goods
import mapdata
import peoples
import raw_goods
import simscript
import worldfiles
import years
from rng import Rng
from blocks import block, join, loc_file, rgb, shade
from paths import GAME_DIR, ROOT

SETUP = "main_menu/setup/fu_sim"
MARKETS = 70                                    # the vanilla world of 1337 has 80
PEOPLE = {"nobles": 0.015, "clergy": 0.015, "burghers": 0.03, "soldiers": 0.015, "laborers": 0.04}   # per peasant
CROWD = 2                                       # times the "people" of its race that a country starts with: there are half as many as at first
# What harsh land can feed. With the full number a place in subpolar land lost half of its people in 25 years.
HARSH = {"arctic": 0.45, "subpolar": 0.5, "arid": 0.75, "cold_arid": 0.75}
FEWEST = 5                                      # thousands of peasants, whatever the land
BLOOD_TAX = 0.85                                # part of a vampire country's peasants who are of other races

VALUES = {"centralization_vs_decentralization": 40, "traditionalist_vs_innovative": -50, "spiritualist_vs_humanist": -40,
          "aristocracy_vs_plutocracy": -60, "serfdom_vs_free_subjects": 0, "mercantilism_vs_free_trade": 0,
          "belligerent_vs_conciliatory": 0, "quality_vs_quantity": 0, "offensive_vs_defensive": 0, "land_vs_naval": 0,
          "capital_economy_vs_traditional_economy": 80, "individualism_vs_communalism": 40, "outward_vs_inward": 0}
HEIRS = {"monarchy": "cognatic_primogeniture", "republic": "oligarchic_elective", "theocracy": "theocratic_elective",
         "steppe_horde": "tribal_oldest_male", "tribe": "tribal_oldest_male"}
WOMEN = {"monarchy": "fu_queens", "republic": "fu_council_of_women", "theocracy": "fu_priestesses", "steppe_horde": "fu_clan_mothers",
         "tribe": "fu_clan_mothers"}

LAWS = {"monarchy": {"marriage_law": "monogamous_marriage", "heir_religion_law": "heir_same_religion"},
        "theocracy": {"marriage_law": "celibacy", "heir_religion_law": "heir_special_succession"}}

RULES_FILE = "main_menu/common/game_rules/00_game_rules.txt"
RULES = {                                       # several vanilla defaults follow the history of Europe
    "ai_colonisation_rule": "all_countries_colonize",
    "ai_exploration_rule": "all_countries_explore",
    "ai_religious_conversion_rule": "free_conversion",
    "historical_ai": "weighted_ai_choices",
    "ai_personalities": "ai_personalities_random_per_ruler",
    "black_death_date_rule": "black_death_date_off",    # M3 has plagues of its own
    "institution_spawn_rule": "institution_spawn_random_city",
    "ahistorical_formable_countries": "no_ahistorical_formable_countries",
}


@cache
def load(seed):
    """(world, countries) as the generator wrote them."""
    folder = ROOT / "worlds" / str(seed)
    if not (folder / "countries.yaml").exists():
        raise SystemExit(f"no world in {folder}; run: python tools/worldgen.py --seed {seed}")
    world, countries = (content.parse((folder / f).read_text(encoding="utf-8")) for f in ["world.yaml", "countries.yaml"])
    chosen = tribes(seed, countries)
    for c in countries:
        if c["tag"] in chosen:
            c["government"] = "tribe"
    return world, countries


def tribes(seed, countries):
    """Tags of the monarchies that begin as tribes: more often in land that feeds few."""
    rng, share = Rng(seed, "tribes of year 1"), content.load("kinds")["history"]["tribes"]
    left = {c["tag"]: 3 if mapdata.locations()[c["location"]]["climate"] in HARSH else 1 for c in countries if c["government"] == "monarchy"}
    count, out = round(share * len(left)), set()
    while left and len(out) < count:
        out.add(tag := rng.weighted(left))
        del left[tag]
    return out


def style_of(world):
    """{faith: its lifestyle, or its own name for the godless faiths}"""
    return {f["id"]: f["lifestyle"] for f in world["faiths"]} | {k: k for k in content.load("outcasts")["faiths"]}


def nearest(countries, locations):
    """{location: country} for the wild people of empty land. Vampires rule others and do not live wild."""
    import numpy as np
    land = mapdata.locations()
    settled = [c for c in countries if c["race"] != "vampire"]
    x = np.array([land[c["location"]]["x"] for c in settled])
    y = np.array([land[c["location"]]["y"] for c in settled])
    here, out = {}, {}
    for c, at in zip(settled, zip(x.tolist(), y.tolist())):
        here.setdefault(at, c)
    for loc in locations:
        if at_home := here.get((land[loc]["x"], land[loc]["y"])):
            out[loc] = at_home
            continue
        dx = np.abs(x - land[loc]["x"])
        out[loc] = settled[int(np.argmin(np.minimum(dx, mapdata.WIDTH - dx) ** 2 + (y - land[loc]["y"]) ** 2))]
    return out


def population(countries, seed=1):
    """{location: [(type, thousands, culture, faith)]} for the capitals and for people of empty land, who are tribesmen."""
    import kinds                                    # it needs this module
    s, slavers, seen = content.load("kinds")["history"], kinds.of_year_1(countries, seed), kinds.views(seed)
    races, out, people = content.load("races")["races"], {}, peoples.of_countries(countries)
    neighbour, stranger = nearest(countries, [c["location"] for c in countries]), {}
    for faith in sorted({c["faith"] for c in countries}):
        stranger |= nearest([c for c in countries if c["faith"] != faith], [c["location"] for c in countries if c["faith"] == faith])
    for c in countries:
        size = races[c["race"]]["people"] * CROWD
        size = max(min(size, FEWEST), round(size * HARSH.get(mapdata.locations()[c["location"]]["climate"], 1), 1))
        pops = [(kind, round(size * part, 3), people[c["tag"]], c["faith"]) for kind, part in PEOPLE.items()]
        if races[c["race"]].get("outcast"):         # a thin ruling layer above people of another race
            near = neighbour[c["location"]]
            pops += [("peasants", round(size * BLOOD_TAX, 3), people[near["tag"]], near["faith"]),
                     ("peasants", round(size * (1 - BLOOD_TAX), 3), people[c["tag"]], c["faith"])]
        else:
            part = s["tribesmen"].get(c["government"], s["tribesmen"]["harsh"] if mapdata.locations()[c["location"]]["climate"] in HARSH else 0)
            pops += [(kind, round(size * n, 3), people[c["tag"]], c["faith"]) for kind, n in (("peasants", 1 - part), ("tribesmen", part)) if n]
        view = seen.get(c["faith"], {})
        near = stranger[c["location"]]
        slaves = 0 if view.get("slavery_blocked") else max(
            s["slaves"]["slavers"] if people[c["tag"]] in slavers else 0, s["slaves"].get(c["government"], 0), s["slaves"]["gods"] if view else 0)
        if slaves:                                  # of another faith, as the game asks
            pops.append(("slaves", round(size * slaves, 3), people[near["tag"]], near["faith"]))
        out[c["location"]] = pops
    empty = kinds.wild(countries, seed)
    near = nearest(countries, empty)
    out |= {k: [("tribesmen", n, people[near[k]["tag"]], near[k]["faith"])] for k, n in empty.items()}
    return out


def markets(countries):
    """Capitals far from each other, the first one with the most neighbours."""
    land = mapdata.locations()
    homes = [land[c["location"]] | {"name": c["location"]} for c in countries]
    chosen = [max(homes, key=lambda h: (len(h["neighbours"]), h["name"]))]
    gap = {h["name"]: mapdata.distance(h, chosen[0]) for h in homes}
    while len(chosen) < MARKETS:
        chosen.append(max(homes, key=lambda h: gap[h["name"]]))
        for h in homes:
            gap[h["name"]] = min(gap[h["name"]], mapdata.distance(h, chosen[-1]))
    return [h["name"] for h in chosen]


def known_areas(countries):
    """{tag: areas a country has heard of: its own region and every area that borders it}"""
    land = mapdata.locations()
    inside, border = {}, {}
    for p in land.values():
        inside.setdefault(p["region"], {})[p["area"]] = None
        for other in p["neighbours"] + p["straits"]:
            border.setdefault(p["region"], {})[land[other]["area"]] = None
    return {c["tag"]: list(inside[r] | border.get(r, {})) for c in countries for r in [land[c["location"]]["region"]]}


def template(country, styles):
    """(lifestyle, government, whether only women rule); countries that agree in all three share a template."""
    return styles[country["faith"]], country["government"], content.load("races")["races"][country["race"]].get("rulers") == "women"


def template_name(style, government, women):
    return f"fu_{style}_{government}{'_women' if women else ''}"


def templates(countries, styles):
    """{template name: text}, one for each kind of country that is in use."""
    every = {**content.load("lifestyles")["lifestyles"], **content.load("outcasts")["faiths"]}
    out = {}
    for style, government, women in sorted({template(c, styles) for c in countries}):
        values = {**VALUES, **every[style]["values"]}
        laws = " ".join(f"{k} = {v}" for k, v in LAWS.get(government, LAWS["monarchy"]).items())
        out[template_name(style, government, women)] = "starting_technology_level = 0\n" + block(
            "government", f"type = {government}", f"heir_selection = {(WOMEN if women else HEIRS)[government]}",
            *(f"{k} = {v}" for k, v in values.items()), "parliament = { parliament_type = assembly }",
            f"laws = {{ {laws} }}") + "\n"
    return out


def location_templates(countries, goods, people):
    """The vanilla file with our raw goods, and with our peoples and faiths on the empty land. people: {location: culture}
    of the countries. The bonuses of Earth, such as the armourers of Milan or the silver of Potosi, are left out."""
    text = (GAME_DIR / "in_game/map_data/location_templates.txt").read_text(encoding="utf-8-sig")
    near = nearest(countries, mapdata.locations())
    some = countries[0]

    def line(m):
        c = near.get(m[1], some)                    # wasteland has a race and a faith too, though nobody lives there
        text = re.sub(r"\breligion = \w+", f"religion = fu_{c['faith']}",
                      re.sub(r"\bculture = \w+", f"culture = {people[c['location']]}", re.sub(r"\bmodifier = \w+ ?", "", m[0])))
        return re.sub(r"\braw_material = \w+", f"raw_material = {goods[m[1]]}", text) if m[1] in goods else text

    return re.sub(r"^(\w+)\s*=\s*\{[^}\n]*\}", line, text, flags=re.M)


def game_rules():
    """The vanilla rules with other defaults: a run without a player uses the default of every rule."""
    text = (GAME_DIR / RULES_FILE).read_text(encoding="utf-8-sig")
    for rule, choice in RULES.items():
        body = re.search(rf"^{rule} = \{{.*?^\}}", text, re.M | re.S)[0]
        if f"\t{choice} = {{" not in body:
            raise ValueError(f"the rule {rule} has no choice {choice}")
        text = text.replace(body, re.sub(r"default = \w+", f"default = {choice}", body, count=1))
    return text


def generate_quick(seed=1):
    """What the test build adds: faster rules and a sample of each building of ours."""
    import kinds                                    # it needs this module
    return simscript.numbers(True) | kinds.numbers(True) | goods.generate_trial(seed, [c["location"] for c in load(seed)[1]])


def generate(seed=1):
    import kinds                                    # it needs this module
    world, countries = load(seed)
    styles = style_of(world)
    areas, people = known_areas(countries), peoples.of_countries(countries)
    f = {**worldfiles.race_files(), **worldfiles.faith_files(world, slaves=True), **simscript.generate(world),
         **peoples.start_effects(countries, kinds.of_year_1(countries, seed)), **years.generate(),
         **kinds.of_history(), **kinds.common_files()}

    f["in_game/setup/countries/_default.txt"] = (       # pirates, mercenaries, dummy
        GAME_DIR / "in_game/setup/countries/_default.txt").read_text(encoding="utf-8-sig")
    f["in_game/setup/countries/fu_countries.txt"] = join(
        block(c["tag"], f"color = {rgb(shade(i, len(countries)))}", f"color2 = {rgb(shade(i + 7, len(countries), 5))}",
              f"culture_definition = {people[c['tag']]}", f"religion_definition = fu_{c['faith']}")
        for i, c in enumerate(countries))
    f.update(loc_file("fu_countries", {
        key: c["name"] for c in countries for key in (c["tag"], c["tag"] + "_ADJ")}))

    for name, text in templates(countries, styles).items():
        f[f"main_menu/setup/templates/{name}.txt"] = text
    f[f"{SETUP}/03_markets.txt"] = block("market_manager", *(f"add_market = {m}" for m in markets(countries))) + "\n"
    f[f"{SETUP}/06_pops.txt"] = block("locations", *(
        block(loc, *(f"define_pop = {{ type = {t} size = {n:g} culture = {r} religion = fu_{fa} }}"
                     for t, n, r, fa in pops)) for loc, pops in population(countries, seed).items())) + "\n"
    f[f"{SETUP}/10_countries.txt"] = "current_age = age_1_traditions\n" + block("countries", block("countries", *(
        block(c["tag"], f"own_control_core = {{ {c['location']} }}", f"capital = {c['location']}",
              f"include = \"{template_name(*template(c, styles))}\"", "government = { ruler = random }",
              f"discovered_areas = {{ {' '.join(areas[c['tag']])} }}", f"court_language = {people[c['tag']]}_dialect")
        for c in countries))) + "\n"

    f[RULES_FILE] = game_rules()
    f["in_game/map_data/location_templates.txt"] = location_templates(
        countries, raw_goods.of_world(seed), {c["location"]: people[c["tag"]] for c in countries})
    first, last = simscript.calendar()
    # Dates of laws and the like are counted from this define, not from the bookmark (M0).
    f["loading_screen/common/defines/fu_defines.txt"] = (
        f'NGame = {{\n\tSTART_DATE = "{first}.1.1"\n}}\n'
        f"NCountry = {{\n\tBASE_RESEARCH_COST = {simscript.RESEARCH_COST}\n}}\n" + peoples.defines())
    f["main_menu/common/bookmarks/00_bookmarks.txt"] = (
        "# Same name as the vanilla file, so it replaces the 1337 bookmark.\n"
        + block("fu_bookmark_sim", f"start_date = {first}.1.1", f"end_date = {last}.4.1", 'setup_folder = "setup/fu_sim"') + "\n")
    return f
