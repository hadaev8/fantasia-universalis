"""Build mod/fu_unlock_trial: can a race, a custom, a holy place and a mark from the history open a thing of their own, and does the computer take it?

    python experiments/unlocks/build_unlocks.py
    python tools/segment.py unlocks --mods fu_play fu_unlock_trial --months 4
    python experiments/unlocks/build_unlocks.py --read

A layer above fu_play (world 1), and no feature. Every thing asks for one of four conditions. The log says for how many countries inside and outside
of the condition the game calls the thing available, and each month who has it.
"""
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/rewards")]
from build_probe import METADATA as META, when  # noqa: E402
from paths import MOD_DIR  # noqa: E402

OUT = MOD_DIR / "fu_unlock_trial"
RACE = "culture ?= { has_culture_group = culture_group:fu_goblin_group }"
CUSTOM = "has_religious_aspect = religious_aspect:fu_ul_custom"
PAST = "has_variable = fu_ul_past"
SITE = "has_variable = fu_ul_site"        # of a location
SAME = "monthly_prestige = 0.05"

FILES = {
    "religious_aspects": "fu_ul_custom = { religion = religion:fu_faith_05 modifier = { global_monthly_food_modifier = 0.05 } }",
    "unit_types": f"""fu_ul_unit = {{
	copy_from = a_age_1_traditions_heavy_infantry
	is_special = yes
	buildable = yes
	upgrades_to = a_men_at_arms
	country_potential = {{ {RACE} }}
	morale_damage_done = 0.1
	morale_damage_taken = -0.1
	maintenance_demand = early_heavy_infantry_maintenance
	construction_demand = early_heavy_infantry_construction
	gfx_tags = {{ medium_tag }}
}}
fu_ul_levy_unit = {{
	copy_from = a_age_1_traditions_heavy_infantry
	is_special = yes
	buildable = no
	levy = yes
	combat_power = 1.2
	maintenance_demand = early_heavy_infantry_maintenance
	construction_demand = early_heavy_infantry_construction
	gfx_tags = {{ medium_tag }}
}}""",
    "levies": f"""fu_ul_levy = {{ size = levy_generic_infantry_size allowed_pop_type = peasants country_allow = {{ {RACE} }} unit = fu_ul_levy_unit }}
fu_ul_levy_custom = {{ size = levy_generic_infantry_size allowed_pop_type = laborers country_allow = {{ {CUSTOM} }} unit = fu_ul_levy_unit }}""",
    "building_types": "\n".join(f"""{name} = {{
	is_special = yes
	is_foreign = no
	pop_type = laborers
	max_levels = 1
	employment_size = village_employment_size
	build_time = infrastructure_build_time
	category = infrastructure_category
	rural_settlement = yes
	town = yes
	city = yes
	megalopolis = yes
	{cond}
	modifier = {{ local_monthly_food_modifier = 0.1 local_population_capacity_modifier = 0.05 }}
	unique_production_methods = {{ {name}_work = {{ produced = tools output = 0.5 iron = 0.2 category = building_maintenance }} {extra} }}
	construction_demand = polders_construction
}}""" for name, cond, extra in (
        ("fu_ul_house", f"country_potential = {{ {RACE} }}", ""),
        ("fu_ul_house_site", f"location_potential = {{ {SITE} }}", ""),
        ("fu_ul_house_all", "", f"fu_ul_recipe = {{ produced = tools output = 1 iron = 0.2 category = building_maintenance potential = {{ {RACE} }} }}"))),
    "town_rights": f"""fu_ul_right_site = {{ location_modifier = {{ local_max_control = 0.1 }} allow = {{ scope:target = {{ {SITE} }} }} color = goods_salt }}
fu_ul_right_race = {{ potential = {{ {RACE} }} location_modifier = {{ local_max_control = 0.1 }} color = goods_salt }}""",
    "laws": "\n".join(f"""fu_ul_law_{n} = {{
	unique = yes
	law_category = administrative
	potential = {{ {cond} }}
	fu_ul_policy_{n}_a = {{ country_modifier = {{ {SAME} }} years = 2 }}
	fu_ul_policy_{n}_b = {{ country_modifier = {{ tax_income_efficiency = 0.05 }} years = 2 }}
}}""" for n, cond in (("race", RACE), ("custom", CUSTOM), ("past", PAST))),
    "estate_privileges": "\n".join(f"fu_ul_privilege_{n} = {{ estate = peasants_estate potential = {{ {cond} }} country_modifier = {{ peasants_estate_target_satisfaction = 0.1 global_monthly_food_modifier = 0.1 }} }}"
                                   for n, cond in (("race", RACE), ("custom", CUSTOM), ("past", PAST))),
    "government_reforms": "\n".join(f"fu_ul_reform_{n} = {{ unique = yes age = age_1_traditions potential = {{ {cond} }} country_modifier = {{ {SAME} global_monthly_food_modifier = 0.1 }} years = 2 }}"
                                    for n, cond in (("race", RACE), ("custom", CUSTOM), ("past", PAST))),
    "cabinet_actions": "\n".join(f"""fu_ul_task_{n} = {{
	ability = adm
	allow_multiple = no
	potential = {{ {cond} }}
	country_modifier = {{ {SAME} global_monthly_food_modifier = 0.05 }}
	ai_will_do = {{ add = 50 }}
}}""" for n, cond in (("race", RACE), ("custom", CUSTOM))),
    "unit_abilities": f"""fu_ul_ability = {{
	duration = 30
	army_only = yes
	map = yes
	hidden = {{ NOT = {{ owner ?= {{ {RACE} }} }} }}
	allow = {{ is_army = yes in_combat = no is_exiled = no }}
	modifier = {{ land_morale_modifier = 0.1 }}
	start_effect = {{ owner = {{ debug_log = "FU_RW|ability used|[GetDateString]|[THIS.GetCountry.GetTag]" }} }}
	ai_will_do = {{ add = 10 }}
}}""",
    "heir_selections": "\n".join(f"""fu_ul_heir_{n} = {{
	potential = {{ government_type = government_type:monarchy {cond} }}
	allow_female = yes
	allow_children = yes
	ignore_ruler = yes
	allowed_estates = {{ crown_estate nobles_estate }}
	heir_is_allowed = {{ }}
	calc = {{ if = {{ limit = {{ exists = root }} add = {{ desc = "HEIR_SELECTION_ADM_DESC" value = root.adm }} }} }}
}}""" for n, cond in (("race", RACE), ("custom", CUSTOM))),
    "bureaucracies": f"""fu_ul_office = {{
	implementation_price = price:implement_bureaucracy_price
	maintenance_price = price:maintain_bureaucracy_price
	removal_price = price:remove_bureaucracy_price
	maintenance_price_modifier = {{ value = country_economical_base multiply = 0.004 }}
	potential = {{ {PAST} }}
	neutral_modifier = {{ {SAME} }}
}}""",
    "chivalric_orders": f"""fu_ul_order = {{
	potential = {{ {PAST} }}
	country_modifier = {{ land_morale_modifier = 0.05 }}
	character_modifier = {{ mil = 10 }}
	character_eligible = {{ is_adult = yes }}
}}""",
    "subject_types": f"""fu_ul_ward = {{
	subject_pays = subject_pays_march
	color = subject_march
	level = 1
	annullment_favours_required = 10
	visible = {{ {RACE} scope:target = {{ subject_type_is_not_locked = yes }} }}
	join_offensive_wars_always = {{ always = no }}
	join_defensive_wars_always = {{ always = yes }}
	has_overlords_ruler = no
	can_be_annexed = no
	overlord_can_cancel = yes
	subject_can_cancel = yes
	fleet_basing_rights = yes
	has_limited_diplomacy = yes
	subject_modifier = {{ global_monthly_food_modifier = 0.1 }}
}}""",
    "international_organizations": """fu_ul_league = {
	has_target = no
	unique = no
	has_leader_country = yes
	leader_type = country
	show_on_diplomatic_map = yes
	can_declare_war = { NOT = { scope:defender ?= { is_member_of_international_organization = scope:recipient } } }
	modifier = { monthly_prestige = 0.02 }
	leader_modifier = { monthly_prestige = 0.05 }
	create_visible_trigger = { always = no }
	invite_visible_trigger = { always = yes }
	can_join_trigger = { is_rebel_country = no }
	can_leave_trigger = { }
	auto_leave_trigger = { always = no }
	auto_disband_trigger = { total_members < 2 }
	ai_desire_to_join = { add = { desc = "WE_WANT_THE_ORGANIZATION_TO_GROW" value = 20 } }
	ai_desire_to_allow_new_member = { add = { desc = "WE_WANT_THE_ORGANIZATION_TO_GROW" value = 20 } }
}""",
    "goods_demand": "fu_ul_feast = { wine = 5 beer = 5 hidden = no category = special_demands }",
    "advances": f"""fu_ul_advance = {{ age = age_1_traditions requires = written_alphabet potential = {{ {PAST} }} unlock_building = fu_ul_house_advance unlock_unit = fu_ul_unit_advance global_monthly_food_modifier = 0.05 }}""",
}
FILES["building_types"] += "\n" + f"""fu_ul_house_advance = {{ is_special = yes is_foreign = no pop_type = laborers max_levels = 1 employment_size = village_employment_size build_time = infrastructure_build_time category = infrastructure_category rural_settlement = yes town = yes city = yes megalopolis = yes modifier = {{ local_monthly_food_modifier = 0.1 }} unique_production_methods = {{ fu_ul_house_advance_work = {{ clay = 0.1 category = building_maintenance }} }} construction_demand = polders_construction }}"""
FILES["unit_types"] += "\n" + """fu_ul_unit_advance = { copy_from = a_age_1_traditions_light_infantry is_special = yes buildable = yes upgrades_to = a_crossbowmen morale_damage_done = 0.1 maintenance_demand = archer_infantry_maintenance construction_demand = archer_infantry_construction gfx_tags = { archer_tag medium_tag } }"""

# What is asked with is_available_for, and what counts as having it
OPEN = {
    "unit race": "unit_type:fu_ul_unit", "unit advance": "unit_type:fu_ul_unit_advance", "levy race": "levy_setup:fu_ul_levy", "levy custom": "levy_setup:fu_ul_levy_custom",
    "building race": "building_type:fu_ul_house", "building advance": "building_type:fu_ul_house_advance", "recipe race": "production_method:fu_ul_recipe",
    "right race": "town_rights_type:fu_ul_right_race",
    **{f"law {n}": f"law:fu_ul_law_{n}" for n in ("race", "custom", "past")}, **{f"privilege {n}": f"estate_privilege:fu_ul_privilege_{n}" for n in ("race", "custom", "past")},
    **{f"reform {n}": f"government_reform:fu_ul_reform_{n}" for n in ("race", "custom", "past")}, **{f"task {n}": f"cabinet_action:fu_ul_task_{n}" for n in ("race", "custom")},
    **{f"heir {n}": f"heir_selection:fu_ul_heir_{n}" for n in ("race", "custom")}, "office past": "bureaucracy_type:fu_ul_office", "order past": "chivalric_order:fu_ul_order",
}
HAS = {
    "unit race": "any_country_sub_unit = { sub_unit_type = unit_type:fu_ul_unit }", "unit advance": "any_country_sub_unit = { sub_unit_type = unit_type:fu_ul_unit_advance }",
    "levy of ours raised": "any_country_sub_unit = { sub_unit_type = unit_type:fu_ul_levy_unit }", "any levy raised": "any_country_sub_unit = { is_levy = yes }", "any levy raised, flag": "has_raised_army_levies = yes",
    "any levy raised, kind": "any_country_sub_unit = { definition_is_for_levy = yes }", "could raise levies": "can_raise_army_levies = yes", "at war": "at_war = yes", "at war and could": "at_war = yes can_raise_army_levies = yes",
    **{f"levies {n}": f"country_total_army_levy_size >= {n}" for n in ("0.001", "1", "10")}, **{f"levies left {n}": f"available_army_levy_percentage >= {n}" for n in ("0.01", "0.2")}, "levy power": "NOT = { country_total_army_levy_size >= 0.001 }",
    "league": "is_member_of_international_organization_of_type = { type = fu_ul_league }", "ward": "is_subject = yes is_subject_type = fu_ul_ward",
    **{f"building {n}": f"any_owned_location = {{ has_building = building_type:fu_ul_house{x} }}" for n, x in (("race", ""), ("site", "_site"), ("all", "_all"), ("advance", "_advance"))},
    **{f"right {n}": f"any_owned_location = {{ has_town_rights = town_rights_type:fu_ul_right_{n} }}" for n in ("race", "site")},
    **{f"law {n} {x}": f"has_policy = fu_ul_policy_{n}_{x}" for n in ("race", "custom", "past") for x in "ab"},
    **{f"privilege {n}": f"has_estate_privilege = estate_privilege:fu_ul_privilege_{n}" for n in ("race", "custom", "past")},
    **{f"reform {n}": f"has_reform = government_reform:fu_ul_reform_{n}" for n in ("race", "custom", "past")},
    **{f"task {n}": f"any_cabinet_action = {{ this = cabinet_action:fu_ul_task_{n} }}" for n in ("race", "custom")},
    **{f"heir {n}": f"succession_law = heir_selection:fu_ul_heir_{n}" for n in ("race", "custom")},
    "office past": "has_bureaucracy_of_type = bureaucracy_type:fu_ul_office", "advance past": "has_advance = fu_ul_advance", "custom": CUSTOM,
}


def pick():
    w = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))
    c = w["countries"]
    towns = defaultdict(list)
    for p, v in w["locations"].items():
        if "owner" in v and v["rank"] == "town":
            towns[v["owner"]].append(p)
    faithful = [t for t in c if c[t]["faith"] == "faith_05"]
    goblins = [t for t in c if c[t]["race"] == "goblin"]
    past = [t for t in c if t not in faithful and t not in goblins and towns[t]][:150]
    sites = [towns[t][0] for t in c if t not in faithful and t not in goblins and t not in past and towns[t]][:60]
    kings = [t for t in goblins if c[t]["government"]["type"] == "monarchy"]
    mercs = [t for t in past if c[t]["government"]["type"] == "monarchy"][3]
    alone = [t for t in past if t not in {x for a, b, *_ in w["relations"]["subjects"] for x in (a, b)}]
    return {"levies": goblins[:12] + faithful[:12] + past[-12:], "taught": past[::2], "league": alone[20:24], "overlord": next(t for t in kings[5:] if t not in {x for a, b, *_ in w["relations"]["subjects"] for x in (a, b)}), "ward": alone[30],
            "faithful": faithful, "goblins": goblins, "past": past, "sites": sites, "king": kings[2], "goblin_town": next(p for t in goblins for p in towns[t]), "merc": mercs,
            "merc_home": towns[mercs][0], "flag": past[5], "flag_of": past[6]}


def on_actions(p):
    tags = lambda name, cond: f'every_country = {{ limit = {{ {cond} }} debug_log = "FU_RW|{name}|[GetDateString]|[THIS.GetCountry.GetTag]" }}'  # noqa: E731
    start = "\n".join([
        *(f"c:{t} ?= {{ add_religious_aspect = religious_aspect:fu_ul_custom }}" for t in p["faithful"]),
        *(f"c:{t} ?= {{ set_variable = {{ name = fu_ul_past value = 1 }} }}" for t in p["past"]),
        *(f"location:{x} = {{ set_variable = {{ name = fu_ul_site value = 1 }} }}" for x in p["sites"]),
        *(f"c:{t} ?= {{ research_advance = advance_type:fu_ul_advance }}" for t in p["taught"]),
        "set_global_variable = { name = fu_ul_wait value = 0 }"])
    opened = "\n".join(tags(f"open {n}", f"{x} = {{ is_available_for = prev }}") for n, x in OPEN.items())
    given = f"""
		c:{p["king"]} = {{
			add_policy = policy:fu_ul_policy_race_b {when("given law", "has_policy = fu_ul_policy_race_b")}
			grant_estate_privilege = estate_privilege:fu_ul_privilege_race {when("given privilege", "has_estate_privilege = estate_privilege:fu_ul_privilege_race")}
			add_reform = government_reform:fu_ul_reform_race {when("given reform", "has_reform = government_reform:fu_ul_reform_race")}
			change_heir_selection = heir_selection:fu_ul_heir_race {when("given heir", "succession_law = heir_selection:fu_ul_heir_race")}
			capital = {{ create_sub_unit = unit_type:fu_ul_unit construct_building = {{ building_type = building_type:fu_ul_house instant = yes }} {when("given building", "has_building = building_type:fu_ul_house")} }}
			{when("given unit", HAS["unit race"])}
		}}
		location:{p["goblin_town"]} = {{ grant_town_rights = town_rights_type:fu_ul_right_race {when("given right", "has_town_rights = town_rights_type:fu_ul_right_race")} }}
		location:{p["sites"][0]} = {{
			grant_town_rights = town_rights_type:fu_ul_right_site {when("given right of the site", "has_town_rights = town_rights_type:fu_ul_right_site")}
			owner = {{ save_scope_as = fu_ul_owner }}
			construct_building = {{ building_type = building_type:fu_ul_house_site instant = yes }} {when("given building of the site", "has_building = building_type:fu_ul_house_site")}
			market = {{ add_temporary_demand = {{ type = demand:fu_ul_feast scale = 1 months = 12 }} {when("given demand", "has_temporary_demand = demand:fu_ul_feast")} }}
		}}
		c:{p["merc"]} = {{
			set_active_chivalric_order = chivalric_order:fu_ul_order
			ruler ?= {{ join_chivalric_order = chivalric_order:fu_ul_order {when("given order, ruler", "is_in_chivalric_order = yes")} }}
			{when("given order, country", "has_chivalric_order = yes")}
			create_mercenary = {{ name = fu_ul_company home = location:{p["merc_home"]} categories = {{ army_heavy_infantry = 3 army_light_infantry = 2 }} cost_multiplier = 0.5 save_scope_as = fu_ul_band }}
			hire_mercenary = scope:fu_ul_band
			{when("given mercenaries", "any_hired_mercenary = { always = yes }")}
		}}
		c:{p["flag"]} = {{ change_country_name = fu_ul_new_name change_country_flag = {p["flag_of"]} change_country_color = map_FRA debug_log = "FU_RW|given name|[GetDateString]|[THIS.GetCountry.GetName]" }}"""
    given += "\n" + "\n".join(f"c:{t} ?= {{ every_province = {{ raise_levies = {{ type = army instant = yes }} }} }}" for t in p["levies"])
    given += f"\nc:{p['levies'][0]} = {{ declare_war_with_cb = {{ target = c:{p['levies'][12]} type = casus_belli:cb_humiliate }} }}"
    first = p["league"][0]
    given += f"""
		c:{first} = {{ create_international_organization = {{ type = international_organization_type:fu_ul_league {" ".join(f"add_country_to_international_organization = c:{t}" for t in p["league"])} set_leader_country = c:{first} }} }}
		c:{p["ward"]} = {{ make_subject_of = {{ target = c:{p["overlord"]} type = subject_type:fu_ul_ward }} }}"""
    watch = "\n".join(tags(f"has {n}", x) for n, x in HAS.items())
    return f"""on_game_start = {{ on_actions = {{ fu_ul_start }} }}
weather_monthly_pulse = {{ on_actions = {{ fu_ul_month }} }}
fu_ul_start = {{ effect = {{ {start} }} }}
fu_ul_month = {{ effect = {{
	change_global_variable = {{ name = fu_ul_wait add = 1 }}
	if = {{ limit = {{ global_var:fu_ul_wait = 1 }}
		{opened}
	}}
	{watch}
	if = {{ limit = {{ global_var:fu_ul_wait = 2 }} {given}
	}}
}} }}
"""


def read():
    p = pick()
    inside = {"race": set(p["goblins"]), "custom": set(p["faithful"]), "past": set(p["past"]), "advance": set(p["past"])}
    print({k: len(v) for k, v in inside.items()})
    seen = defaultdict(lambda: defaultdict(set))
    for line in (ROOT / ".run/results/unlocks/debug.log").read_text(encoding="utf-8", errors="replace").splitlines():
        if "FU_RW|" in line:
            name, date, value = line.split("FU_RW|", 1)[1].split("|", 2)
            seen[name][date].add(value.strip())
    for name, dates in seen.items():
        if name.startswith("given"):
            print(name, dict(dates))
            continue
        mine = next((v for k, v in inside.items() if k in name.split()), None)
        print(f"{name:26}", " ".join(f"{len(v)}" + (f"/{len(v - mine)}!" if mine and v - mine else "") for v in dates.values()))
    print("Not a single one:", [n for n in [f"open {x}" for x in OPEN] + [f"has {x}" for x in HAS] if n not in seen])



def main():
    if "--read" in sys.argv:
        return read()
    if OUT.exists():
        if '"fantasia_universalis.fu_unlock_trial"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    files = {".metadata/metadata.json": META.replace("fu_rewards", "fu_unlock_trial"), "in_game/common/on_action/fu_unlock_trial.txt": on_actions(pick())}
    files |= {f"in_game/common/{folder}/fu_unlock_trial.txt": text + "\n" for folder, text in FILES.items()}
    for name, text in files.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if name.startswith(".metadata") else "utf-8-sig")
    print("built", OUT)


if __name__ == "__main__":
    main()
