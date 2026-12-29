"""Build mod/fu_miracles: do the commands behind data/miracles.yaml do what we need? A layer above fu_play (world 1).

    python experiments/miracles/build_probe.py
    python tools/segment.py miracles --mods fu_play fu_miracles --months 7
    python experiments/rewards/read_probe.py miracles

Nothing here is a feature. Every trial writes `FU_RW|<trial>|<date>|before or after ...` to debug.log.
Peaceful trials run in the first month on a few countries. Trials on armies and sieges take whatever wars and sieges there are,
every month, and look at the same army or place a month later.
"""
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/rewards")]
import mapdata  # noqa: E402
from build_probe import METADATA as META, ladder, when  # noqa: E402
from paths import MOD_DIR  # noqa: E402

OUT = MOD_DIR / "fu_miracles"
METADATA = META.replace("fu_rewards", "fu_miracles")


def pick():
    w = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))
    places, countries, land, rel = w["locations"], w["countries"], mapdata.locations(), w["relations"]
    mine = defaultdict(list)
    for p, v in places.items():
        if "owner" in v:
            mine[v["owner"]].append(p)
    subjects = {t for a, b, *_ in rel["subjects"] for t in (a, b)}
    fighting = {t for war in w["wars"] for side in war for t in side}
    allies = [(a, b) for a, b, kind, *_ in rel["mutual"] if kind == "alliance"]
    calm = lambda t: t not in subjects and t not in fighting and t in mine  # noqa: E731
    near = {o: {places[q].get("owner") for p in mine[o] for q in land[p]["neighbours"]} - {o, None} for o in mine}
    size = lambda p, kind=None: sum(x[1] for x in places[p]["pops"] if kind in (None, x[0]))  # noqa: E731
    big = sorted((t for t in countries if calm(t)), key=lambda t: -len(mine[t]))
    a = big[3]
    b = next(t for t in sorted(near[a], key=lambda t: -len(mine[t])) if calm(t) and len(mine[t]) >= 3)
    far = next(t for t in big[10:] if t not in near[a] and t != b and countries[t]["race"] != countries[a]["race"])
    capital = countries[a]["capital"]
    rural = sorted((p for p in mine[a] if places[p]["rank"] == "rural_settlement" and p != capital), key=lambda p: -size(p, "peasants"))
    town = next(p for t in big[4:] if t not in (b, far) for p in mine[t] if places[p]["rank"] == "town")
    foreign = next(p for p in sorted(mine[b]) if p != countries[b]["capital"])
    rivals = next((x, y) for x, y in rel["rivals"] if calm(x) and calm(y))
    allied = next((x, y) for x, y in allies if calm(x) and calm(y) and not {x, y} & {a, b, far})
    busy, wars = {a, b, far, *rivals, *allied}, []
    for t in big[4:]:
        victim = next((n for n in sorted(near[t], key=lambda n: len(mine[n])) if calm(n) and n not in busy and len(mine[n]) >= 4), None)
        if t not in busy and victim and len(wars) < 25:
            wars.append((t, victim))
            busy |= {t, victim}
    levy, debt = [t for t in big[4:] if t not in busy][:2]
    out = {"a": a, "b": b, "far": far, "capital": capital, "near_capital": countries[b]["capital"], "town_up": rural[0], "peasants": rural[1], "split": rural[2],
           "market": town, "foreign": foreign, "rival": rivals, "allied": allied, "art": w["art"][0]["at"],
           "fort": next(at for kind, owner, at, _ in w["buildings"] if kind == "castle" and owner in big), "levy": levy, "debt": debt, "wars": wars}
    print(out)
    return out


def number(trial, trigger, steps):
    return ladder(trial, trigger, steps)


SIEGE = "days [THIS.GetLocation.GetSiege.GetTotalDays] phase [THIS.GetLocation.GetSiege.GetSiegePhaseProgress] chance [THIS.GetLocation.GetSiege.GetFallChance] breaches [THIS.GetLocation.GetSiege.GetNumOfBreach]"
def sizes(trial, kind):
    """How many people of a kind a place has, in thousands, at least."""
    out = ""
    for i, n in enumerate((20, 10, 5, 3, 2, 1, 0.5, 0.2, 0.1, 0.01)):
        out += (f'{"else_if" if i else "if"} = {{ limit = {{ any_pop = {{ pop_type = pop_type:{kind} pop_size >= {n} }} }} '
                f'debug_log = "FU_RW|{trial}|[GetDateString]|{n}" }} ')
    return out + f'else = {{ debug_log = "FU_RW|{trial}|[GetDateString]|none" }}'


GARRISON = [0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 5, 10, 100, 500, 1000, 2000]
SHARES = [n / 50 for n in range(1, 51)]


def peaceful(p):
    a, b, far = f"c:{p['a']}", f"c:{p['b']}", f"c:{p['far']}"
    r1, r2 = (f"c:{t}" for t in p["rival"])
    x1, x2 = (f"c:{t}" for t in p["allied"])
    steps = [1, 2, 3, 5, 8, 12, 20, 30, 50, 80, 120, 200, 400]
    return f"""
	location:{p["town_up"]} = {{ change_location_rank = location_rank:town {when("town_up", "location_rank = location_rank:town")} }}
	location:{p["capital"]} = {{
		add_road_to = {{ target = location:{p["near_capital"]} type = gravel_road }}
		{when("road to a neighbour's capital", f"has_road_to = location:{p['near_capital']}")}
	}}
	location:{p["market"]} = {{ {when("market before", "is_market_center = yes")} save_scope_as = fu_mi_market }}
	create_market = {{ builder = scope:fu_mi_market.owner location = scope:fu_mi_market price = price:create_market price_modifier = 0 instant = yes }}
	location:{p["market"]} = {{ {when("market after", "is_market_center = yes")} }}
	location:{p["peasants"]} = {{
		{sizes("burghers before", "burghers")}
		every_pop = {{ limit = {{ pop_type = pop_type:peasants }} split_pop = {{ fraction = 0.25 type = pop_type:burghers }} }}
		{sizes("burghers after a split", "burghers")}
	}}
	location:{p["split"]} = {{
		every_pop = {{ limit = {{ pop_type = pop_type:peasants }} split_pop = {{ fraction = 0.1 religion = {far}.religion }} }}
		{when("faith by a split", f"any_pop = {{ religion = {far}.religion }}")}
		every_pop = {{ limit = {{ pop_type = pop_type:peasants }} split_pop = {{ fraction = 0.1 culture = {far}.culture }} }}
		{when("people by a split", f"any_pop = {{ culture = {far}.culture }}")}
	}}
	{a} = {{
		{when("family before", f"has_accepted_culture = {far}.culture")}
		add_accepted_culture = {far}.culture
		{when("family after", f"has_accepted_culture = {far}.culture")}
		{number("value before", '"societal_value(centralization_vs_decentralization)"', [-80, -60, -40, -20, 0, 20, 40, 60, 80])}
		set_societal_value = {{ type = centralization_vs_decentralization value = -60 }}
		{number("value after", '"societal_value(centralization_vs_decentralization)"', [-80, -60, -40, -20, 0, 20, 40, 60, 80])}
		{when("strict before", "has_policy = strict_censorship")}
		add_policy = policy:no_censorship
		{when("strict after", "has_policy = strict_censorship")} {when("law changed", "has_policy = no_censorship")}
		lift_fog_of_war = {far}
		create_relation = {{ type = relation_type:alliance first = {a} second = {far} }}
		{when("alliance far away", f"is_allied_with = {{ target = {far} }}")}
		{when("nickname before", "ruler ?= { has_nickname = yes }")}
		ruler ?= {{ set_nickname = fu_mi_wobbly {number("traits before", "num_of_traits", [1, 2, 3, 4])} remove_traits_of_category = ruler {number("traits gone", "num_of_traits", [1, 2, 3, 4])}
			add_random_trait_from_category = ruler {number("traits new", "num_of_traits", [1, 2, 3, 4])} }}
		{when("nickname after", "ruler ?= { has_nickname = yes }")}
		random_character = {{ limit = {{ is_ruler = no is_heir = no is_adult = yes }} save_scope_as = fu_mi_heir }}
		set_as_designated_heir = scope:fu_mi_heir
	}}
	scope:fu_mi_heir ?= {{ {when("heir chosen", f"is_heir_of = {a}")} }}
	{b} = {{
		random_character = {{ limit = {{ is_ruler = no is_heir = no is_adult = yes }} save_scope_as = fu_mi_guest }}
		ruler ?= {{ save_scope_as = fu_mi_king }}
		heir ?= {{ save_scope_as = fu_mi_prince }}
	}}
	scope:fu_mi_guest ?= {{ move_country = {a} {when("person comes", f"owner = {a}")} }}
	scope:fu_mi_king ?= {{ remove_ruler = {b} {when("ruler has left", "is_ruler = no")} }}
	scope:fu_mi_prince ?= {{ {b} = {{ set_new_ruler = scope:fu_mi_prince }} }}
	{b} = {{ {when("another rules at once", "has_ruler = yes")} }}
	c:{p["debt"]} = {{
		ruler ?= {{ save_scope_as = fu_mi_tired }}
		if = {{ limit = {{ has_heir = yes }} set_new_ruler = heir {when("the heir rules", "NOT = { ruler ?= scope:fu_mi_tired }")} }}
	}}
	{" ".join(f"c:{x} = {{ declare_war_with_cb = {{ target = c:{y} type = casus_belli:cb_humiliate }} raise_all_levies = {{ type = army instant = yes }} }}" for x, y in p["wars"])}
	{far} = {{
		random_character = {{ limit = {{ is_adult = yes is_married = no is_female = yes }} save_scope_as = fu_mi_bride }}
		{number("research before", "research_progress", steps)}
		add_research_progress = -1000
		{number("research after", "research_progress", steps)}
		{number("gold before", "gold", [0, 100, 300, 1000, 3000, 10000])}
		set_gold = {{ value = gold multiply = 0.5 }}
		{number("gold after", "gold", [0, 100, 300, 1000, 3000, 10000])}
	}}
	{r1} = {{ random_character = {{ limit = {{ is_adult = yes is_married = no is_female = no }} save_scope_as = fu_mi_groom }} }}
	scope:fu_mi_bride ?= {{ if = {{ limit = {{ exists = scope:fu_mi_groom }} move_country = {r1} marry_character = scope:fu_mi_groom {when("wedding", "is_married = yes")}
		if = {{ limit = {{ is_married = no }} marry_character_ignore_blocks = scope:fu_mi_groom {when("wedding whatever they say", "is_married = yes")} }} }} }}
	{x1} = {{
		{when("allies before", f"is_allied_with = {{ target = {x2} }}")}
		annul_all_treaties_with = {x2}
		{when("allies after", f"is_allied_with = {{ target = {x2} }}")}
		add_truce_with = {{ target = {x2} years = 5 mutual = yes }}
		{when("truce", f"has_truce_with = {x2}")}
		remove_truce_with = {x2}
		{x2} = {{ remove_truce_with = {x1} }}
		{when("truce gone", f"has_truce_with = {x2}")}
	}}
	location:{p["foreign"]} = {{
		change_location_owner = {a} add_core = {a} change_integration_level = core
		{when("owner without a war", f"owner = {a}")} {when("core", f"is_core_of = {a}")}
	}}
	{a} = {{ {when("no war for the place", f"at_war_with = {b}")} }}
	random_work_of_art = {{ limit = {{ exists = owner NOT = {{ owner = {a} }} }} move_art = location:{p["capital"]} {when("art comes home", f"location ?= location:{p['capital']}")} }}
	c:{p["levy"]} = {{
		{number("levies before", "num_regiments", steps)}
		raise_all_levies = {{ type = army instant = yes }}
		{number("levies after", "num_regiments", steps)}
		capital = {{ create_sub_unit = unit_type:a_light_cavalry create_sub_unit = unit_type:a_light_cavalry create_sub_unit = unit_type:a_light_cavalry }}
		{number("horsemen after", "num_regiments", steps)}
	}}
	random_country = {{
		limit = {{ num_loans >= 1 }}
		{number("loans before", "num_loans", [1, 2, 3, 5, 8])} pay_off_loans = {{ fraction = 1 }} {number("loans after", "num_loans", [1, 2, 3, 5, 8])}
	}}
	every_country = {{ limit = {{ NOT = {{ this = {b} }} }} {b} = {{ block_treaties = prev }} }}
	{" ".join(f"c:{x} ?= {{ trigger_event_silently = {{ id = fu_miracles.1 days = 3 }} }}" for x, _ in p["wars"])}
	location:{p["fort"]} = {{
		{number("garrison before", "garrison_strength", GARRISON)}
		change_garrison_size = 1000
		{number("garrison after 1000", "garrison_strength", GARRISON)}
		change_garrison_size = -50
		{number("garrison after -50", "garrison_strength", GARRISON)}
	}}
	scope:fu_mi_bride ?= {{ save_scope_as = fu_mi_wife }}
	{a} = {{ trigger_event_silently = {{ id = fu_miracles.4 days = 5 }} }}
	debug_log = "FU_RW|end of the peaceful trials|[GetDateString]|reached"
"""


# Every month: armies of countries at war, half of them locked, and what became of them a month later
ARMIES = f"""
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_mi_rivals }} }}
		random_country = {{
			limit = {{ any_rival = {{ count >= 1 }} }}
			set_global_variable = {{ name = fu_mi_rivals value = 1 }}
			random_rival = {{ save_scope_as = fu_mi_rival }}
			{when("rivals before", "any_rival = { this = scope:fu_mi_rival }")}
			remove_rival = scope:fu_mi_rival
			scope:fu_mi_rival = {{ remove_rival = prev }}
			{when("rivals after", "any_rival = { this = scope:fu_mi_rival }")}
		}}
	}}
	every_country = {{ every_army = {{
		limit = {{ has_variable = fu_mi_at }}
		if = {{
			limit = {{ has_variable = fu_mi_lock }}
			if = {{ limit = {{ unit_location = var:fu_mi_at }} debug_log = "FU_RW|locked and slowed army|[GetDateString]|stands" }} else = {{ debug_log = "FU_RW|locked and slowed army|[GetDateString]|moved" }}
			remove_variable = fu_mi_lock
		}}
		else_if = {{
			limit = {{ has_variable = fu_mi_slow }}
			if = {{ limit = {{ unit_location = var:fu_mi_at }} debug_log = "FU_RW|slowed army|[GetDateString]|stands" }} else = {{ debug_log = "FU_RW|slowed army|[GetDateString]|moved" }}
			remove_variable = fu_mi_slow
		}}
		else_if = {{ limit = {{ unit_location = var:fu_mi_at }} debug_log = "FU_RW|free army|[GetDateString]|stands" }}
		else = {{ debug_log = "FU_RW|free army|[GetDateString]|moved" }}
		remove_variable = fu_mi_at
	}} }}
	every_country = {{
		limit = {{ at_war = yes }}
		random_army = {{
			limit = {{ exists = unit_location in_siege = no }}
			set_variable = {{ name = fu_mi_at value = unit_location }}
			random_list = {{ 1 = {{ set_variable = {{ name = fu_mi_lock value = 1 }} lock_unit = 40 add_unit_modifier = {{ modifier = fu_mi_still months = 1 mode = replace }} }} 1 = {{ set_variable = {{ name = fu_mi_slow value = 1 }} add_unit_modifier = {{ modifier = fu_mi_still months = 1 mode = replace }} }} 1 = {{ }} }}
		}}
	}}
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_mi_army }} }}
		random_country = {{
			limit = {{ at_war = yes any_army = {{ has_commander = yes num_subunits >= 3 strength_percentage >= 0.5 }} }}
			set_global_variable = {{ name = fu_mi_army value = 1 }}
			random_army = {{
				limit = {{ has_commander = yes num_subunits >= 3 strength_percentage >= 0.5 }}
				{number("strength before", "strength_percentage", SHARES)} damage_unit_percent = 0.1 {number("strength after 0.1", "strength_percentage", SHARES)}
				{number("morale before", "morale_percentage", SHARES)} damage_unit_morale_percent = 0.9 {number("morale after 0.9", "morale_percentage", SHARES)}
				remove_commander = leader
				{when("commander after", "has_commander = yes")}
				set_variable = {{ name = fu_mi_headless value = 1 }}
			}}
			random_current_war = {{ save_scope_as = fu_mi_war }}
			save_scope_as = fu_mi_me
			{number("war score before", '"war_score_in_war(scope:fu_mi_war)"', [-50, -20, -10, -5, 0, 5, 10, 20, 50])}
			scope:fu_mi_war = {{ add_bonus_warscore = {{ country = scope:fu_mi_me amount = 20 }} }}
			trigger_event_silently = {{ id = fu_miracles.3 days = 2 }}
			{number("war score after 20", '"war_score_in_war(scope:fu_mi_war)"', [-50, -20, -10, -5, 0, 5, 10, 20, 50])}
		}}
	}}
	every_country = {{ every_army = {{
		limit = {{ has_variable = fu_mi_headless }}
		{when("commander next month", "has_commander = yes")}
	}} }}
	every_country = {{ every_army = {{
		limit = {{ has_prisoners = yes NOT = {{ has_global_variable = fu_mi_captives }} }}
		set_global_variable = {{ name = fu_mi_captives value = 1 }}
		hire_prisoners_as_mercenaries = {{ }}
		{when("prisoners after", "has_prisoners = yes", "still there", "hired")}
	}} }}
"""

SIEGES = f"""
	every_country = {{
		limit = {{ at_war = yes }}
		every_owned_location = {{
			limit = {{ has_siege = yes }}
			if = {{
				limit = {{ has_variable = fu_mi_siege }}
				debug_log = "FU_RW|siege a month later|[GetDateString]|[THIS.GetLocation.GetTag] SIEGE"
			}}
			else = {{
				set_variable = {{ name = fu_mi_siege value = 1 }}
				owner = {{ trigger_event_silently = {{ id = fu_miracles.2 days = 2 }} }}
				debug_log = "FU_RW|siege before|[GetDateString]|[THIS.GetLocation.GetTag] SIEGE"
				random_list = {{
					1 = {{
						siege = {{ random_besieging_unit = {{ owner = {{ save_scope_as = fu_mi_besieger }} }} }}
						change_location_controller = scope:fu_mi_besieger
						change_location_controller = owner
						debug_log = "FU_RW|siege again|[GetDateString]|[THIS.GetLocation.GetTag] SIEGE" }}
					1 = {{ change_siege_progress = 1 debug_log = "FU_RW|siege progress +1|[GetDateString]|[THIS.GetLocation.GetTag] SIEGE" }}
					1 = {{ siege = {{ add_breach = 1 }} {when("breach", "siege = { has_breach = yes }")} }}
					1 = {{
						siege = {{ random_besieging_unit = {{ owner = {{ save_scope_as = fu_mi_besieger }} }} }}
						change_location_controller = scope:fu_mi_besieger
						{when("fortress falls", "NOT = { controller = owner }")} {when("siege over", "has_siege = no")}
					}}
				}}
			}}
		}}
	}}
	every_country = {{
		limit = {{ at_war = yes }}
		random_owned_location = {{
			limit = {{ NOT = {{ controller = owner }} has_siege = no }}
			change_location_controller = owner
			{when("occupied place free", "controller = owner")}
		}}
	}}
"""


def files(p, siege):
    later = f"""
	c:{p["levy"]} ?= {{ {number("regiments later", "num_regiments", [1, 2, 3, 5, 8, 12, 20, 50])} {when("army later", "any_army = { num_subunits >= 1 }")} }}
	c:{p["b"]} ?= {{ {when("another rules later", "has_ruler = yes")} }}
	{" ".join(f'c:{x} ?= {{ if = {{ limit = {{ at_war = yes any_army = {{ num_subunits >= 1 }} }} debug_log = "FU_RW|at war with an army|[GetDateString]|{x}" }} }}' for x, _ in p["wars"])}
"""
    month = ARMIES + SIEGES.replace("SIEGE", siege)
    text = f"""weather_monthly_pulse = {{ on_actions = {{ fu_mi_month }} }}
fu_mi_month = {{ effect = {{
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_mi_begun }} }}
		set_global_variable = {{ name = fu_mi_begun value = 1 }}
		{peaceful(p)}
	}}
	{later}
	{month}
}} }}
"""
    events = f"""namespace = fu_miracles
fu_miracles.1 = {{ type = country_event hidden = yes immediate = {{
	{when("three days after the levies", "any_army = { num_subunits >= 1 }", "army", "no army")} {when("three days after the war", "at_war = yes", "at war", "not at war")}
}} }}
fu_miracles.2 = {{ type = country_event hidden = yes immediate = {{
	every_owned_location = {{ limit = {{ has_siege = yes }} debug_log = "FU_RW|siege two days later|[GetDateString]|[THIS.GetLocation.GetTag] {siege}" }}
}} }}
fu_miracles.4 = {{ type = country_event hidden = yes immediate = {{
	location:{p["capital"]} = {{ {when("road five days later", f"has_road_to = location:{p['near_capital']}")} }}
	{when("wedding five days later", "exists = scope:fu_mi_wife scope:fu_mi_wife = { is_married = yes }")}
	location:{p["fort"]} = {{ {number("garrison five days later", "garrison_strength", GARRISON)} }}
}} }}
fu_miracles.3 = {{ type = country_event hidden = yes immediate = {{
	random_current_war = {{ save_scope_as = fu_mi_war }}
	{number("war score two days later", '"war_score_in_war(scope:fu_mi_war)"', [-50, -20, -10, -5, 0, 5, 10, 20, 50])}
}} }}
"""
    return {
        "in_game/events/fu_miracles.txt": events,
        "main_menu/common/static_modifiers/fu_miracles.txt": "fu_mi_still = { game_data = { category = unit } army_movement_speed = -0.95 }\n",
        ".metadata/metadata.json": METADATA,
        "in_game/common/on_action/fu_miracles.txt": text,
        "main_menu/localization/english/fu_miracles_l_english.yml": 'l_english:\n fu_mi_wobbly: "the Wobbly"\n',
    }


def main():
    if OUT.exists():
        if '"fantasia_universalis.fu_miracles"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    for name, text in files(pick(), SIEGE).items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if name.startswith(".metadata") else "utf-8-sig")
    print("built", OUT)


if __name__ == "__main__":
    main()
