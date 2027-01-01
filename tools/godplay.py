"""The gods of a world in the game after 1337: power, favour, the patron and the religious modifiers (SPEC 5.1, 5.2, 5.7; PLAN 6.1, 6.2, 6.2a).

files(data, world, faiths) returns {path in the mod: text}. What does not depend on the world is written by hand in mod_src/play.
A god cannot hold variables, so its numbers are in global maps with the god as the key (fu_power, fu_income...), and what differs
from god to god is written out for each: "if scope:fu_god is this one".
"""
from collections import Counter, defaultdict

import content
import religion
from blocks import block, join, loc_file, static_modifiers

EFFECTS, TRIGGERS = "in_game/common/scripted_effects/fu_world_gods.txt", "in_game/common/scripted_triggers/fu_world_gods.txt"
SLOTS = "abc"                               # places for entries in the book of a country (behaviour.yaml)


def key(god):
    return f"god:fu_{god}"


def number(god):
    return god.removeprefix("god_")


def yes(name):
    return f"{name} = yes"


def by_god(gods, body, scope="scope:fu_god"):
    """if, else_if... with the lines of body(god) for each god."""
    return [f"{'else_' if i else ''}{block('if', f'limit = {{ {scope} = {key(g)} }}', *body(g))}" for i, g in enumerate(gods)]


def put(name, god, value):
    return f"add_to_global_variable_map = {{ name = {name} key = {key(god)} value = {value} }}"


# --- numbers -------------------------------------------------------------------------------------

def values():
    """Script values from data/power.yaml and data/behaviour.yaml."""
    p, f, b = content.load("power")["power"], content.load("power")["favour"], religion.load("behaviour")
    d, z = b["favour"], p["zeal"]

    def when(name, value):
        return f"if = {{ limit = {{ has_variable = {name} }} add = {value} }}"
    book = [f"if = {{ limit = {{ has_variable = fu_book_{s} }} add = var:fu_book_{s} }}" for s in SLOTS]
    return join(["# Written by tools/godplay.py from data/power.yaml and data/behaviour.yaml.",
                 f"fu_per_million = {p['per_million']}", f"fu_years_held = {p['years_held']}", f"fu_least_pool = {p['least_pool']}",
                 f"fu_new_age_favour = {f['new_age']}", f"fu_least_favour = {f['least']}", f"fu_most_favour = {f['most']}", f"fu_patron_pause = {f['patron_pause']}",
                 block("fu_zeal", "value = 0", f"add = {{ value = var:fu_held multiply = {z['held']} }}",
                       f"add = {{ value = var:fu_broken multiply = {z['broken']} }}", f"min = {z['least']}", f"max = {z['most']}"),
                 block("fu_holy_buildings", "value = 0",
                       f"if = {{ limit = {{ capital ?= {{ fu_holy_place = yes }} }} add = {z['holy_building']} }}",
                       *(f"if = {{ limit = {{ any_owned_location = {{ count >= {n} is_capital = no fu_holy_place = yes }} }} add = {z['holy_building']} }}"
                         for n in range(1, z["places"] + 1))),
                 "# What a year of the country is worth to its patron, before the share and the weight (SPEC 5.2)",
                 block("fu_deeds", f"value = {d['base']}", f"add = {{ value = var:fu_held multiply = {d['like']} }}",
                       f"add = {{ value = var:fu_broken multiply = {d['dislike']} }}",
                       f"if = {{ limit = {{ capital ?= {{ has_building = building_type:fu_monastery }} }} add = {d['monastery']} }}",
                       when("fu_sites", f"{{ value = var:fu_sites max = 2 multiply = {d['holy_site']} }}"),
                       when("fu_custom_deeds", "var:fu_custom_deeds"),
                       *(when(f"fu_xd_{n}", f"var:fu_xd_{n}") for n in range(1, 5)), when("fu_reign_deeds", "var:fu_reign_deeds"),       # events of the spheres
                       f"if = {{ limit = {{ ruler ?= {{ has_trait = fu_mark_faith }} }} add = {{ value = var:fu_broken multiply = {d['dislike']} }} }}",
                       f"if = {{ limit = {{ religion = {{ has_variable = fu_temple_life }} }} add = {d['temple_life']} }}",
                       *book, f"min = {d['least']}", f"max = {d['most']}", "if = { limit = { has_variable = fu_reign_worship } multiply = 0 }"),
                 "# The same for a god of the faith that is not the patron: only what it likes and dislikes",
                 block("fu_deeds_for_others", f"value = {d['base']}", f"add = {{ value = var:fu_held multiply = {d['like']} }}",
                       f"add = {{ value = var:fu_broken multiply = {d['dislike']} }}", f"min = {d['least']}", f"max = {d['most']}"),
                 "# What the patron, and what the god in scope:fu_dear feels for this country, from -100 to 100",
                 block("fu_favour", "value = 0", "if = { limit = { has_variable = fu_patron has_variable_map = fu_favours is_key_in_variable_map = { name = fu_favours target = var:fu_patron } } "
                       'add = "variable_map(fu_favours|var:fu_patron)" }'),
                 block("fu_favour_of_god", "value = 0", "if = { limit = { has_variable_map = fu_favours is_key_in_variable_map = { name = fu_favours target = scope:fu_dear } } "
                       'add = "variable_map(fu_favours|scope:fu_dear)" }'),
                 "# The square root of the millions of people",
                 block("fu_weight", "value = total_population", "divide = 1000", "min = 0.0001", "pow = 0.5",
                       f"min = {f['people']['least']}", f"max = {f['people']['most']}")])


# --- what differs from god to god ----------------------------------------------------------------

def lines_of(aspects, known, data):
    """Names of the triggers for what a god likes and dislikes (scripted_triggers/fu_commandments.txt)."""
    first, second = religion.two_spheres(aspects, known)
    likes = [f"fu_like_{first}_{i}" for i in range(1, 1 + len(data["spheres"][first]["likes"]))]
    dislikes = [f"fu_dislike_{first}_{i}" for i in range(1, 1 + len(data["spheres"][first]["dislikes"]))]
    if second != first:
        likes, dislikes = likes + [f"fu_like_{second}_1"], dislikes + [f"fu_dislike_{second}_1"]
    return likes, dislikes


def effects(gods):
    """gods: {id: god}"""
    known, data = religion.aspects(), religion.load("behaviour")

    def weigh(g):
        likes, dislikes = lines_of(gods[g]["aspects"], known, data)
        return [f"if = {{ limit = {{ {t} = yes }} change_variable = {{ name = fu_{what} add = 1 }} }}"
                for what, lines in (("held", likes), ("broken", dislikes)) for t in lines]
    return join([
        "# Written by tools/godplay.py: what differs from god to god.",
        "# this = country, scope:fu_god: how many things that the god likes and dislikes hold there (fu_held, fu_broken)",
        block("fu_weigh_deeds", "set_variable = { name = fu_held value = 0 }", "set_variable = { name = fu_broken value = 0 }", *by_god(gods, weigh)),
        block("fu_give_patron_modifier", *by_god(gods, lambda g: [f"add_country_modifier = {{ modifier = fu_patron_{number(g)} years = -1 mode = replace }}"])),
        block("fu_take_patron_modifiers", *(f"if = {{ limit = {{ has_country_modifier = fu_patron_{number(g)} }} remove_country_modifier = fu_patron_{number(g)} }}"
                                            for g in gods)),
    ])


def triggers(gods):
    friend = [block("AND", f"scope:fu_god = {key(g)}", block(
        "any_country_at_war_with", block("religion", "has_variable = fu_head", "var:fu_head = { save_temporary_scope_as = fu_other }"), f"NOT = {{ scope:fu_other = {key(g)} }}",
        f'"global_variable_map(fu_opinion_{number(g)}|scope:fu_other)" >= 60')) for g in gods]
    return join(["# Written by tools/godplay.py.", "# this = country: at war with a country whose head god is a friend of scope:fu_god",
                 block("fu_fights_a_friend", "at_war = yes", block("OR", *friend))])


def modifiers(gods):
    """The secondary religious modifier, of the patron (SPEC 5.7). The main one is in the faith (faith_modifier)."""
    known, data = religion.aspects(), religion.load("religious_modifiers")
    return static_modifiers({f"fu_patron_{number(g)}": (
        "country", {"en": f"Patron: {god['name']['en']}", "ru": f"Покровитель: {god['name']['ru']}"},
        {"en": f"{god['name']['en']} was chosen from the gods of the faith and keeps an eye on us. This is what the eye does.",
         "ru": f"{god['name']['ru']}: наш выбор среди богов веры. За нами присматривают, и вот что от этого бывает."},
        religion.modifier(god["aspects"], known, data)) for g, god in gods.items()})


def faith_modifier(faith, gods):
    """The main religious modifier, of the head of the pantheon, for every country of the faith."""
    return religion.modifier(gods[faith["head"]]["aspects"], religion.aspects(), religion.load("religious_modifiers"))


# --- the first day -------------------------------------------------------------------------------

def people(data):
    """{tag: Counter of the thousands of people of each faith}"""
    out = defaultdict(Counter)
    for v in data["locations"].values():
        if "owner" in v:
            for _, size, _, faith, *_ in v["pops"]:
                out[v["owner"]][faith] += size
    return out


def parts(god, faith, patron=None):
    """The part of a god in what the believers of a faith give (SPEC 5.1)."""
    p = content.load("power")["power"]["parts"]
    total = len(faith["gods"]) * p["god"] + p["head"] + (p["patron"] if patron else 0)
    return (p["god"] + p["head"] * (god == faith["head"]) + p["patron"] * (god == patron)) / total


def incomes(data, world):
    """{god: power a year} in 1337, without what the countries do."""
    gods, faiths = {g["id"]: g for g in world["gods"]}, {f["id"]: f for f in world["faiths"]}
    out, scale = Counter(dict.fromkeys(gods, 0)), content.load("power")["power"]["per_million"]
    for tag, believers in people(data).items():
        c = data["countries"].get(tag, {})
        for f, n in believers.items():
            faith = faiths.get(f)
            for g in faith["gods"] if faith else []:
                out[g] += scale * n / 1000 * gods[g]["audience"] * parts(g, faith, c.get("patron") if f == c.get("faith") else None)
    return out


def first_day(data, world):
    """Effects: the maps of the gods, the marks of the faiths and the patrons of the countries."""
    import castworld
    import custombook
    import mightybook
    import riftbook
    import simworld
    import sites
    import temperbook
    p, lives = content.load("power")["power"], content.load("lifestyles")["lifestyles"]
    out = ["set_global_variable = { name = fu_first_year value = current_year }"]
    income = incomes(data, world)
    for g in world["gods"]:
        i = g["id"]
        out += [f"add_to_global_variable_list = {{ name = fu_gods target = {key(i)} }}", put("fu_ids", i, f"flag:{i}"),
                put("fu_power", i, round(max(p["least_pool"] / 2, income[i] * p["years_at_start"]), 2)), put("fu_income", i, 0), put("fu_gifts", i, 0),
                put("fu_last_income", i, round(income[i], 2)), put("fu_own", i, 0), put("fu_busy", i, 0), put("fu_holiness", i, 0), put("fu_whims", i, temperbook.whim(g["aspects"])), put("fu_audience", i, round(100 * g["audience"], 2))]
        if g["esoteric"]:
            out.append(f"add_to_global_variable_list = {{ name = fu_esoteric target = {key(i)} }}")
        out += [put(f"fu_opinion_{number(i)}", other, round(v, 2)) for other, v in world["relations"][i].items()]
    for f in world["faiths"]:
        out.append(block(f"religion:fu_{f['id']}", f"set_variable = {{ name = fu_id value = flag:{f['id']} }}",
                         f"set_variable = {{ name = fu_head value = {key(f['head'])} }}",
                         f"set_variable = {{ name = fu_number_of_gods value = {len(f['gods'])} }}",
                         "set_variable = { name = fu_temple_life value = yes }" if "monthly_religious_influence" in lives[f["lifestyle"]]["modifiers"] else ""))
    out += [f"religion:fu_{f} = {{ set_variable = {{ name = fu_id value = flag:{f} }} }}" for f in content.load("outcasts")["faiths"]]
    out += [f"c:{tag} = {{ fu_set_patron = {{ god = {key(c['patron'])} }} }}" for tag, c in data["countries"].items() if c.get("patron")]
    faiths, f = {x["id"]: x for x in world["faiths"]}, content.load("power")["favour"]
    for tag, c in data["countries"].items():            # nobody starts with more than half of the scale: the first day is a new age
        mine = min(c["currencies"].get("religious_influence", 0), f["new_age"])
        if c.get("patron") and mine:
            others = [f"fu_add_favour_of = {{ god = {key(g)} amount = {round(mine * f['others_at_start'], 2)} }}" for g in faiths[c["faith"]]["gods"] if g != c["patron"]]
            out.append(block(f"c:{tag}", f"fu_add_favour = {{ amount = {round(mine, 2)} }}", *others))
    return out + castworld.first_day(data) + mightybook.first_day(data) + sites.first_day(data, world) + riftbook.first_day(world, simworld.load(data["seed"])[0]["relations"]) + custombook.first_day(data, world)


def favour_texts():
    """What a window says when favour is given, taken or asked for. Script cannot put a number into a text, so each amount has its own."""
    prices = {t["favour"] for t in content.load("power")["tiers"].values()}
    out, now = {}, "[Player.MakeScope.ScriptValue('fu_favour')|0]"
    for n in sorted(prices | {5, 10, 15, 20, 100}):
        out[f"fu_favour_plus_{n}"] = {"en": f"The favour of our patron grows by #G {n}#!", "ru": f"Милость покровителя растёт на #G {n}#!"}
        out[f"fu_favour_minus_{n}"] = {"en": f"The favour of our patron falls by #R {n}#!", "ru": f"Милость покровителя падает на #R {n}#!"}
        out[f"fu_favour_needed_{n}"] = {"en": f"The favour of our patron is at least {n} (now {now})", "ru": f"Милость покровителя не меньше {n} (сейчас {now})"}
    return out


def files(data, world):
    import bloodbook
    import castbook
    import castworld                        # both use this module
    import custombook
    import deedbook
    import demandbook
    import mightybook
    import movebook
    import riftbook
    import sites
    import spherebook
    import temperbook
    gods = {g["id"]: g for g in world["gods"]}
    script, texts = modifiers(gods)
    return {EFFECTS: effects(gods), TRIGGERS: triggers(gods), "in_game/common/script_values/fu_gods.txt": values(),
            "main_menu/common/static_modifiers/fu_patrons.txt": script, **loc_file("fu_patrons", texts),
            **castbook.files(world), **temperbook.files(world), **castworld.files(data, world), **mightybook.files(data, world), **sites.files(data, world), **demandbook.files(world), **deedbook.files(world), **spherebook.files(world), **riftbook.files(world), **movebook.files(), **bloodbook.files(), **custombook.files(world),
            **loc_file("fu_play", {**content.load("play_texts"), **favour_texts()})}
