"""Check the design of the religions and make a page to read, .run/religion.md.

    python tools/religion.py [--seed 1] [--worlds 200]

Reads religious_modifiers.yaml, mighty.yaml, holy_places.yaml, behaviour.yaml, customs.yaml, events.yaml and marks.yaml in data/. Needs no run of the game; with .run/docs it also looks up the modifiers and commands.
"""
import argparse
import json
import re
from collections import Counter
from functools import cache

import yaml

import modifier_list
from miracles import LONGEST, SCRIPT, TITLES, VAGUE
from paths import GAME_DIR, ROOT, RUN_DIR

PRICES = {1: 1, 2: 0.8, 3: 0.6, 4: 0.45, 5: 0.25}  # of an aspect, by its group (SPEC 4.1)
# The pairs of societal values that are open from the first day. The others open in ages 3 to 5.
PAIRS = [("centralization", "decentralization"), ("traditionalist", "innovative"), ("spiritualist", "humanist"), ("aristocracy", "plutocracy"),
         ("serfdom", "free_subjects"), ("belligerent", "conciliatory"), ("quality", "quantity"), ("offensive", "defensive"), ("land", "naval"),
         ("capital_economy", "traditional_economy"), ("individualism", "communalism")]
# Conditions that the script of the unmodded game uses, though its list of triggers lacks them
UNLISTED = {"societal_value", "is_allied_with", "modifier", "religion", "raw_material", "estate_power", "location_rank", "controller"}
# Commands that only move a number of the country. An event needs an option with something more: a place, a person, an army, another country
NUMBERS = {"add_estate_satisfaction", "add_gold", "add_country_modifier", "add_opinion", "change_societal_value", "add_stability", "add_legitimacy", "add_prestige",
           "add_war_exhaustion", "set_war_exhaustion", "add_inflation", "set_inflation", "add_army_tradition", "add_yearly_gold", "fu_win_favour", "fu_add_favour"}
# Land, a throne or a country changes: rules.heavy
HEAVY = {"change_location_owner", "abandon_location", "make_subject_of", "create_country_from_location", "cancel_subject", "relocate_market", "set_capital",
         "set_new_ruler", "set_new_foreign_ruler"}
LATER = {"outward": "inward", "mercantilism": "free_trade", "absolutism": "liberalism"}  # open in age 3, 4 and 5
# The most a country may have from its way of life, two gods and its customs together; literacy is counted in percent
CEILINGS = {"discipline": 0.05, "research_speed_modifier": 0.05, "land_morale_modifier": 0.1, "global_monthly_food_modifier": 0.15,
            "global_production_efficiency": 0.15, "tax_income_efficiency": 0.15, "global_max_literacy": 15, "global_migration_attraction": 0.15}
HANDED = "script"  # how `ai` begins where no computer takes a thing by itself (data/kinds_of_rewards.yaml)
SIZES = ("small", "medium", "large")
SAME_GAIN = 4  # customs of the 89 that may share their main gain
PLACE_CEILING = 0.4  # for one place (rewards), in shares
OPPOSITE = {**dict(PAIRS), **{b: a for a, b in PAIRS}}


def load(name):
    return yaml.safe_load((ROOT / f"data/{name}.yaml").read_text(encoding="utf-8"))


def opens_problems(key, opens, kinds):
    """opens: {kind, does, ai} of a thing that is no number."""
    kind = kinds.get(opens["kind"])
    if not kind:
        return [f"{key}: unknown kind of reward {opens['kind']}"]
    out = vague(key, opens, ["does", "ai"])
    if kind["computer"] == "script" and HANDED not in opens["ai"]:
        out.append(f"{key}: no computer takes a {opens['kind']} by itself, so the script has to give it")
    return out


def aspects():
    return {a["id"]: a for a in load("aspects")["aspects"]}


def names(log, start):
    """Names of the modifiers, effects or triggers that the game knows, or None without its lists."""
    path = RUN_DIR / "docs" / f"{log}.log"
    return set(re.findall(rf"(?m)^{start}(\w+)", path.read_text(encoding="utf-8-sig"))) if path.exists() else None


# ---------------------------------------------------------------- religious modifiers

def weights(god_aspects, known):
    """[(sphere, weight)] of a god, the heaviest first."""
    total, first = Counter(), {}
    for a in god_aspects:
        sphere = known[a]["sphere"]
        total[sphere] += PRICES[known[a]["group"]]
        first[sphere] = min(first.get(sphere, 999), known[a]["number"])
    return sorted(((s, round(w, 2)) for s, w in total.items()), key=lambda x: (-x[1], first[x[0]]))


def two_spheres(god_aspects, known):
    """The sphere of the number and that of the pull."""
    order = [s for s, _ in weights(god_aspects, known)]
    return order[0], order[1] if len(order) > 1 else order[0]


def modifier(god_aspects, known, data):
    number, pull = two_spheres(god_aspects, known)
    (name, size), towards = data["spheres"][number]["number"], data["spheres"][pull]["towards"]
    return {name: size, f"monthly_towards_{towards}": data["pull"]}


def of_country(head, patron, known, data):
    """All that a country gets from its gods. head, patron: lists of aspects."""
    out = Counter()
    for god in (head, patron):
        out.update(modifier(god, known, data))
    for a, b in PAIRS:  # what pulls to both sides comes to nothing
        a, b = f"monthly_towards_{a}", f"monthly_towards_{b}"
        both = min(out[a], out[b])
        out[a] -= both
        out[b] -= both
    return {k: round(v, 4) for k, v in out.items() if v}


def modifier_problems(data, known_modifiers=None):
    out, spheres = [], data["spheres"]
    out += [f"{s}: no religious modifier" for s in TITLES if s not in spheres]
    for what, values in (("number", [x["number"][0] for x in spheres.values()]), ("pull", [x["towards"] for x in spheres.values()])):
        out += [f"the {what} {v} stands {c} times" for v, c in Counter(values).items() if c > 1]
    for s, x in spheres.items():
        if x["towards"] not in OPPOSITE:
            out.append(f"{s}: {x['towards']} is not open from the start")
        if known_modifiers:
            out += [f"{s}: no modifier {m}" for m in (x["number"][0], f"monthly_towards_{x['towards']}") if m not in known_modifiers]
    return out


def world(seed):
    """(gods {id: god}, faiths {id: faith}, countries {tag: country}) of an exported world."""
    import simworld
    made, _ = simworld.load(seed)
    countries = json.loads((ROOT / f"worlds/{seed}/export/world.json").read_text(encoding="utf-8"))["countries"]
    return {g["id"]: g for g in made["gods"]}, {f["id"]: f for f in made["faiths"]}, countries


def modifier_report(seed, worlds, known, data):
    import worldgen
    lists = [[g["aspects"] for g in worldgen.make_gods(s) if not g["esoteric"]] for s in range(1, worlds + 1)]
    n = sum(map(len, lists))
    pairs = [[two_spheres(a, known) for a in w] for w in lists]
    print(f"religious modifiers of {n} gods of {worlds} worlds")
    print("  number:", ", ".join(f"{s} {c / n:.0%}" for s, c in Counter(p[0] for w in pairs for p in w).most_common()))
    print("  pull:  ", ", ".join(f"{s} {c / n:.0%}" for s, c in Counter(p[1] for w in pairs for p in w).most_common()))
    print(f"  both lines the same as another god of the world: {sum(c for w in pairs for c in Counter(w).values() if c > 1) / n:.0%}")
    if not (ROOT / f"worlds/{seed}/export/world.json").exists():
        return
    gods, faiths, countries = world(seed)
    kinds = Counter()
    for c in countries.values():
        head = faiths.get(c["faith"], {}).get("head")  # necromancers and vampires have no gods
        if head and c.get("patron"):
            got = of_country(gods[head]["aspects"], gods[c["patron"]]["aspects"], known, data)
            kinds["doubled" if head == c["patron"] else "two gods, a pull lost" if sum(k.startswith("monthly_towards") for k in got) == 0 else "two gods"] += 1
        else:
            kinds["without a patron"] += 1
    print(f"  world {seed}:", dict(kinds))


@cache
def shown():
    """How the game shows each modifier: {name: definition}, empty without the game."""
    out = {}
    for path in sorted((GAME_DIR / modifier_list.DEFINITIONS).glob("*.txt")):
        out |= modifier_list.definitions(modifier_list.read(path))
    return out


def size(modifier_name, value):
    """A bonus as a player reads it."""
    kind = shown().get(modifier_name, {})
    if kind.get("already_percent") == "yes":
        return f"{value:+g}%"
    return f"{round(value * 100, 3):+g}%" if kind.get("percent") == "yes" else f"{value:+g}"


def modifier_page(seed, known, data):
    out = ["## Religious modifiers", "",
           "Each god has one, with two lines: the number of its heaviest sphere and the pull of the second heaviest. "
           "The head of the pantheon gives it to every country of the faith, the patron to his own; patron = head gives the double.", "",
           "| Sphere | Number | Doubled | Pull | Why |", "|---|---|---|---|---|"]
    for s, x in data["spheres"].items():
        m, v = x["number"]
        out.append(f"| {TITLES[s]} | `{m}` {size(m, v)} | {size(m, 2 * v)} | {x['towards']} | {x['why']} |")
    out += ["", f"A pull moves the value by {data['pull']} a month, {data['pull'] * 12:g} a year, on the scale from -100 to 100; doubled by {data['pull'] * 24:g}."]
    if (ROOT / f"worlds/{seed}/export/world.json").exists():
        gods, _, countries = world(seed)
        patrons = Counter(c.get("patron") for c in countries.values())
        out += ["", f"The gods of world {seed}:", "", "| God | Spheres by weight | Number | Pull | Patron of |", "|---|---|---|---|---|"]
        for g in gods.values():
            (m, v), (pull, _) = modifier(g["aspects"], known, data).items()
            out.append(f"| {g['name']['en']} | {', '.join(f'{TITLES[s]} {w:g}' for s, w in weights(g['aspects'], known))} | `{m}` {size(m, v)} | "
                       f"{pull.removeprefix('monthly_towards_')} | {patrons[g['id']]} |")
    return out


# ---------------------------------------------------------------- mighty miracles

def vague(key, entry, parts):
    """Instructions that are too vague or too long."""
    out = []
    for part in parts:
        text = str(entry.get(part, ""))
        if word := VAGUE.search(text):
            out.append(f"{key}: {part} is vague: {word[0]}")
        if len(text) > LONGEST:
            out.append(f"{key}: {part} is longer than {LONGEST} signs")
    return out


def mighty_problems(data, known, miracles, commands=None):
    out, spheres = [], data["spheres"]
    out += [f"{s}: no mighty miracle" for s in TITLES if s not in spheres]
    out += [f"{a}: no twist" for a in known if a not in data["aspects"]] + [f"{a}: no such aspect" for a in data["aspects"] if a not in known]
    out += [f"{a}: unknown twist {t}" for a, t in data["aspects"].items() if t not in data["twists"]]
    out += [f"twist {t} is not used" for t in data["twists"] if t not in data["aspects"].values()]
    twice = Counter((known[a]["sphere"], t) for a, t in data["aspects"].items() if a in known)
    out += [f"twist {t} twice in {s}" for (s, t), c in twice.items() if c > 1]
    for t, x in data["twists"].items():
        out += vague(f"twist {t}", x, ["does"])
    main = {s: set() for s in TITLES}  # commands of the main effects of the plain miracles
    for a, m in miracles["miracles"].items():
        main[known[a]["sphere"]] |= {tuple(miracles["effects"][m["effects"][0]]["commands"])}
    for s, x in spheres.items():
        out += vague(s, x, ["does", "needs", "ai"])
        if len(x["sizes"]) != len(data["ages"]) or "{size}" not in x["does"]:
            out.append(f"{s}: a size for each age is missing")
        if any(set(c) & set(x["commands"]) for c in main[s]) and "differs" not in x:
            out.append(f"{s}: a bigger copy of a plain miracle of the sphere")
        if commands:
            out += [f"{s}: no command {c}" for c in x["commands"] if c not in commands | SCRIPT]
    titles = Counter(x["name"]["en"] for x in [*spheres.values(), *miracles["miracles"].values(), *miracles["common"].values()])
    out += [f"the name {n} stands {c} times" for n, c in titles.items() if c > 1]
    return out


def mighty_page(known, data):
    out = ["", "## Mighty miracles", "",
           "100 favour, one winner in the world in each age. The sphere says what happens, the age how large it is, the aspect what it costs. "
           "The winner picks one aspect of its patron. No reach is needed.", ""]
    for s, x in data["spheres"].items():
        out += [f"### {TITLES[s]}: {x['name']['en']} ({x['name']['ru']})", "", f"{x['does'].replace('{size}', '**[size]**')}.", "",
                "| " + " | ".join(map(str, data["ages"])) + " |", "|" + "---|" * len(data["ages"]), "| " + " | ".join(x["sizes"]) + " |", "",
                f"- **Needs:** {x['needs']}.", f"- **Computer:** {x['ai']}.",
                "- **Aspects:** " + "; ".join(f"{known[a]['name']['en']}: *{data['twists'][t]['name']['en']}*" for a, t in data["aspects"].items() if known[a]["sphere"] == s) + ".", ""]
    out += ["### The 15 twists", "", "| Twist | Kind | What it means | Aspects |", "|---|---|---|---|"]
    count = Counter(data["aspects"].values())
    out += [f"| **{x['name']['en']}**<br>{x['name']['ru']} | {x['kind']} | {x['does']}. | {count[t]} |" for t, x in data["twists"].items()]
    return out


# ---------------------------------------------------------------- holy places

def place_problems(data, known_modifiers=None):
    out, types, opens = [], data["sites"]["types"], data["sites"]["opens"]
    out += [f"{s}: {(s in types) + (s in opens)} types of holy site, not 1" for s in TITLES if (s in types) == (s in opens)]
    out += [x for s, o in opens.items() for x in opens_problems(s, o, load("kinds_of_rewards"))]
    out += [f"the site bonus {m} stands {c} times" for m, c in Counter(m for m, _ in types.values()).items() if c > 1]
    for s, (m, v) in types.items():
        if m.startswith("local_") and not m.endswith(("literacy", "attrition")) and v * 5 > PLACE_CEILING + 1e-9:
            out.append(f"{s}: a site of importance 5 gives {v * 5:.0%}, more than {PLACE_CEILING:.0%}")
    if set(data["sites"]["covers"]) != {1, 2, 3, 4, 5}:
        out.append("a site needs what it covers for each importance")
    out += [f"{b}: covers {x['covers']}" for b, x in data["buildings"].items() if x["covers"] not in ("province", "area")]
    for key, x in {**data["buildings"], "sites": data["sites"], "reach": data["reach"]}.items():
        out += vague(key, x, [k for k, v in x.items() if isinstance(v, str)])
    if known_modifiers:
        used = {m for m, _ in types.values()} | {m for b in data["buildings"].values() for m in b.get("modifiers", {})}
        out += [f"no modifier {m}" for m in sorted(used - known_modifiers)]
    return out


def place_page(data, religious):
    sites = data["sites"]
    out = ["", "## Holy places", "", "### Reach of a miracle", "", *(f"- {x}." for x in data["reach"].values()), "",
           "### Buildings", "", "| Building | Covers | Where | Gives |", "|---|---|---|---|"]
    for b in data["buildings"].values():
        out.append(f"| **{b['name']['en']}**<br>{b['name']['ru']}{'' if b['exists'] else '<br>*new*'} | the {b['covers']} | {b['where']}. | {b['gives']}. |")
    new = next(b for b in data["buildings"].values() if not b["exists"])
    out += ["", "The monastery:", "", f"- **Price:** {new['price']}.", f"- **Upkeep:** {new['upkeep']}.",
            "- **The place:** " + ", ".join(f"`{m}` {size(m, v)}" for m, v in new["modifiers"].items()) + ".", f"- **Its end:** {new['ends']}.", f"- **Computer:** {new['ai']}.",
            "", "### Holy sites", "", *(f"- **{title}:** {sites[k]}." for k, title in (("holy_to", "Holy to"), ("place", "The place"), ("owner", "The owner"), ("god", "The god"),
                                                                                         ("favour", "Favour"), ("lost", "If it is lost"), ("destroy", "Destroying it"), ("rule", "Rule"))),
            "- **Reach:** " + ", ".join(f"importance {k} the {v}" for k, v in sites["covers"].items()) + ".",
            "", "| Where a site comes from | Importance | World 1 |", "|---|---|---|", *(f"| {x['from']} | {x['importance']} | {x.get('in_world_1', 'in play')} |" for x in sites["sources"]),
            "", "| Sphere of the site | The place, for each point | At importance 5 | The owner |", "|---|---|---|---|"]
    for s, (m, v) in sites["types"].items():
        k, w = religious["spheres"][s]["number"]
        out.append(f"| {TITLES[s]} | `{m}` {size(m, v)} | {size(m, 5 * v)} | `{k}` {size(k, w / 2)} |")
    kinds = load("kinds_of_rewards")
    out += ["", "At the sites of four spheres stands a thing of its own in place of the number; the owner has his half of the religious modifier there too.", "",
            "| Sphere | What | Exactly | Computer |", "|---|---|---|---|",
            *(f"| {TITLES[s]} | **{o['name']['en']}**<br>{o['name']['ru']}<br>{kinds[o['kind']]['title']} | {o['does']}. | {o['ai']}. |" for s, o in sites["opens"].items())]
    return out


# ---------------------------------------------------------------- behaviour of the gods

def lines_of(god_aspects, known, data):
    """(likes, dislikes) of a god: all of its heaviest sphere, the first of its second."""
    first, second = two_spheres(god_aspects, known)
    likes, dislikes = ([x["does"] for x in data["spheres"][first][k]] for k in ("likes", "dislikes"))
    if second != first:
        likes, dislikes = likes + [data["spheres"][second]["likes"][0]["does"]], dislikes + [data["spheres"][second]["dislikes"][0]["does"]]
    return likes, dislikes


def deeds(data, likes=0, dislikes=0, monastery=False, sites=0, book=(), temple_life=False, customs=0):
    """What a year of a country is worth to its patron, before the share and the weight of the people."""
    f = data["favour"]
    total = (f["base"] + f["like"] * likes + f["dislike"] * dislikes + f["monastery"] * monastery + f["holy_site"] * min(sites, 2)
             + f["temple_life"] * temple_life + customs + sum(data["book"][x]["favour"] for x in book))
    return round(min(f["most"], max(f["least"], total)), 2)


def behaviour_problems(data, known, triggers=None):
    out, spheres = [], data["spheres"]
    out += [f"{s}: no behaviour" for s in TITLES if s not in spheres]
    said = Counter()
    for s, x in spheres.items():
        if (len(x["likes"]), len(x["dislikes"])) != (3, 2):
            out.append(f"{s}: not 3 likes and 2 dislikes")
        said.update({(k, line["does"]) for k in ("likes", "dislikes") for line in x[k]})
        for line in [*x["likes"], *x["dislikes"], x["counts"]]:
            out += vague(s, line, ["does"])
            if triggers:
                out += [f"{s}: no condition {c}" for c in line["check"] if c not in triggers | UNLISTED]
    out += [f"{n} spheres share: {text}" for (k, text), n in said.items() if n > 2]
    firsts = [x["likes"][0]["does"] for x in spheres.values()] + [x["dislikes"][0]["does"] for x in spheres.values()]
    out += [f"twice in the first place: {text}" for text, n in Counter(firsts).items() if n > 1]
    out += [f"{a}: no task" for a in known if a not in data["demands"]] + [f"{a}: no such aspect" for a in data["demands"] if a not in known]
    for a, (task, n) in data["demands"].items():
        if task not in data["tasks"]:
            out.append(f"{a}: unknown task {task}")
        elif ("N" in re.findall(r"\w+", data["tasks"][task]["does"])) != (n != ""):
            out.append(f"{a}: {task} {'needs a number' if n == '' else 'takes no number'}")
        elif task == "rite" and n not in OPPOSITE:
            out.append(f"{a}: {n} is not open from the start")
    out += [f"task {t} is not used" for t in data["tasks"] if t not in {t for t, _ in data["demands"].values()}]
    for t, x in data["tasks"].items():
        out += vague(f"task {t}", x, ["does", "half"])
        if triggers:
            out += [f"task {t}: no condition {c}" for c in x["check"] if c not in triggers | UNLISTED]
    for part in ("demand", "unasked"):
        out += vague(part, data[part], list(data[part]))
    return out


def task_of(aspect, data):
    task, n = data["demands"][aspect]
    return re.sub(r"\bN\b", str(n).replace("_", " "), data["tasks"][task]["does"])


def behaviour_page(known, data):
    f = data["favour"]
    out = ["", "## Behaviour of the gods", "", "### Favour of a year", "",
           f"Base {f['base']}; each like that holds {f['like']:+g}; each dislike that holds {f['dislike']:+g}; a monastery in the capital {f['monastery']:+g}; each own holy site "
           f"{f['holy_site']:+g}, at most 2; the way of life of the Temple {f['temple_life']:+g}; and the entries of the book. Never under {f['least']} or over {f['most']}. "
           "The sum is multiplied by the share of the patron and the weight of the people (SPEC 5.2).", "",
           "A god has all lines of its heaviest sphere, and the first like and the first dislike of its second.", "",
           "| Sphere | Likes | Dislikes | Counts |", "|---|---|---|---|"]
    for s, x in data["spheres"].items():
        rows = ["<br>".join(f"{i}. {line['does']}" for i, line in enumerate(x[k], 1)) for k in ("likes", "dislikes")]
        out.append(f"| {TITLES[s]} | {rows[0]} | {rows[1]} | {x['counts']['number']} {x['counts']['does']} |")
    out += ["", "### The book", "", "At most 3 entries for each country; a fourth takes the place of the oldest.", "", "| Entry | Favour a year | Years |", "|---|---|---|",
            *(f"| {x['what']} | {x['favour']:+g} | {x['years']} |" for x in data["book"].values()),
            "", "### Demands", "", *(f"- **{'Computer' if k == 'ai' else k.capitalize()}:** {v}." for k, v in data["demand"].items()), "", "| Answer | What follows |", "|---|---|",
            *(f"| {k.capitalize()} | {x['does']}.{' Needs: ' + x['needs'] + '.' if 'needs' in x else ''} |" for k, x in data["answers"].items()),
            "", "| Aspect | What has to be done | Half of it |", "|---|---|---|",
            *(f"| {known[a]['name']['en']} | {task_of(a, data)} | {data['tasks'][t]['half']} |" for a, (t, _) in data["demands"].items()),
            "", "### Acts that nobody asked for", "", *(f"- **{k.replace('_', ' ').capitalize()}:** {v}." for k, v in data["unasked"].items())]
    return out


# ---------------------------------------------------------------- customs

def effects_of(custom, data):
    """{modifier: value} of a custom, the bad numbers with their sign turned."""
    sizes = data["sizes"]
    return ({m: sizes[m][SIZES.index(s)] for m, s in custom["gives"].items()}
            | {m: -sizes[m][SIZES.index(s)] for m, s in custom["costs"].items()})


def taste_of(modifier_name):
    """The good whose demand a modifier raises, or None."""
    found = re.fullmatch(r"global_(\w+)_pop_demand", modifier_name)
    return found and found[1]


def group_title(group):
    return TITLES.get(group) or ("Vampires" if group == "vampires" else load("lifestyles")["lifestyles"][group]["name"]["en"])


def ceiling(modifier_name, data, religious):
    """The most that a country can get of a modifier: way of life, the same god twice, one custom of each group."""
    lives, best = load("lifestyles")["lifestyles"], []
    of_god = max([0, *(2 * x["number"][1] for x in religious["spheres"].values() if x["number"][0] == modifier_name)])
    for life, entry in lives.items():
        groups = {}
        for c in data["customs"].values():
            if c["group"] in (life, *TITLES):
                groups[c["group"]] = max(groups.get(c["group"], 0), effects_of(c, data).get(modifier_name, 0))
        spheres = sorted((v for g, v in groups.items() if g != life), reverse=True)
        own = groups.get(life, 0)
        slots = len(data["rules"]["slots"]["normal"])
        best.append(entry["modifiers"].get(modifier_name, 0) + of_god + max(own + sum(spheres[:slots - 1]), sum(spheres[:slots])))
    return round(max(best), 4)


def custom_problems(data, religious, known_modifiers=None):
    customs, out, kinds = data["customs"], [], load("kinds_of_rewards")
    lives = load("lifestyles")["lifestyles"]
    wanted = {**{s: 5 for s in TITLES}, "paths": 6, "order": 6, "prosperity": 6, **{w: 2 for w in lives}, "vampires": 4}
    found = Counter(c["group"] for c in customs.values())
    out += [f"{g}: {found[g]} customs, not {n}" for g, n in wanted.items() if found[g] != n] + [f"unknown group {g}" for g in found if g not in wanted]
    if sorted(c["number"] for c in customs.values()) != list(range(1, 90)):
        out.append("the numbers are not 1 to 89")
    open_later = set(LATER) | set(LATER.values())
    if set(data["later"]) != open_later:
        out.append("the values that open later are not the six of the game")
    mains, in_group = Counter(), Counter()
    for key, c in customs.items():
        used = [*c["gives"], *c["costs"]]
        out += [f"{key}: no size for {m}" for m in used if m not in data["sizes"]]
        out += [f"{key}: {m} is both a gain and a cost" for m in c["gives"] if m in c["costs"]]
        out += [f"{key}: the size of {m} is {s}" for k in ("gives", "costs") for m, s in c[k].items() if s not in SIZES[:len(data["sizes"].get(m, SIZES))]]
        out += [f"{key}: more people, which no race and no custom may give" for m in used if "population_growth" in m]
        out += [f"{key}: unknown value {v}" for v in c["pulls"] if v not in OPPOSITE and v not in open_later]
        if any(OPPOSITE.get(v) in c["pulls"] for v in c["pulls"]):
            out.append(f"{key}: pulls to both sides of a value")
        if not (c["gives"] or "opens" in c) or not c["pulls"]:
            out.append(f"{key}: gives nothing or pulls nowhere")
            continue
        out += opens_problems(key, c["opens"], kinds) if "opens" in c else []
        main = c["opens"]["kind"] if "opens" in c else next(iter(c["gives"]))
        mains[main] += 1
        in_group[c["group"], main] += 1
        if c["group"] in TITLES and religious["spheres"][c["group"]]["number"][0] == main:
            out.append(f"{key}: its main gain is the religious modifier of its own sphere")
        out += [f"{key}: the text ({lang}) is longer than 200" for lang, text in c["text"].items() if len(text) > 200]
    out += [f"{g}: two customs with the main gain {m}" for (g, m), n in in_group.items() if n > 1]
    out += [f"{n} customs with the main gain {m}" for m, n in mains.items() if n > SAME_GAIN]
    out += [f"two customs are called {n}" for lang in ("en", "ru") for n, k in Counter(c["name"][lang] for c in customs.values()).items() if k > 1]
    pairs = Counter(frozenset(x) for k in ("excludes", "dislike", "like") for x in data["opinions"][k])
    out += [f"customs {sorted(x)} stand twice in the opinions" for x, n in pairs.items() if n > 1]
    out += [f"customs {x} stand twice in the opinions" for x in data["opinions"]["dislikes"] if frozenset(x) in pairs]
    out += [f"the opinions name custom {n}" for k in ("excludes", "dislike", "dislikes", "like") for x in data["opinions"][k] for n in x if not 1 <= n <= 89]
    liked = Counter(taste_of(m) for c in customs.values() for m in c["costs"] if taste_of(m)) + Counter(g for c in customs.values() for g in c.get("craves", []))
    out += [f"{n} customs raise the demand for {g}" for g, n in liked.items() if n > 1]
    if not any("no size" in x or "customs, not" in x for x in out):
        out += [f"{m}: a country can get {got:g}, more than {most:g}" for m, most in CEILINGS.items() if (got := ceiling(m, data, religious)) > most + 1e-9]
    if known_modifiers:
        out += [f"no modifier {m}" for m in data["sizes"] if m not in known_modifiers and m != "deeds"]
        out += [f"no modifier monthly_towards_{v}" for v in {*OPPOSITE, *open_later} if f"monthly_towards_{v}" not in known_modifiers]
    return out


def later_ceiling(modifier_name, later, data, religious):
    """The most of a modifier with the later customs: every sphere once, two of Our Own Idea, and at most one custom that is there for this modifier if a later one is."""
    lives, k = load("lifestyles")["lifestyles"], len(data["rules"]["slots"]["normal"])
    of_god = max([0, *(2 * x["number"][1] for x in religious["spheres"].values() if x["number"][0] == modifier_name)])
    new, best = later["customs"], 0

    def give(c):
        return max(0, effects_of(c, data).get(modifier_name, 0) + c.get("opens", {}).get("main", {}).get(modifier_name, 0))

    def main(c):
        return modifier_name in [*list(c["gives"])[:1], *c.get("opens", {}).get("main", {})]

    for life, entry in lives.items():
        mine = [c for c in [*data["customs"].values(), *new.values()] if c["group"] in (life, "own", *TITLES)]
        firsts = [None, *(c for c in new.values() if main(c))]
        for first in firsts:
            groups = {}
            for c in mine:
                if c is not first and not (main(c) and (first or any(c is x for x in new.values()))):
                    groups.setdefault(c["group"], []).append(give(c))
            if first and first["group"] != "own":
                groups.pop(first["group"], None)
            room = later["rules"]["own"]["most"] - (first is not None and first["group"] == "own")
            values = sorted([max(v) for g, v in groups.items() if g != "own"] + sorted(groups.get("own", []), reverse=True)[:room], reverse=True)
            total = give(first) + sum(values[:k - 1]) if first else sum(values[:k])
            best = max(best, entry["modifiers"].get(modifier_name, 0) + of_god + total)
    return round(best, 4)


def later_problems(later, data, religious):
    """The later customs (data/later_customs.yaml): besides what the 89 have to keep, what opens them."""
    new, old, out, kinds, known, races = later["customs"], data["customs"], [], load("kinds_of_rewards"), load("aspects")["aspects"], load("races")["races"]
    first, known, everyone = later["rules"]["first_number"], {a["id"] for a in known}, {**old, **new}
    if sorted(c["number"] for c in new.values()) != list(range(first, first + len(new))) or len(old) + 1 != first:
        out.append("the numbers of the later customs do not go on from the 89")
    out += [f"{k} is the key of two customs" for k in new if k in old]
    out += [f"two customs are called {n}" for lang in ("en", "ru") for n, k in Counter(c["name"][lang] for c in everyone.values()).items() if k > 1]
    advances, leaves = {}, set()
    for f in (GAME_DIR / "in_game/common/advances").glob("*.txt"):
        for key, body in re.findall(r"^(\w+)\s*=\s*\{(.*?)^\}", f.read_text(encoding="utf-8-sig"), re.M | re.S):
            advances[key] = (re.search(r"age\s*=\s*age_(\d)", body) or [0, 0])[1]
            if re.search(r"allow_children\s*=\s*no", body):
                leaves.add(key)
    for key, c in new.items():
        used, want = [*c["gives"], *c["costs"]], [x for x in ("aspects", "race", "lived") if x in c]
        out += [f"{key}: no size for {m}" for m in used if m not in data["sizes"]]
        out += [f"{key}: more people, which no race and no custom may give" for m in used if "population_growth" in m]
        out += [f"{key}: unknown value {v}" for v in c["pulls"] if v not in {*OPPOSITE, *LATER, *LATER.values()}]
        out += [f"{key}: the text ({lang}) is longer than 200" for lang, text in c["text"].items() if len(text) > 200]
        if not (c["gives"] or "opens" in c) or not c["pulls"] or not c["costs"]:
            out.append(f"{key}: gives nothing, costs nothing or pulls nowhere")
        if advances and advances.get(c["advance"]["key"]) != str(c["advance"]["age"]):
            out.append(f"{key}: no advance {c['advance']['key']} in age {c['advance']['age']}")
        if c["advance"]["key"] in leaves:
            out.append(f"{key}: nothing may come after the advance {c['advance']['key']}")
        if advances and not (GAME_DIR / f"main_menu/gfx/interface/advance/{c['advance']['icon']}.dds").exists():
            out.append(f"{key}: no picture {c['advance']['icon']}")
        if len(want) > 1:
            out.append(f"{key}: more than one condition besides the advance")
        if (c["group"] in TITLES) != ("aspects" in c) or c["group"] not in {"own", *TITLES}:
            out.append(f"{key}: a custom of an aspect belongs to a sphere, any other to Our Own Idea")
        out += [f"{key}: unknown aspect {a}" for a in c.get("aspects", []) if a not in known]
        if "aspects" in c and not 3 <= len(c["aspects"]) <= 5:
            out.append(f"{key}: {len(c['aspects'])} aspects, not 3 to 5")
        if c.get("race", "ogre") not in races or c.get("lived", "siege") not in later["lived"]:
            out.append(f"{key}: unknown race or unknown past")
        out += opens_problems(key, c["opens"], kinds) if "opens" in c else []
        if c["group"] in TITLES and c["gives"] and religious["spheres"][c["group"]]["number"][0] == next(iter(c["gives"])):
            out.append(f"{key}: its main gain is the religious modifier of its own sphere")
    liked = Counter(taste_of(m) for c in everyone.values() for m in c["costs"] if taste_of(m)) + Counter(g for c in everyone.values() for g in c.get("craves", []))
    out += [f"{n} customs raise the demand for {g}" for g, n in liked.items() if n > 1]
    if not any("no size" in x for x in out):
        out += [f"{m}: with the later customs a country can get {got:g}, more than {most:g}" for m, most in CEILINGS.items() if (got := later_ceiling(m, later, data, religious)) > most + 1e-9]
    return out


def later_page(later, data):
    """The table of the later customs for .run/religion.md."""
    out, known, races, last = ["", "## Later customs", "", *(f"- **{k.capitalize()}:** {later['rules'][k]}." for k in ("together", "exchange", "seen"))], aspects(), load("races")["races"], None
    for c in sorted(later["customs"].values(), key=lambda c: (c["group"] != "own", c["group"], c["number"])):
        if c["group"] != last:
            last = c["group"]
            out += ["", f"### Later: {later['rules']['own']['name']['en'] if last == 'own' else group_title(last)}", "", "| No. | Custom | Opens with | Pulls to | Gives | Costs |", "|---|---|---|---|---|---|"]
        values = effects_of(c, data)
        need = ("; one of " + ", ".join(known[a]["name"]["en"] for a in c["aspects"]) if "aspects" in c else f"; {races[c['race']]['name']['en']}" if "race" in c else f"; {later['lived'][c['lived']]['en']}" if "lived" in c else "")
        cells = {k: "<br>".join(([f"{c['opens']['does']}. *Computer: {c['opens']['ai']}.*"] if k == "gives" and "opens" in c else []) + [f"favour a year {values[m]:+g}" if m == "deeds" else f"`{m}` {size(m, values[m])}" for m in c[k]]) for k in ("gives", "costs")}
        out.append(f"| {c['number']} | **{c['name']['en']}**<br>{c['name']['ru']} | `{c['advance']['key']}`, age {c['advance']['age']}{need} | {', '.join(v.replace('_', ' ') for v in c['pulls'])} | {cells['gives']} | {cells['costs']} |")
    return out


def custom_page(data):
    rules, kinds, by_no = data["rules"], load("kinds_of_rewards"), {c["number"]: c for c in data["customs"].values()}
    enemies = {n: sorted({b if a == n else a for a, b in data["opinions"]["excludes"] if n in (a, b)}) for n in by_no}

    def line(custom, k):
        values = effects_of(custom, data)
        lines = [f"**{kinds[custom['opens']['kind']]['title']}.** {custom['opens']['does']}. *Computer: {custom['opens']['ai']}.*"] if k == "gives" and "opens" in custom else []
        return "<br>".join(lines + [f"favour a year {values[m]:+g}" if m == "deeds" else f"`{m}` {size(m, values[m])}" for m in custom[k]] + ([f"each year `{data['craving']:+.0%}` demand for one of: {', '.join(custom['craves'])}"] if k == "costs" and "craves" in custom else [])) or "—"

    out = ["", "## Customs", "", f"- **Slots:** from {', '.join(map(str, rules['slots']['normal']))}; vampires from {', '.join(map(str, rules['slots']['vampires']))}.",
           *(f"- **{title}:** {rules[k]}." for k, title in (("groups", "Which together"), ("list", "What a faith offers"), ("start", "At the start"), ("take", "Taking one"), ("drop", "Dropping one"),
                                                             ("why_not_favour", "Why not for favour"), ("faith_changes", "A new faith"), ("ai", "Computer"))),
           f"- **Pull:** each value by {data['pull']} a month."]
    last = None
    for n, c in sorted(by_no.items()):
        if c["group"] != last:
            last = c["group"]
            out += ["", f"### {group_title(last)}", "", "| No. | Custom | Pulls to | Gives | Costs | Not with |", "|---|---|---|---|---|---|"]
        pulls = ", ".join(v.replace("_", " ") + (f" (from age {data['later'][v]})" if v in data["later"] else "") for v in c["pulls"])
        out.append(f"| {n} | **{c['name']['en']}**<br>{c['name']['ru']} | {pulls} | {line(c, 'gives')} | {line(c, 'costs')} | {', '.join(map(str, enemies[n])) or '—'} |")
    return out


# ---------------------------------------------------------------- events of the spheres

def event_problems(data, effects=None, triggers=None):
    out, events, kinds = [], data["events"], load("kinds_of_rewards")
    found = Counter(e["sphere"] for e in events.values())
    out += [f"{s}: {found[s]} events, not 5 or 6" for s in TITLES if found[s] not in (5, 6)] + [f"unknown sphere {s}" for s in found if s not in TITLES]
    out += vague("rules", data["rules"], list(data["rules"]))
    for key, e in events.items():
        options, used = e["options"], {c for o in e["options"] for c in o["commands"]}
        if len(options) not in (2, 3):
            out.append(f"{key}: {len(options)} options, not 2 or 3")
        if sum("price" not in o for o in options) > 1:
            out.append(f"{key}: more than one option without a price")
        if used <= NUMBERS:
            out.append(f"{key}: moves only numbers")
        if bool(e.get("heavy")) != bool(used & HEAVY):
            out.append(f"{key}: heavy is {'missing' if used & HEAVY else 'wrong'}")
        out += vague(key, e, ["when", "ai"])
        for i, o in enumerate(options, 1):
            out += vague(f"{key} {i}", o, ["gain", "price"])
            text = o["gain"] + " " + o.get("price", "")
            out += [f"{key} {i}: {n} months of gold, more than 30" for n in map(int, re.findall(r"Gold: (\d+) months", text) + re.findall(r"(\d+) months of gold", text)) if n > 30]
            if effects:
                out += [f"{key} {i}: no command {c}" for c in o["commands"] if c not in effects]
            if o.get("opens", "law") not in kinds:
                out.append(f"{key} {i}: unknown kind of reward {o['opens']}")
        if triggers:
            out += [f"{key}: no condition {c}" for c in e["check"] if c not in triggers | UNLISTED]
    names_ = Counter(o["do"] for e in events.values() for o in e["options"])
    out += [f"two options are called {n}" for n, k in names_.items() if k > 1]
    return out


def event_page(data):
    out = ["", "## Events of the spheres", "", *(f"- **{k.capitalize()}:** {v}." for k, v in data["rules"].items())]
    last = None
    for key, e in data["events"].items():
        if e["sphere"] != last:
            last = e["sphere"]
            out += ["", f"### Events: {TITLES[last]}"]
        out += ["", f"**{key.replace('_', ' ').capitalize()}**{' (heavy)' if e.get('heavy') else ''}. {e['about']}.", "", f"When: {e['when']}. Computer: {e['ai']}.", "",
                "| Option | Gain | Price |", "|---|---|---|", *(f"| {o['do']} | {o['gain']} | {o.get('price', '—')} |" for o in e["options"])]
    return out


# ---------------------------------------------------------------- marks of the gods

# The game counts a trait only in the role of its category; "health" works on the person in every role, but not on the country
ROLES = {"ruler": {"ruler": "Country"}, "general": {"general": "Unit"}, "minister": {"cabinet": "Country", "health": "Character"}, "anyone": {"health": "Character"}}
HOOKS = {"monthly", "yearly", "script"}


def modifier_kinds():
    """What each modifier of the game belongs to: Country, Unit, Character and so on."""
    path = RUN_DIR / "docs/modifiers.log"
    return dict(re.findall(r"(?m)^Tag: (\w+), Categories: ([^,]+)", path.read_text(encoding="utf-8-sig"))) if path.exists() else None


def mark_problems(data, religious, events, kinds=None, effects=None, triggers=None):
    marks, out, mains = data["marks"], [], Counter()
    out += [f"{s}: no mark" for s in TITLES if s not in marks] + [f"unknown sphere {s}" for s in marks if s not in TITLES]
    out += vague("rules", data["rules"], list(data["rules"]))
    for key, m in marks.items():
        lines = m["modifier"]
        kind = ROLES.get(m["role"], {}).get(m["category"])
        if not kind:
            out.append(f"{key}: a trait of the category {m['category']} does not work for the role {m['role']}")
        if not lines and "deed" not in m:
            out.append(f"{key}: does nothing")
        if ("commands" in m or "deed" in m) and "hook" not in m:
            out.append(f"{key}: no hook for what the script does")
        if lines:
            mains[next(iter(lines))] += 1
        if religious["spheres"].get(key, {}).get("number", [None])[0] in lines:
            out.append(f"{key}: has the religious modifier of its own sphere")
        out += [f"{key}: {n} {lines[n]:g} is above {most:g}" for n, most in CEILINGS.items() if n in lines and lines[n] > most]
        out += vague(key, m, ["deed", "price"])
        if kinds:
            out += [f"{key}: {n} is of the kind {kinds.get(n)}, not {kind}" for n in lines if kind and kinds.get(n) != kind]
        if effects:
            out += [f"{key}: no command {c}" for c in m.get("commands", []) if c not in effects]
        if triggers and "hook" in m and m["hook"] not in HOOKS | triggers:
            out.append(f"{key}: no hook {m['hook']}")
        event = events["events"].get(m["event"])
        if not event or event["sphere"] != key:
            out.append(f"{key}: {m['event']} is no event of its sphere")
    out += [f"two marks have the main gain {n}" for n, k in mains.items() if k > 1]
    out += [f"two marks are called {n}" for lang in ("en", "ru") for n, k in Counter(m["name"][lang] for m in marks.values()).items() if k > 1]
    given = [(s, k, "add_trait" in o["commands"]) for k, e in events["events"].items() for o in e["options"] for s in re.findall(r"mark of (\w+)", o["gain"])]
    out += [f"{key}: {n} events give its mark, not 1" for key in marks if (n := sum(s == key for s, *_ in given)) != 1]
    out += [f"{k}: gives the mark of {s}, which belongs to another event" for s, k, _ in given if marks.get(s, {}).get("event") != k]
    return out + [f"{k}: gives a mark without add_trait" for _, k, adds in given if not adds]


def mark_page(data):
    out = ["", "## Marks of the gods", "", *(f"- **{k.replace('_', ' ').capitalize()}:** {v}." for k, v in data["rules"].items()), "",
           "| Sphere | Mark | Works for | Always | By script | Price | Event |", "|---|---|---|---|---|---|---|"]
    for key, m in data["marks"].items():
        lines = "; ".join(n if v is True else f"{n} {v:+g}" for n, v in m["modifier"].items())
        out.append(f"| {TITLES[key]} | {m['name']['en']} / {m['name']['ru']} | {m['role']} | {lines or '—'} | {m.get('deed', '—')} | {m.get('price', '—')} | {m['event'].replace('_', ' ')} |")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--worlds", type=int, default=200)
    args = p.parse_args()
    known, modifiers = aspects(), names("modifiers", "Tag: ")
    religious = load("religious_modifiers")
    mighty = load("mighty")
    places = load("holy_places")
    behaviour, triggers = load("behaviour"), names("triggers", "## ")
    triggers = triggers and triggers | set(re.findall(r"(?m)^(on_\w+):", (RUN_DIR / "docs/on_actions.log").read_text(encoding="utf-8-sig")))
    customs, events, effects = load("customs"), load("events"), names("effects", "## ")
    marks = load("marks")
    wrong = (modifier_problems(religious, modifiers) + mighty_problems(mighty, known, load("miracles"), effects) + place_problems(places, modifiers)
             + behaviour_problems(behaviour, known, triggers) + custom_problems(customs, religious, modifiers) + later_problems(load("later_customs"), customs, religious)
             + event_problems(events, effects, triggers) + mark_problems(marks, religious, events, modifier_kinds(), effects, triggers))
    print("\n".join(wrong) or "the files are in order")
    modifier_report(args.seed, args.worlds, known, religious)
    out = RUN_DIR / "religion.md"
    page = ["# Religion: the rules in numbers", "", "Made by `tools/religion.py` from the files in `data/`; changes belong there. A proposal, nothing is in the game yet.", "",
            *modifier_page(args.seed, known, religious), *mighty_page(known, mighty), *place_page(places, religious), *behaviour_page(known, behaviour), *custom_page(customs), *later_page(load("later_customs"), customs), *event_page(events), *mark_page(marks)]
    out.write_text("\n".join(page) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
