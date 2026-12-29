"""Build mod/fu_rewards: small trials of what the ideas for rewards need. A layer above fu_play (world 1).

    python experiments/rewards/build_probe.py
    python tools/segment.py rewards --mods fu_play fu_rewards --months 72
    python experiments/rewards/read_probe.py

Nothing here is a feature. Every trial writes lines `FU_RW|<trial>|...` to debug.log; the numbers are for looking only.
The countries and places are those of world 1, chosen by hand from its export.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from paths import MOD_DIR  # noqa: E402

OUT, PLAY = MOD_DIR / "fu_rewards", MOD_DIR / "fu_play"
NAME = '"fantasia_universalis.fu_rewards"'
METADATA = """{
	"name": "fu_rewards",
	"id": %s,
	"version": "0.0.1",
	"supported_game_version": "1.4.*",
	"short_description": "Trials for rewards",
	"tags": ["Overhaul"],
	"relationships": [],
	"game_custom_data": {}
}""" % NAME

DWARF = "culture = { has_culture_group = culture_group:fu_dwarf_group }"
RICH = "OR = { raw_material = goods:goods_gold raw_material = goods:silver raw_material = goods:gems }"

ADVANCES = f"""# An advance without `requires` can not be researched (fu_rw_tag shows it). By people, by a mark from the history that is set when the game starts, by tag, and one that an event opens for the next age
fu_rw_dwarf = {{ age = age_1_traditions requires = written_alphabet potential = {{ {DWARF} }} global_monthly_food_modifier = 0.1 }}
fu_rw_past = {{ age = age_1_traditions requires = written_alphabet potential = {{ has_variable = fu_rw_past }} global_monthly_food_modifier = 0.1 }}
fu_rw_tag = {{ age = age_1_traditions potential = {{ tag = B0M }} global_monthly_food_modifier = 0.1 }}
fu_rw_next = {{ age = age_2_renaissance requires = written_alphabet potential = {{ {DWARF} }} global_monthly_food_modifier = 0.1 }}
fu_rw_given = {{ age = age_1_traditions potential = {{ {DWARF} }} global_monthly_food_modifier = 0.1 }}
fu_rw_later = {{ age = age_2_renaissance requires = written_alphabet potential = {{ has_variable = fu_rw_later }} global_monthly_food_modifier = 0.1 }}
"""

ASPECTS = """fu_rw_custom_a = {
	religion = fu_faith_01 religion = fu_faith_09
	enabled = { NOT = { has_religious_aspect = religious_aspect:fu_rw_custom_b } }
	modifier = { global_monthly_food_modifier = 0.1 monthly_towards_innovative = societal_value_monthly_move }
	opinions = { fu_rw_custom_a = 10 fu_rw_custom_b = -20 }
}
fu_rw_custom_b = {
	religion = fu_faith_01 religion = fu_faith_09
	enabled = { NOT = { has_religious_aspect = religious_aspect:fu_rw_custom_a } }
	modifier = { global_monthly_food_modifier = -0.1 monthly_towards_traditionalist = societal_value_monthly_move }
}
"""

CB = f"""fu_rw_treasure = {{
	create_visible = {{ always = no }}
	province = {{ any_location_in_province = {{ {RICH} }} }}
	war_goal_type = fu_rw_treasure
}}
"""
WARGOAL = f"""fu_rw_treasure = {{
	type = take_province
	attacker = {{ conquer_cost = 0.5 allowed_locations = {{ scope:location = {{ {RICH} }} }} }}
	defender = {{ }}
	ticking_war_score = 0.5
}}
"""

ACTIONS = f"""# One mighty miracle an age: the first with 100 favour takes it. The AI chooses the place.
fu_rw_mighty = {{
	type = owncountry
	show_message = no
	ai_tick = monthly
	ai_tick_frequency = 1
	potential = {{ scope:actor = {{ has_variable = fu_rw_faithful religious_influence >= 100 }} }}
	allow = {{ NOT = {{ has_global_variable = fu_rw_taken }} }}
	select_trigger = {{
		looking_for_a = location
		source = actor
		target_flag = target
		name = "fu_rw_choose"
		column = {{ data = name }}
		visible = {{ NOT = {{ raw_material = goods:goods_gold }} }}
	}}
	ai_will_do = {{ value = 100 }}
	effect = {{
		set_global_variable = {{ name = fu_rw_taken value = 1 }}
		scope:actor = {{ add_religious_influence = -100 debug_log = "FU_RW|mighty|[GetDateString]|[THIS.GetCountry.GetTag]" }}
		scope:target = {{
			change_raw_material = goods:goods_gold
			debug_log = "FU_RW|mighty_place|[THIS.GetLocation.GetTag]"
		}}
	}}
}}
# A miracle that reaches the places with a house of the country and their neighbours.
fu_rw_reach = {{
	type = owncountry
	show_message = no
	ai_tick = monthly
	ai_tick_frequency = 6
	potential = {{ scope:actor = {{ tag = C1Z }} }}
	allow = {{ }}
	select_trigger = {{
		looking_for_a = location
		interaction_source_list = {{
			scope:actor = {{
				every_owned_foreign_building_location = {{
					add_to_list = source
					every_neighbor_location = {{ limit = {{ is_ownable = yes }} add_to_list = source }}
				}}
			}}
		}}
		target_flag = target
		name = "fu_rw_choose"
		column = {{ data = name }}
		enabled = {{ NOT = {{ has_location_modifier = fu_rw_blessed }} }}
	}}
	ai_will_do = {{ value = 100 }}
	effect = {{
		scope:target = {{
			add_location_modifier = {{ modifier = fu_rw_blessed years = 20 mode = replace }}
			debug_log = "FU_RW|reach|[GetDateString]|[THIS.GetLocation.GetTag]"
		}}
	}}
}}
# The dwarves ask for tribute for a foreign mine, or get a reason for war.
fu_rw_ours = {{
	type = diplomacy
	show_message = no
	ai_tick = monthly
	ai_tick_frequency = 12
	potential = {{ scope:actor = {{ {DWARF} }} }}
	allow = {{ scope:actor = {{ NOT = {{ has_variable = fu_rw_asked }} }} }}
	select_trigger = {{
		looking_for_a = location
		interaction_source_list = {{
			scope:actor = {{ every_neighbor_country = {{ limit = {{ NOT = {{ {DWARF} }} }} every_owned_location = {{ limit = {{ {RICH} }} add_to_list = source }} }} }}
		}}
		target_flag = target
		name = "fu_rw_choose"
		column = {{ data = name }}
	}}
	ai_will_do = {{ value = 100 }}
	effect = {{
		scope:actor = {{ set_variable = {{ name = fu_rw_asked value = 1 years = 20 }} save_scope_as = fu_rw_dwarf }}
		scope:target = {{ save_scope_as = fu_rw_mine }}
		scope:target.owner = {{ trigger_event_non_silently = fu_rewards.1 }}
	}}
}}
"""

EVENTS = """namespace = fu_rewards
fu_rewards.1 = {
	type = country_event
	title = fu_rewards.1.title
	desc = fu_rewards.1.desc
	option = {
		name = fu_rewards.1.a
		ai_chance = { base = 50 }
		add_gold = -5
		scope:fu_rw_dwarf = { add_gold = 5 }
		debug_log = "FU_RW|ours_paid|[GetDateString]|[THIS.GetCountry.GetTag]"
	}
	option = {
		name = fu_rewards.1.b
		ai_chance = { base = 50 }
		scope:fu_rw_dwarf = {
			add_casus_belli = { target = root type = casus_belli:fu_rw_treasure province = scope:fu_rw_mine.province years = 10 }
			debug_log = "FU_RW|ours_refused|[GetDateString]|[THIS.GetCountry.GetTag]"
			if = {
				limit = { has_casus_belli_of_type_on = { type = casus_belli:fu_rw_treasure target = root } }
				debug_log = "FU_RW|ours_has_cb|[THIS.GetCountry.GetTag]"
			}
			if = {
				limit = { NOT = { has_global_variable = fu_rw_forced } }
				set_global_variable = { name = fu_rw_forced value = 1 }
				declare_war_with_cb = { target = root type = casus_belli:fu_rw_treasure target_province = scope:fu_rw_mine.province }
				if = {
					limit = { in_war_of_casus_belli = casus_belli:fu_rw_treasure }
					debug_log = "FU_RW|ours_forced_war|[THIS.GetCountry.GetTag]"
				}
			}
		}
	}
}
"""

MODIFIERS = """fu_rw_blessed = { game_data = { category = location } local_raw_material_output = 0.25 }
fu_rw_unread = { game_data = { category = location } local_monthly_literacy = -1 }
fu_rw_curse = { game_data = { category = country } global_monthly_food_modifier = -0.1 monthly_towards_belligerent = 0.5 }
"""


def say(trial, text, scope="THIS.GetLocation"):
    return f'debug_log = "FU_RW|{trial}|[GetDateString]|{text.replace("@", scope)}"'


def when(trial, condition, yes="yes", no="no"):
    return (f'if = {{ limit = {{ {condition} }} debug_log = "FU_RW|{trial}|[GetDateString]|{yes}" }} '
            f'else = {{ debug_log = "FU_RW|{trial}|[GetDateString]|{no}" }}')


def ladder(trial, trigger, steps):
    """The largest step that the trigger reaches: a log can not print every number."""
    out = ""
    for i, n in enumerate(sorted(steps, reverse=True)):
        out += f'{"else_if" if i else "if"} = {{ limit = {{ {trigger} >= {n} }} debug_log = "FU_RW|{trial}|[GetDateString]|{n}" }}\n'
    return out + f'else = {{ debug_log = "FU_RW|{trial}|[GetDateString]|less" }}\n'


LIT = [0.5, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30]


def on_actions(p):
    start = f"""
		c:B0M = {{ set_variable = {{ name = fu_rw_past value = 1 }} }}
		c:B5N = {{ set_variable = {{ name = fu_rw_past value = 1 }} research_advance = advance_type:fu_rw_given }}
		set_global_variable = {{ name = fu_rw_wait value = 0 }}
		{" ".join(f"c:{t} = {{ set_variable = {{ name = fu_rw_faithful value = 1 }} add_religious_influence = 100 }}" for t in p["faithful"])}
		c:{p["custom"]} = {{ add_religious_aspect = religious_aspect:fu_rw_custom_a }}
		c:{p["cursed"]} = {{ add_country_modifier = {{ modifier = fu_rw_curse years = 10 mode = replace }} }}
		location:{p["town"]} = {{ {ladder("literacy", "average_location_literacy", LIT)} add_location_modifier = {{ modifier = fu_rw_unread years = 10 mode = replace }} }}
		location:{p["gold"]} = {{
			change_raw_material = goods:goods_gold
			change_max_raw_material_workers = 1
			{when("gold", "raw_material = goods:goods_gold")}
		}}
		create_holy_site = {{ name = fu_rw_site type = temple importance = 3 location = location:{p["gold"]} religions = {{ religion:fu_faith_01 }} }}
		location:{p["gold"]} = {{ {when("holy_site", "location_num_holy_sites >= 1")} }}
		c:{p["custom"]}.ruler = {{ add_trait = trait:sickly {when("ill", "has_trait = sickly")} remove_trait = trait:sickly {when("healed", "NOT = { has_trait = sickly }")} }}
		c:{p["slime_a"]} = {{ annex_country = {{ country = c:{p["slime_b"]} reason = Diplomatic transfer = yes }} }}
		location:{p["slime_place"]} = {{ {when("slimes", f"owner = c:{p['slime_a']}")} }}
		c:{p["hunter"]} = {{ declare_war_with_cb = {{ target = c:{p["lizard"]} type = casus_belli:cb_humiliate }} }}
		location:{p["orc_town"]} = {{ {ladder("orphans_before", "population", p["steps"])} }}
		location:{p["orphan_town"]} = {{ every_pop = {{ limit = {{ pop_type = pop_type:peasants }} split_pop = {{ fraction = 0.5 location = location:{p["orc_town"]} }} }} }}
		location:{p["orc_town"]} = {{ {ladder("orphans_after", "population", p["steps"])} }}
		location:{p["town"]} = {{ grant_town_rights = town_rights_type:{p["rights"]} {when("rights", f"has_town_rights = town_rights_type:{p['rights']}")} }}"""
    tail = f"""
			c:{p["hunter"]} = {{
				{when("tail_war_before", f"at_war_with = c:{p['lizard']}")}
				location:{p["tail"]} = {{ change_location_owner = c:{p["hunter"]} }}
				leave_all_wars_with = c:{p["lizard"]}
				add_truce_with = {{ target = c:{p["lizard"]} years = 10 mutual = yes }}
				{when("tail_war_after", f"at_war_with = c:{p['lizard']}")}
				{when("tail_truce", f"has_truce_with = c:{p['lizard']}")}
			}}
			location:{p["tail"]} = {{ {when("tail_place", f"owner = c:{p['hunter']}")} }}
			location:{p["orc_town"]} = {{ {ladder("orphans_month_3", "population", p["steps"])} }}
			location:{p["dead"]} = {{
				create_country_from_location = {{
					overlord = c:{p["dead_owner"]}
					subject_type = subject_type:vassal
					set_capital = location:{p["dead"]}
					save_scope_as = fu_rw_new
				}}
				{when("revived_owner", f"owner = c:{p['dead_owner']}", "still the old one", "a new one")}
			}}
			if = {{
				limit = {{ exists = scope:fu_rw_new }}
				scope:fu_rw_new = {{
					change_country_name = fu_rw_old_name
					debug_log = "FU_RW|revived|[GetDateString]|[THIS.GetCountry.GetTag]"
					{when("revived_subject", f"is_subject_of = c:{p['dead_owner']}")}
				}}
			}}"""
    # Twice a year: which advances of ours are seen, taken or open
    watch = ""
    for tag in ("B0M", "B5N", "A2U"):
        for name in ("dwarf", "past", "tag", "next", "later", "given"):
            a = f"fu_rw_{name}"
            watch += f"""
				c:{tag} ?= {{
					if = {{ limit = {{ has_advance = {a} }} debug_log = "FU_RW|advance {name}|[GetDateString]|{tag} has it" }}
					else_if = {{ limit = {{ can_research_advance = {a} }} debug_log = "FU_RW|advance {name}|[GetDateString]|{tag} can take it" }}
					else_if = {{ limit = {{ has_advance_available = {a} }} debug_log = "FU_RW|advance {name}|[GetDateString]|{tag} is shown it" }}
					else = {{ debug_log = "FU_RW|advance {name}|[GetDateString]|{tag} no" }}
				}}"""
    return f"""on_game_start = {{ on_actions = {{ fu_rw_start }} }}
weather_monthly_pulse = {{ on_actions = {{ fu_rw_month }} }}
on_new_age_global = {{ on_actions = {{ fu_rw_age }} }}
fu_rw_start = {{ effect = {{ {start}
}} }}
fu_rw_age = {{ effect = {{
	debug_log = "FU_RW|age|[GetDateString]|new"
	remove_global_variable = fu_rw_taken
	{" ".join(f"c:{t} ?= {{ add_religious_influence = 100 }}" for t in p["faithful"])}
}} }}
fu_rw_month = {{ effect = {{
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_rw_tail }} }}
		change_global_variable = {{ name = fu_rw_wait add = 1 }}
		if = {{
			limit = {{ has_global_variable = fu_rw_wait global_var:fu_rw_wait >= 3 }}
			set_global_variable = {{ name = fu_rw_tail value = 1 }} {tail}
		}}
	}}
	if = {{
		limit = {{ OR = {{ current_month = 1 current_month = 7 }} }} {watch}
		location:{p["town"]} = {{ {ladder("literacy", "average_location_literacy", LIT)} }}
		location:{p["gold"]} = {{ {when("gold", "raw_material = goods:goods_gold")} }}
		c:{p["custom"]} ?= {{ {when("custom_a", "has_religious_aspect = religious_aspect:fu_rw_custom_a")} {when("custom_b_open", "is_religious_aspect_enabled = religious_aspect:fu_rw_custom_b")} }}
		every_country = {{
			limit = {{ num_of_religious_aspects >= 1 }}
			if = {{ limit = {{ has_religious_aspect = religious_aspect:fu_rw_custom_a }} debug_log = "FU_RW|customs|[GetDateString]|a [THIS.GetCountry.GetTag]" }}
			else = {{ debug_log = "FU_RW|customs|[GetDateString]|b [THIS.GetCountry.GetTag]" }}
		}}
		every_country = {{
			limit = {{ in_war_of_casus_belli = casus_belli:fu_rw_treasure }}
			debug_log = "FU_RW|ours_war|[GetDateString]|[THIS.GetCountry.GetTag]"
		}}
	}}
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_rw_opened }} current_year >= 1339 }}
		set_global_variable = {{ name = fu_rw_opened value = 1 }}
		c:B0M ?= {{ set_variable = {{ name = fu_rw_later value = 1 }} }}
		c:A2U ?= {{ set_variable = {{ name = fu_rw_past value = 1 }} set_variable = {{ name = fu_rw_later value = 1 }} }}
	}}
}} }}
"""


TEXTS = {"fu_rw_choose": "Which place?", "fu_rw_old_name": "The Old Realm", "fu_rw_old_name_ADJ": "Old",
         "fu_rw_mighty": "Mighty miracle", "fu_rw_mighty_desc": "Gold here.", "fu_rw_reach": "Miracle by a house",
         "fu_rw_reach_desc": "It reaches as far as our houses.", "fu_rw_ours": "This is ours",
         "fu_rw_ours_desc": "All treasure under the ground belongs to the dwarves.",
         "fu_rewards.1.title": "This is ours", "fu_rewards.1.desc": "The dwarves point at the mine.",
         "fu_rewards.1.a": "Pay", "fu_rewards.1.b": "Refuse", "fu_rw_treasure": "Treasure under the ground",
         "fu_rw_treasure_desc": "Ours.", "fu_rw_treasure_PROV": "Treasure", "fu_rw_site": "Trial site"}
for _n in ("dwarf", "past", "tag", "next", "later", "given", "custom_a", "custom_b"):
    TEXTS |= {f"fu_rw_{_n}": f"Trial {_n}", f"fu_rw_{_n}_desc": "Trial."}
for _n in ("blessed", "unread", "curse"):
    TEXTS |= {f"STATIC_MODIFIER_NAME_fu_rw_{_n}": f"Trial {_n}", f"STATIC_MODIFIER_DESC_fu_rw_{_n}": "Trial."}


def files(p):
    faiths = (PLAY / "in_game/common/religions/fu_religions.txt").read_text(encoding="utf-8-sig")
    line = "\thas_religious_influence = yes\n"
    assert line in faiths
    return {
        ".metadata/metadata.json": METADATA,
        "in_game/common/religions/fu_religions.txt": faiths.replace(line, line + "\treligious_aspects = 3\n"),
        "in_game/common/religious_aspects/fu_rewards.txt": ASPECTS,
        "in_game/common/advances/fu_rewards.txt": ADVANCES,
        "in_game/common/casus_belli/fu_rewards.txt": CB,
        "in_game/common/wargoals/fu_rewards.txt": WARGOAL,
        "in_game/common/generic_actions/fu_rewards.txt": ACTIONS,
        "in_game/common/on_action/fu_rewards.txt": on_actions(p),
        "in_game/events/fu_rewards.txt": EVENTS,
        "main_menu/common/static_modifiers/fu_rewards.txt": MODIFIERS,
        "main_menu/localization/english/fu_rewards_l_english.yml":
            "l_english:\n" + "".join(f' {k}: "{v}"\n' for k, v in TEXTS.items()),
    }


def main():
    from pick import pick
    if OUT.exists():
        if NAME not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    for rel, text in files(pick()).items():
        path = OUT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if rel.endswith(".json") else "utf-8-sig", newline="\n")
    print("built", OUT)


if __name__ == "__main__":
    main()
