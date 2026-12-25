"""The world of year 1 as files of the "sim" build: countries, population, bookmark (SPEC 9, step 2).

generate(seed) reads worlds/<seed>/world.yaml and countries.yaml and returns {path in the mod: text}.
"""
import re
from functools import cache

import yaml

import content
import mapdata
import raw_goods
import simscript
import worldfiles
from paths import GAME_DIR, ROOT
from worldfiles import block, join, rgb, shade

SETUP = "main_menu/setup/fu_sim"
MARKETS = 70                                    # the vanilla world of 1337 has 80
PEOPLE = {"nobles": 0.015, "clergy": 0.015, "burghers": 0.03, "soldiers": 0.015, "laborers": 0.04}   # per peasant
BLOOD_TAX = 0.85                                # part of a vampire country's peasants who are of other races

VALUES = {"centralization_vs_decentralization": 40, "traditionalist_vs_innovative": -50, "spiritualist_vs_humanist": -40,
          "aristocracy_vs_plutocracy": -60, "serfdom_vs_free_subjects": 0, "mercantilism_vs_free_trade": 0,
          "belligerent_vs_conciliatory": 0, "quality_vs_quantity": 0, "offensive_vs_defensive": 0, "land_vs_naval": 0,
          "capital_economy_vs_traditional_economy": 80, "individualism_vs_communalism": 40, "outward_vs_inward": 0}
HEIRS = {"monarchy": "cognatic_primogeniture", "republic": "oligarchic_elective", "theocracy": "theocratic_elective",
         "steppe_horde": "tribal_oldest_male"}

LAWS = {"monarchy": "marriage_law = monogamous_marriage heir_religion_law = heir_same_religion",
        "theocracy": "marriage_law = celibacy heir_religion_law = heir_special_succession"}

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
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return tuple(yaml.load((folder / f).read_text(encoding="utf-8"), loader) for f in ["world.yaml", "countries.yaml"])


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
    out = {}
    for loc in locations:
        dx = np.abs(x - land[loc]["x"])
        out[loc] = settled[int(np.argmin(np.minimum(dx, mapdata.WIDTH - dx) ** 2 + (y - land[loc]["y"]) ** 2))]
    return out


def population(countries):
    """{location: [(type, thousands, race, faith)]} for the capitals."""
    races, out = content.load("races")["races"], {}
    neighbour = nearest(countries, [c["location"] for c in countries])
    for c in countries:
        size = races[c["race"]]["people"]
        pops = [(kind, round(size * part, 3), c["race"], c["faith"]) for kind, part in PEOPLE.items()]
        if races[c["race"]].get("outcast"):         # a thin ruling layer above people of another race
            near = neighbour[c["location"]]
            pops += [("peasants", round(size * BLOOD_TAX, 3), near["race"], near["faith"]),
                     ("peasants", round(size * (1 - BLOOD_TAX), 3), c["race"], c["faith"])]
        else:
            pops.append(("peasants", size, c["race"], c["faith"]))
        out[c["location"]] = pops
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


def templates(countries, styles):
    """{template name: text}, one for each pair of lifestyle and government that is in use."""
    every = {**content.load("lifestyles")["lifestyles"], **content.load("outcasts")["faiths"]}
    out = {}
    for style, government in sorted({(styles[c["faith"]], c["government"]) for c in countries}):
        values = {**VALUES, **every[style]["values"]}
        out[f"fu_{style}_{government}"] = "starting_technology_level = 0\n" + block(
            "government", f"type = {government}", f"heir_selection = {HEIRS[government]}",
            *(f"{k} = {v}" for k, v in values.items()), "parliament = { parliament_type = assembly }",
            f"laws = {{ {LAWS.get(government, LAWS['monarchy'])} }}") + "\n"
    return out


def location_templates(countries, goods):
    """The vanilla file with our raw goods, and with our races and faiths on the empty land."""
    text = (GAME_DIR / "in_game/map_data/location_templates.txt").read_text(encoding="utf-8-sig")
    near = nearest(countries, mapdata.locations())
    some = countries[0]

    def line(m):
        c = near.get(m[1], some)                    # wasteland has a race and a faith too, though nobody lives there
        text = re.sub(r"\breligion = \w+", f"religion = fu_{c['faith']}",
                      re.sub(r"\bculture = \w+", f"culture = fu_{c['race']}", m[0]))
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


def generate(seed=1):
    world, countries = load(seed)
    styles = style_of(world)
    areas = known_areas(countries)
    f = {**worldfiles.race_files(), **worldfiles.faith_files(world), **simscript.generate(world)}

    f["in_game/setup/countries/_default.txt"] = (       # pirates, mercenaries, dummy
        GAME_DIR / "in_game/setup/countries/_default.txt").read_text(encoding="utf-8-sig")
    f["in_game/setup/countries/fu_countries.txt"] = join(
        block(c["tag"], f"color = {rgb(shade(i, len(countries)))}", f"color2 = {rgb(shade(i + 7, len(countries), 5))}",
              f"culture_definition = fu_{c['race']}", f"religion_definition = fu_{c['faith']}")
        for i, c in enumerate(countries))
    f.update(worldfiles.loc_file("fu_countries", {
        key: c["name"] for c in countries for key in (c["tag"], c["tag"] + "_ADJ")}))

    for name, text in templates(countries, styles).items():
        f[f"main_menu/setup/templates/{name}.txt"] = text
    f[f"{SETUP}/03_markets.txt"] = block("market_manager", *(f"add_market = {m}" for m in markets(countries))) + "\n"
    f[f"{SETUP}/06_pops.txt"] = block("locations", *(
        block(loc, *(f"define_pop = {{ type = {t} size = {n:g} culture = fu_{r} religion = fu_{fa} }}"
                     for t, n, r, fa in pops)) for loc, pops in population(countries).items())) + "\n"
    f[f"{SETUP}/10_countries.txt"] = "current_age = age_1_traditions\n" + block("countries", block("countries", *(
        block(c["tag"], f"own_control_core = {{ {c['location']} }}", f"capital = {c['location']}",
              f"include = \"fu_{styles[c['faith']]}_{c['government']}\"", "government = { ruler = random }",
              f"discovered_areas = {{ {' '.join(areas[c['tag']])} }}", f"court_language = fu_{c['race']}_language")
        for c in countries))) + "\n"

    f[RULES_FILE] = game_rules()
    f["in_game/map_data/location_templates.txt"] = location_templates(countries, raw_goods.of_world(seed))
    # Dates of laws and the like are counted from this define, not from the bookmark (M0).
    f["loading_screen/common/defines/fu_defines.txt"] = (
        'NGame = {\n\tSTART_DATE = "1.1.1"\n}\n'
        f"NCountry = {{\n\tBASE_RESEARCH_COST = {simscript.RESEARCH_COST}\n}}\n")
    f["main_menu/common/bookmarks/00_bookmarks.txt"] = (
        "# Same name as the vanilla file, so it replaces the 1337 bookmark.\n"
        + block("fu_bookmark_sim", "start_date = 1.1.1", "end_date = 1337.4.1", 'setup_folder = "setup/fu_sim"') + "\n")
    return f
