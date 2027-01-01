"""The 86 customs as religious aspects of the game (SPEC 5.9, PLAN 6.9a). Numbers and texts: data/customs.yaml; the ten things that a custom can open
and what happens once a year: mod_src/play/.../fu_customs.txt.

The window and the three actions are those of the game; mod_src/play/vanilla rules in mod_src/common/vanilla.yaml (category `customs`) give them our prices and conditions.
"""
import random
from functools import cache

import content
import mapdata
import religion
from blocks import block, join, loc_file

NONE = {"faith_apostate"}               # necromancers have movements instead
BLOOD = "faith_blood"
SATISFACTION = {"nobles", "clergy", "burghers", "peasants"}
C = "in_game/common"
FAR = 4                                 # so many places from the capital must the land reach before a governor is worth it


@cache
def table():
    return content.load("customs")


def ref(key):
    return f"religious_aspect:fu_cu_{key}"


def side(value):
    """(name of the pair, -1 for its first value or 1 for its second)"""
    first = {**dict(religion.PAIRS), **religion.LATER}
    return (f"{value}_vs_{first[value]}", -1) if value in first else next((f"{a}_vs_{b}", 1) for a, b in first.items() if b == value)


def offers(world):
    """{faith: [customs]}: both of its way of life and some of each sphere of its gods, first those that pull to different sides."""
    import spherebook
    customs, spheres, out = table()["customs"], spherebook.spheres_of(world), {}
    for f in world["faiths"]:
        mine = sorted(set().union(*(spheres[g] for g in f["gods"])))
        each, rng = 5 if len(mine) <= 3 else 3 if len(mine) <= 5 else 2, random.Random(f"{world.get('seed', 1)} customs {f['id']}")
        chosen = [k for k, c in customs.items() if c["group"] == f["lifestyle"]]
        seen = {v for k in chosen for v in customs[k]["pulls"]}
        for s in mine:
            left = [k for k, c in customs.items() if c["group"] == s]
            rng.shuffle(left)
            for _ in range(each):
                best = max(left, key=lambda k: sum(v not in seen for v in customs[k]["pulls"]))
                left.remove(best)
                chosen.append(best)
                seen |= set(customs[best]["pulls"])
        out[f["id"]] = chosen
    return out | {BLOOD: [k for k, c in customs.items() if c["group"] == "vampires"]}


def slots(faith):
    """How many customs the faith ever allows, for the definition of the religion."""
    return 0 if faith in NONE else len(table()["rules"]["slots"]["vampires" if faith == BLOOD else "normal"])


def weight(custom, values):
    """Twice the chance for each pull on whose side the country already is, half for each on whose other side it is."""
    out = 1.0
    for pull in custom["pulls"]:
        pair, sign = side(pull)
        out *= 2 if values.get(pair, 0) * sign > 0 else 0.5 if values.get(pair, 0) * sign < 0 else 1
    return out


def may_have(key, government):
    return key != "cradle_lots" or government == "monarchy"


def wide(data):
    """Countries whose own land reaches FAR places or more from the capital."""
    land, own, out = mapdata.locations(), {}, set()
    for place, v in data["locations"].items():
        own.setdefault(v.get("owner"), set()).add(place)
    for tag, c in data["countries"].items():
        edge = seen = {c["capital"]} & own.get(tag, set())
        for _ in range(FAR):
            edge = {b for a in edge if a in land for b in land[a]["neighbours"]} & own.get(tag, set()) - seen
            seen = seen | edge
        if edge:
            out.add(tag)
    return out


def at_start(data, world):
    """{tag: the custom of 1337}"""
    can, customs, out, large = offers(world), table()["customs"], {}, wide(data)
    for tag, c in data["countries"].items():
        keys = [k for k in can.get(c["faith"], []) if may_have(k, c["government"]["type"]) and (k != "door_kin" or tag in large)]
        if keys:
            rng = random.Random(f"{data['seed']} custom of {tag}")
            out[tag] = rng.choices(keys, [weight(customs[k], c["government"]["values"]) for k in keys])[0]
    return out


def remembered(data):
    """{tag: [administration, diplomacy, military]} of the last ruler of the history who reigned 10 years or more."""
    year, out = lambda date: int(str(date).split(".")[0]), {}
    for tag, c in data["countries"].items():
        for term in c["government"].get("terms", []):
            skills = data["characters"].get(term.get("character"), {}).get("skills")
            if skills and term.get("start") and term.get("end") and year(term["end"]) - year(term["start"]) >= 10:
                out[tag] = skills
    return out


def first_day(data, world):
    memory = [f"c:{tag} = {{ {' '.join(f'set_variable = {{ name = fu_last_{a} value = {n} }}' for a, n in zip(('adm', 'dip', 'mil'), skills))} }}" for tag, skills in remembered(data).items()]
    return memory + [f"c:{tag} = {{ fu_take_custom = {{ custom = {ref(k)} }} }}" for tag, k in at_start(data, world).items()]


def opinions():
    """{number: {number: points}}"""
    data, out = table()["opinions"], {n: {} for n in range(1, 87)}
    for kind in ("excludes", "dislike", "like"):
        for a, b in data[kind]:
            out[a][b] = out[b][a] = data["sizes"][kind]
    for a, b in data["dislikes"]:
        out[a][b] = data["sizes"]["dislikes"]
    return out


def aspects(world):
    data, can, think = table(), offers(world), opinions()
    customs = data["customs"]
    by_no, out = {c["number"]: k for k, c in customs.items()}, []
    for key, c in customs.items():
        n = c["number"]
        enemies = {by_no[b if a == n else a] for a, b in data["opinions"]["excludes"] if n in (a, b)}
        enemies |= {k for k, x in customs.items() if x["group"] == c["group"] and k != key}
        numbers = {m: v for m, v in religion.effects_of(c, data).items() if m != "deeds"} | {f"monthly_towards_{v}": data["pull"] for v in c["pulls"]}
        if key == "cradle_lots":
            numbers["global_nobles_estate_power"] = -0.2        # part of what it opens
        out.append(block(
            f"fu_cu_{key}", *(f"religion = fu_{f}" for f, keys in can.items() if key in keys),
            block("enabled", block("NOR", *(f"has_religious_aspect = {ref(k)}" for k in customs if k in enemies)),
                  "government_type = government_type:monarchy" if key == "cradle_lots" else ""),
            block("modifier", *(f"{m} = {v}" for m, v in numbers.items())),
            block("opinions", *(f"fu_cu_{by_no[x]} = {v}" for x, v in sorted(think[n].items())))))
    return join(out)


def lacks(custom):
    """Conditions of a country that should not take a custom with this bad number."""
    out = []
    for m in custom["costs"]:
        if m == "tax_income_efficiency":
            out.append("num_loans > 0")
        elif m.endswith("_estate_target_satisfaction") and m.split("_")[0] in SATISFACTION:
            e = f"estate_type:{m.split('_')[0]}_estate"
            out.append(f"any_estate = {{ estate_type = {e} satisfaction < 0.4 }}")
        elif m == "global_estate_target_satisfaction":
            out += [f"any_estate = {{ estate_type = estate_type:{e}_estate satisfaction < 0.4 }}" for e in sorted(SATISFACTION)]
    return out


def script(world):
    """Values, triggers and effects that go through all customs."""
    data = table()
    customs = data["customs"]
    weights, drops, deeds, gone, log = [], [], [], [], []
    can = offers(world)
    for key, c in customs.items():
        factors, against = [], []
        for pull in c["pulls"]:
            pair, sign = side(pull)
            here, there = (f"societal_value:{pair} {'<' if s < 0 else '>'} 0" for s in (sign, -sign))
            factors += [block("if", f"limit = {{ {here} }}", "multiply = 2"), block("else_if", f"limit = {{ {there} }}", "multiply = 0.5")]
            against.append(f"societal_value:{pair} {'>' if sign < 0 else '<'} {-sign * 50}")
        if c["pulls"] and any(v in data["later"] for v in c["pulls"]):
            factors = [f for f, v in zip(factors, [v for v in c["pulls"] for _ in "ab"]) if v not in data["later"]]
            against = []
        bad = lacks(c) + (["NOT = { any_owned_location = { fu_far_from_capital = yes } }"] if key == "door_kin" else [])
        weights.append(block("if", f"limit = {{ scope:target = {ref(key)} }}", "add = 10", *factors, block("if", f"limit = {{ {block('OR', *bad)} }}", "multiply = 0") if bad else ""))
        if len(against) == 2:
            drops.append(block("AND", f"scope:existing_religious_aspect = {ref(key)}", *against))
        if "deeds" in c["gives"]:
            deeds.append(block("if", f"limit = {{ has_religious_aspect = {ref(key)} }}", f"change_variable = {{ name = fu_custom_deeds add = {religion.effects_of(c, data)['deeds']} }}"))
        home = [f"religion = religion:fu_{f}" for f, keys in can.items() if key in keys]
        gone.append(block("if", f"limit = {{ has_religious_aspect = {ref(key)} {block('NOR', *home) if home else ''} }}", f"remove_religious_aspect = {ref(key)}",
                          f"set_global_variable = {{ name = fu_log_m value = flag:{key} }}", "fu_log_custom_change = { what = gone }"))
        log.append(block("if", f"limit = {{ has_religious_aspect = {ref(key)} }}", f"set_global_variable = {{ name = fu_log_m value = flag:{key} }}", "fu_log_custom_change = { what = keeps }"))
    name = [block("if", f"limit = {{ $custom$ = {ref(k)} }}", f"set_global_variable = {{ name = fu_log_m value = flag:{k} }}") for k in customs]
    note = "# Written by tools/custombook.py from data/customs.yaml."
    return {
        "script_values": join([note, "# root or this = country, scope:target = a custom: how much a computer wants it",
                               block("fu_weight_of_custom", "value = 0", block("scope:actor", *weights, "if = { limit = { stability < 30 } multiply = 0 }"),
                                     "if = { limit = { scope:actor = { stability >= 30 } } multiply = { value = { 60 140 } divide = 100 } }")]),
        "scripted_triggers": join([note, block("fu_custom_pulls_the_wrong_way", block("OR", *drops))]),
        "scripted_effects": join([note, block("fu_count_custom_deeds", "set_variable = { name = fu_custom_deeds value = 0 }", *deeds), block("fu_lose_foreign_customs", *gone),
                                  block("fu_name_custom", *name), block("fu_log_all_customs", *log)])}


def problems():
    """The table itself is checked by tools/religion.py."""
    known = religion.names("modifiers", "Tag: ")
    return religion.custom_problems(table(), religion.load("religious_modifiers"), known)


def files(world):
    texts = {}
    for key, c in table()["customs"].items():
        tells = c.get("opens", {}).get("tells")
        texts |= {f"fu_cu_{key}": c["name"], f"fu_cu_{key}_desc": {lang: c["text"][lang].strip() + (f"\\n\\n{tells[lang]}" if tells else "") for lang in ("en", "ru")}}
    return {f"{C}/religious_aspects/fu_customs.txt": aspects(world), **{f"{C}/{folder}/fu_customs_world.txt": text for folder, text in script(world).items()}, **loc_file("fu_customs", texts)}
