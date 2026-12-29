"""Build mod/fu_gift_trial: what the tables of races and peoples count on and build_unlocks.py did not try.

    python experiments/unlocks/build_gifts.py
    python tools/segment.py gifts --mods fu_play fu_gift_trial --months 4 --limit 0.25 --old-build
    python experiments/unlocks/build_gifts.py --read

A layer above fu_play (world 1), and no feature. The condition by people is a variable on the culture, set when the game starts, for every tenth people.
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

OUT = MOD_DIR / "fu_gift_trial"
GOBLIN = "culture ?= { has_culture_group = culture_group:fu_goblin_group }"
PEOPLE = "culture ?= { has_variable = fu_gt_gift }"          # of a country
HERE = "dominant_culture ?= { has_variable = fu_gt_gift }"   # of a place


def building(name, conditions, foreign="no"):
    return f"""{name} = {{
	is_special = yes
	is_foreign = {foreign}
	pop_type = laborers
	max_levels = 1
	employment_size = village_employment_size
	build_time = infrastructure_build_time
	category = infrastructure_category
	rural_settlement = yes
	town = yes
	city = yes
	megalopolis = yes
	{conditions}
	modifier = {{ local_monthly_food_modifier = 0.1 local_proximity_source = 10 }}
	unique_production_methods = {{ {name}_work = {{ clay = 0.1 category = building_maintenance }} }}
	construction_demand = polders_construction
}}"""


FILES = {
    "goods_demand": "fu_gt_nothing = { cloth = 0.01 hidden = no category = special_demands }",
    "unit_types": f"""fu_gt_opener = {{
	copy_from = a_age_1_traditions_heavy_infantry
	is_special = yes
	buildable = yes
	assault = yes
	bombard = yes
	bombard_efficiency = 0.1
	upgrades_to = a_men_at_arms
	country_potential = {{ {GOBLIN} }}
	maintenance_demand = early_heavy_infantry_maintenance
	construction_demand = early_heavy_infantry_construction
	gfx_tags = {{ medium_tag }}
}}
fu_gt_walker = {{
	copy_from = a_age_1_traditions_light_infantry
	is_special = yes
	buildable = yes
	upgrades_to = a_crossbowmen
	country_potential = {{ {PEOPLE} }}
	combat = {{ forest = 0.25 jungle = 0.25 }}
	maintenance_demand = archer_infantry_maintenance
	construction_demand = archer_infantry_construction
	gfx_tags = {{ archer_tag medium_tag }}
}}
fu_gt_seal = {{
	copy_from = n_age_1_traditions_light_ship
	is_special = yes
	buildable = yes
	country_potential = {{ {GOBLIN} }}
	movement_speed = 7
	construction_demand = fu_gt_nothing
	maintenance_demand = fu_gt_nothing
	repair_demand = fu_gt_nothing
}}""",
    "building_types": "\n".join([
        building("fu_gt_here", f"location_potential = {{ {HERE} }}"),
        building("fu_gt_abroad", f"country_potential = {{ {GOBLIN} }}\n	need_good_relation = no\n	stronger_power_projection = no", "yes")]),
    "town_rights": f"fu_gt_right = {{ potential = {{ {PEOPLE} }} location_modifier = {{ local_max_control = 0.1 }} color = goods_salt }}",
    "laws": f"""fu_gt_law = {{
	unique = yes
	law_category = administrative
	potential = {{ {PEOPLE} }}
	fu_gt_policy_a = {{ country_modifier = {{ monthly_prestige = 0.05 }} years = 2 }}
	fu_gt_policy_b = {{ country_modifier = {{ tax_income_efficiency = 0.05 }} years = 2 }}
}}""",
    "advances": f"""fu_gt_road = {{ age = age_1_traditions requires = written_alphabet potential = {{ {GOBLIN} }} unlock_road_type = paved_road }}
fu_gt_mend = {{ age = age_1_traditions requires = written_alphabet potential = {{ {PEOPLE} }} ship_repair_at_sea = 0.025 ship_repair_at_sea_to_max_strength = 0.3 naval_unit_attrition = -0.25 }}""",
}
OPEN = {"unit goblin": "unit_type:fu_gt_opener", "ship goblin": "unit_type:fu_gt_seal", "abroad goblin": "building_type:fu_gt_abroad", "unit people": "unit_type:fu_gt_walker",
        "right people": "town_rights_type:fu_gt_right", "law people": "law:fu_gt_law"}
HAS = {"unit goblin": "any_country_sub_unit = { sub_unit_type = unit_type:fu_gt_opener }", "ship goblin": "any_country_sub_unit = { sub_unit_type = unit_type:fu_gt_seal }",
       "unit people": "any_country_sub_unit = { sub_unit_type = unit_type:fu_gt_walker }", "law people": "OR = { has_policy = fu_gt_policy_a has_policy = fu_gt_policy_b }",
       "right people": "any_owned_location = { has_town_rights = town_rights_type:fu_gt_right }", "road goblin": "has_advance = fu_gt_road", "mend people": "has_advance = fu_gt_mend",
       "building people": "any_owned_location = { has_building = building_type:fu_gt_here }"}


def pick():
    w = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))
    c, places = w["countries"], w["locations"]
    peoples = sorted({f"{x['race']}_{x['people']}" for x in c.values()})[::10]
    goblins = [t for t in c if c[t]["race"] == "goblin"]
    size = defaultdict(dict)
    for p, v in places.items():
        for _, n, race, _, _, number in v["pops"]:
            size[p][f"{race}_{number}"] = size[p].get(f"{race}_{number}", 0) + n
    here = [p for p in places if places[p].get("owner") and size[p] and max(size[p], key=size[p].get) in peoples]
    owned = defaultdict(list)
    for p, v in places.items():
        owned[v.get("owner")].append(p)
    sys.path.insert(0, str(ROOT / "tools"))
    import mapdata
    land = mapdata.locations()
    road = next((t, a, b) for t in goblins for a in owned[t] for b in land[a]["neighbours"] if b in owned[t])
    host = next(p for p in owned if p and p not in goblins and c[p]["rank"] != "rank_county")
    port = next(p for t in goblins for p in owned[t] if land[p]["coast"])
    return {"peoples": peoples, "goblins": goblins, "mine": [t for t in c if f"{c[t]['race']}_{c[t]['people']}" in peoples], "here": here, "road": road,
            "host": c[host]["capital"], "port": port, "other": next(p for p in places if places[p].get("owner") and size[p] and p not in here)}


def on_actions(p):
    tags = lambda name, cond: f'every_country = {{ limit = {{ {cond} }} debug_log = "FU_RW|{name}|[GetDateString]|[THIS.GetCountry.GetTag]" }}'  # noqa: E731
    t, a, b = p["road"]
    start = "\n".join([*(f"culture:fu_{x} = {{ set_variable = {{ name = fu_gt_gift value = 1 }} }}" for x in p["peoples"]),
                       *(f"c:{x} ?= {{ research_advance = advance_type:fu_gt_road }}" for x in p["goblins"]), "set_global_variable = { name = fu_gt_wait value = 0 }"])
    opened = "\n".join(tags(f"open {n}", f"{x} = {{ is_available_for = prev }}") for n, x in OPEN.items())
    given = f"""
		location:{p["here"][0]} = {{ construct_building = {{ building_type = building_type:fu_gt_here instant = yes }} {when("given building where the people is the largest", "has_building = building_type:fu_gt_here")} }}
		location:{p["other"]} = {{ {when("may build where another people is", "can_build_building = building_type:fu_gt_here")} }}
		location:{p["host"]} = {{ construct_building = {{ building_type = building_type:fu_gt_abroad owner = c:{t} instant = yes }} {when("given building abroad", "has_building = building_type:fu_gt_abroad")} }}
		c:{t} = {{ location:{a} = {{ {when("paved road before", f"has_road_of_type_to = {{ target = location:{b} type = paved_road }}")} }} construct_road = {{ road_type = road_type:paved_road from = location:{a} to = location:{b} }}
			{when("paved road is being built", f"location:{a} = {{ has_road_constructions = yes }}")} }}
		location:{p["port"]} = {{ create_sub_unit = unit_type:fu_gt_seal create_sub_unit = unit_type:fu_gt_opener owner = {{ {when("given ship", HAS["ship goblin"])} {when("given opener", HAS["unit goblin"])} }} }}"""
    watch = "\n".join(tags(f"has {n}", x) for n, x in HAS.items())
    watch += f'\nlocation:{a} = {{ {when("paved road there", f"has_road_of_type_to = {{ target = location:{b} type = paved_road }}")} }}'
    watch += f'\nlocation:{p["host"]} = {{ {when("building abroad there", "has_building = building_type:fu_gt_abroad")} }}'
    return f"""on_game_start = {{ on_actions = {{ fu_gt_start }} }}
weather_monthly_pulse = {{ on_actions = {{ fu_gt_month }} }}
fu_gt_start = {{ effect = {{ {start} }} }}
fu_gt_month = {{ effect = {{
	change_global_variable = {{ name = fu_gt_wait add = 1 }}
	if = {{ limit = {{ global_var:fu_gt_wait = 1 }}
		{opened}
		{given}
	}}
	{watch}
}} }}
"""


def read():
    p = pick()
    inside = {"people": set(p["mine"]), "goblin": set(p["goblins"])}
    print({k: len(v) for k, v in inside.items()}, "road", p["road"])
    seen = defaultdict(lambda: defaultdict(set))
    for line in (ROOT / ".run/results/gifts/debug.log").read_text(encoding="utf-8", errors="replace").splitlines():
        if "FU_RW|" in line:
            name, date, value = line.split("FU_RW|", 1)[1].split("|", 2)
            seen[name][date].add(value.strip())
    for name, dates in seen.items():
        mine = next((v for k, v in inside.items() if name.split()[0] in ("open", "has") and name.split()[-1] == k), None)
        print(f"{name:46}", *((f"{len(v)}" + (f"/{len(v - mine)}!" if v - mine else "") for v in dates.values()) if mine else ("+".join(sorted(v)) for v in dates.values())))
    print("Not a single one:", [n for n in [f"open {x}" for x in OPEN] + [f"has {x}" for x in HAS] if n not in seen])


def main():
    if "--read" in sys.argv:
        return read()
    if OUT.exists():
        if '"fantasia_universalis.fu_gift_trial"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    files = {".metadata/metadata.json": META.replace("fu_rewards", "fu_gift_trial"), "in_game/common/on_action/fu_gift_trial.txt": on_actions(pick())}
    files |= {f"in_game/common/{folder}/fu_gift_trial.txt": text + "\n" for folder, text in FILES.items()}
    for name, text in files.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if name.startswith(".metadata") else "utf-8-sig")
    print("built", OUT)


if __name__ == "__main__":
    main()
