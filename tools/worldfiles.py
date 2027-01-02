"""Script files for what the generator made: races, languages, faiths and gods. Both builds use them.

Every function returns {path in the mod: text}. All keys begin with fu_.
"""
import yaml

import content
import endings
import goods
import names
import naming
import peoples
import tastes
from blocks import block, join, loc_file, modifiers, rgb, shade
from paths import ROOT
from rng import Rng
from worldgen import attitude

NAMES = {"male": 120, "female": 120, "dynasty": 100}        # of each race
ICONS = {"growth": "green", "death": "black", "elements": "blue", "paths": "brown", "order": "white", "change": "orange",
         "war": "red", "concord": "pink", "prosperity": "yellow", "knowledge": "white", "secrecy": "dark_blue",
         "fate": "purple", "feelings": "pink", "faith": "yellow"}
INFLUENCE = "monthly_religious_influence"
NEVER = "9999.1.1"                                          # a dormant faith; script enables it


def descriptions(world):
    """{god: {en, ru}} from worlds/<seed>/gods.yaml, for the gods that still have the name they were written for (PLAN 6.6b)."""
    file = ROOT / f"worlds/{world.get('seed')}/gods.yaml"
    if not file.exists():
        return {}
    told = yaml.safe_load(file.read_text(encoding="utf-8"))
    return {g["id"]: {lang: told[g["id"]][lang] for lang in content.LANGUAGES} for g in world["gods"] if told.get(g["id"], {}).get("of") == g["name"]["en"]}


# --- races --------------------------------------------------------------------------------------

def name_lists(lists):
    return [block(f"{kind}_names", " ".join(lists[kind])) for kind in NAMES] + [block("lowborn", " ".join(lists["dynasty"][:40]))]


def dialect_names(dialect, lists):
    """A distinct half of each race list, shared by both builds so the names in saves still work."""
    rng = Rng("names of", dialect)
    return {kind: sorted(pool, key=lambda _: rng.random())[:len(pool) // 2] for kind, pool in lists.items()}


def race_files(called=None, locations=None, views=None, slavers=(), wants=None):
    """called: {slot of a people, such as orc_2: (name, why it is called so)} after a history (worldnames.cultures); without
    it a people has the name of its race and a number. views: {slot: {slot: what it thinks of it}} at the end of a history.
    slavers: peoples with the habit of taking slaves (kinds.py). wants: {race: {good: times}}, for play only (tastes.py). In Russian the names are whole words, and the texts
    of the game get the stems from fu_stem_<number> (endings.py)."""
    races, generators = content.load("races")["races"], content.load("names")["races"]
    stems = {key: r["stem"][0].upper() + r["stem"][1:] for key, r in content.load("naming_words")["races"].items()}
    texts, languages, cultures, groups = {}, [], [], []
    bonuses = peoples.specialties(locations) if locations else {}
    desc = {k: r["desc"] for k, r in races.items()}
    for k, liked in (wants or {}).items():
        line = tastes.told(liked, why=tastes.table()["races"][k]["why"])
        desc[k] = {lang: f"{desc[k][lang]}\\n{line[lang]}" for lang in content.LANGUAGES}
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
        dialects = []
        groups.append(block(peoples.group(key), modifiers("country_modifier", race["modifiers"]),
                            modifiers("character_modifier", race.get("character")), modifiers("goods_demand_modifier", (wants or {}).get(key))))
        for n in range(1, peoples.slots()[key] + 1):
            culture = peoples.key(key, n)
            dialect = f"{culture}_dialect"
            dialects.append(block(dialect, *name_lists(dialect_names(dialect, lists))))
            cultures.append(block(culture, f"language = {dialect}",
                                  f"color = {rgb(shade(i + 1 + len(races) * n, sum(peoples.slots().values())))}",
                                  f"tags = {{ {' '.join(race['look'])} }}", f"culture_groups = {{ {peoples.group(key)} }}",
                                  modifiers("location_modifier", bonuses.get(culture)),
                                  modifiers("country_modifier", content.load("kinds")["slaves"]["habit"] if f"{key}_{n}" in slavers else None),
                                  modifiers("opinions", {f"fu_{k}": v for k, v in (views or {}).get(f"{key}_{n}", {}).items()})))
            given = (called or {}).get(f"{key}_{n}")
            name, why = given or ({lang: f"{race['name'][lang]} {n}" for lang in content.LANGUAGES}, None)
            texts[dialect] = {"en": name["en"] + " dialect", "ru": name["ru"] + "ий говор" if given else f"{stems[key]}ий говор {n}"}
            texts[culture] = {**name, "ru": name["ru"] + "ая"} if given else name      # whole on the map; the stem is for texts
            texts[f"{endings.STEM}{len(cultures) - 1}"] = name
            texts.update({f"{culture}_desc": {
                lang: " ".join([desc[key][lang], *([why[lang]] if why else []),
                                *([content.load("kinds")["slaves"]["desc"][lang]] if f"{key}_{n}" in slavers else [])])
                for lang in content.LANGUAGES}})
        languages.append(block(f"fu_{key}_language", f"color = {color}", *name_lists(lists), block("dialects", *dialects)))
        texts.update({f"fu_{key}_language": {**race["name"], "ru": stems[key] + "ий"}, peoples.group(key): {**race["name"], "ru": stems[key] + "ая"},
                      f"{peoples.group(key)}_desc": desc[key]})
    return {"in_game/common/languages/fu_languages.txt": join(languages),
            "in_game/common/culture_groups/fu_culture_groups.txt": join(groups),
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


def slavery(faith, gods):
    """Modifiers of a faith from the views of its gods (data/slavery.yaml)."""
    data, aspects = content.load("slavery"), content.aspects()
    said = []
    for g in sorted(faith["gods"], key=lambda g: g != faith["head"]):
        own = [a for a in gods[g]["aspects"] if a in data["aspects"]]
        if own:
            said.append(data["aspects"][max(own, key=lambda a: aspects[a]["price"])])
    if said[:1] == ["forbidden"]:
        return data["views"]["forbidden"]
    return {k: v for view in said if view != "forbidden" for k, v in data["views"][view].items()}


def creed(key, stem, number, group=""):
    """The adjective of a faith as a whole word for the map, and its stem for the texts that add an ending (endings.py)."""
    whole = {"en": stem["en"], "ru": stem["ru"] + naming.STEM_ENDINGS["f"]}
    return {f"{key}_ADJ": whole, **{f"{endings.CREED}{group}{k}": stem for k in (number, key)}}


def faith_files(world, awake=(), called=None, slaves=False, gift=None, wants=({}, {})):
    """slaves: write what the gods think of slavery, for play only.
    gift: function(faith, gods) for the religious modifier of the head of the pantheon, for play only (tools/godplay.py). Then favour is
    kept apart for each god, and religious influence is a resource of its own with a small income (SPEC 5.2).
    wants: {faith: {good: times}} for all believers and for the clergy, for play only (tastes.py).
    awake: faiths that slept in year 1 and are there from the first day of this build.
    called: {faith: (name, adjective, why it is called so)} after a history; without it the names of year 1."""
    import custombook
    gods = {g["id"]: g for g in world["gods"]}
    styles, heresies = content.load("lifestyles")["lifestyles"], content.load("heresies")["heresies"]
    outcasts, aspects = content.load("outcasts"), content.aspects()
    faiths, texts, religions = world["faiths"], {}, []
    called = called or {f["id"]: (f["name"], f["name"], None) for f in faiths}
    names_of = {k: v[0] for k, v in called.items()}
    speed = content.load("peoples")["assimilation"]             # slow between races, quick inside one (SPEC 3.2)
    fixed = {"global_pop_assimilation_speed_modifier": speed["faiths"]}
    never = {"global_pop_assimilation_speed_modifier": speed["never"]}
    for i, f in enumerate(faiths):
        opinions = {f"fu_{o['id']}": opinion(f, o, world["relations"]) for o in faiths if o is not f}
        opinions |= {f"fu_{k}": "enemy" for k in outcasts["faiths"]}
        life = dict(styles[f["lifestyle"]]["modifiers"])
        if gift:
            life[INFLUENCE] = round(life.get(INFLUENCE, 0) + content.load("power")["favour"]["influence"], 2)
        religions.append(block(
            f"fu_{f['id']}", f"color = {rgb(shade(i, len(faiths)))}", f"group = fu_{f['pantheon']}",
            "" if f["kind"] == "active" or f["id"] in awake else f"enable = {NEVER}", "has_religious_influence = yes", f"religious_aspects = {custombook.slots(f['id'])}" if gift else "",
            modifiers("definition_modifier", {**fixed, "maximum_religious_influence": 100, **goods.wants(f["id"]),
                                              **life,
                                              **(slavery(f, gods) if slaves else {}), **(gift(f, gods) if gift else {})}),
            modifiers("goods_demand_modifier", wants[0].get(f["id"])), modifiers("clergy_goods_demand_modifier", wants[1].get(f["id"])),
            block("opinions", *(f"{k} = {v}" for k, v in opinions.items() if v != "neutral")),
            "tags = { pagan_gfx }"))
        texts[f"fu_{f['id']}"], stem, why = called[f["id"]]
        texts |= creed(f"fu_{f['id']}", stem, i)
        desc = (heresies[f["heresy"]] if f["heresy"] else styles[f["lifestyle"]])["desc"]
        links = ", ".join(f"[ShowGodName('fu_{g}')]" for g in f["gods"])             # pointing at one tells what it feels for us
        liked = [w.get(f["id"]) for w in wants]
        bought = {lang: "\\n" + line if any(liked) else "" for lang, line in tastes.told(*liked).items()}
        texts[f"fu_{f['id']}_desc"] = {lang: (desc[lang] if why in (None, desc) else f"{desc[lang]} {why[lang]}") + bought[lang] + f"\\n{word}: {links}"
                                       for lang, word in [("en", "Gods"), ("ru", "Боги")]}
    for i, (key, f) in enumerate(outcasts["faiths"].items(), len(faiths)):
        religions.append(block(
            f"fu_{key}", f"color = {rgb(f['color'])}", "group = fu_godless", f"enable = {NEVER}" if f.get("dormant") and key not in awake else "",
            f"has_{f['currency']} = yes" if "currency" in f else "", f"religious_aspects = {custombook.slots(key)}" if gift and custombook.slots(key) else "",
            modifiers("definition_modifier", {**never, **f["modifiers"], **goods.wants(key)}),
            block("opinions", *(f"fu_{o['id']} = enemy" for o in faiths)), "tags = { pagan_gfx }"))
        texts |= {f"fu_{key}": f["name"], f"fu_{key}_desc": f["desc"], **creed(f"fu_{key}", naming.outcast_adjective(key), i)}

    groups = [block("fu_godless", f"color = {rgb([90, 50, 60])}")]
    texts["fu_godless"] = outcasts["group"]["name"]
    texts |= creed("fu_godless", naming.outcast_adjective("group"), 0, "group_")
    texts["fu_godless_desc"] = outcasts["group"]["desc"]
    for i, p in enumerate(world["pantheons"]):
        groups.append(block(f"fu_{p['id']}", f"color = {rgb(shade(i, len(world['pantheons'])))}"))
        head = gods[p["head"]]["name"]
        texts[f"fu_{p['id']}"], stem = naming.pantheon(head)
        texts |= creed(f"fu_{p['id']}", stem, i + 1, "group_")
        members = [names_of[f["id"]] for f in faiths if f["pantheon"] == p["id"] and f["kind"] == "active"]
        texts[f"fu_{p['id']}_desc"] = {
            "en": f"Faiths that honour {head['en']} as the head of the gods: {', '.join(m['en'] for m in members)}.",
            "ru": f"Веры, для которых глава богов — {head['ru']}: {', '.join(m['ru'] for m in members)}."}

    scripts, told = [], descriptions(world)
    for g in gods.values():
        scripts.append(block(
            f"fu_{g['id']}", f"icon = god_folk_{ICONS[main_sphere(g)]}", "is_female = yes" if g["female"] else "",
            *(f"religion = {{ religion = fu_{f['id']} name_key = fu_{g['id']} }}" for f in faiths if g["id"] in f["gods"])))
        texts[f"fu_{g['id']}"] = g["name"]
        look = {lang: f"{word}: {g['look'][lang]}. " if "look" in g else "" for lang, word in [("en", "Seen as"), ("ru", "Облик")]}
        texts[f"fu_{g['id']}_desc"] = told.get(g["id"]) or {lang: look[lang] + ". ".join(aspects[a]["name"][lang].strip("«»\"") for a in g["aspects"]) + "."
                                       for lang in content.LANGUAGES}
    return {"in_game/common/religions/fu_religions.txt": join(religions),
            "in_game/common/religion_groups/fu_religion_groups.txt": join(groups),
            "in_game/common/gods/fu_gods.txt": join(scripts),
            **loc_file("fu_faiths", texts)}
