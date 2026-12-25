"""The world of worlds/<seed>/export/world.json as files of the "play" build (SPEC 9.4, step 5).

generate(seed) returns {path in the mod: text}. The files of the bookmark's folder follow the vanilla setup/1337.
"""
import copy
import re
from collections import defaultdict
from functools import cache

import chronicle
import content
import mapdata
import placenames
import simworld
import vanilla
import worldfiles
from paths import GAME_DIR
from worldfiles import block, join, rgb, shade

ROLES = ("ruler", "consort", "heir")


def setup_folder(seed):
    return f"main_menu/setup/fu_{seed}"


def bookmark(seed):
    return f"fu_bookmark_{seed}"


@cache
def trait_kinds():
    """{trait: the word that gives it to a person in the setup}"""
    out = {}
    for f in sorted((GAME_DIR / "in_game/common/traits").glob("*.txt")):
        out.update({k: f"{kind}_trait" for k, kind in vanilla_traits(f.read_text(encoding="utf-8-sig"))})
    return out


def vanilla_traits(text):
    text = re.sub(r"#[^\n]*", "", text)
    return re.findall(r"^(\w+)\s*=\s*\{.*?^\s*category\s*=\s*(\w+)", text, re.M | re.S)


def num(x):
    return f"{x:.5f}".rstrip("0").rstrip(".")


def row(name, /, **fields):
    """name = { a = 1 b = 2 } in one line, without what is None."""
    return f"{name} = {{ {' '.join(f'{k} = {v}' for k, v in fields.items() if v is not None)} }}"


def words(name, items):
    return f"{name} = {{ {' '.join(items)} }}" if items else ""


# --- people --------------------------------------------------------------------------------------

def dynasties(data):
    return block("dynasty_manager", *(
        row(k, name=f"{{ name = {d['name']} }}", home=d["home"], dynasty_name_type=d["type"])
        for k, d in data["dynasties"].items())) + "\n"


def characters(data):
    kinds, out = trait_kinds(), []
    for k, p in data["characters"].items():
        adm, dip, mil = p["skills"]
        out.append(block(
            k, f"first_name = {{ name = {p['name']} }}", f"culture = fu_{p['race']}", f"religion = fu_{p['faith']}",
            "female = yes" if p["female"] else "", f"adm = {adm} dip = {dip} mil = {mil}", f"birth_date = {p['born']}",
            f"death_date = {p['died']}" if "died" in p else "", f"birth = {p['birthplace']}", f"estate = {p['estate']}",
            *(f"{x} = {p[x]}" for x in ("dynasty", "father", "mother", "spouse") if x in p),
            *(f"{kinds[t]} = {t}" for t in p.get("traits", []) if t in kinds and "died" not in p),
            f"tag = {p['tag']}"))                       # last, otherwise the game counts the dead among the living
    return block("character_db", *out) + "\n"


# --- countries -----------------------------------------------------------------------------------

def terms(g):
    """Everyone who ruled. Only the one who rules now has no end; reigns do not overlap."""
    out, last = [], g["terms"][-1] if g["terms"] else None
    for t, after in zip(g["terms"], [*g["terms"][1:], None]):
        if t is not last and (t["start"] == t["end"] or t["start"] == after["start"]):
            continue                                    # ruled for less than a day
        end = t["end"]
        if end is None and t["character"] != g.get("ruler"):
            end = after["start"] if after else g["regency"]["start"] if "regency" in g else t["start"]
        out.append(row("ruler_term", character=t["character"], start_date=t["start"], end_date=end, regnal_number=t["number"]))
    return out


def government(g):
    regency = g.get("regency")
    kind = g["type"]
    laws = {**dict(re.findall(r"(\w+) = (\w+)", simworld.LAWS.get(kind, simworld.LAWS["monarchy"]))), **g["laws"]}
    return block(
        "government", f"type = {kind}", f"heir_selection = {g['heir_selection']}",
        *(f"{role} = {g[role]}" for role in ROLES if role in g),
        *([f"regency = {regency['type']}", f"active_regent = {regency['regent']}", f"start_regency_date = {regency['start']}",
           f"end_regency_date = {regency['end']}" if regency["end"] else ""] if regency else []),
        *terms(g), block("regnal_numbers", *(f"{k} = {v}" for k, v in g["regnal_numbers"].items())) if g["regnal_numbers"] else "",
        row("laws", **laws), words("reforms", g["reforms"]), words("privilege", g["privileges"]),
        *(f"{k} = {num(v)}" for k, v in g["values"].items()),
        f"parliament = {{ parliament_type = {g['parliament']} }}" if g["parliament"] else "")


def countries(data):
    land, lost, families = defaultdict(lambda: defaultdict(list)), defaultdict(list), defaultdict(dict)
    for loc, v in data["locations"].items():
        if "owner" in v:
            land[v["owner"]][v["status"]].append(loc)
            for tag in v["cores"]:
                lost[tag].append(loc)
    for p in data["characters"].values():
        if "dynasty" in p and "died" not in p:
            families[p["tag"]][p["dynasty"]] = None
    out = []
    for tag, c in data["countries"].items():
        g = c["government"]
        house = data["characters"].get(g.get("ruler"), {}).get("dynasty")
        out.append(block(
            tag, *(words(f"own_control_{status}", locs) for status, locs in sorted(land[tag].items())),
            words("our_cores_conquered_by_others", lost[tag]), f"capital = {c['capital']}",
            f"country_rank = {c['rank']}" if c["rank"] else "", "starting_technology_level = 0",
            row("researched_advances", **dict.fromkeys(c["advances"], "yes")) if c["advances"] else "", government(g),
            row("currency_data", **{k: num(v) for k, v in c["currencies"].items()}),
            *(f"dynasty = {d}" for d in sorted(families[tag], key=lambda d: (d != house, d))),
            words("accepted_cultures", [f"fu_{r}" for r in c["accepted"]]),
            words("tolerated_cultures", [f"fu_{r}" for r in c["tolerated"]]),
            f"court_language = {c['court_language']}", f"liturgical_language = {c['liturgical_language']}",
            words("discovered_areas", c["areas"]), words("discovered_provinces", c["provinces"])))
    return "current_age = age_1_traditions\n" + block("countries", block("countries", *out)) + "\n"


# --- land and what stands on it --------------------------------------------------------------------

def pops(data):
    """Without literacy: the game ignores it here and gives everyone the most that the place allows."""
    return block("locations", *(block(loc, *(
        f"define_pop = {{ type = {kind} size = {num(size)} culture = fu_{race} religion = fu_{faith} }}"
        for kind, size, race, faith, _ in v["pops"])) for loc, v in data["locations"].items() if v["pops"])) + "\n"


def cities(data):
    places = [row(loc, rank=v["rank"] if v["rank"] != "rural_settlement" else None,
                  prosperity=num(v["prosperity"]) if v["prosperity"] else None)
              for loc, v in data["locations"].items() if v["rank"] != "rural_settlement" or v["prosperity"]]
    return block("locations", *places) + block("building_manager", *(
        row(kind, tag=tag, level=level, location=loc) for kind, tag, loc, level in data["buildings"]
        if data["locations"][loc]["rank"] not in unfit().get(kind, ()))) + "\n"


@cache
def unfit():
    """{building: ranks of a location that cannot have it}. A town that shrank to a village keeps its hospital in the
    save, but the game refuses it at the start."""
    out = {}
    for f in (GAME_DIR / "in_game/common/building_types").glob("*.txt"):
        for kind, body in re.findall(r"^(\w+) = \{(.*?)^\}", mapdata.strip_comments(f.read_text(encoding="utf-8-sig")), re.M | re.S):
            allowed = dict(re.findall(r"^\t(rural_settlement|town|city) = (yes|no)", body, re.M))
            out[kind] = {rank for rank in ("rural_settlement", "town", "city") if allowed.get(rank) != "yes"}
    return out


def institutions(data):
    return block("locations", *(row(loc, **dict.fromkeys(known, "yes")) for loc, v in data["locations"].items()
                                if (known := [k for k, x in v.get("institutions", {}).items() if x >= 100]))) + "\n"


def core(data):
    return block("institution_manager", block("institutions", *(
        row(k, active="yes", birth_place=place) for k, place in data["institutions"].items()))) + "\n"


def development(data):
    return block("development", "base = 0", *(
        f"{loc} = {num(v['development'])}" for loc, v in data["locations"].items() if v["development"])) + "\n"


# --- between countries -----------------------------------------------------------------------------

def marriage(data, a, b, one, other, since):
    """As in a save. The game numbers the persons of 05_characters.txt from 0 in their order."""
    number = {k: i for i, k in enumerate(data["characters"])}
    return row("royal_marriage", first=a, second=b, start_date=since, named_targets="{ " + " ".join(
        f"{{ flag = {side} target = {{ type = char identity = {number[k]} }} }}" for side, k in [("first", one), ("second", other)]) + " }")


def diplomacy(data):
    r = data["relations"]
    return block(
        "diplomacy_manager",
        *(row("dependency", first=a, second=b, subject_type=kind, start_date=since) for a, b, kind, since in r["subjects"]),
        *(row("scripted_mutual", first=a, second=b, type=kind, start_date=since) for a, b, kind, since in r["mutual"]),
        *(row("scripted_oneway", first=a, second=b, type=kind, start_date=since) for a, b, kind, since in r["oneway"]),
        *(marriage(data, *m) for m in r["marriages"]),
        *(row("rival", first=a, second=b) for a, b in r["rivals"])) + "\n"


def truces(data):
    """Wars that were going on end on the first day (SPEC 9.4). Land stays with those who own it."""
    months, year = content.load("play")["truce_months"], str(content.load("play")["start"]).split(".")[0]
    return block("war_manager", *(block(
        "truce", *(f"attacker = {t}" for t in attackers), *(f"defender = {t}" for t in defenders),
        f"start_date = {year}.1.1", f"months = {months}") for attackers, defenders in data["wars"])) + "\n"


def unions(data):
    return block("international_organization_manager", *(block(
        "add_international_organization", f"type = {u['type']}", f"creation_date = {u['created']}",
        words("members", u["members"]), f"leader = {u['leader']}" if u["leader"] else "",
        words("laws", list(u["laws"].values()))) for u in data["unions"])) + "\n"


def first_day(data):
    """The game gives every country some gold at the start; the treasury has to be that of the history."""
    return block("on_game_start", "on_actions = { fu_play_start }") + "\n" + block("fu_play_start", block("effect", *(
        f"c:{tag} = {{ set_gold = {num(c['currencies'].get('gold', 0))} }}" for tag, c in data["countries"].items()))) + "\n"


# --- all of it --------------------------------------------------------------------------------------

def world_now(data):
    """world.yaml with the relations of the gods as the history left them."""
    world = copy.deepcopy(simworld.load(data["seed"])[0])
    world["relations"] = {g: v["relations"] for g, v in data["gods"].items()}
    return world


def generate(seed=1):
    import export
    data, settings, folder = export.load(seed), content.load("play"), setup_folder(seed)
    world = world_now(data)
    places, tags = placenames.make(data)
    story = chronicle.make(data, places, tags)
    f = {**worldfiles.race_files(), **worldfiles.faith_files(world, data["awake"]), **placenames.loc_files(data, places),
         **chronicle.files(data, story)}
    f["in_game/setup/countries/_default.txt"] = (       # pirates, mercenaries, dummy
        GAME_DIR / "in_game/setup/countries/_default.txt").read_text(encoding="utf-8-sig")
    number = {c["tag"]: i for i, c in enumerate(simworld.load(seed)[1])}
    f["in_game/setup/countries/fu_countries.txt"] = join(
        block(tag, f"color = {rgb(c['color'] or shade(i, len(tags)))}",
              f"color2 = {rgb(shade(number.get(tag, i) + 7, max(len(tags), len(number)), 5))}",
              f"culture_definition = fu_{c['race']}", f"religion_definition = fu_{c['faith']}")
        for i, (tag, c) in enumerate(data["countries"].items()))
    f.update(worldfiles.loc_file("fu_countries", {key: n for tag, n in tags.items() for key in (tag, tag + "_ADJ")}))
    for name, text in {
            "02_core": core(data), "03_markets": block("market_manager", *(f"add_market = {m}" for m in data["markets"])) + "\n",
            "04_dynasties": dynasties(data), "05_characters": characters(data), "06_pops": pops(data),
            "07_cities_and_buildings": cities(data), "08_institutions": institutions(data),
            "09_roads": block("road_network", *(f"{a} = {b}" for a, b, _ in data["roads"])) + "\n",
            "10_countries": countries(data), "12_diplomacy": diplomacy(data), "14_development": development(data),
            "15_international_organizations": unions(data), "16_wars": truces(data)}.items():
        f[f"{folder}/{name}.txt"] = text
    f["in_game/common/on_action/fu_play.txt"] = first_day(data)
    f[simworld.RULES_FILE] = simworld.game_rules()
    # Raw goods of the save. The people of empty land are all in 06_pops.txt; the file still needs races of ours.
    wild = [{"location": loc, "race": v["pops"][0][2], "faith": v["pops"][0][3]}
            for loc, v in data["locations"].items() if v["pops"]]
    f["in_game/map_data/location_templates.txt"] = simworld.location_templates(
        wild, {loc: v["good"] for loc, v in data["locations"].items() if v["good"]})
    f["loading_screen/common/defines/fu_defines.txt"] = f'NGame = {{\n\tSTART_DATE = "{settings["start"]}"\n}}\n'
    f["main_menu/common/bookmarks/00_bookmarks.txt"] = (
        "# Same name as the vanilla file, so it replaces the bookmark of 1337.\n"
        + block(bookmark(seed), f"start_date = {settings['start']}", f"end_date = {settings['end']}",
                f'setup_folder = "{folder.removeprefix("main_menu/")}"') + "\n")
    return f
