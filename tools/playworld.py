"""The world of worlds/<seed>/export/world.json as files of the "play" build (SPEC 9.4, step 5).

generate(seed) returns {path in the mod: text}. The files of the bookmark's folder follow the vanilla setup/1337.
"""
import copy
import re
from collections import Counter, defaultdict
from functools import cache, lru_cache

import chronicle
import content
import endings
import godplay
import kinds
import mapdata
import people_events
import peoples
import placenames
import simworld
import tastes
import windows
import worldfiles
import worldnames
from blocks import block, join, loc_file, rgb, shade
from paths import GAME_DIR
from worldread import order

NO_COLOR = [255, 0, 255]                    # how the game shows that a colour is missing
MOST_FAVOUR = content.load("power")["favour"]["new_age"]          # the game starts a new age for the gods (SPEC 5.2)
ROLES = ("ruler", "consort", "heir")


def setup_folder(seed):
    return f"main_menu/setup/fu_{seed}"


@cache
def trait_kinds():
    """{trait: the word that gives it to a person in the setup}"""
    out = {}
    for f in sorted((GAME_DIR / "in_game/common/traits").glob("*.txt")):
        out.update({k: f"{kind}_trait" for k, kind in vanilla_traits(f.read_text(encoding="utf-8-sig"))})
    return out


def vanilla_traits(text):
    return re.findall(r"^(\w+)\s*=\s*\{.*?^\s*category\s*=\s*(\w+)", mapdata.strip_comments(text), re.M | re.S)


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


# The game crashes while loading when the setup has a colonial nation (tried on 26.12.2026 with 8 of them).
SETUP_KIND = {"colonial_nation": "vassal"}


def characters(data):
    kinds, out = trait_kinds(), []
    for k, p in data["characters"].items():
        adm, dip, mil = p["skills"]
        out.append(block(
            k, f"first_name = {{ name = {p['name']} }}", f"culture = {peoples.key(p['race'], p['people'])}", f"religion = fu_{p['faith']}",
            "female = yes" if p["female"] else "", f"adm = {adm} dip = {dip} mil = {mil}", f"birth_date = {p['born']}",
            f"death_date = {p['died']}" if "died" in p else "", f"birth = {p['birthplace']}", f"estate = {p['estate']}",
            *(f"{x} = {p[x]}" for x in ("dynasty", "father", "mother", "spouse") if x in p),
            *(f"{kinds[t]} = {t}" for t in p.get("traits", []) if t in kinds and "died" not in p),
            f"tag = {p['tag']}"))                       # last, otherwise the game counts the dead among the living
    return block("character_db", *out) + "\n"


# --- countries -----------------------------------------------------------------------------------

def terms(g):
    """Everyone who ruled. Only the one who rules now has no end; reigns do not overlap."""
    # A save also has reigns that end before they begin, and some of less than a day.
    held = [t for t in g["terms"] if t["end"] is None or order(t["start"]) < order(t["end"])]
    out, last = [], held[-1] if held else None
    for t, after in zip(held, [*held[1:], None]):
        if t is not last and t["start"] == after["start"]:
            continue
        end = t["end"]
        if end is not None and after and order(end) > order(after["start"]):
            end = after["start"]
        if end is None and t["character"] != g.get("ruler"):
            end = after["start"] if after else g["regency"]["start"] if "regency" in g else t["start"]
        out.append(row("ruler_term", character=t["character"], start_date=t["start"], end_date=end, regnal_number=t["number"]))
    return out


def government(g):
    regency = g.get("regency")
    kind = g["type"]
    laws = {**simworld.LAWS.get(kind, simworld.LAWS["monarchy"]), **g["laws"]}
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
            tag, f"type = {c['kind']}" if "kind" in c else "", *(words(f"own_control_{status}", locs) for status, locs in sorted(land[tag].items())),
            words("our_cores_conquered_by_others", lost[tag]), f"capital = {c['capital']}",
            f"country_rank = {c['rank']}" if c["rank"] else "",
            f"ai_personality = {c['mentality']}" if "mentality" in c else "", "starting_technology_level = 0",
            row("researched_advances", **dict.fromkeys(c["advances"], "yes")) if c["advances"] else "", government(g),
            row("currency_data", **{k: num(min(v, MOST_FAVOUR) if k == "religious_influence" else v) for k, v in c["currencies"].items()}),
            *(f"dynasty = {d}" for d in sorted(families[tag], key=lambda d: (d != house, d))),
            words("accepted_cultures", [peoples.key(*r) for r in c["accepted"]]),
            words("tolerated_cultures", [peoples.key(*r) for r in c["tolerated"]]),
            f"court_language = {c['court_language']}", f"liturgical_language = {c['liturgical_language']}",
            words("discovered_areas", c["areas"]), words("discovered_provinces", c["provinces"])))
    return "current_age = age_1_traditions\n" + block("countries", block("countries", *out, *kinds.setup(data))) + "\n"


# --- land and what stands on it --------------------------------------------------------------------

def without_surplus(place):
    """The pops of a place as the start of the game wants them. It begins with works for a tenth of the peasants (RGO_LOAD_TIME_*
    in the defines) and turns every worker beyond that into a peasant of the first people of the country. So the surplus is
    written as peasants of their own people; first_day() sets the true levels, and they go back to work."""
    size = Counter()
    for kind, n, *_ in place["pops"]:
        size[kind] += n
    stay = max(0, size["laborers"] - place.get("works", size["laborers"])) + size["peasants"] // 10
    if "works" not in place or size["laborers"] <= stay:
        return place["pops"]
    out, share = Counter(), stay / size["laborers"]
    for kind, n, *who in place["pops"]:
        if kind == "laborers":
            out["peasants", *who] += n * (1 - share)
            n *= share
        out[kind, *who] += n
    return [[kind, n, *who] for (kind, *who), n in out.items() if n]


def pops(data):
    """Without literacy: the game ignores it here and gives everyone the most that the place allows."""
    return block("locations", *(block(loc, *(
        f"define_pop = {{ type = {kind} size = {num(size)} culture = {peoples.key(race, n)} religion = fu_{faith} }}"
        for kind, size, race, faith, _, n in without_surplus(v))) for loc, v in data["locations"].items() if v["pops"])) + "\n"


def cities(data):
    places = [row(loc, rank=v["rank"] if v["rank"] != "rural_settlement" else None,
                  prosperity=num(v["prosperity"]) if v["prosperity"] else None)
              for loc, v in data["locations"].items() if v["rank"] != "rural_settlement" or v["prosperity"]]
    return block("locations", *places) + block("building_manager", *(
        row(kind, tag=tag, level=level, location=loc) for kind, tag, loc, level in [*data["buildings"], *kinds.buildings(data)]
        if data["locations"][loc]["rank"] not in unfit().get(kind, ())
        # Histories before 1.1.2027 filled the world with them, and the game reports each one that stands where none may
        and (kind != "fu_repair_workshop" or data["countries"].get(tag, {}).get("faith") == "faith_apostate"))) + "\n"


def town_rights(data):
    return block("townrights_manager", *(f"{loc} = {right}" for loc, v in data["locations"].items() for right in v.get("rights", []))) + "\n"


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


def at_home(data, institution, loc):
    """Whether a place may start with an institution: some stay around their birthplace (home_only in data/play.yaml)."""
    level = content.load("play")["home_only"].get(institution)
    if level is None or institution not in data["institutions"]:
        return True
    tree = mapdata.hierarchy()
    return tree[loc][level] == tree[data["institutions"][institution]][level]


def institutions(data):
    """The complete ones. The game takes any number here for a complete one too, so first_day adds the rest."""
    return block("locations", *(row(loc, **dict.fromkeys(known, "yes")) for loc, v in data["locations"].items()
                                if (known := [k for k, x in v.get("institutions", {}).items()
                                              if x >= 100 and at_home(data, k, loc)]))) + "\n"


def half_spread(data):
    return [f"location:{loc} = {{ change_institution_progress = {{ type = institution:{k} value = {num(x)} }} }}"
            for loc, v in data["locations"].items() for k, x in v.get("institutions", {}).items() if 0 < x < 100 and at_home(data, k, loc)]


def core(data):
    return block("institution_manager", block("institutions", *(
        row(k, active="yes", birth_place=place) for k, place in data["institutions"].items()))) + "\n"


def development(data):
    return block("development", "base = 0", *(
        f"{loc} = {num(v['development'])}" for loc, v in data["locations"].items() if v["development"])) + "\n"


# --- between countries -----------------------------------------------------------------------------

def numbers_of_persons(data):
    """The game numbers the persons of 05_characters.txt from 0 in their order."""
    return {k: i for i, k in enumerate(data["characters"])}


def marriage(number, a, b, one, other, since):
    """As in a save. number: {person: number}"""
    return row("royal_marriage", first=a, second=b, start_date=since, named_targets="{ " + " ".join(
        f"{{ flag = {side} target = {{ type = char identity = {number[k]} }} }}" for side, k in [("first", one), ("second", other)]) + " }")


def diplomacy(data):
    r, number = data["relations"], numbers_of_persons(data)
    return block(
        "diplomacy_manager",
        *(row("dependency", first=a, second=b, subject_type=SETUP_KIND.get(kind, kind), start_date=since) for a, b, kind, since in r["subjects"]),
        *(row("scripted_mutual", first=a, second=b, type=kind, start_date=since) for a, b, kind, since in r["mutual"]),
        *(row("scripted_oneway", first=a, second=b, type=kind, start_date=since) for a, b, kind, since in r["oneway"]),
        *(marriage(number, *m) for m in r["marriages"]),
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


def art(data):
    """Without a key the game makes up a name, as it does for a work of play."""
    return block("work_of_art_manager", *(
        f"{w['type']} = {{ {'artist = ' + w['artist'] + ' ' if 'artist' in w else ''}location = {w['at']} origin = {w['from']} "
        f"quality = {w['quality']} creation_date = {w['made']}{' key = ' + w['key'] if 'key' in w else ''} }}"
        for w in data.get("art", []))) + "\n"


def ministers(data):
    """The setup knows no cabinet. The first day seats those of the history and gives them back what they did; how far
    they had come with it is lost."""
    scope = {"province": "location:{}.province", "religion": "religion:{}", "culture": "culture:{}"}

    def lines(m):
        yield f"add_character_to_first_open_cabinet = {{ target = character:{m['who']} }}"
        if "does" in m and "value" not in m:
            to = "".join(f" {flag} = {scope[kind].format(key)}" for flag, (kind, key) in m["targets"].items())
            yield (f"random_cabinet = {{ limit = {{ cabinet_member ?= character:{m['who']} }} "
                   f"set_cabinet_action = {{ type = cabinet_action:{m['does']}{to} }} }}")

    return [f"c:{tag} = {{ {' '.join(x for m in seats for x in lines(m))} }}" for tag, seats in data.get("cabinet", {}).items()]


def first_day(data, more=()):
    """What the game sets by itself at the start and the history knows better: the gold of a country, the levels of the
    works for raw goods, the progress of institutions and the cabinet. Workers beyond those levels become peasants of the first people of
    the country on the same day."""
    works = (f"location:{loc} = {{ change_max_raw_material_workers = {{ value = {v['works']} subtract = rgo_level }} }}"
             for loc, v in data["locations"].items() if "works" in v)
    return block("on_game_start", "on_actions = { fu_play_start }") + "\n" + block("fu_play_start", block("effect", *(
        f"c:{tag} = {{ set_gold = {num(c['currencies'].get('gold', 0))} }}" for tag, c in [*data["countries"].items(), *((t, {"currencies": {"gold": o["gold"]}}) for t, o in data["others"].items())]), *works, *half_spread(data), *ministers(data), *more)) + "\n"


# --- all of it --------------------------------------------------------------------------------------

def world_now(data):
    """world.yaml with the relations of the gods as the history left them."""
    world = copy.deepcopy(simworld.load(data["seed"])[0])
    world["relations"] = {g: v["relations"] for g, v in data["gods"].items()}
    return world


@lru_cache(maxsize=1)
def told(seed):
    """(world.json, names of the places, names of the countries, chronicle). The build and chronicle.md both need them."""
    import export
    data = export.load(seed)
    places, tags = placenames.make(data)
    return data, places, tags, chronicle.make(data, places, tags)


def generate(seed=1):
    (data, places, tags, story), settings, folder = told(seed), content.load("play"), setup_folder(seed)
    world = world_now(data)
    named = worldnames.make(data, places)
    faiths = worldnames.faith_names(named)
    adjectives = {f"{tag}_ADJ": worldnames.adjective(n) for tag, n in named["countries"].items()}
    others = kinds.names(data, named, places)
    adjectives |= {f"{tag}_ADJ": worldnames.adjective(n) for tag, n in others.items()}
    histories = {f"country_history_{tag}": n["reason"] for tag, n in others.items()}
    of_races, *of_faiths = tastes.of_world(world, data["locations"])
    f = {**worldfiles.race_files(worldnames.cultures(named), data["locations"], data.get("views"), data["slavers"], of_races),
         **worldfiles.faith_files(world, data["awake"], faiths, slaves=True, gift=godplay.faith_modifier, wants=of_faiths), **placenames.loc_files(data, places),
         **chronicle.files(data, story, {tag: n["reason"] for tag, n in named["countries"].items()}),
         **people_events.generate(), **endings.generate(),
         **worldnames.grammar({**{tag: named["countries"][tag] for tag in data["countries"]}, **others}, world), **kinds.common_files()}
    f |= windows.files(f)
    f["in_game/setup/countries/_default.txt"] = (       # pirates, mercenaries, dummy
        GAME_DIR / "in_game/setup/countries/_default.txt").read_text(encoding="utf-8-sig")
    number = {c["tag"]: i for i, c in enumerate(simworld.load(seed)[1])}
    f["in_game/setup/countries/fu_countries.txt"] = join([*(
        block(tag, f"color = {rgb(c['color'] if c['color'] not in (None, NO_COLOR) else shade(i, len(tags)))}",
              f"color2 = {rgb(shade(number.get(tag, i) + 7, max(len(tags), len(number)), 5))}",
              f"culture_definition = {peoples.key(c['race'], c['people'])}", f"religion_definition = fu_{c['faith']}")
        for i, (tag, c) in enumerate(data["countries"].items())), *kinds.definitions(data)])
    f.update(loc_file("fu_countries", {**tags, **{t: worldnames.short(n) for t, n in others.items()}, **adjectives, **histories}))
    for name, text in {
            "02_core": core(data), "03_markets": block("market_manager", *(f"add_market = {m}" for m in data["markets"])) + "\n",
            "04_dynasties": dynasties(data), "05_characters": characters(data), "06_pops": pops(data),
            "07_cities_and_buildings": cities(data), "08_institutions": institutions(data),
            "24_town_rights": town_rights(data),
            "09_roads": block("road_network", *(f"{a} = {b}" for a, b, _ in data["roads"])) + "\n",
            "10_countries": countries(data), "11_art": art(data), "12_diplomacy": diplomacy(data), "14_development": development(data),
            "15_international_organizations": unions(data), "16_wars": truces(data),
            "27_armies": kinds.armies(data)}.items():
        f[f"{folder}/{name}.txt"] = text
    f["in_game/common/on_action/fu_play.txt"] = first_day(data, godplay.first_day(data, world))
    f |= godplay.files(data, world)
    f[simworld.RULES_FILE] = simworld.game_rules()
    # Raw goods of the save. The people of empty land are all in 06_pops.txt; the file still needs races of ours.
    wild = [{"location": loc, "race": v["pops"][0][2], "faith": v["pops"][0][3]}
            for loc, v in data["locations"].items() if v["pops"]]
    f["in_game/map_data/location_templates.txt"] = simworld.location_templates(
        wild, {loc: v["good"] for loc, v in data["locations"].items() if v["good"]},
        {loc: peoples.key(v["pops"][0][2], v["pops"][0][5]) for loc, v in data["locations"].items() if v["pops"]})
    f["loading_screen/common/defines/fu_defines.txt"] = f'NGame = {{\n\tSTART_DATE = "{settings["start"]}"\n}}\n' + peoples.defines()
    f["main_menu/common/bookmarks/00_bookmarks.txt"] = (
        "# Same name as the vanilla file, so it replaces the bookmark of 1337.\n"
        + block(chronicle.bookmark(seed), f"start_date = {settings['start']}", f"end_date = {settings['end']}",
                f'setup_folder = "{folder.removeprefix("main_menu/")}"') + "\n")
    return f
