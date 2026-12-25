"""Script files for what the generator made: races, languages, faiths and gods. Both builds use them.

Every function returns {path in the mod: text}. All keys begin with fu_.
"""
import colorsys

import content
import names
from rng import Rng
from worldgen import attitude

NAMES = {"male": 120, "female": 120, "dynasty": 100}        # of each race
ICONS = {"growth": "green", "death": "black", "elements": "blue", "paths": "brown", "order": "white", "change": "orange",
         "war": "red", "concord": "pink", "prosperity": "yellow", "knowledge": "white", "secrecy": "dark_blue",
         "fate": "purple", "feelings": "pink", "faith": "yellow"}
NEVER = "9999.1.1"                                          # a dormant faith; script enables it


def rgb(color):
    return "rgb {{ {} {} {} }}".format(*color)


def shade(i, n, light=0):
    """Colour i of n, far from its neighbours in the list."""
    hue = i * 0.618034 % 1
    r, g, b = colorsys.hsv_to_rgb(hue, 0.45 + 0.4 * (i * 7 % n) / n, 0.45 + 0.45 * ((i * 3 + light) % n) / n)
    return [round(255 * x) for x in (r, g, b)]


def block(name, *lines):
    """A script block; lines may hold blocks of their own."""
    body = "".join("\t" + x + "\n" for line in lines for x in line.split("\n") if x.strip())
    return f"{name} = {{\n{body}}}"


def modifiers(name, values):
    return block(name, *(f"{k} = {'yes' if v is True else v}" for k, v in values.items())) if values else ""


def join(blocks):
    return "\n".join(blocks) + "\n"


def loc_file(name, texts):
    """{path: text} for both languages from {key: {en, ru}}."""
    out = {}
    for lang, folder in [("en", "english"), ("ru", "russian")]:
        rows = "".join(' {}: "{}"\n'.format(k, v[lang].replace('"', "'")) for k, v in texts.items())
        out[f"main_menu/localization/{folder}/{name}_l_{folder}.yml"] = f"l_{folder}:\n{rows}"
    return out


# --- races --------------------------------------------------------------------------------------

def race_files():
    races, generators = content.load("races")["races"], content.load("names")["races"]
    texts, languages, cultures = {}, [], []
    for i, (key, race) in enumerate(races.items()):
        rng, lists = Rng("names of", key), {}
        for kind, count in NAMES.items():
            taken = {}
            while len(taken) < count:
                name = names.make(rng, generators[key], kind, taken)
                taken[name["en"]] = name
            prefix = "fu_dynasty_" if kind == "dynasty" else "fu_name_"
            lists[kind] = [prefix + n.lower() for n in taken]
            texts.update({prefix + n.lower(): v for n, v in taken.items()})
        color = rgb(shade(i, len(races)))
        languages.append(block(f"fu_{key}_language", f"color = {color}",
                               *(block(f"{kind}_names", " ".join(lists[kind])) for kind in NAMES),
                               block("lowborn", " ".join(lists["dynasty"][:40]))))
        cultures.append(block(f"fu_{key}", f"language = fu_{key}_language", f"color = {color}",
                              f"tags = {{ {' '.join(race['look'])} }}", modifiers("country_modifier", race["modifiers"]),
                              f"culture_groups = {{ fu_{key}_group }}",
                              "" if race["share"] else "suppress_no_pops_error = yes"))
        texts.update({f"fu_{key}": race["name"], f"fu_{key}_desc": race["desc"],
                      f"fu_{key}_language": race["name"], f"fu_{key}_group": race["name"],
                      f"fu_{key}_group_desc": race["desc"]})
    return {"in_game/common/languages/fu_languages.txt": join(languages),
            "in_game/common/culture_groups/fu_culture_groups.txt": join(f"fu_{k}_group = {{ }}" for k in races),
            "in_game/common/cultures/fu_cultures.txt": join(cultures),
            **loc_file("fu_races", texts)}


# --- faiths and gods ----------------------------------------------------------------------------

def opinion(one, other, relations):
    """What one faith thinks of another (SPEC 4.3). The other may answer differently: relations can be one-sided."""
    if one["pantheon"] == other["pantheon"]:
        if one["kind"] == other["kind"] == "successor" and one["head"] != other["head"]:
            # Sides of a schism (SPEC 8). Their gods have quarrelled by then, whatever they thought in year 1.
            return "enemy" if attitude(relations[one["head"]][other["head"]]) == "enemy" else "negative"
        return "negative" if "heresy" in (one["kind"], other["kind"]) else "kindred"
    if one["head"] == other["head"]:
        return "kindred"
    return attitude(relations[one["head"]][other["head"]])


def main_sphere(god):
    """The sphere of the god's dearest aspect."""
    aspects = content.aspects()
    return aspects[max(god["aspects"], key=lambda a: aspects[a]["price"])]["sphere"]


def faith_files(world, awake=()):
    """awake: faiths that slept in year 1 and are there from the first day of this build."""
    gods = {g["id"]: g for g in world["gods"]}
    styles, heresies = content.load("lifestyles")["lifestyles"], content.load("heresies")["heresies"]
    outcasts, aspects = content.load("outcasts"), content.aspects()
    faiths, texts, religions = world["faiths"], {}, []
    fixed = {"global_pop_assimilation_speed_modifier": -10}             # race never changes (SPEC 3.2)
    for i, f in enumerate(faiths):
        opinions = {f"fu_{o['id']}": opinion(f, o, world["relations"]) for o in faiths if o is not f}
        opinions |= {f"fu_{k}": "enemy" for k in outcasts["faiths"]}
        religions.append(block(
            f"fu_{f['id']}", f"color = {rgb(shade(i, len(faiths)))}", f"group = fu_{f['pantheon']}",
            "" if f["kind"] == "active" or f["id"] in awake else f"enable = {NEVER}", "has_religious_influence = yes",
            modifiers("definition_modifier", {**fixed, "maximum_religious_influence": 100,
                                              **styles[f["lifestyle"]]["modifiers"]}),
            block("opinions", *(f"{k} = {v}" for k, v in opinions.items() if v != "neutral")),
            "tags = { pagan_gfx }"))
        texts[f"fu_{f['id']}"] = texts[f"fu_{f['id']}_ADJ"] = f["name"]
        texts[f"fu_{f['id']}_desc"] = (heresies[f["heresy"]] if f["heresy"] else styles[f["lifestyle"]])["desc"]
    for key, f in outcasts["faiths"].items():
        religions.append(block(
            f"fu_{key}", f"color = {rgb(f['color'])}", "group = fu_godless", f"enable = {NEVER}" if f.get("dormant") and key not in awake else "",
            f"has_{f['currency']} = yes" if "currency" in f else "",
            modifiers("definition_modifier", {**fixed, **f["modifiers"]}),
            block("opinions", *(f"fu_{o['id']} = enemy" for o in faiths)), "tags = { pagan_gfx }"))
        texts |= {f"fu_{key}": f["name"], f"fu_{key}_ADJ": f["name"], f"fu_{key}_desc": f["desc"]}

    groups = [block("fu_godless", f"color = {rgb([90, 50, 60])}")]
    texts["fu_godless"] = texts["fu_godless_ADJ"] = outcasts["group"]["name"]
    texts["fu_godless_desc"] = outcasts["group"]["desc"]
    for i, p in enumerate(world["pantheons"]):
        groups.append(block(f"fu_{p['id']}", f"color = {rgb(shade(i, len(world['pantheons'])))}"))
        head = gods[p["head"]]["name"]
        texts[f"fu_{p['id']}"] = texts[f"fu_{p['id']}_ADJ"] = {
            "en": f"Pantheon of {head['en']}", "ru": f"Пантеон {names.genitive(head['ru'])}"}
        members = [f["name"] for f in faiths if f["pantheon"] == p["id"] and f["kind"] == "active"]
        texts[f"fu_{p['id']}_desc"] = {
            "en": f"Faiths that honour {head['en']} as the head of the gods: {', '.join(m['en'] for m in members)}.",
            "ru": f"Веры, для которых глава богов — {head['ru']}: {', '.join(m['ru'] for m in members)}."}

    scripts = []
    for g in gods.values():
        scripts.append(block(
            f"fu_{g['id']}", f"icon = god_folk_{ICONS[main_sphere(g)]}", "is_female = yes" if g["female"] else "",
            *(f"religion = {{ religion = fu_{f['id']} name_key = fu_{g['id']} }}" for f in faiths if g["id"] in f["gods"])))
        texts[f"fu_{g['id']}"] = g["name"]
        texts[f"fu_{g['id']}_desc"] = {lang: ". ".join(aspects[a]["name"][lang].strip("«»\"") for a in g["aspects"]) + "."
                                       for lang in content.LANGUAGES}
    return {"in_game/common/religions/fu_religions.txt": join(religions),
            "in_game/common/religion_groups/fu_religion_groups.txt": join(groups),
            "in_game/common/gods/fu_gods.txt": join(scripts),
            **loc_file("fu_faiths", texts)}
