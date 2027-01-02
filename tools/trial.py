"""The build "fu_trial": a layer above fu_play that makes things happen at once which a short run would not see.

    python tools/segment.py gods --mods fu_play fu_trial --months 33 --saves "1338|1340"

It only calls the effects of the mod itself, for countries of world 1, and nobody plays with it. steps(...) returns {month after the start: lines}.
"""
from collections import defaultdict

import castbook
import content
import export
import mightybook
import playworld
import religion
import sites
from blocks import block, join

START = 4                                    # the game begins in April 1337


def countries(data, faiths, most=6, gods=1, favour=0):
    """Tags of countries that have at least so many gods and so much favour, the largest first."""
    land = {}
    for v in data["locations"].values():
        if "owner" in v:
            land[v["owner"]] = land.get(v["owner"], 0) + 1
    fit = [t for t, c in data["countries"].items() if c.get("patron") and len(faiths[c["faith"]]["gods"]) >= gods
           and c["currencies"].get("religious_influence", 0) >= favour]
    return sorted(fit, key=lambda t: (-land.get(t, 0), t))[:most]


def patrons(data, world):
    """Six countries take the next god of their pantheon."""
    faiths, out = {f["id"]: f for f in world["faiths"]}, []
    esoteric = {g["id"] for g in world["gods"] if g["esoteric"]}
    for tag in countries(data, faiths, 6, gods=2, favour=20):
        c = data["countries"][tag]
        new = next(g for g in faiths[c["faith"]]["gods"] if g != c["patron"] and g not in esoteric)
        out.append(f"c:{tag} = {{ fu_change_patron = {{ god = god:fu_{new} }} }}")
    return out


def queue(data):
    """Four countries of one patron ask at once: the one with the most favour is heard first (SPEC 5.3)."""
    groups, out = {}, []
    for t, c in data["countries"].items():
        if c.get("patron"):
            groups.setdefault(c["patron"], []).append(t)
    for god, tags in sorted(groups.items()):
        for tag, favour in zip(sorted(tags)[:4], (65, 95, 75, 85)):
            out.append(f"c:{tag} ?= {{ if = {{ limit = {{ num_locations > 0 var:fu_patron ?= god:fu_{god} NOT = {{ has_variable = fu_request }} }} save_scope_as = actor "
                       f"fu_set_favour = {{ amount = {favour} }} fu_pick_mark_the_spot = yes if = {{ limit = {{ fu_can_mark_the_spot = yes }} "
                       f"fu_ask = {{ miracle = mark_the_spot favour = 40 power = 40 }} }} }} }}")
        out.append(f"god:fu_{god} = {{ save_scope_as = fu_god }}")
        out.append('set_local_variable = { name = fu_more value = { value = 400 subtract = "global_variable_map(fu_power|scope:fu_god)" } } fu_add_power = { amount = local_var:fu_more }')
    return out


# --- every miracle once --------------------------------------------------------------------------

# Some miracles need a situation that is rare in a run of three years. WHO: where the country is looked for; STAGE: what is done to it before.
SIEGE = "at_war = yes any_country_at_war_with = { any_owned_location = { has_siege = yes } }"
WHO = {"unopened_doors": SIEGE, "bad_ideas_that_worked": SIEGE, "almost": "at_war = yes any_owned_location = { has_siege = yes }",
       "respect_for_enemy": "any_army = { has_prisoners = yes }", "death.army": "any_neighbor_country = { fu_of_the_dead = yes }", "exists_unseen": "at_war = yes num_locations > 2", "hope": "at_war = yes", "revenge": "any_neighbor_country = { num_locations > 1 }",
       "borders": "any_owned_location = { fu_has_fort = yes any_neighbor_location = { has_owner = yes NOT = { owner = prev.owner } } }", "transformations.slaves": "any_owned_location = { num_pop_type:slaves >= 1 NOT = { location_rank = location_rank:rural_settlement } }", "love": "any_subject = { liberty_desire > 0 }"}
STAGE = {"life": "ruler ?= { add_trait = trait:sickly }", "death.army": "every_neighbor_country = { limit = { fu_of_the_dead = yes } raise_all_levies = { type = army instant = yes } capital = { create_sub_unit_of_category = sub_unit_category:army_heavy_infantry } }",
         "revenge": "random_neighbor_country = { limit = { NOT = { is_at_war_with = scope:actor } } random_owned_location = { limit = { is_capital = no NOT = { location_rank = location_rank:city } } "
                    "add_core = scope:actor set_variable = { name = fu_former value = scope:actor } } }",
         "exists_unseen": "random_country_at_war_with = { save_scope_as = fu_foe } random_owned_location = { limit = { is_capital = no } change_location_controller = scope:fu_foe }",
         "memory": "random_owned_location = { set_variable = { name = fu_best_year value = { value = development add = 10 } } }",
         "five_more_minutes.loan": "create_estate_loan = { amount = 50 interest = 5 months = 10 }"}


def try_all(rounds=3):
    """({month: lines}, scripted effects): in each round every miracle is tried with 25 countries by chance, until it has worked once.

    Whose god grants it plays no part here, and the choice of the computer (ai) neither: what counts is that the effect does what its text says.
    """
    script, effects = castbook.read(), []
    names = list(script)
    for name, e in script.items():
        k = castbook.key(name)
        effects.append(block(f"fu_trial_{k}", block("if", f"limit = {{ has_global_variable = fu_tried_{k} }}", f"remove_global_variable = fu_tried_{k}"), block(
            "while", f"count = {100 if name in WHO else 25}", f"limit = {{ NOT = {{ has_global_variable = fu_tried_{k} }} }}",
            block("random_country", f"limit = {{ is_real_country = yes num_locations > 1 has_variable = fu_patron {WHO.get(name, '')} {'' if name in STAGE else e.get('asks', '')} }}",
                  "save_scope_as = actor", "var:fu_patron = { save_scope_as = fu_god }", STAGE.get(name, ""), *castbook.pick(name, e),
                  block("if", f"limit = {{ fu_can_{k} = yes }}", "set_local_variable = { name = fu_paid value = yes }", f"fu_work_{k} = yes",
                        "remove_local_variable = fu_paid", f"set_global_variable = {{ name = fu_tried_{k} value = yes }}"))),
            block("if", f"limit = {{ NOT = {{ has_global_variable = fu_tried_{k} }} }}", f'debug_log = "FU_UNTRIED|[GetDateString]|{name}"')))
    months, each = {}, 14
    parts = [names[i:i + each] for i in range(0, len(names), each)]
    for n in range(rounds * len(parts)):
        months[4 + n] = [f"fu_trial_{castbook.key(m)} = yes" for m in parts[n % len(parts)]]
    return months, join(effects)


def wars(data):
    """The largest countries attack a neighbour, so there are armies, sieges and prisoners to try miracles on."""
    out = []
    for tag in sorted(data["countries"], key=lambda t: -sum(v.get("owner") == t for v in data["locations"].values()))[:40]:
        out.append(f"c:{tag} = {{ if = {{ limit = {{ at_war = no }} random_neighbor_country = {{ limit = {{ at_war = no num_locations > 2 is_subject = no }} save_scope_as = fu_prey }} "
                   f"if = {{ limit = {{ exists = scope:fu_prey }} declare_war_with_cb = {{ target = scope:fu_prey type = casus_belli:cb_humiliate }} raise_all_levies = {{ type = army instant = yes }} }} }} }}")
    return out


def great(data):
    """One country of each patron has saved for a great miracle, and its god can pay (SPEC 5.3)."""
    first = {}
    for t, c in sorted(data["countries"].items()):
        if c.get("patron"):
            first.setdefault(c["patron"], []).append(t)
    return [f"c:{t} ?= {{ if = {{ limit = {{ num_locations > 0 has_variable = fu_patron NOT = {{ has_variable = fu_request }} }} fu_set_favour = {{ amount = 100 }} "
            "set_variable = { name = fu_saving value = 3 } var:fu_patron = { save_scope_as = fu_god } fu_add_power = { amount = 160 } fu_computer_asks = yes } }"
            for tags in first.values() for t in tags[4:8]]


def steps(data, world):
    months, _ = try_all()
    out = {1: ["set_global_variable = { name = fu_testing value = yes }"], 2: patrons(data, world), 3: wars(data)}
    for m, lines in months.items():
        out.setdefault(m, []).extend(lines)
    out.setdefault(9, []).extend(queue(data))
    out.setdefault(15, []).extend(great(data))
    return out


def on_action(made):
    """The months of a trial: {month after the start: lines}."""
    return "\n".join([block("weather_monthly_pulse", "on_actions = { fu_trial_month }"),
                      block("fu_trial_month", block(
                          "effect", "if = { limit = { NOT = { has_global_variable = fu_trial } } set_global_variable = { name = fu_trial value = 0 } }",
                          "change_global_variable = { name = fu_trial add = 1 }",
                          *(block("if", f"limit = {{ global_var:fu_trial = {month} }}", *lines) for month, lines in sorted(made.items()))))]) + "\n"


def generate():
    data = export.load(1)
    return {"in_game/common/scripted_effects/fu_trial.txt": try_all()[1],
            "in_game/common/on_action/fu_trial.txt": on_action(steps(data, playworld.world_now(data)))}


# --- mighty miracles and the reach (validate.py miracles --mighty) --------------------------------

def reach_of(data, most=8):
    """Countries whose reach is counted: large ones with a few neighbours, one with houses abroad, and the smallest."""
    land = {}
    for v in data["locations"].values():
        if "owner" in v:
            land[v["owner"]] = land.get(v["owner"], 0) + 1
    houses = [o for kind, o, _, _ in data["buildings"] if kind == "fu_order_house" and o in land]
    order = sorted(land, key=lambda t: (-land[t], t))
    return [*dict.fromkeys([*order[30:33], *order[len(order) // 2:len(order) // 2 + 3], *order[-2:], *houses[:2]])][:most]


def mighty():
    data, d, script, effects = export.load(1), content.load("mighty"), mightybook.ready(), []
    spheres, twists = list(script), list(d["twists"])
    pairs = [(spheres[i % len(spheres)], twists[(i + shift) % len(twists)]) for shift in (0, 6) for i in range(len(twists))]
    for n, (s, t) in enumerate(pairs):
        effects.append(block(f"fu_trial_{n}", "remove_local_variable = fu_done", block(
            "while", "count = 40", "limit = { NOT = { has_local_variable = fu_done } }",
            block("random_country", f"limit = {{ is_real_country = yes num_locations > 3 is_ai = yes has_variable = fu_patron NOT = {{ has_variable = fu_tried_mighty }} NOT = {{ has_variable = fu_late_sphere }} {script[s].get('asks', '')} }}",
                  "save_scope_as = actor", "var:fu_patron = { save_scope_as = fu_god }",
                  f"set_variable = {{ name = fu_mighty_sphere value = flag:{s} }}", f"set_variable = {{ name = fu_mighty_twist value = flag:{t} }}",
                  *(["fu_mighty_deal = yes"] if t == "blind" and script[s]["kind"] != "none" else []), f"fu_mighty_pick_any_{s} = yes",
                  block("if", f"limit = {{ fu_mighty_can_{s} = yes }}", "set_variable = { name = fu_tried_mighty value = yes }",
                        "set_local_variable = { name = fu_done value = yes }", "fu_set_favour = { amount = 100 }", "fu_mighty_begin = yes"))),
            block("if", "limit = { NOT = { has_local_variable = fu_done } }", f'debug_log = "FU_UNTRIED|[GetDateString]|mighty_{s} {t}"')))
    months = {1: ["set_global_variable = { name = fu_testing value = yes }"], 2: wars(data)}
    for tag in reach_of(data):
        months[1].append(f"c:{tag} = {{ save_scope_as = actor clear_local_variable_list = fu_candidates {castbook.candidates('foreign_places', 'fu_candidates')} "
                         "set_global_variable = { name = fu_log_a value = 0 } every_in_local_list = { variable = fu_candidates change_global_variable = { name = fu_log_a add = 1 } "
                         "if = { limit = { fu_in_reach = no } change_global_variable = { name = fu_log_a add = 100000 } } } "
                         "debug_log = \"FU_REACH|[GetDateString]|[THIS.GetCountry.GetTag]|[GetGlobalVariable('fu_log_a').GetValue]\" }")
    # Two pairs a month; the first half with the numbers of the first age, the second half with those of the fifth
    half = len(pairs) // 2
    for n in range(len(pairs)):
        months.setdefault(4 + n // 2 + (n >= half), []).append(f"fu_trial_{n} = yes")
    months[3] = ["set_global_variable = { name = fu_age value = 1 }"]
    months.setdefault(4 + half // 2, []).insert(0, "set_global_variable = { name = fu_age value = 5 }")
    # The race: an age begins, and three of the chosen countries get their 100 favour
    start = 5 + len(pairs) // 2
    for i, month in enumerate((start, start + 3)):
        months.setdefault(month, []).extend([
            f"set_global_variable = {{ name = fu_age value = {i} }}", "fu_mighty_age = yes", "set_local_variable = { name = fu_n value = 0 }",
            "every_in_global_list = { variable = fu_heroes if = { limit = { local_var:fu_n < 3 } fu_set_favour = { amount = 100 } change_local_variable = { name = fu_n add = 1 } } }"])
    # Monasteries as the player builds them, in the capital and abroad. The game counts one abroad only when it is finished, so its place is looked for
    months[2].append("random_country = { limit = { num_locations > 20 is_ai = yes any_neighbor_country = { num_locations > 3 } } add_gold = 1000 set_global_variable = { name = fu_trial_builder value = this } "
                     "capital = { construct_building = { building_type = building_type:fu_monastery owner = global_var:fu_trial_builder } } "
                     "random_neighbor_country = { limit = { num_locations > 3 } capital = { construct_building = { building_type = building_type:fu_monastery_abroad owner = global_var:fu_trial_builder } } } }")
    months.setdefault(28, []).append("global_var:fu_trial_builder = { " + say("BUILT", "total_building_levels_including_construction:fu_monastery",
                                                                                      "0 every_owned_foreign_building_location = { limit = { any_buildings_in_location = { building_type = building_type:fu_monastery_abroad owner = global_var:fu_trial_builder } } add = 1 }") + " }")
    for month in (6, 12, 18, 24, 29):         # what the computer has, and what is left of its influence
        months.setdefault(month, []).append("set_global_variable = { name = fu_log_x value = 0 } set_global_variable = { name = fu_log_y value = 0 } every_country = { limit = { has_variable = fu_patron } "
                                            "change_global_variable = { name = fu_log_x add = total_building_levels_including_construction:fu_monastery } change_global_variable = { name = fu_log_y add = religious_influence } } "
                                            'debug_log = "FU_MONKS|[GetDateString]|[GetGlobalVariable(\'fu_log_x\').GetValue]|[GetGlobalVariable(\'fu_log_y\').GetValue]"')
    return {"in_game/common/scripted_effects/fu_trial.txt": join(effects), "in_game/common/on_action/fu_trial.txt": on_action(months)}


# --- holy sites (validate.py sites) ----------------------------------------------------------------

def say(kind, *values):
    """Lines that write FU_<kind>|date|tag of this country|values. A value is a script value, or "=text" for a plain word."""
    lines, shown = [], []
    for letter, v in zip("abcde", values):
        if v.startswith("="):
            shown.append(v[1:])
        else:
            lines.append(f"set_global_variable = {{ name = fu_log_{letter} value = {{ value = {v} }} }}")
            shown.append(f"[GetGlobalVariable('fu_log_{letter}').GetValue]")
    return " ".join([*lines, f'debug_log = "FU_{kind}|[GetDateString]|[THIS.GetCountry.GetTag]|{"|".join(shown)}"'])


def sites_trial():
    data = export.load(1)
    world = playworld.world_now(data)
    known, gods, all_sites = religion.aspects(), {g["id"]: g for g in world["gods"]}, sites.of_history(data, world)
    numbers = content.load("religious_modifiers")["spheres"]
    months = {1: ["set_global_variable = { name = fu_testing value = yes }"], 2: [], 3: [], 4: [], 5: [], 6: [], 8: []}
    for one in all_sites:
        s = sites.sphere(gods[one["god"]], known)
        months[2].append(f"location:{one['place']} = {{ save_scope_as = fu_here owner = {{ "
                         + say("SITEAT", f"={one['place']}", "scope:fu_here.location_num_holy_sites", "scope:fu_here.location_holy_site_importance", "scope:fu_here.var:fu_site_worth") + " } }")
        # A country without this god takes the place, and gives it back three months later
        m = numbers[s]["number"][0]
        here = f"location:{one['place']} = {{ save_scope_as = fu_here if = {{ limit = {{ has_variable = fu_site_god }} var:fu_site_god = {{ save_scope_as = fu_site_of }} }} "
        months[3].append(here + "owner = { save_scope_as = fu_was } random_country = { limit = { is_neighbor_of = scope:fu_was fu_has_this_god = no num_locations > 2 NOT = { has_variable = fu_took } } save_scope_as = fu_taker } "
                         f"if = {{ limit = {{ has_variable = fu_site_god exists = scope:fu_taker is_capital = no fu_site_of_ours = yes scope:fu_was = {{ num_locations > 1 }} }} set_variable = {{ name = fu_first_owner value = scope:fu_was }} "
                         f"scope:fu_taker = {{ set_variable = {{ name = fu_took value = yes }} }} set_variable = {{ name = fu_second_owner value = scope:fu_taker }} "
                         f"scope:fu_was = {{ {say('TAKEN', f'={one["place"]}', '=before', f'modifier:{m}', 'fu_reasons_against_taker', 'fu_neighbours_who_care')} }} "
                         "change_location_owner = scope:fu_taker } clear_saved_scope = fu_taker }")
        for month, when in ((5, "after"), (8, "back")):
            months[month].append(here + "if = { limit = { has_variable = fu_site_god has_variable = fu_first_owner exists = var:fu_first_owner exists = var:fu_second_owner } var:fu_second_owner = { save_scope_as = fu_taker } var:fu_first_owner = { "
                                 + say("TAKEN", f"={one['place']}", f"={when}", f"modifier:{m}", "fu_reasons_against_taker", "fu_neighbours_who_care") + " } } }")
        months[6].append(here + "if = { limit = { has_variable = fu_first_owner exists = var:fu_first_owner } change_location_owner = var:fu_first_owner } }")
    # New sites of every god, one of them twice at one place: the more important one stays
    for g in gods:
        # two months between them: a site made today is not yet in the list of the country (every_holy_site_in_country)
        months[2] = months.get(2, []) + [f"god:fu_{g} = {{ save_scope_as = fu_god }} random_country = {{ limit = {{ num_locations > 5 has_variable = fu_patron var:fu_patron = scope:fu_god NOT = {{ any_owned_location = {{ has_variable = fu_site_god }} }} }} "
                         "random_owned_location = { limit = { fu_town = yes } save_scope_as = fu_spot } } "
                         f"if = {{ limit = {{ exists = scope:fu_spot }} fu_make_site = {{ place = scope:fu_spot importance = 1 }} set_global_variable = {{ name = fu_spot_{g} value = scope:fu_spot }} }} clear_saved_scope = fu_spot"]
        months[4].append(f"if = {{ limit = {{ has_global_variable = fu_spot_{g} }} god:fu_{g} = {{ save_scope_as = fu_god }} global_var:fu_spot_{g} = {{ save_scope_as = fu_spot }} "
                         "fu_make_site = { place = scope:fu_spot importance = 5 } fu_make_site = { place = scope:fu_spot importance = 2 } "
                         "scope:fu_spot = { save_scope_as = fu_here owner = { " + say("SITEAT", f"=new_{g}", "scope:fu_here.location_num_holy_sites", "scope:fu_here.location_holy_site_importance", "scope:fu_here.var:fu_site_worth") + " } } clear_saved_scope = fu_spot }")
    # The computer builds at its sites, and one site is destroyed by a country that does not believe in it
    for month in range(9, 15):
        months.setdefault(month, []).append("every_in_global_list = { variable = fu_holy_places limit = { has_owner = yes OR = { fu_site_is_order = yes fu_site_is_prosperity = yes } } save_scope_as = fu_here "
                                            "owner = { add_gold = 500 while = { count = 10 fu_computer_and_sites = yes } " + say("BUILT", "scope:fu_here.fu_court_levels", "scope:fu_here.fu_workshop_levels", "scope:fu_here.var:fu_site_worth") + " } }")
    months[7] = ["random_country = { limit = { any_owned_location = { has_variable = fu_site_god fu_site_of_ours = no } } save_scope_as = actor random_owned_location = { limit = { has_variable = fu_site_god fu_site_of_ours = no } save_scope_as = target } "
                 + say("GONE", "=before", "stability", "scope:target.location_num_holy_sites") + " fu_destroy_site = yes " + say("GONE", "=after", "stability", "scope:target.location_num_holy_sites") + " }"]
    values = """# of all countries, scope:fu_taker = who took the place, scope:fu_site_of = its god
fu_reasons_against_taker = { value = 0 every_country = { limit = { has_casus_belli_of_type_on = { target = scope:fu_taker type = casus_belli:fu_holy_site_lost } } add = 1 } }
fu_neighbours_who_care = { value = 0 every_country = { limit = { num_locations > 0 is_neighbor_of = scope:fu_taker fu_has_this_god = yes } add = 1 } }
"""
    return {"in_game/common/on_action/fu_trial.txt": on_action(months), "in_game/common/script_values/fu_trial.txt": values}


# --- weather (validate.py weather) ----------------------------------------------------------------

def weather():
    """Fronts sent by countries of the computer, wild ones, and those that a battle leaves; one a month, so that their ways do not mix."""
    data = export.load(1)
    months = {1: ["set_global_variable = { name = fu_testing value = yes }"], 2: wars(data)}
    names = [castbook.key(m) for m, e in castbook.read().items() if "fu_front" in e["do"] and "scope:target_2" in e["do"]]
    needs = {"unopened_doors": "any_country_at_war_with = { any_owned_location = { has_siege = yes } }", "despair": "num_locations > 20"}         # without these there is nothing to send it against
    stage = {"despair": "create_rebel = { category = estate estate = peasants_estate name = enclosure_riots } every_rebel = { add_rebel_progress = 0.6 }"}
    for month in range(3, 15):
        months[month] = ["fu_wild_weather = yes"] if month % 4 == 0 else [
            "set_local_variable = { name = fu_n value = 0 }",
            *(f"while = {{ count = {25 if k in needs else 1} random_country = {{ limit = {{ is_ai = yes num_locations > 3 has_variable = fu_patron NOT = {{ has_variable = fu_request }} {needs.get(k, '')} }} save_scope_as = actor "
              f"var:fu_patron = {{ save_scope_as = fu_god }} fu_set_favour = {{ amount = 100 }} fu_add_power = {{ amount = 200 }} {stage.get(k, "")} fu_try_{k} = yes }} }}" for k in names)]
        months[month].append("random_country = { limit = { at_war = yes any_army = { exists = unit_location unit_location = { has_owner = yes } } } random_army = { limit = { exists = unit_location unit_location = { has_owner = yes } } "
                             "save_scope_as = actor } fu_leave_dead_of_trial = yes }")
    text = "fu_leave_dead_of_trial = { scope:actor.unit_location = { save_scope_as = fu_field_of_dead } fu_leave_them = yes }\n"
    return {"in_game/common/on_action/fu_trial.txt": on_action(months), "in_game/common/scripted_effects/fu_trial.txt": text}


# --- casting by hand (validate.py casting) --------------------------------------------------------

def casting():
    """Countries of the computer play the player: a miracle is pointed at a place in reach, twice, at one out of reach, and without the favour for it."""
    data = export.load(1)
    world = playworld.world_now(data)
    granted, script, tiers = castbook.grants(world), castbook.read(), content.load("power")["tiers"]
    names = [m for m, e in script.items() if e["kind"] == "location" and "second" not in e and "asks" not in e and granted[castbook.base(m)]
             and e["list"] in ("foreign_places", "places_in_reach", "border_places", "towns_in_reach", "own_places")]
    months = {1: ["set_global_variable = { name = fu_testing value = yes }"]}
    for n, m in enumerate(names * 2):
        k, e = castbook.key(m), script[m]
        price = tiers[castbook.table()[castbook.base(m)]["tier"]]["favour"]
        can = lambda case, at: (  # noqa: E731
            f"set_global_variable = {{ name = fu_log_a value = 0 }} if = {{ limit = {{ can_do_generic_action = {{ generic_action = generic_action:fu_m_{k} recipient = scope:actor.religion target = scope:{at} }} }} "
            f"set_global_variable = {{ name = fu_log_a value = 1 }} }} set_global_variable = {{ name = fu_log_b value = fu_favour }} "
            f"debug_log = \"FU_CAST|[GetDateString]|[THIS.GetCountry.GetTag]|{m}|{case}|[GetGlobalVariable('fu_log_a').GetValue]|[GetGlobalVariable('fu_log_b').GetValue]|{price}\" ")
        months.setdefault(3 + n % 6, []).append(
            f"random_country = {{ limit = {{ is_ai = yes num_locations > 3 has_variable = fu_patron NOT = {{ has_variable = fu_by_hand }} NOT = {{ has_variable = fu_request }} fu_may_ask = yes fu_grants_{castbook.base(m)} = yes }} "
            "save_scope_as = actor clear_saved_scope = fu_far clear_saved_scope = target set_variable = { name = fu_by_hand value = yes } fu_set_favour = { amount = 90 } "
            "var:fu_patron = { save_scope_as = fu_god fu_add_power = { amount = 200 } } "
            f"fu_pick_any_{k} = yes if = {{ limit = {{ exists = scope:target fu_can_{k} = yes }} scope:target = {{ save_scope_as = fu_near }} "
            "random_country = { limit = { num_locations > 3 NOT = { is_neighbor_of = scope:actor } NOT = { this = scope:actor } NOT = { is_subject_of = scope:actor } } random_owned_location = { limit = { fu_in_reach = no } save_scope_as = fu_far } } "
            + can("near", "fu_near") + "if = { limit = { exists = scope:fu_far } " + can("far", "fu_far") + "} "
            "fu_set_favour = { amount = 10 } " + can("poor", "fu_near") + "fu_set_favour = { amount = 90 } "
            f"fire_generic_action = {{ type = fu_m_{k} actor = scope:actor recipient = scope:actor.religion target = scope:fu_near }} " + can("again", "fu_near") + "} }")
    picks = [block(f"fu_pick_any_{castbook.key(m)}", *castbook.pick(m, script[m])) for m in names]
    return {"in_game/common/on_action/fu_trial.txt": on_action(months), "in_game/common/scripted_effects/fu_trial.txt": join(picks)}


# --- demands (validate.py demands) ------------------------------------------------------------------

def demands():
    """Each kind of task, whole and by half, for countries that can do it; every window once; and many countries whose demand is due this year."""
    import demandbook
    asks, months = demandbook.table(), {1: ["set_global_variable = { name = fu_testing value = yes }"]}
    kinds = {}
    for a, (task, _, thing) in asks.items():
        kinds.setdefault((task, "" if task != "building" else thing), a)
    who = lambda extra: (f"random_country = {{ limit = {{ is_real_country = yes is_ai = yes num_locations > 3 at_war = no has_variable = fu_patron NOT = {{ has_variable = fu_demand }} {extra} }} ")  # noqa: E731
    for n, ((task, thing), a) in enumerate(kinds.items()):
        can = demandbook.possible(task, thing)
        rare = 8 if task in ("debt", "ship", "spies", "war", "road", "tolerate") else 2             # few countries can do them, and some never finish
        for m, answer in enumerate(("fu_comply", "fu_bargain") * rare):
            extra = {"debt": "any_loan = { loan_amount < 100 }", "tolerate": "fu_dislike_faith_1 = no", "war": "fu_can_win_demanded_war = yes", "road": "any_owned_location = { count >= 9 fu_without_road = yes }",
                     "alliance": "any_known_country = { is_allied_with = { target = prev } }"}.get(task, can)
            months.setdefault(2 + (n + m) % 4, []).append(
                who(extra) + f"save_scope_as = actor var:fu_patron = {{ save_scope_as = fu_god }} add_gold = 300 set_variable = {{ name = fu_demand value = flag:{a} }} fu_note_task = yes {answer} = yes "
                "if = { limit = { has_variable = fu_task_keeps } set_variable = { name = fu_task_time value = yes months = 4 } } }")
    # What is broken: a war during a promised peace, a building in the woods, a war that never came
    begin = lambda a: f"var:fu_patron = {{ save_scope_as = fu_god }} set_variable = {{ name = fu_demand value = flag:{a} }} fu_note_task = yes fu_comply = yes "  # noqa: E731
    months[3].append(who("fu_can_win_demanded_war = yes") + begin("peace") + "random_neighbor_country = { limit = { fu_may_be_attacked = yes } save_scope_as = fu_prey } declare_war_with_cb = { target = scope:fu_prey type = casus_belli:cb_conquer_province } }")
    months[3].append(who("any_owned_location = { location_rank = location_rank:rural_settlement fu_wild_wood = yes }") + begin("nature") + "if = { limit = { has_variable = fu_task_place } var:fu_task_place = { change_location_rank = location_rank:town } } }")
    months[3].append(who("any_port_in_country = { count >= 1 }") + begin("water") + "set_variable = { name = fu_task_base value = 1000 } set_variable = { name = fu_task_time value = yes months = 3 } }")
    # Every window, answered by the computer as it likes
    for n, a in enumerate(asks):
        months.setdefault(6 + n % 4, []).append(who("") + f"var:fu_patron = {{ save_scope_as = fu_god }} set_variable = {{ name = fu_demand value = flag:{a} }} fu_note_task = yes fu_ask_the_player = yes }}")
    for n in range(1, 6):
        months[7].append(who("") + f"var:fu_patron = {{ save_scope_as = fu_god }} fu_find_voice = yes trigger_event_non_silently = {{ id = fu_voice.{n} }} }}")
    # Many at once: a demand is due, or the country has lied
    months[1].append("every_country = { limit = { has_variable = fu_patron is_ai = yes num_locations > 0 } random_list = { 1 = { set_variable = { name = fu_next_demand value = 1337 } } "
                     "1 = { set_variable = { name = fu_pretends value = yes years = 5 } fu_write_in_book = { what = fulfilled favour = 0.5 years = 10 } fu_log_demand = { what = lies } } 1 = { } } }")
    return {"in_game/common/on_action/fu_trial.txt": on_action(months)}


# --- deeds (validate.py deeds) ----------------------------------------------------------------------

def deeds():
    """Three months in which every god has much to spend, then a year as it is; books with entries, counts that are nearly full."""
    counts = {k: v["counts"]["number"] for k, v in religion.load("behaviour")["spheres"].items()}
    entry = lambda what, favour: f"1 = {{ fu_write_in_book = {{ what = {what} favour = {favour} years = 10 }} }}"  # noqa: E731
    months = {1: ["set_global_variable = { name = fu_testing value = yes }",
                  "every_country = { limit = { has_variable = fu_patron num_locations > 0 } random_list = { 8 = { } " + " ".join(
                      entry(*x) for x in (("refused", -0.5), ("caught", -1), ("fulfilled", 0.5), ("counted", 0.5))) + " } " + " ".join(
                      f"if = {{ limit = {{ has_variable = fu_sphere var:fu_sphere = flag:{s} }} set_variable = {{ name = fu_counter value = {n - 1} }} }}" for s, n in counts.items()) + " }",
                  "every_country = { limit = { has_variable = fu_patron num_locations > 3 } random = { chance = 3 add_to_variable_list = { name = fu_sites_destroyed target = var:fu_patron years = 20 } } }"]}
    for m in range(2, 5):
        months[m] = ["every_in_global_list = { variable = fu_gods save_scope_as = fu_god fu_add_own = { amount = 60 } }"]
    months[4].append("every_country = { limit = { has_variable = fu_sphere var:fu_sphere = flag:secrecy } random_neighbor_country = { save_scope_as = fu_watched } "
                     "if = { limit = { exists = scope:fu_watched } add_spy_network = { target = scope:fu_watched value = 100 } } }")
    for n, way in ((1, "help"), (2, "harm")):       # the windows too, answered by the computer
        months[8] = months.get(8, []) + [f"random_country = {{ limit = {{ has_variable = fu_why has_variable = fu_did }} var:fu_patron ?= {{ save_scope_as = fu_god }} fu_find_voice = yes trigger_event_non_silently = {{ id = fu_deed.{n} }} }}"]
    return {"in_game/common/on_action/fu_trial.txt": on_action(months)}


# --- events of the spheres (validate.py events) ----------------------------------------------------

def spheres():
    """Every option of every event once, by the first country that could have it; what comes later comes after two months. Wars, subjects and rebels are made for it."""
    import spherebook
    data = export.load(1)
    files, chosen = spherebook.files(playworld.world_now(data), trial=True)
    look = block("fu_look_at_country", *(f"set_global_variable = {{ name = fu_$when$_{k} value = {v} }}" for k, v in spherebook.SEEN.items()))
    each = 20
    parts = [chosen[i:i + each] for i in range(0, len(chosen), each)]
    months = {1: ["set_global_variable = { name = fu_testing value = yes }"], 3: wars(data),
              2: ["every_country = { limit = { num_locations > 2 } random_list = { 6 = { } 1 = { create_rebel = { category = estate estate = peasants_estate save_scope_as = fu_rebels } scope:fu_rebels ?= { add_rebel_progress = 0.5 } } "
                  "1 = { create_estate_loan = { amount = 50 interest = 5 months = 30 } } 1 = { set_variable = { name = fu_dead_adm value = 60 } set_variable = { name = fu_dead_dip value = 40 } set_variable = { name = fu_dead_mil value = 20 } } "
                  "1 = { random_rival = { save_scope_as = fu_watched } if = { limit = { exists = scope:fu_watched } add_spy_network = { target = scope:fu_watched value = 100 } scope:fu_watched = { add_spy_network = { target = prev value = 60 } } } } "
                  "1 = { random_province = { change_province_food_percentage = -1 } } "
                  "1 = { random_neighbor_country = { limit = { num_locations < 4 is_subject = no } save_scope_as = fu_small } if = { limit = { exists = scope:fu_small is_subject = no } save_scope_as = fu_large scope:fu_small = { make_subject_of = { target = scope:fu_large type = subject_type:vassal } } } } } }"]}
    pulse = ["monthly_country_pulse = { on_actions = { fu_trial_events } }", block("fu_trial_events", "trigger = { has_global_variable = fu_trial global_var:fu_trial >= 4 is_real_country = yes num_locations > 0 has_variable = fu_patron is_ai = yes }", block(
        "effect", *(block("if", f"limit = {{ global_var:fu_trial >= {4 + n} }}", *part) for n, part in enumerate(parts))))]
    return {**files, "in_game/common/scripted_effects/fu_trial.txt": look + "\n", "in_game/common/on_action/fu_trial.txt": on_action(months) + join(pulse)}


# --- events between gods (validate.py pantheons) and the schism (validate.py crisis) -------------------

def pantheons():
    """Every event between gods once, and no schism."""
    import riftbook
    world = playworld.world_now(export.load(1))
    months = {1: ["set_global_variable = { name = fu_testing value = yes }", "set_global_variable = { name = fu_schism_rests value = yes }"]}
    for n, name in enumerate(e for e, data in riftbook.event_list().items() if riftbook.possible(world, data)):
        months.setdefault(2 + n // 2, []).append(f"fu_between_{name} = yes")
    return {"in_game/common/on_action/fu_trial.txt": on_action(months)}


def crisis():
    """Five schisms one after another, each pushed to another outcome; the two gods are made to hate each other before each of them."""
    import riftbook
    world = playworld.world_now(export.load(1))
    rifts = {tuple(sorted(r)) for *_, r in riftbook.torn_faiths(world).values()}
    both = lambda amount: f"fu_change_opinion = {{ amount = {amount} }} fu_turn_round = yes fu_change_opinion = {{ amount = {amount} }}"  # noqa: E731
    hate = [f"god:fu_{a} = {{ save_scope_as = fu_first }} god:fu_{b} = {{ save_scope_as = fu_second }} {both(-200)}" for a, b in sorted(rifts)]
    case = lambda *n: "OR = { " + " ".join(f"global_var:fu_case = {x}" for x in n) + " }"  # noqa: E731
    change = lambda loser, winner: f"global_var:{loser} = {{ every_country_in_religion = {{ fu_joins = {{ side = global_var:{winner} }} }} }}"  # noqa: E731
    windows = {1: "fu_schism.1 fu_schism.2", 2: "fu_schism.3", 3: "fu_schism.4"}
    every = [
        "set_global_variable = { name = fu_testing value = yes }",
        "if = { limit = { NOT = { has_global_variable = fu_case } } set_global_variable = { name = fu_case value = 0 } }",
        "if = { limit = { has_global_variable = fu_sch_phase NOT = { has_global_variable = fu_counted } } change_global_variable = { name = fu_case add = 1 } set_global_variable = { name = fu_counted value = yes } }",
        "if = { limit = { NOT = { has_global_variable = fu_sch_phase } } remove_global_variable = fu_counted " + " ".join(hate) + " }",
        f"if = {{ limit = {{ has_global_variable = fu_sch_phase global_var:fu_sch_phase = 1 global_var:fu_sch_clock <= 2 {case(1)} }} fu_schism_feelings = yes {both(200)} }}",
        f"if = {{ limit = {{ has_global_variable = fu_sch_phase global_var:fu_sch_phase = 3 global_var:fu_sch_since >= 1 {case(3)} }} fu_schism_feelings = yes {both(200)} }}",
        f"if = {{ limit = {{ has_global_variable = fu_sch_phase global_var:fu_sch_phase = 3 global_var:fu_sch_since = 2 {case(2)} }} {change('fu_sch_b', 'fu_sch_a')} }}",
        f"if = {{ limit = {{ has_global_variable = fu_sch_phase global_var:fu_sch_phase = 3 global_var:fu_sch_since = 2 {case(5)} }} {change('fu_sch_a', 'fu_sch_b')} }}",
        *(f"if = {{ limit = {{ has_global_variable = fu_sch_phase global_var:fu_sch_phase = {phase} }} fu_name_schism = yes "
          f"global_var:fu_sch_old = {{ random_country_in_religion = {{ limit = {{ is_ai = yes }} {' '.join(f'trigger_event_silently = {{ id = {e} }}' for e in events.split())} }} }} }}"
          for phase, events in windows.items()),
        "if = { limit = { has_global_variable = fu_sch_phase global_var:fu_sch_phase = 3 } fu_name_schism = yes set_local_variable = { name = fu_n1 value = 0 } set_local_variable = { name = fu_n2 value = 0 } set_local_variable = { name = fu_n3 value = 0 } set_local_variable = { name = fu_n4 value = 0 } set_local_variable = { name = fu_n5 value = 0 } set_local_variable = { name = fu_n6 value = 0 } every_country = { limit = { OR = { religion = global_var:fu_sch_a religion = global_var:fu_sch_b } } change_local_variable = { name = fu_n1 add = 1 } if = { limit = { is_ai = yes at_war = no is_subject = no } change_local_variable = { name = fu_n2 add = 1 } if = { limit = { stability >= 0 } change_local_variable = { name = fu_n3 add = 1 } save_scope_as = fu_believer save_scope_as = fu_asked if = { limit = { any_neighbor_country = { fu_other_side_of_prev = yes } } change_local_variable = { name = fu_n4 add = 1 } if = { limit = { any_neighbor_country = { fu_other_side_of_believer = yes fu_may_be_attacked = yes } } change_local_variable = { name = fu_n5 add = 1 } if = { limit = { any_neighbor_country = { fu_other_side_of_believer = yes fu_may_be_attacked = yes total_population < scope:fu_believer.total_population } } change_local_variable = { name = fu_n6 add = 1 } } } } } } } set_global_variable = { name = fu_log_a value = local_var:fu_n1 } set_global_variable = { name = fu_log_b value = local_var:fu_n2 } set_global_variable = { name = fu_log_c value = local_var:fu_n3 } set_global_variable = { name = fu_log_d value = local_var:fu_n4 } set_global_variable = { name = fu_log_e value = local_var:fu_n5 } set_global_variable = { name = fu_log_f value = local_var:fu_n6 } debug_log = \"FU_SEEK|[GetDateString]|[GetGlobalVariable('fu_log_a').GetValue]|[GetGlobalVariable('fu_log_b').GetValue]|[GetGlobalVariable('fu_log_c').GetValue]|[GetGlobalVariable('fu_log_d').GetValue]|[GetGlobalVariable('fu_log_e').GetValue]|[GetGlobalVariable('fu_log_f').GetValue]\" }",            # how many could go to a war of faith, one condition after the other
        "if = { limit = { NOT = { has_global_variable = fu_sch_phase } has_global_variable = fu_sch_outcome } fu_name_schism = yes "
        "global_var:fu_sch_old = { random_country_in_religion = { trigger_event_silently = { id = fu_schism.5 } } } }",
    ]
    return {"in_game/common/on_action/fu_trial.txt": "\n".join([block("weather_monthly_pulse", "on_actions = { fu_trial_month }"), block("fu_trial_month", block("effect", *every))]) + "\n"}


def quarrel():
    """For the run of 100 years (validate.py balance): from 1362 on the gods that could part hate each other, until one schism has begun. Nothing else."""
    import riftbook
    rifts = {tuple(sorted(r)) for *_, r in riftbook.torn_faiths(playworld.world_now(export.load(1))).values()}
    both = "fu_change_opinion = { amount = -200 } fu_turn_round = yes fu_change_opinion = { amount = -200 }"
    hate = [f"god:fu_{a} = {{ save_scope_as = fu_first }} god:fu_{b} = {{ save_scope_as = fu_second }} {both}" for a, b in sorted(rifts)]
    every = ["if = { limit = { has_global_variable = fu_sch_phase } set_global_variable = { name = fu_quarrelled value = yes } }",
             "if = { limit = { current_year >= 1362 NOT = { has_global_variable = fu_quarrelled } } " + " ".join(hate) + " }"]
    return {"in_game/common/on_action/fu_trial.txt": "\n".join([block("weather_monthly_pulse", "on_actions = { fu_trial_month }"), block("fu_trial_month", block("effect", *every))]) + "\n"}


def whims():
    """Six months in which most countries of the computer ask for something, with gods that have all the power they need (SPEC 5.3a): validate.py whims."""
    roll = lambda name, low, high: f"set_local_variable = {{ name = {name} value = {{ fixed_range = {{ min = {low} max = {high} }} }} }}"  # noqa: E731
    feel = ("every_country = { limit = { num_locations > 0 has_variable = fu_patron } save_scope_as = fu_keeper religion = { every_god_in_religion = { save_scope_as = fu_dear "
            "scope:fu_keeper = { " + roll("fu_mood", -100, 100) + " change_local_variable = { name = fu_mood subtract = fu_favour_of_god } fu_change_favour = { amount = local_var:fu_mood } } } } }")
    ask = ("every_in_global_list = { variable = fu_gods save_scope_as = fu_god fu_add_power = { amount = 3000 } } "
           "every_country = { limit = { num_locations > 0 is_ai = yes has_variable = fu_patron NOT = { has_variable = fu_request } } random = { chance = 60 save_scope_as = actor "
           "var:fu_patron = { save_scope_as = fu_god } set_local_variable = { name = fu_mood value = fu_favour } " + roll("fu_rich", 45, 100) + " fu_set_favour = { amount = local_var:fu_rich } "
           "set_local_variable = { name = fu_tier value = 1 } random = { chance = 50 set_local_variable = { name = fu_tier value = 2 } } "
           "random = { chance = 10 fu_set_favour = { amount = 100 } set_local_variable = { name = fu_tier value = 3 } } "
           "while = { count = 2 limit = { NOT = { has_variable = fu_request } } fu_look_for_a_miracle = yes } } }")
    return {"in_game/common/on_action/fu_trial.txt": on_action({1: [feel], **{m: [ask] for m in range(2, 8)}})}


def cheat():
    """For the author, to try things by hand: python tools/play.py --mods fu_play fu_trial_cheat. Two buttons among the religious actions; console: event fu_cheat.1"""
    full = {"favour": "fu_set_favour = { amount = 100 }", "power": "var:fu_patron = { save_scope_as = fu_god fu_add_power = { amount = 1000 } }"}
    actions = [block(f"fu_cheat_{k}", "type = religious", "icon = favor_god", "show_message = no", "sound = UI_action_religion_generic", "ai_tick = never",
                     "potential = { scope:actor = { is_ai = no has_variable = fu_patron } }", "allow = { always = yes }",
                     'select_trigger = { looking_for_a = religion source = actor target_flag = recipient name = "choose_religion" column = { data = name } }',
                     f"effect = {{ scope:actor = {{ custom_tooltip = fu_cheat_{k}_does hidden_effect = {{ {e} }} }} }}") for k, e in full.items()]
    texts = {"english": {"favour": ("TEST: favour 100", "Sets your favour to 100."), "power": ("TEST: a strong patron", "Gives your patron 1000 power.")},
             "russian": {"favour": ("ТЕСТ: милость 100", "Ставит вашу милость на 100."), "power": ("ТЕСТ: сильный покровитель", "Даёт вашему покровителю 1000 силы.")}}
    out = {"in_game/common/generic_actions/fu_cheat.txt": join(actions),
           "in_game/events/fu_cheat.txt": join(["namespace = fu_cheat", block(
               "fu_cheat.1", "type = country_event", "hidden = yes", "title = fu_cheat_favour", "trigger = { has_variable = fu_patron }", block("immediate", *full.values()))])}
    for lang, t in texts.items():
        lines = [f"l_{lang}:"]
        for k, (name, does) in t.items():
            lines += [f' fu_cheat_{k}: "{name}"', f' fu_cheat_{k}_desc: "{does}"', f' fu_cheat_{k}_does: "{does}"']
        out[f"main_menu/localization/{lang}/fu_cheat_l_{lang}.yml"] = "\ufeff" + "\n".join(lines) + "\n"
    return out


# --- necromancers (validate.py necromancers) -----------------------------------------------------------

def necromancers():
    """The republics of 1337 until their first elections; one begins with all movements high, and for half a year the gods think of nobody else."""
    import movebook
    names = list(movebook.table()["movements"])
    one = "every_country = { limit = { fu_necromancer_republic = yes } "
    months = {2: [one + "add_gold = 300 }", "random_country = { limit = { fu_necromancer_republic = yes } save_scope_as = actor } scope:actor = { "
                  + " ".join(f"set_variable = {{ name = fu_mv_{m} value = 70 }}" for m in names) + " add_stability = 60 fu_movements_weigh = yes set_variable = { name = fu_strongest value = flag:" + names[0] + " } fu_log_movement = { what = year } }"]}
    months[14] = [one + "fu_campaign_of_ruler = yes }"]                     # people take sides only after a year
    months[16] = [one + "add_country_modifier = { modifier = fu_mv_bad_harvest months = 12 mode = replace } trigger_event_non_silently = { id = fu_movements.1 } }"]
    for month in range(3, 15):
        months[month] = months.get(month, []) + ["every_country = { limit = { num_locations > 0 fu_necromancer_republic = no } set_variable = { name = fu_touched value = yes months = 2 } }",
                         one + "remove_variable = fu_touched }", "every_in_global_list = { variable = fu_gods save_scope_as = fu_god fu_add_own = { amount = 50 } }"]
    return {"in_game/common/on_action/fu_trial.txt": on_action(months)}


# --- vampires (validate.py vampires) -------------------------------------------------------------------

def vampires():
    """World 1 has no vampire country in 1337. Three big ones turn to the Blood Covenant: a monarchy, a republic and a theocracy; all get their privileges."""
    import bloodbook
    estates = bloodbook.table()["estates"]
    begin = []
    for e, v in estates.items():
        kind = " ".join(f"government_type = government_type:{g}" for g in v["government"])
        begin += [f"ordered_country = {{ limit = {{ {kind} num_locations > 0 is_rebel_country = no has_variable = fu_patron any_neighbor_country = {{ has_variable = fu_patron }} }} order_by = total_population max = 1 save_scope_as = fu_to_blood }}",
                  f"if = {{ limit = {{ exists = scope:fu_to_blood }} scope:fu_to_blood = {{ set_global_variable = {{ name = fu_log_m value = flag:{e} }} "
                  "debug_log = \"FU_TOBLOOD|[GetDateString]|[THIS.GetCountry.GetTag]|[GetGlobalVariable('fu_log_m').GetFlagName]\" "
                  "change_religion = religion:fu_faith_blood remove_variable = fu_patron set_variable = { name = fu_trial_blood value = yes } } clear_saved_scope = fu_to_blood }"]
    grant = ["every_country = { limit = { has_variable = fu_trial_blood } " + " ".join(
        f"if = {{ limit = {{ NOT = {{ has_estate_privilege = estate_privilege:{k} }} religion = religion:fu_faith_blood {bloodbook.governments(bloodbook.privileges()[k][0])} }} grant_estate_privilege = estate_privilege:{k} set_global_variable = {{ name = fu_log_m value = flag:{k} }} "
        "debug_log = \"FU_PRIV|[GetDateString]|[THIS.GetCountry.GetTag]|[GetGlobalVariable('fu_log_m').GetFlagName]\" }" for k in bloodbook.privileges()) + " }"]
    return {"in_game/common/on_action/fu_trial.txt": on_action({2: begin, 4: grant, 16: grant})}


# --- customs (validate.py customs) ---------------------------------------------------------------------

def customs():
    """Every second country forgets its custom and has to find another; each custom that opens something is given to five countries, the later ones too.
    From the third month on every country knows the advances of the later customs that fit it, so that computers can take them by themselves."""
    import custombook
    data, faiths = export.load(1), defaultdict(list)
    for tag, c in data["countries"].items():
        faiths[c["faith"]].append(tag)
    world = playworld.world_now(data)
    can, taken, give = custombook.offers(world), set(), []
    for f, keys in custombook.offers_later(world).items():
        can[f] = can[f] + keys
    for key, c in custombook.every().items():
        if "opens" not in c:
            continue
        if not any(key in keys for keys in can.values()):            # no faith of this world knows it: any five countries
            can["faith_18"] = can["faith_18"] + [key]
        fit = [t for f, keys in can.items() if key in keys for t in faiths[f] if t not in taken and custombook.may_have(key, data["countries"][t]["government"]["type"])][:5]
        taken |= set(fit)
        give += [f"c:{t} ?= {{ fu_forget_all_customs = yes fu_take_custom = {{ custom = {custombook.ref(key)} }} set_variable = {{ name = fu_keeps value = flag:{key} }} }}" for t in fit]
    forget = ["random_country = { limit = { num_locations > 0 } }",
              "every_country = { limit = { num_locations > 0 NOT = { has_variable = fu_keeps } num_of_religious_aspects > 0 } random = { chance = 50 fu_forget_all_customs = yes set_variable = { name = fu_forgot value = yes } add_stability = 60 } }"]
    tell = lambda m: [  # noqa: E731
        "every_country = { limit = { num_locations > 0 } fu_log_all_customs = yes }",
        *(f"every_country = {{ limit = {{ has_variable = fu_keeps {test} }} set_global_variable = {{ name = fu_log_m value = flag:{n} }} "
          "debug_log = \"FU_OPENED|[GetDateString]|[THIS.GetCountry.GetTag]|[GetGlobalVariable('fu_log_m').GetFlagName]\" }"
          for n, test in {"picture": "has_estate_privilege = estate_privilege:fu_child_in_the_picture", "walls": "OR = { has_policy = fu_walls_go_too has_policy = fu_walls_stay }",
                          "guns": "any_country_sub_unit = { OR = { sub_unit_type = unit_type:a_fu_village_gun_4 sub_unit_type = unit_type:a_fu_village_gun_5 sub_unit_type = unit_type:a_fu_village_gun_6 } }",
                          "compared": "has_variable = fu_compared", "chorus": "has_estate_privilege = estate_privilege:fu_chorus", "lots": "succession_law ?= heir_selection:fu_cradle_lots", "task": "any_cabinet_action = { this = cabinet_action:fu_pay_for_whispers }",
                          "praise": "OR = { has_country_modifier = fu_praised_adm has_country_modifier = fu_praised_dip has_country_modifier = fu_praised_mil }",
                          "two": "OR = { has_policy = fu_before_dawn has_policy = fu_after_dawn has_policy = fu_both_laws }",
                          "boats": "any_country_sub_unit = { sub_unit_type = unit_type:n_fishing_boat is_levy = yes }"}.items())]
    gone = block("fu_forget_all_customs", *(f"if = {{ limit = {{ has_religious_aspect = {custombook.ref(k)} }} remove_religious_aspect = {custombook.ref(k)} }}" for k in custombook.every()))
    homes = custombook.homes(world)
    learn = [f"every_country = {{ limit = {{ num_locations > 0 {' '.join(custombook.at_home(k, homes))} {custombook.asks(c)} }} research_advance = advance_type:{custombook.advance_of(k)} }}" for k, c in custombook.later()["customs"].items()]
    spies = ["every_country = { limit = { has_variable = fu_keeps any_cabinet_action = { this = cabinet_action:fu_pay_for_whispers } } save_scope_as = fu_heard every_neighbor_country = { limit = { num_locations > 0 } add_spy_network = { target = scope:fu_heard value = 50 } } }"]
    return {"in_game/common/on_action/fu_trial.txt": on_action({**{m: spies for m in (5, 6, 7, 9, 10, 11, 12, 13)}, 1: ["set_global_variable = { name = fu_testing value = yes }", *tell(1)], 2: give + forget[1:], 3: tell(3) + learn, 8: tell(8), 14: tell(14)}), "in_game/common/scripted_effects/fu_trial_customs.txt": gone + "\n"}


# --- tastes (validate.py tastes) ----------------------------------------------------------------------

TASTED = "pottery"
STAGES = ("plain", "race", "faith", "both", "again")    # who lives in the markets of the trial, two months each


def tastes_trial():
    """In three markets everybody becomes of a race and a faith without a taste for pottery, then of a race with it, a faith with it, both, and neither again.
    How much the demand grows tells whether the two multiply."""
    import peoples
    import tastes
    data = export.load(1)
    world = playworld.world_now(data)
    races, faiths, _ = tastes.of_world(world, data["locations"])
    fond = next(r for r, g in races.items() if TASTED in g)
    here = [f["id"] for f in world["faiths"] if f["kind"] == "active"]
    devout, plain = (next(f for f in here if (TASTED in faiths.get(f, {})) == x) for x in (True, False))
    size = {m: sum(p[1] for p in data["locations"][m]["pops"]) for m in data["markets"] if data["locations"][m].get("owner")}
    markets = sorted(size, key=size.get, reverse=True)[:3]
    made = defaultdict(list)
    for i, stage in enumerate(STAGES):
        race, faith = fond if stage in ("race", "both") else "human", devout if stage in ("faith", "both") else plain
        for m in markets:
            made[2 + 2 * i].append(f"location:{m}.market = {{ every_location_in_market = {{ every_pop = {{ change_pop_culture = culture:{peoples.key(race, 1)} change_pop_religion = religion:fu_{faith} }} }} }}")
            made[4 + 2 * i].insert(0, f"location:{m}.owner = {{ {say('TASTE', f'={m}', f'={stage}', f'"location:{m}.market.goods_demand_in_market(goods:{TASTED})"', f'location:{m}.average_satisfaction')} }}")
    return {"in_game/common/on_action/fu_trial.txt": on_action(made)}


TOPICS = {"tastes": tastes_trial, "cheat": cheat, "whims": whims, "quarrel": quarrel, "customs": customs, "vampires": vampires, "necromancers": necromancers, "pantheons": pantheons, "crisis": crisis, "events": spheres, "deeds": deeds, "demands": demands, "mighty": mighty, "sites": sites_trial, "weather": weather, "casting": casting}                  # builds fu_trial_<topic> (tools/build.py)
