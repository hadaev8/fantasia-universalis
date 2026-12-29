"""Build mod/fu_religion_trial: the commands and bonuses that the last tables need and that no trial had used. A layer above fu_play (world 1).

    python experiments/miracles/build_religion.py
    python tools/segment.py religion --mods fu_play fu_religion_trial --months 8
    python experiments/rewards/read_probe.py religion

    python experiments/miracles/build_religion.py --pull      only the pull: a third of all countries gets none, a third 0.1, a third 1
    python tools/segment.py pull --mods fu_play fu_religion_trial --months 4
    python experiments/miracles/build_religion.py --read      the mean of each third

    python experiments/miracles/build_religion.py --events    commands that only data/events.yaml needs
    python tools/segment.py events --mods fu_play fu_religion_trial --months 2
    python experiments/rewards/read_probe.py events

    python experiments/miracles/build_religion.py --traits    traits of our own: in which role they work, who gets them by chance, undying persons
    python tools/segment.py traits --mods fu_play fu_religion_trial --months 5
    python experiments/rewards/read_probe.py traits

Nothing here is a feature. One country gets every custom of data/customs.yaml at once, so a bonus the game does not know shows in its log.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/rewards"), str(ROOT / "experiments/miracles")]
import religion  # noqa: E402
from build_probe import METADATA as META, ladder, when  # noqa: E402
from paths import MOD_DIR  # noqa: E402

OUT = MOD_DIR / "fu_religion_trial"
METADATA = META.replace("fu_rewards", "fu_religion_trial")
VALUE = "spiritualist_vs_humanist"
STEPS = [-3, -2, -1.5, -1.2, -1, -0.8, -0.6, -0.4, -0.2, 0, 0.2, 0.5, 1, 2]


def pick():
    import importlib.util
    spec = importlib.util.spec_from_file_location("miracle_probe", ROOT / "experiments/miracles/build_probe.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.pick()


def modifiers():
    data, out = religion.load("customs"), []
    for key, c in data["customs"].items():
        lines = {m: v for m, v in religion.effects_of(c, data).items() if m != "deeds"} | {f"monthly_towards_{v}": data["pull"] for v in c["pulls"]}
        out.append(f"fu_cu_{key} = {{ game_data = {{ category = country }} {' '.join(f'{m} = {v:g}' for m, v in lines.items())} }}")
    out += [f"fu_pull{n} = {{ game_data = {{ category = country }} monthly_towards_spiritualist = {v} }}" for n, v in (("", 0.1), ("_strong", 1))]
    for sphere, (m, v) in religion.load("holy_places")["sites"]["types"].items():
        out.append(f"fu_site_{sphere} = {{ game_data = {{ category = location }} {m} = {v:g} }}")
    return "\n".join(out) + "\n"


MONASTERY = """fu_monastery = {
	audio_tier = 3
	is_foreign = yes
	need_good_relation = yes
	pop_type = clergy
	category = religious_category
	max_levels = 1
	employment_size = religious_building_employment
	pop_size_created = religious_building_employment
	rural_settlement = yes
	town = yes
	city = yes
	megalopolis = yes
	build_time = religious_building_time
	modifier = { local_clergy_max_literacy = 10 local_max_literacy = 2.5 local_clergy_food_consumption = 0.1 }
}
"""


def effects(p):
    a, b, far = (f"c:{p[k]}" for k in ("a", "b", "far"))
    keys = [f"fu_cu_{k}" for k in religion.load("customs")["customs"]]
    x, y = p["wars"][0]
    first = f"""
	{far} = {{ {" ".join(f"add_country_modifier = {{ modifier = {k} years = 50 }}" for k in keys)} {when("all customs at once", f"has_country_modifier = {keys[-1]}")} }}
	location:{p["market"]} = {{ {" ".join(f"add_location_modifier = {{ modifier = fu_site_{s} years = 50 }}" for s in religion.TITLES)} {when("bonuses of the sites", "has_location_modifier = fu_site_faith")} }}
	{a} = {{ set_societal_value = {{ type = {VALUE} value = 0 }} add_country_modifier = {{ modifier = fu_pull years = 50 }} }}
	{b} = {{ set_societal_value = {{ type = {VALUE} value = 0 }} }}
	location:{p["foreign"]} = {{
		construct_building = {{ building_type = building_type:fu_monastery owner = {a} cost_multiplier = 0 instant = yes }}
		{when("monastery abroad", f"any_foreign_buildings_in_location = {{ building_type = building_type:fu_monastery }}")}
	}}
	location:{p["capital"]} = {{
		construct_building = {{ building_type = building_type:fu_monastery owner = {a} cost_multiplier = 0 instant = yes }}
		{when("monastery at home", "has_building = building_type:fu_monastery")}
	}}
	c:{p["debt"]} = {{
		change_religion = {far}.religion
		{when("another faith of the state", f"religion = {far}.religion")}
	}}
	c:{x} = {{ declare_war_with_cb = {{ target = c:{y} type = casus_belli:cb_humiliate }} raise_all_levies = {{ type = army instant = yes }} }}
"""
    month = f"""
	{a} = {{ {ladder("value with a pull of 0.1", f'"societal_value({VALUE})"', STEPS)} }}
	{b} = {{ {ladder("value without a pull", f'"societal_value({VALUE})"', STEPS)} }}
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_re_army }} c:{x} ?= {{ any_army = {{ num_subunits >= 2 }} }} }}
		set_global_variable = {{ name = fu_re_army value = 1 }}
		c:{x} = {{
			random_army = {{
				limit = {{ num_subunits >= 2 }}
				{ladder("army before", "strength_percentage", [n / 20 for n in range(1, 21)])}
				every_sub_unit = {{ add_subunit_strength_percentage = -0.5 }}
				{ladder("army after -0.5", "strength_percentage", [n / 20 for n in range(1, 21)])}
				every_sub_unit = {{ add_subunit_strength_percentage = 0.3 }}
				{ladder("army after +0.3", "strength_percentage", [n / 20 for n in range(1, 21)])}
			}}
			{ladder("regiments before", "num_regiments", [1, 2, 3, 5, 8, 12, 20, 50])}
			random_army = {{ limit = {{ num_subunits >= 2 }} destroy_unit = yes }}
			{ladder("regiments after one army is gone", "num_regiments", [1, 2, 3, 5, 8, 12, 20, 50])}
		}}
	}}
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_re_civil }} any_country = {{ any_rebel = {{ rebel_size >= 0 }} at_war = no }} }}
		set_global_variable = {{ name = fu_re_civil value = 1 }}
		random_country = {{
			limit = {{ any_rebel = {{ rebel_size >= 0 }} at_war = no }}
			random_rebel = {{ start_civil_war = {{ save_scope_as = fu_re_rebels }} }}
			{when("civil war", "at_war = yes")} {when("rebels are a country", "exists = scope:fu_re_rebels")}
		}}
	}}
"""
    return f"""weather_monthly_pulse = {{ on_actions = {{ fu_re_month }} }}
fu_re_month = {{ effect = {{
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_re_begun }} }}
		set_global_variable = {{ name = fu_re_begun value = 1 }}
		{first}
	}}
	{month}
}} }}
"""


def pull_only():
    """Every value starts at 0; two and three months later each country says how far it has come."""
    steps = [n / 10 for n in range(-60, 61)]
    return f"""weather_monthly_pulse = {{ on_actions = {{ fu_re_month }} }}
fu_re_month = {{ effect = {{
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_re_begun }} }}
		set_global_variable = {{ name = fu_re_begun value = 1 }}
		every_country = {{
			set_societal_value = {{ type = {VALUE} value = 0 }}
			random_list = {{
				1 = {{ set_variable = {{ name = fu_re_group value = 1 }} }}
				1 = {{ set_variable = {{ name = fu_re_group value = 2 }} add_country_modifier = {{ modifier = fu_pull years = 50 }} }}
				1 = {{ set_variable = {{ name = fu_re_group value = 3 }} add_country_modifier = {{ modifier = fu_pull_strong years = 50 }} }}
			}}
		}}
	}}
	else = {{
		every_country = {{ limit = {{ has_variable = fu_re_group }}
			{" ".join(f'if = {{ limit = {{ var:fu_re_group = {g} }} {ladder(f"pull {n}", chr(34) + f"societal_value({VALUE})" + chr(34), steps)} }}' for g, n in ((1, "none"), (2, "0.1"), (3, "1")))}
		}}
	}}
}} }}
"""


def events_only(p):
    """The options of data/events.yaml that need a command no trial had used. Each on countries of its own."""
    a, b, far = (f"c:{p[k]}" for k in ("a", "b", "far"))
    w = [f"c:{x}" for pair in p["wars"] for x in pair]
    skills = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95]
    months = [-10, -5, -1, 0, 1, 5, 10, 50, 100, 500, 1000, 5000]
    first = f"""
	{a} = {{ abandon_location = location:{p["peasants"]} }}
	location:{p["peasants"]} = {{ {when("land given up", "has_owner = no")} }}
	location:{p["market"]} = {{ market = {{ save_scope_as = fu_ev_market }} owner = {{ save_scope_as = fu_ev_owner }} }}
	scope:fu_ev_owner = {{ random_owned_location = {{ limit = {{ NOT = {{ this = location:{p["market"]} }} is_market_center = no }} save_scope_as = fu_ev_new }} }}
	scope:fu_ev_market = {{ relocate_market = scope:fu_ev_new }}
	scope:fu_ev_new = {{ {when("market has moved", "is_market_center = yes")} }}
	{a} = {{ set_capital = location:{p["split"]} {when("capital has moved", f"capital = location:{p['split']}")} }}
	location:{p["town_up"]} = {{ create_country_from_location = {{ save_scope_as = fu_ev_land }} }}
	scope:fu_ev_land ?= {{
		make_subject_of = {{ target = {a} type = subject_type:vassal }}
		{when("new country is a subject", f"is_subject_of = {a}")}
		create_character = {{ age = 30 adm = 80 dip = 5 mil = 100 culture = {far}.culture religion = religion save_scope_as = fu_ev_person }}
		set_new_ruler = scope:fu_ev_person
		{when("made person rules it", "ruler ?= scope:fu_ev_person")}
	}}
	scope:fu_ev_person ?= {{ {ladder("administration 80", "adm", skills)} {ladder("military 100", "mil", skills)} {ladder("diplomacy 5", "dip", skills)} }}
	{b} = {{
		random_character = {{ limit = {{ is_ruler = no is_adult = yes }} save_scope_as = fu_ev_regent }}
		set_regent = scope:fu_ev_regent
		{when("a regent beside a living ruler", "has_regent = yes")} {when("ruler beside the regent", "has_ruler = yes")}
	}}
	{far} = {{
		ruler ?= {{ save_scope_as = fu_ev_old }}
		random_character = {{ limit = {{ is_ruler = no is_adult = yes }} save_scope_as = fu_ev_double }}
		set_new_ruler = scope:fu_ev_double
		{when("another reigns", "ruler ?= scope:fu_ev_double")}
	}}
	scope:fu_ev_old ?= {{ {when("old ruler lives at the court", f"is_alive = yes owner = {far}")} }}
	{w[0]} = {{
		create_character = {{ age = 0 adm = 60 dip = 60 mil = 60 save_scope_as = fu_ev_baby }}
		ruler ?= {{ adopt_character = scope:fu_ev_baby }}
		set_as_designated_heir = scope:fu_ev_baby
		{when("foundling is the heir", "heir ?= scope:fu_ev_baby")}
		create_character = {{ age = 40 adm = 90 dip = 10 mil = 10 estate = estate_type:peasants_estate save_scope_as = fu_ev_minister }}
		random_character = {{ limit = {{ in_cabinet = yes }} save_scope_as = fu_ev_sacked }}
		remove_from_cabinet = scope:fu_ev_sacked
		random_cabinet = {{ limit = {{ NOT = {{ exists = cabinet_member }} }} add_to_cabinet = scope:fu_ev_minister }}
	}}
	scope:fu_ev_minister ?= {{ {when("peasant sits in the council", "in_cabinet = yes")} }}
	{w[1]} = {{
		{ladder("gold before the bag", "gold", months)}
		add_gold_to_estate = {{ estate_type = estate_type:nobles_estate value = 1000 }}
		transfer_gold_from_estate = {{ estate_type = estate_type:nobles_estate value = 1000 }}
		{ladder("gold after the bag, 1000 asked", "gold", months)}
	}}
	random_country = {{
		limit = {{ num_loans >= 1 }}
		{ladder("loans before", "num_loans", [1, 2, 3, 5, 8])}
		every_loan = {{ cancel_loan = this }}
		{ladder("loans after", "num_loans", [1, 2, 3, 5, 8])}
	}}
	{w[2]} = {{
		create_rebel = {{ category = estate estate = peasants_estate save_scope_as = fu_ev_rebels }}
		{when("rebels made", "any_rebel = { rebel_size >= 0 }")}
	}}
	scope:fu_ev_rebels ?= {{ add_rebel_progress = 0.5 {ladder("rebels half ready", "rebel_progress", [0, 0.1, 0.25, 0.5, 0.75, 1, 25, 50])} start_revolt = yes }}
	{w[4]} = {{ declare_war_with_cb = {{ target = {w[5]} type = casus_belli:cb_humiliate }} {when("made to declare war", f"is_at_war_with = {w[5]}")} }}
	{w[6]} = {{
		random_character = {{ limit = {{ is_ruler = no is_adult = yes }} save_scope_as = fu_ev_guest }}
	}}
	{w[7]} = {{ set_new_foreign_ruler = scope:fu_ev_guest {when("person of another court rules", "ruler ?= scope:fu_ev_guest")} }}
	location:{p["fort"]} = {{
		change_building_level_in_location = {{ building = building_type:castle value = 3 }}
		{ladder("castle above its maximum", '"location_building_level(building_type:castle)"', [0, 1, 2, 3, 4, 5, 6])}
	}}
"""
    later = f"""
	{w[2]} ?= {{ {when("revolt a month later", "at_war = yes")} }}
	{b} ?= {{ {when("regent a month later", "has_regent = yes")} set_new_ruler = scope:fu_ev_regent }}
	{far} ?= {{ {when("another still reigns", "has_ruler = yes")} }}
"""
    return f"""weather_monthly_pulse = {{ on_actions = {{ fu_re_month }} }}
fu_re_month = {{ effect = {{
	if = {{ limit = {{ NOT = {{ has_global_variable = fu_re_begun }} }} set_global_variable = {{ name = fu_re_begun value = 1 }} {first} }}
	else = {{ {later} }}
}} }}
"""


# A bonus of each kind that nothing else in world 1 gives: country, army, person
SIGNS = "can_ignore_papal_bulls = yes call_jihad_cost_modifier = 1 can_recruit_crusader_regiments = yes army_disembark_speed = 1 blocked_from_marriage = yes"
KINDS = ("ruler", "general", "cabinet", "health")


def traits():
    out = [f"fu_tr_{k} = {{ category = {k} allow = {{ always = no }} modifier = {{ {SIGNS} }} }}" for k in KINDS]
    out += ["fu_tr_skill = { category = health allow = { always = no } modifier = { adm = 20 } }",
            "fu_tr_undying = { category = health allow = { always = no } modifier = { is_immortal = yes } }",
            "fu_tr_strong = { category = general chance = { base = 0 } modifier = { military_tactics = 3 discipline = 1 land_morale_modifier = 2 } }",
            "fu_tr_plain = { category = ruler }", "fu_tr_zero = { category = ruler chance = { base = 0 } }"]
    show = lambda v: "yes" if v is True else f"{v:g}"  # noqa: E731
    out += [f"fu_mark_{s} = {{ category = {m['category']} chance = {{ base = 0 }} modifier = {{ {' '.join(f'{k} = {show(v)}' for k, v in m['modifier'].items())} }} }}"
            for s, m in religion.load("marks")["marks"].items()]
    return "\n".join(out) + "\n"


def traits_only(p):
    """Each kind of trait on a ruler, a minister, a courtier and a commander, each in a country of its own."""
    w = [f"c:{x}" for pair in p["wars"] for x in pair]
    whom = {"ruler": "ruler ?= { save_scope_as = X }", "minister": "random_character = { limit = { in_cabinet = yes } save_scope_as = X }",
            "courtier": "random_character = { limit = { is_ruler = no in_cabinet = no is_general = no is_adult = yes } save_scope_as = X }"}

    def signs(name):
        return f"""{ladder(f"{name}: country", "modifier:call_jihad_cost_modifier", [0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 1, 1.5, 2])} {when(f"{name}: country, yes or no", "modifier:can_ignore_papal_bulls = yes")}"""

    first, later, n, old = "", "", 0, f"c:{p['far']}"
    for kind in KINDS:
        for role, find in whom.items():
            c, name, x = old if (kind, role) == ("health", "ruler") else w[n], f"{kind} trait on a {role}", f"fu_tr_x{n}"
            n += 1
            first += f"""
	{c} = {{ {find.replace("X", x)} set_variable = {{ name = fu_tr_who value = scope:{x} }} }}
	scope:{x} ?= {{ add_trait = trait:fu_tr_{kind} {when(f"{name}: has it", f"has_trait = fu_tr_{kind}")} }}"""
            later += f"""
	{c} ?= {{ {signs(name)} var:fu_tr_who ?= {{ {when(f"{name}: person", "modifier:blocked_from_marriage = yes")} {when(f"{name}: still has it", f"has_trait = fu_tr_{kind}")} }} }}"""
    sold = w[n:]
    first += f"""
	{" ".join(f"{c} = {{ raise_all_levies = {{ type = army instant = yes }} }}" for c in sold)}
	{" ".join(f"{x} = {{ declare_war_with_cb = {{ target = {y} type = casus_belli:cb_humiliate }} }}" for x, y in zip(sold[::2], sold[1::2]))}
	{" ".join(f"{x} = {{ set_variable = {{ name = fu_tr_side value = {1 if i % 2 else 3} }} }} {y} = {{ set_variable = {{ name = fu_tr_side value = {2 if i % 2 else 4} }} }}" for i, (x, y) in enumerate(zip(sold[::2], sold[1::2])))}
	{old} = {{
		ruler ?= {{ {ladder("administration before", "adm", range(0, 101, 5))} add_trait = trait:fu_tr_skill {ladder("administration with a trait of +20", "adm", range(0, 101, 5))} }}
		while = {{ count = 40 create_character = {{ age = 90 save_scope_as = fu_tr_old }} scope:fu_tr_old = {{ add_trait = trait:fu_tr_undying set_variable = {{ name = fu_tr_old value = 1 }} }} }}
		while = {{ count = 40 create_character = {{ age = 90 save_scope_as = fu_tr_old }} scope:fu_tr_old = {{ set_variable = {{ name = fu_tr_old value = 2 }} }} }}
		create_character = {{ age = 30 save_scope_as = fu_tr_killed }}
		scope:fu_tr_killed = {{ add_trait = trait:fu_tr_undying {when("undying", "is_immortal = yes")} }}
		create_character = {{ age = 40 save_scope_as = fu_tr_minister }}
		scope:fu_tr_minister = {{ add_trait = trait:fu_mark_order }}
		random_character = {{ limit = {{ in_cabinet = yes }} save_scope_as = fu_tr_sacked }}
		remove_from_cabinet = scope:fu_tr_sacked
		random_cabinet = {{ limit = {{ NOT = {{ exists = cabinet_member }} }} add_to_cabinet = scope:fu_tr_minister }}
		{ladder("research before", "research_progress", [0, 1, 2, 5, 10, 20, 50, 100, 200, 500])}
		add_research_progress = 10
		{ladder("research after 10 more", "research_progress", [0, 1, 2, 5, 10, 20, 50, 100, 200, 500])}
		every_rival = {{ save_scope_as = fu_tr_rival {old} = {{ add_spy_network = {{ target = scope:fu_tr_rival value = 15 }} }} {when("network in a rival", "always = yes")} }}
		kill_character = {{ target = scope:fu_tr_killed }}
		scope:fu_tr_killed = {{ {when("undying and killed by script: alive", "is_alive = yes")} }}
	}}"""
    armies = "".join(f"""
	if = {{
		limit = {{ NOT = {{ has_global_variable = fu_tr_army_{k} }} any_country = {{ NOT = {{ has_variable = fu_tr_army }} any_army = {{ has_commander = yes }} }} }}
		set_global_variable = {{ name = fu_tr_army_{k} value = 1 }}
		random_country = {{
			limit = {{ NOT = {{ has_variable = fu_tr_army }} any_army = {{ has_commander = yes }} }}
			set_variable = {{ name = fu_tr_army value = {i} }}
			create_character = {{ age = 30 mil = 50 save_scope_as = fu_tr_g{i} }}
			scope:fu_tr_g{i} = {{ add_trait = trait:fu_tr_{k} }}
			random_army = {{ limit = {{ has_commander = yes }} set_as_commander = scope:fu_tr_g{i} }}
		}}
	}}
	random_country = {{
		limit = {{ has_variable = fu_tr_army var:fu_tr_army = {i} }}
		{signs(f"{k} trait on a commander")}
		{when(f"{k} trait on a commander: he leads", f"any_character = {{ has_trait = fu_tr_{k} is_general = yes }}")}
		{when(f"{k} trait on a commander: an army has it, number", "any_army = { modifier:army_disembark_speed > 0 }")}
		{when(f"{k} trait on a commander: an army has it, yes or no", "any_army = { modifier:can_recruit_crusader_regiments = yes }")}
	}}""" for i, k in enumerate(KINDS, 1))
    count = f"""
	every_country = {{ every_character = {{ limit = {{ is_adult = yes NOT = {{ has_trait = fu_mark_growth }} }} add_trait = trait:fu_mark_growth }} }}
	every_country = {{ every_army = {{
		limit = {{ has_commander = yes }}
		if = {{
			limit = {{ location = {{ OR = {{ vegetation = vegetation:woods vegetation = vegetation:forest vegetation = vegetation:jungle }} }} }}
			add_unit_modifier = {{ modifier = fu_in_the_forest months = 1 mode = replace }}
			{when("army in the forest has its bonus", "has_unit_modifier = fu_in_the_forest")}
		}}
		if = {{ limit = {{ in_siege = yes }} {when("army in a siege: siege of the place", "location = { exists = siege }")} siege = {{ add_breach = 1 {when("breach by a general", "has_breach = yes")} }} }}
		if = {{ limit = {{ owner = {{ has_variable = fu_tr_side var:fu_tr_side = 2 }} }} owner = {{ every_character = {{ limit = {{ is_general = yes NOT = {{ has_trait = fu_tr_strong }} }} add_trait = trait:fu_tr_strong }} }} }}
	}} }}
	{old} = {{
		random_character = {{ limit = {{ has_trait = fu_mark_order }}
			{when("mark of Order: in the council", "in_cabinet = yes")}
			{ladder("mark of Order: efficiency", "modifier:character_cabinet_efficiency", [-0.5, -0.2, 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1])}
			{when("mark of Order: cannot be dismissed", "modifier:cannot_be_removed_from_from_cabinet = yes")}
		}}
		ruler ?= {{ {ladder("administration of that ruler later", "adm", range(0, 101, 5))} }}
		every_character = {{ limit = {{ has_variable = fu_tr_old var:fu_tr_old = 1 }} {when("aged 90, undying, alive", "is_alive = yes")} }}
		every_character = {{ limit = {{ has_variable = fu_tr_old var:fu_tr_old = 2 }} {when("aged 90, alive", "is_alive = yes")} }}
	}}
	every_country = {{ every_character = {{
		{" ".join(f'if = {{ limit = {{ has_trait = fu_tr_{k} }} {when(f"holders of {k}", "always = yes")} }}' for k in ("plain", "zero", "ruler"))}
	}} }}"""
    return f"""weather_monthly_pulse = {{ on_actions = {{ fu_re_month }} }}
on_battle_won_character = {{ on_actions = {{ fu_re_won }} }}
on_battle_lost_character = {{ on_actions = {{ fu_re_lost }} }}
on_character_death = {{ on_actions = {{ fu_re_death }} }}
on_character_birth = {{ on_actions = {{ fu_re_birth }} }}
on_war_declared = {{ on_actions = {{ fu_re_war }} }}
fu_re_won = {{ effect = {{ if = {{ limit = {{ owner ?= {{ has_variable = fu_tr_side }} }}
	{" ".join(f'if = {{ limit = {{ owner = {{ var:fu_tr_side = {n} }} }} {when(f"won: {who}", "always = yes")} }}' for n, who in ((1, "the larger, against strong generals"), (2, "the smaller, with strong generals"), (3, "the larger, no trait in the war"), (4, "the smaller, no trait in the war")))}
}} }} }}
fu_re_lost = {{ effect = {{ }} }}
fu_re_death = {{ effect = {{ scope:character ?= {{ if = {{ limit = {{ has_trait = fu_tr_undying }} {when("death names the bearer", "always = yes")} }} }} }} }}
fu_re_birth = {{ effect = {{
	{when("born: scope:character", "exists = scope:character")}
	scope:character ?= {{ {when("born: a parent bears the mark", "any_parent = { has_trait = fu_mark_growth }")} add_trait = trait:child_prodigy {when("born: prodigy", "has_trait = child_prodigy")} }}
}} }}
fu_re_war = {{ effect = {{ scope:actor ?= {{ {when("a declared war names the country", "at_war = yes")} }} }} }}
fu_re_month = {{ effect = {{
	if = {{ limit = {{ NOT = {{ has_global_variable = fu_re_begun }} }} set_global_variable = {{ name = fu_re_begun value = 1 }} {first} }}
	else = {{ {later} }}
	{armies}
	{count}
}} }}
"""


def read():
    from collections import defaultdict
    from statistics import mean, median
    said = defaultdict(list)
    for line in (ROOT / ".run/results/pull/debug.log").read_text(encoding="utf-8", errors="replace").splitlines():
        if "FU_RW|pull" in line:
            trial, date, value = line.split("FU_RW|", 1)[1].split("|")
            said[date, trial].append(-6 if value == "less" else float(value))
    for (date, trial), x in said.items():
        print(f"{date:18} {trial:10} {len(x):5} countries, mean {mean(x):6.2f}, median {median(x):6.2f}")


def main():
    if "--read" in sys.argv:
        return read()
    if OUT.exists():
        if '"fantasia_universalis.fu_religion_trial"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    files = {
        ".metadata/metadata.json": METADATA,
        "main_menu/common/static_modifiers/fu_religion_trial.txt": modifiers(),
        "in_game/common/building_types/fu_religion_trial.txt": MONASTERY,
        "in_game/common/on_action/fu_religion_trial.txt": pull_only() if "--pull" in sys.argv else events_only(pick()) if "--events" in sys.argv else traits_only(pick()) if "--traits" in sys.argv else effects(pick()),
    }
    if "--traits" in sys.argv:
        files["main_menu/common/static_modifiers/fu_religion_trial.txt"] += "fu_in_the_forest = { game_data = { category = unit } commander_combat_bonus = 2 land_morale_modifier = 0.1 }\n"
        files["in_game/common/traits/fu_religion_trial.txt"] = traits()
    for name, text in files.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if name.startswith(".metadata") else "utf-8-sig")
    print("built", OUT)


if __name__ == "__main__":
    main()
