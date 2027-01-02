"""Script of the history simulation that depends on the world or on data/simulation.yaml (SPEC 9.2).

The rules themselves are written by hand in mod_src/sim. This module adds the numbers, the gods with their relations,
the pairs that can split a pantheon, one miracle for each sphere, and the limits of technology.
"""
import re

import accept
import content
import mapdata
import people_events
import peoples
import raw_goods
import vanilla
from blocks import block, chain, join, loc_file, rgb, shade, static_modifier, static_modifiers
from paths import GAME_DIR
from worldfiles import main_sphere, slavery

COLORS = 240                    # different ones for new countries
RESEARCH_COST = 190             # the game has 25; decides when the advances of the start of 1337 are known
SPHERES = {                     # what a miracle gives to a country for ten years
    "growth": {"global_population_growth": 0.002, "global_monthly_food_modifier": 0.1},
    "death": {"global_disease_resistance": 0.1, "tolerance_own": 1},
    "elements": {"global_hostile_attrition": 1, "global_monthly_food_modifier": 0.05},
    "paths": {"army_movement_speed": 0.1, "global_merchant_power": 0.05},
    "order": {"global_max_control": 0.05, "tolerance_own": 1},
    "change": {"cultural_tradition_modifier": 0.1, "global_construction_speed": 0.05},
    "war": {"discipline": 0.05, "global_levy_size_modifier": 0.1},
    "concord": {"diplomatic_reputation": 1, "diplomatic_capacity_modifier": 0.1},
    "prosperity": {"global_max_rgo_size_modifier": 0.05, "global_merchant_power": 0.1},
    "knowledge": {"global_max_literacy": 5, "research_speed_modifier": 0.05},
    "secrecy": {"diplomatic_capacity_modifier": 0.1, "global_defensive": 0.1},
    "fate": {"army_light_infantry_power": 0.05, "global_life_expectancy": 5},
    "feelings": {"stability_cost_efficiency": 0.1, "tolerance_own": 1},
    "faith": {"tolerance_heathen": 1, "tolerance_heretic": 1},
}


ROUNDING = "{ -0.4999 0.4999 }"                                # a random number between the two
YEARS = {"institution_year", "upheaval_year", "doom_year", "schism_year", "necromancer_year", "necromancer_last"}


def calendar():
    """(first, last) year of the history."""
    c = content.load("simulation")["calendar"]
    return c["first"], c["last"]


def rates(quick=False, mixing=None):
    """{rate: value} of a build. mixing: another number than the one in data/simulation.yaml."""
    data = content.load("simulation")
    steps = 1 if quick else data["mixing"] if mixing is None else mixing
    if not isinstance(steps, int) or not 1 <= steps <= 12:
        raise ValueError("mixing is the number of months in which the rules run: 1 to 12")
    values = {k: v + data["per_step"].get(k, 0) * (steps - 1) for k, v in data["rates"].items()}
    values |= {k: max(1, round(values[k] / steps)) for k in data["shorter"]}
    values |= data["quick"] if quick else {}
    return {k: v + calendar()[0] - 1 if k in YEARS else round(v, 4) for k, v in values.items()}


def pulses(steps):
    """When the rules that mix the world run. Once a year they run as in the first trial, together with the yearly ones."""
    months = f"current_month <= {steps}"
    country = "yearly_country_pulse" if steps == 1 else "monthly_country_pulse"
    return join([
        f"{country} = {{ on_actions = {{ fu_mixing_country }} }}", "weather_monthly_pulse = { on_actions = { fu_mixing_world } }",
        block("fu_mixing_country", block("trigger", "" if steps == 1 else months, "is_real_country = yes",
                                         "num_locations > 0", "is_rebel_country = no"),
              block("effect", "fu_settle = yes", "fu_break_up = yes")),
        block("fu_mixing_world", f"trigger = {{ {months} }}",
              block("effect", "fu_count_countries = yes", "fu_disasters = yes"))])


def script_value(rate, number):
    """The game makes a whole per cent of a chance: it cuts the fraction off a plain number, so 0.9 would never happen, and
    rounds a computed one to the nearest. With a random fraction 0.9 becomes 1 in nine rolls of ten."""
    if rate.endswith(("_chance", "_chance_full", "_alone")) and number % 1:
        return f"{{ value = {number:g} add = {ROUNDING} }}"
    return f"{number:g}"


def crowded_value(number):
    """A chance that grows with the people of the world. It is computed, so the game rounds it to the nearest per cent."""
    return f"{{ value = {number:g} multiply = fu_crowding add = {ROUNDING} }}"


def crowding(rule):
    """How many times as often sickness and hunger come. fu_people is counted in thousands, right before the disasters."""
    if not (0 < rule["from"] < rule["to"] and rule["times"] >= 1):
        raise ValueError("crowding goes from a smaller to a larger number of people, and makes nothing rarer")
    return (f"{{ value = global_var:fu_people subtract = {rule['from'] * 1000} divide = {(rule['to'] - rule['from']) * 1000} "
            f"multiply = {rule['times'] - 1:g} add = 1 min = 1 max = {rule['times']:g} }}")


def fading(years):
    """The part of the discounts of the young world that is left: 1 up to the first year, 0 from the last."""
    if not years["from"] < years["to"]:
        raise ValueError("the young world ends after it begins to fade")
    return f"{{ value = {years['to']} subtract = current_year divide = {years['to'] - years['from']} min = 0 max = 1 }}"


def numbers(quick):
    data, values = content.load("simulation"), rates(quick)
    crowded, growth = data["crowding"], values.pop("growth_bonus")
    young = {"fu_young_world": {"global_population_growth": round(growth / 1000, 6), **data["every_age"]}, "fu_young_prices": data["young_world"]}
    stores = static_modifier("fu_stores", "location", data["stores"])
    return {"in_game/common/script_values/fu_rates.txt": join([
        f"fu_crowding = {crowding(crowded)}", f"fu_young_share = {fading(data['young_fades'])}",
        *(f"fu_{k} = {crowded_value(v) if k in crowded['rates'] else script_value(k, v)}" for k, v in values.items())]),
            "main_menu/common/static_modifiers/fu_young_world.txt": join([*(static_modifier(name, "country", effects) for name, effects in young.items()), stores]),
            "in_game/common/on_action/fu_mixing.txt": pulses(1 if quick else data["mixing"])}


def world_effects(world):
    gods, faiths = world["gods"], world["faiths"]
    number = {g["id"]: g["id"].removeprefix("god_") for g in gods}
    key = {g: f"god:fu_{g}" for g in number}
    asleep = [f for f in faiths if f["kind"] != "active"]
    active = [f for f in faiths if f["kind"] == "active"]
    child = {(f["parent"], f["id"][-1]): f["id"] for f in asleep}
    pantheons = {p["id"]: p for p in world["pantheons"]}

    def entry(name, god, value):
        return f"add_to_global_variable_map = {{ name = {name} key = {key[god]} value = {value} }}"

    start = [f"set_global_variable = {{ name = {k} value = {v} }}" for k, v in {
        "fu_countries": 600, "fu_awake": 0, "fu_awake_limit": len(asleep) // 2 - 1, "fu_republics": 0,
        "fu_republics_made": 0, "fu_holy_wars": 0, "fu_empty": 100, "fu_owned": 600, "fu_land_total": len(mapdata.locations())}.items()]
    start += [f"religion:fu_{f} = {{ set_variable = {{ name = fu_id value = flag:{f} }} }}"
              for f in [f["id"] for f in faiths] + list(content.load("outcasts")["faiths"])]
    for g in gods:
        start += [f"add_to_global_variable_list = {{ name = fu_gods target = {key[g['id']]} }}",
                  entry("fu_power", g["id"], 50), entry("fu_income", g["id"], 0),
                  entry("fu_ids", g["id"], f"flag:{g['id']}"),            # a god cannot have variables
                  entry("fu_audience", g["id"], round(100 * g["audience"]))]
        if g["esoteric"]:
            start.append(f"add_to_global_variable_list = {{ name = fu_esoteric target = {key[g['id']]} }}")
        start += [entry(f"fu_opinion_{number[g['id']]}", other, value)
                  for other, value in world["relations"][g["id"]].items()]
    styles, of = content.load("lifestyles")["lifestyles"], {g["id"]: g for g in gods}
    for f in faiths:
        view = slavery(f, of)
        for rule, name in (("slavery_blocked", "no_slaves"), ("auto_slave_raid_different_religion", "captives")):
            if rule in view:
                start.append(f"religion:fu_{f['id']} = {{ set_variable = {{ name = fu_{name} value = yes }} }}")
        style = styles[f["lifestyle"]]
        if style["free"]:
            other = next(g for g in style["governments"] if g != "monarchy")
            start.append(f"religion:fu_{f['id']} = {{ set_variable = {{ name = fu_government value = government_type:{other} }} }}")
    for f in active:
        start.append(block(f"religion:fu_{f['id']}", *(
            f"set_variable = {{ name = fu_{name} value = religion:fu_{child[f['id'], end]} }}"
            for name, end in [("successor_a", "a"), ("successor_b", "b"), ("heresy", "h")])))

    # The name of a map cannot be an argument, so what a god thinks is written out for each god.
    def of(name, n):
        return f'"global_variable_map(fu_{name}_{n}|scope:fu_second)"'

    def put(name, n, *value):
        return "\n".join([block("set_local_variable", "name = fu_new", block("value", *value)),
                          f"remove_from_global_variable_map = {{ name = fu_{name}_{n} key = scope:fu_second }}",
                          f"add_to_global_variable_map = {{ name = fu_{name}_{n} key = scope:fu_second value = local_var:fu_new }}"])

    def weigh(n):
        return put("opinion", n, f"value = {of('nature', n)}", f"add = {of('strife', n)}", f"subtract = {of('grudge', n)}",
                   "min = -100", "max = 100")

    def strife(n, *change):                     # never more than nature leaves room for, or it would be forgotten too late
        return put("strife", n, f"value = {of('strife', n)}", *change, f"min = {{ value = -100 subtract = {of('nature', n)} }}",
                   f"max = {{ value = 100 subtract = {of('nature', n)} }}")

    def by_god(*body):
        return [block("if", f"limit = {{ scope:fu_first = {key[g]} }}", *(part(n) for part in body)) for g, n in number.items()]

    opinion = by_god(lambda n: strife(n, "add = $amount$"), weigh)
    grudge = by_god(lambda n: put(
        "grudge", n, "value = 1", f"subtract = {{ value = {of('grudge', n)} divide = fu_grudge_limit }}",
        "multiply = local_var:fu_dead", "multiply = fu_grudge_per_thousand", f"add = {of('grudge', n)}", "max = fu_grudge_limit"), weigh)
    forget = [block("every_in_global_list", "variable = fu_gods", f"limit = {{ NOT = {{ this = {key[g]} }} }}",
                    "save_scope_as = fu_second", put("grudge", n, f"value = {of('grudge', n)}", "multiply = fu_grudge_kept"),
                    strife(n, "multiply = fu_quarrel_kept"), weigh(n)) for g, n in number.items()]
    first = ["set_global_variable = { name = fu_grudges value = yes }"]
    for g, n in number.items():
        first += [entry(f"fu_nature_{n}", other, value) for other, value in world["relations"][g].items()]
        first += [block("every_in_global_list", "variable = fu_gods", f"limit = {{ NOT = {{ this = {key[g]} }} }}",
                        "save_scope_as = fu_second",
                        f"add_to_global_variable_map = {{ name = fu_grudge_{n} key = scope:fu_second value = 0 }}",
                        block("set_local_variable", "name = fu_new",
                              f"value = {{ value = {of('opinion', n)} subtract = {of('nature', n)} }}"),
                        f"add_to_global_variable_map = {{ name = fu_strife_{n} key = scope:fu_second value = local_var:fu_new }}")]

    miracle = [block("if", f"limit = {{ scope:fu_god = {key[g['id']]} }}",
                     f"add_country_modifier = {{ modifier = fu_miracle_{main_sphere(g)} years = 10 mode = replace size = $size$ }}",
                     "set_global_variable = { name = fu_who value = root }",
                     "set_global_variable = { name = fu_where value = root.capital }",
                     f'debug_log = "FU|[GetDateString]|MIRACLE|[GetGlobalVariable(\'fu_who\').GetCountry.GetTag]|{g["id"]}|'
                     f'[GetGlobalVariable(\'fu_where\').GetLocation.GetTag]| $tier$ {main_sphere(g)}"') for g in gods]

    torn, calm = [], []
    for f in active:
        rift, me = pantheons[f["pantheon"]].get("rift"), f"religion:fu_{f['id']}"
        ready = (f"{me} = {{ num_countries_in_religion >= 4 }} "
                 f"religion:fu_{child[f['id'], 'a']} = {{ is_religion_enabled = no }}")
        if rift:
            a, b = rift
            why = block("OR", *(f'"global_variable_map(fu_opinion_{number[x]}|{key[y]})" <= -40' for x, y in [(a, b), (b, a)]))
            torn.append(block("if", block("limit", why, ready), f"{me} = {{ add_to_list = fu_torn }}"))
            calm.append(block("if", f"limit = {{ scope:fu_old = {me} }}", *(
                f"{key[x]} = {{ save_scope_as = fu_first }}\n{key[y]} = {{ save_scope_as = fu_second }}\n"
                "fu_change_opinion = { amount = 40 }" for x, y in [(a, b), (b, a)])))
        else:                                   # one god alone: the faith splits over how to live (SPEC 3.3)
            why = f"world_religion_percentage = {{ religion = {me} value >= fu_crowded_faith }}"
            torn.append(block("if", block("limit", why, ready),
                              block("random", "chance = fu_crowded_chance", f"{me} = {{ add_to_list = fu_torn }}")))

    races = [block("if", block("limit", f"NOT = {{ has_global_variable = fu_no_{r} }}",
                               f"world_culture_group_population = {{ culture_group = culture_group:{peoples.group(r)} value < {accept.ALIVE:g} }}"),
                   f"set_global_variable = {{ name = fu_no_{r} value = yes }}",
                   f'debug_log = "FU|[GetDateString]|RACE_EXTINCT|{r}|||"')
             for r, d in content.load("races")["races"].items() if d["share"]]
    return join([block("fu_prepare_world", *start), block("fu_change_opinion", *opinion),
                 block("fu_add_grudge", *grudge), block("fu_forget", *forget), block("fu_prepare_grudges", *first),
                 block("fu_grant_miracle", *miracle), block("fu_find_torn_faiths", *torn),
                 block("fu_calm_rivals", *calm), block("fu_count_races", *races)])


def open_advances(government=None):
    """What can be researched before 1337: what vanilla countries know at its start, and the way to it.

    With a government only what a country with it can learn.
    """
    data = content.load("start_advances")
    needs = {a: re.findall(r"^\s*requires\s*=\s*(\w+)", body, re.M) for a, body in accept.advance_bodies().items()}
    found, queue = set(), data["everyone"] + [
        a for g, names in data["by_government"].items() if government in (None, g) for a in names]
    while queue:
        a = queue.pop()
        if a not in found:
            found.add(a)
            queue += needs[a]
    return found


def advances():
    """Vanilla advances where only the open ones can be researched.

    The first age lasts until 1342, so later ages are closed by themselves; without this a country would also learn
    the advances of the first age that a vanilla country learns after 1337.
    """
    cleaned, out = vanilla.generate()["files"], {}
    known, opened = accept.advances(), open_advances()
    folder = "in_game/common/advances"
    for f in sorted((GAME_DIR / folder).glob("*.txt")):
        rel = f"{folder}/{f.name}"
        text = cleaned.get(rel, f.read_text(encoding="utf-8-sig"))

        def close(m):
            if known.get(m[1]) != "age_1_traditions" or m[1] in opened:
                return m[0]
            body, shut = re.subn(r"(\bpotential\s*=\s*\{)", r"\1 always = no", m[2], count=1)
            return f"{m[1]} = {{{body if shut else chr(10) + chr(9) + 'potential = { always = no }' + m[2]}"

        new = re.sub(r"^(\w+)[ \t]*=[ \t]*\{(.*?^\})", close, text, flags=re.M | re.S)
        if new != text:
            out[rel] = new
    return out


def upheavals():
    """Modifiers of the upheavals (data/upheavals.yaml)."""
    kinds = content.load("upheavals")
    modifiers, texts = static_modifiers({f"fu_up_{k}": (v["for"], v["name"], v["desc"], v["effects"]) for k, v in kinds.items()})
    return {"main_menu/common/static_modifiers/fu_upheavals.txt": modifiers, **loc_file("fu_upheavals", texts)}


VEGETATION = "in_game/common/vegetation/00_default.txt"


POPS = "in_game/common/pop_types/00_default.txt"


def appetite():
    """What people eat in the history (`appetite` in data/simulation.yaml): hunger bounds their number."""
    data = content.load("simulation")["appetite"]
    text = vanilla.generate()["files"].get(POPS, (GAME_DIR / POPS).read_text(encoding="utf-8-sig"))

    def eats(m):
        own = data["tribesmen"] if m[1] == "tribesmen" else float(m[3])
        return f"{m[1]} = {{{m[2]}pop_food_consumption = {own * data['times']:g}"
    return {POPS: re.sub(r"^(\w+) = \{((?:(?!^\}).)*?)pop_food_consumption = ([\d.]+)", eats, text, flags=re.M | re.S)}


def capacity(part, rels):
    """The files of the game that give a place its population capacity, with only a part of it."""
    cleaned, out = vanilla.generate()["files"], {}
    for rel in rels:
        text = cleaned.get(rel, (GAME_DIR / rel).read_text(encoding="utf-8-sig"))
        out[rel], n = re.subn(r"(\blocal_population_capacity = )(\d+)", lambda m: f"{m[1]}{int(m[2]) * part:g}", text)
        if not n:
            raise ValueError(f"{rel} gives no population capacity any more")
    return out


def room_by_land():
    """Room for people by vegetation and area: a small place holds less than in the game, a large one more."""
    return capacity(content.load("simulation")["capacity_of_vegetation"], [VEGETATION]) | room_by_area()


def room_by_area():
    """A large location holds more people, the more so the better its vegetation; the game itself gives no room for area. A flat
    number and not a percentage, because percentages are added up and a good climate would leave little of it. `location_size` is the root of the area, and
    the game multiplies its own `location_size_impact` by it, so a modifier of ours takes the square. It is given once, at the
    start of a game: a location never changes its area. It lasts 2000 years, not for ever: the map of location modifiers
    colours every place with a permanent one."""
    script, texts = static_modifiers({"fu_room": (
        "location", {"en": "Area", "ru": "Площадь"},
        {"en": "A large location holds more people than a small one, above all on good land.", "ru": "В большой локации помещается больше людей, чем в маленькой, особенно на хорошей земле."},
        {"local_population_capacity": "1"})})
    give = chain(block("if", f"limit = {{ vegetation = {kind} }}", block(
        "add_location_modifier", "modifier = fu_room", "years = 2000", "mode = replace",
        f"size = {{ value = location_size multiply = location_size multiply = {room:g} divide = 100 }}"))
        for kind, room in content.load("simulation")["capacity_of_area"].items())
    return {"main_menu/common/static_modifiers/fu_room.txt": script, **loc_file("fu_room", texts),
            "in_game/common/on_action/fu_room.txt": join([
                "on_game_start = { on_actions = { fu_room_start } }",
                block("fu_room_start", block("effect", block("every_location_in_the_world", "limit = { is_ownable = yes }", *give)))])}


def loose_cores():
    """The integration levels of the game without the control that integrated land and cores have at any distance.
    In the history only the reach of the capital counts."""
    rel = "main_menu/common/static_modifiers/integration.txt"
    text = vanilla.generate()["files"].get(rel, (GAME_DIR / rel).read_text(encoding="utf-8-sig"))
    out, n = re.subn(r"(?m)^[ \t]*local_max_control = 0\.\d+[ \t]*\n", "", text)
    if n != 2:
        raise ValueError(f"{rel}: control comes from {n} levels, not from integrated and core")
    return {rel: out}


def windfalls(seed):
    """Short and strong bonuses for a country, a region, a kind of land or the places of one good (data/windfalls.yaml)."""
    data, land = content.load("windfalls"), mapdata.locations().values()
    modifiers, texts = static_modifiers(
        {f"fu_wf_{k}": ("location", v["name"], v["desc"], v["effects"]) for k, v in data["kinds"].items()})
    give = "add_location_modifier = { modifier = fu_wf_$kind$ years = fu_windfall_years mode = replace }"

    def alike(link, values):                    # script cannot compare two places by a property, so every value has its block
        return "\n".join(chain(block("if", f"limit = {{ scope:fu_site = {{ {link} = {v} }} }}", block(
            "scope:fu_site.continent", block("every_location_in_continent", f"limit = {{ is_ownable = yes {link} = {v} }}", give)))
            for v in sorted(values)))

    targets = {
        "country": block("scope:fu_owner", block("every_owned_location", give)),
        "region": block("scope:fu_site.region", block("every_location_in_region", "limit = { is_ownable = yes }", give)),
        "land": block("random_list", *(block("1", alike(axis, {x[axis] for x in land if x["size"]}))
                                       for axis in ("topography", "vegetation"))),
        "good": alike("raw_material", {f"goods:{g}" for g in raw_goods.of_world(seed).values()})}
    strike = [block(str(weight), targets[t], f"fu_windfall_line = {{ what = $kind$_{t} }}") for t, weight in data["targets"].items()]
    return {
        "main_menu/common/static_modifiers/fu_windfalls.txt": modifiers, **loc_file("fu_windfalls", texts),
        "in_game/common/scripted_effects/fu_windfalls.txt": join([
            block("fu_windfalls", block("random", "chance = fu_windfall_chance", "clear_saved_scope = fu_site", "fu_choose_site = yes",
                  block("if", "limit = { exists = scope:fu_site }",
                        block("random_list", *(f"1 = {{ fu_windfall = {{ kind = {k} }} }}" for k in data["kinds"]))))),
            block("fu_windfall", block("random_list", *strike)),
            block("fu_windfall_line", "set_global_variable = { name = fu_who value = scope:fu_owner }",
                  "set_global_variable = { name = fu_where value = scope:fu_site }",
                  "debug_log = \"FU|[GetDateString]|WINDFALL|[GetGlobalVariable('fu_who').GetCountry.GetTag]||"
                  "[GetGlobalVariable('fu_where').GetLocation.GetTag]| $what$\"")])}


def colors():
    """Colours for countries born during the history. The game takes only a named colour here; anything else turns the
    country into the magenta of a missing colour, as with all new countries of the first long run."""
    shades = {f"fu_map_{i:03}": shade(i, COLORS) for i in range(COLORS)}
    return {"main_menu/common/named_colors/fu_map.txt": join([block("colors", *(f"{k} = {rgb(v)}" for k, v in shades.items()))]),
            "in_game/common/scripted_effects/fu_colors.txt": join([
                block("fu_new_color", block("random_list", *(f"1 = {{ change_country_color = {k} }}" for k in shades)))])}


def subject_kinds():
    """The kinds of subjects of the game; text cannot print the key of one, so the log needs a line for each."""
    kinds = [k for f in sorted((GAME_DIR / "in_game/common/subject_types").glob("*.txt"))
             for k in re.findall(r"^([a-z_]+)\s*=\s*\{", mapdata.strip_comments(f.read_text(encoding="utf-8-sig")), re.M)]
    lines = chain(block("if", f"limit = {{ is_subject_type = {k} }}", f"fu_subject_line = {{ what = {k} }}")
                  for k in kinds)
    return {"in_game/common/scripted_effects/fu_subjects.txt": join([
        block("fu_subject_kind", *lines, block("else", "fu_subject_line = { what = other }"))])}


def generate(world):
    used = {main_sphere(g) for g in world["gods"]}
    names = {k: {lang: v[lang] for lang in content.LANGUAGES} for k, v in content.load("spheres")["spheres"].items() if k in used}
    texts = {"STATIC_MODIFIER_NAME_fu_young_world": {"en": "The young world", "ru": "Молодой мир"},
             "STATIC_MODIFIER_NAME_fu_stores": {"en": "Stores of the settlers", "ru": "Запасы поселенцев"},
             "STATIC_MODIFIER_NAME_fu_young_prices": {"en": "Prices of the young world", "ru": "Цены молодого мира"},
             "STATIC_MODIFIER_NAME_fu_hidden_shield": {"en": "Nobody knows where they went", "ru": "Никто не знает, куда они ушли"}}
    texts |= {f"STATIC_MODIFIER_NAME_fu_miracle_{k}": {"en": f"Miracle: {v['en']}", "ru": f"Чудо: {v['ru']}"}
              for k, v in names.items()}
    return {
        **numbers(False),
        **people_events.generate(history=True),
        "in_game/common/scripted_effects/fu_world.txt": world_effects(world),
        "main_menu/common/static_modifiers/fu_miracles.txt": join(
            static_modifier(f"fu_miracle_{k}", "country", effects) for k, effects in SPHERES.items() if k in used),
        **advances(), **upheavals(), **windfalls(world["seed"]), **appetite(), **loose_cores(), **colors(), **subject_kinds(),
        **loc_file("fu_sim", texts)}
