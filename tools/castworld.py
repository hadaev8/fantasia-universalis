"""Script for the miracles that depends on the world: who likes whom, holy sites, vanished peoples, goods, values of a society, marks.

files(data, world) returns {path in the mod: text}. The miracles themselves: tools/castbook.py.
"""
import re

import castbook
import content
import godplay
import peoples
import religion
from paths import GAME_DIR
from blocks import block, chain, join, loc_file, modifiers, static_modifiers

FRIEND, FOE = 30, -30                      # what one god thinks of another, from -100 to 100 [P]
NAMES = 40                                 # names for the miracle "names": play_texts.yaml, fu_renamed_<n>
VALUES = [f"{a}_vs_{b}" for a, b in religion.PAIRS]     # the values of a society that are open from the start


SIDES = {"centralization_vs_decentralization": "Централизация или децентрализация", "traditionalist_vs_innovative": "Старое или новое",
         "spiritualist_vs_humanist": "Духовное или человеческое", "aristocracy_vs_plutocracy": "Аристократия или плутократия",
         "serfdom_vs_free_subjects": "Крепостные или свободные", "belligerent_vs_conciliatory": "Воинственность или миролюбие",
         "quality_vs_quantity": "Качество или количество", "offensive_vs_defensive": "Нападение или оборона", "land_vs_naval": "Суша или море",
         "capital_economy_vs_traditional_economy": "Деньги или обычай", "individualism_vs_communalism": "Каждый за себя или все вместе"}


def feelings(gods, relations):
    """Triggers, this = a god, scope:actor = a country: what the god thinks of the patron of the country."""
    def of(fits):
        rows = []
        for g in gods:
            others = [o for o, v in relations[g].items() if fits(v)]
            if others:
                rows.append(block("AND", f"this = {godplay.key(g)}", block("OR", *(f"scope:actor.var:fu_patron = {godplay.key(o)}" for o in others))))
        return rows or ["always = no"]
    has = "scope:actor = { has_variable = fu_patron }"
    return [block("fu_likes_the_patron", has, block("OR", *of(lambda v: v >= FRIEND))), block("fu_hates_the_patron", has, block("OR", *of(lambda v: v <= FOE)))]


def sphere(god, known):
    return religion.two_spheres(god["aspects"], known)[0]


def lost_peoples(data):
    """[(place, culture)] of the peoples without a living member that once had a home on the map."""
    alive, last = {(p[2], p[5]) for v in data["locations"].values() for p in v["pops"]}, {}
    for p in data["peoples"]:
        race, n = p["slot"].rsplit("_", 1)
        if (race, int(n)) not in alive and p.get("ended") and p["home"] in data["locations"] and int(n) <= peoples.slots().get(race, 0):
            last[p["home"]] = peoples.key(race, int(n))        # the later one of two at the same place
    return sorted(last.items())


def goods_of(data):
    return sorted({v["good"] for v in data["locations"].values() if v["good"]})


def advances():
    """Keys of the common advances, which no country has for itself, from the oldest age on."""
    out = []
    for f in sorted((GAME_DIR / "in_game/common/advances").glob("[0-3]_*.txt")):
        text = re.sub(r"#.*", "", f.read_text(encoding="utf-8-sig"))
        for m in re.finditer(r"^(\w+) = \{(.*?)^\}", text, re.M | re.S):
            if not re.search(r"\b(?:potential|for|government|country_type|starting_technology_level)\s*=", m[2]):
                out.append(m[1])
    return out


def learning():
    """(effects, triggers, custom texts): what takes any advance has to name all of them, since the game accepts no variable there."""
    a = advances()
    can = lambda x: f"can_research_advance = {x}"  # noqa: E731
    others = "NOT = {{ var:fu_door_{} ?= flag:{} }}"
    effects = [
        block("fu_learn_random", block("random_list", *(f"1 = {{ trigger = {{ {can(x)} }} research_advance = advance_type:{x} }}" for x in a))),
        block("fu_learn_from_target", block("random_list", *(
            f"1 = {{ trigger = {{ {can(x)} scope:target = {{ has_advance = {x} }} }} research_advance = advance_type:{x} }}" for x in a))),
        block("fu_offer_one", block("random_list", *(
            f"1 = {{ trigger = {{ {can(x)} {' '.join(others.format(n, x) for n in (1, 2, 3))} }} set_variable = {{ name = fu_door_$n$ value = flag:{x} }} }}" for x in a))),
        block("fu_open_door", *chain([block("if", f"limit = {{ var:fu_door_$n$ = flag:{x} }}", f"research_advance = advance_type:{x}") for x in a]))]
    triggers = [block("fu_has_an_advance_to_learn", block("OR", *map(can, a))),
                "# this = country: does it know something that scope:actor could learn now?",
                block("fu_knows_more_than_actor", block("OR", *(f"AND = {{ has_advance = {x} scope:actor = {{ {can(x)} }} }}" for x in a)))]
    names = [block(f"GetFuDoor{n}", "type = country", *(block("text", f"localization_key = {x}", f"trigger = {{ var:fu_door_{n} ?= flag:{x} }}") for x in a),
                   block("text", "localization_key = fu_said_nothing", "fallback = yes")) for n in (1, 2, 3, 4)]
    return effects, triggers, names


def marks():
    out, texts = [], {}
    for s, m in content.load("marks")["marks"].items():
        out.append(block(f"fu_mark_{s}", f"category = {m['category']}", "chance = { base = 0 }", modifiers("modifier", m["modifier"])))
        texts[f"fu_mark_{s}"] = m["name"]
        texts[f"desc_fu_mark_{s}"] = {"en": "A mark of the god. For life.", "ru": "Метка бога. На всю жизнь."}
        texts[f"fu_mark_{s}_die_desc"] = {"en": "The mark went out like a lamp.", "ru": "Метка погасла, как лампа."}
        texts[f"fu_mark_{s}_born_with"] = {"en": "was marked by a god.", "ru": "был отмечен богом."}
    return join(out), texts


def what_was_said(miracles):
    """What fu_say has written down, as a text (the window fu_choice.9)."""
    flags = [k.removeprefix("fu_said_") for k in content.load("play_texts") if k.startswith("fu_said_")]
    flags = [x for x in flags if x not in ("title", "desc", "nothing")]
    rows = [block("text", f"localization_key = {text}", f"trigger = {{ has_variable = fu_said var:fu_said = flag:{flag} }}")
            for flag, text in [*((x, f"fu_said_{x}") for x in flags), *((f"m_{m}", f"fu_told_{m.split('__')[0]}") for m in miracles)]]
    return join([block("GetFuSaid", "type = country", *rows, block("text", "localization_key = fu_said_nothing", "fallback = yes"))])


def first_day(data):
    return [f"location:{place} = {{ set_variable = {{ name = fu_lost_people value = culture:{culture} }} }}" for place, culture in lost_peoples(data)]


def files(data, world):
    known, gods = religion.aspects(), {g["id"]: g for g in world["gods"]}
    goods, spheres = goods_of(data), religion.TITLES
    head = "# Written by tools/castworld.py."
    learn, can_learn, doors = learning()
    mark = [block("if", f"limit = {{ {' '.join(['OR = {', *(f'root.var:fu_patron = {godplay.key(g)}' for g, x in gods.items() if sphere(x, known) == s), '}'])} }}",
                  f"add_trait = trait:fu_mark_{s}") for s in spheres if any(sphere(x, known) == s for x in gods.values())]
    effects = [
        head, "# this = character of the country root: the mark of the first sphere of its patron, if the person has none (data/marks.yaml)",
        block("fu_give_mark_of_patron", block("if", "limit = { fu_has_a_mark = no root = { has_variable = fu_patron } }", *chain(mark))),
        "# this = location: its market wants what it gives, var:fu_horses says how much",
        block("fu_demand_for_good", "save_scope_as = fu_place", *chain([block(
            "if", f"limit = {{ raw_material = goods:{g} }}",
            f"market = {{ add_temporary_demand = {{ type = demand:fu_wanted_{g} months = 60 scale = scope:fu_place.var:fu_horses }} }}") for g in goods])),
        "# this = location",
        block("fu_take_a_name", *chain([block("if", f"limit = {{ global_var:fu_names_given = {n} }}", f"rename_location = fu_renamed_{n}")
                                                for n in range(1, NAMES + 1)])),
        "# this = country",
        block("fu_one_value_anew", block("random_list", *(f"1 = {{ set_societal_value = {{ type = {v} value = {n} }} }}" for v in VALUES for n in (-60, 60)))),
        block("fu_write_value", *chain([block("if", f"limit = {{ var:fu_page = flag:{v} }}", f"set_societal_value = {{ type = {v} value = $value$ }}")
                                                for v in VALUES])),
    ]
    triggers = [head, "# this = god, scope:actor = country", *feelings(gods, world["relations"]),
                "# this = character", block("fu_has_a_mark", block("OR", *(f"has_trait = fu_mark_{s}" for s in spheres)))]
    effects += learn
    triggers += can_learn
    pages = [block("fu_choice.2", "type = country_event", "title = fu_choice_page_title", "desc = fu_choice_page", "outcome = neutral",
                   "illustration_tags = { 10 = interior }", *(block("option", f"name = fu_page_{v}", f"set_variable = {{ name = fu_page value = flag:{v} }}",
                                                                    "trigger_event_non_silently = { id = fu_choice.5 }") for v in VALUES))]
    trait, texts = marks()
    names = content.load("spheres")["spheres"]
    for s in spheres:
        texts[f"fu_site_{s}"] = {"en": f"Holy place of {names[s]['en']}", "ru": f"Святое место: {names[s]['ru']}"}
        texts[f"fu_site_{s}_desc"] = {"en": "A god was here, and it can still be felt.", "ru": "Здесь был бог, и это до сих пор чувствуется."}
        texts[f"fu_site_of_{s}"] = {"en": f"Here Was a God ({names[s]['en']})", "ru": f"Здесь был бог ({names[s]['ru']})"}
    side = {"en": lambda v: v.replace("_vs_", " or ").replace("_", " ").capitalize(), "ru": lambda v: SIDES[v]}
    texts |= {f"fu_page_{v}": {lang: f(v) for lang, f in side.items()} for v in VALUES}
    texts |= {f"fu_wanted_{g}": {"en": "Something Everybody Needs", "ru": "То, что всем понадобилось"} for g in goods}
    script, words = static_modifiers({"fu_on_the_way": ("character", {"en": "On the Way", "ru": "В пути"}, {"en": "Nobody knows where exactly.", "ru": "Где именно, никто не знает."},
                                                        {"blocked_from_cabinet": True, "blocked_from_being_leader": True, "blocked_from_marriage": True})})
    texts |= words
    c = "in_game/common"
    return {f"{c}/scripted_effects/fu_miracles_world.txt": join(effects), f"{c}/scripted_triggers/fu_miracles_world.txt": join(triggers),
            f"{c}/traits/fu_marks.txt": trait, f"{c}/customizable_localization/fu_miracles.txt": what_was_said([castbook.key(m) for m in castbook.read()]) + join(doors),
            "in_game/events/fu_pages.txt": join(["namespace = fu_choice", *pages]),
            f"{c}/goods_demand/fu_wanted.txt": join(block(f"fu_wanted_{g}", f"{g} = 1", "hidden = yes", "category = special_demands") for g in goods),
            "main_menu/common/static_modifiers/fu_miracles_world.txt": script, **loc_file("fu_miracles_world", texts)}
