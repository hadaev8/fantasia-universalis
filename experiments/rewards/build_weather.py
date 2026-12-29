"""Build mod/fu_weather: can a miracle send weather from one place to another? A layer above fu_play (world 1).

    python experiments/rewards/build_weather.py
    python tools/segment.py weather --mods fu_play fu_weather --months 13
    python experiments/rewards/read_weather.py weather

Nothing here is a feature. Lines `FU_RW|<trial>|...` go to debug.log.
  front, cyclone, tornado   the places that one weather reaches, in their order
  carried                   3% of the people of each place that the front reaches move to its end
  winter_<climate>_<long|plain>   the winter of 40 places each, every month: areas with a long winter by script, and without
  rain                      a modifier on armies, and a small storm that is started again every month where it stands
  region                    a modifier on every place of a region
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import mapdata  # noqa: E402
from build_probe import METADATA as META, ladder, say, when  # noqa: E402
from paths import MOD_DIR  # noqa: E402

OUT = MOD_DIR / "fu_weather"
METADATA = META.replace("fu_rewards", "fu_weather")
CLIMATES = ("continental", "oceanic", "mediterranean", "subtropical", "tropical")
PATHS = {"front": ("france_region", 5, 120), "cyclone": ("russian_region", 6, 200), "tornado": ("ruthenia_region", 7, 60)}


def pick():
    places = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))["locations"]
    land = mapdata.locations()
    owned = sorted(p for p, v in places.items() if "owner" in v)
    size = lambda p: sum(x[1] for x in places[p]["pops"])  # noqa: E731
    out = {}
    for kind, (region, *_) in PATHS.items():
        here = [p for p in owned if land[p]["region"] == region and size(p) > 5]
        out[kind] = min(((a, b) for a in here[::3] for b in here[::3] if a != b),
                        key=lambda ab: abs(mapdata.distance(land[ab[0]], land[ab[1]]) - 350))
    out["winter"] = {}
    for climate in CLIMATES:
        areas = sorted({land[p]["area"] for p in owned if land[p]["climate"] == climate})
        for i, how in enumerate(("long", "plain")):
            mine = set(areas[i::2])
            here = [p for p in owned if land[p]["climate"] == climate and land[p]["area"] in mine]
            out["winter"][f"{climate}_{how}"] = here[::max(1, len(here) // 40)][:40]
    out["region_places"] = sum(land[p]["region"] == "france_region" for p in owned)
    end = out["front"][1]
    out["steps"] = sorted({round(size(end) * k, 1) for k in (0.9, 1, 1.05, 1.1, 1.2, 1.35, 1.5, 1.75, 2, 2.5, 3, 4, 6)})
    out["areas"] = sorted({land[p]["area"] for k, v in out["winter"].items() if k.endswith("long") for p in v})
    clash = {land[p]["area"] for k, v in out["winter"].items() if k.endswith("plain") for p in v} & set(out["areas"])
    out["winter"] = {k: [p for p in v if land[p]["area"] not in clash] for k, v in out["winter"].items()}
    out["areas"] = [a for a in out["areas"] if a not in clash]
    print({k: v for k, v in out.items() if k not in ("winter", "areas")}, {k: len(v) for k, v in out["winter"].items()}, f"| people at the end {size(end):.1f}, way {mapdata.distance(land[out['front'][0]], land[end]):.0f} pixels")
    return out


def winter(name, place):
    out = ""
    for i, level in enumerate(("severe", "normal", "mild")):
        out += f'{"else_if" if i else "if"} = {{ limit = {{ winter_level = {level} }} {say("winter_" + name, level)} }}\n'
    return f'location:{place} = {{ {out} else = {{ {say("winter_" + name, "none")} }} }}'


def script(p):
    begin = ""
    for kind, (region, month, width) in PATHS.items():
        a, b = p[kind]
        begin += f"""
	if = {{
		limit = {{ current_year = 1337 current_month = {month} }}
		set_global_variable = {{ name = fu_rw_now value = flag:{kind} }}
		set_global_variable = {{ name = fu_rw_region value = region:{region} }}
		start_weather_system = {{ width = {width} length = 60 strength = 0.8 speed = 20 type = {kind} location = location:{a} location = location:{b} save_scope_as = fu_rw_storm }}
		{say(kind, f"starts at {a}, goes to {b}")}
		{when(kind + "_scope", "exists = scope:fu_rw_storm")}
	}}"""
    kinds = " ".join(f'if = {{ limit = {{ global_var:fu_rw_now = flag:{k} }} {say(k, "[@.GetTag]")} }}' for k in PATHS)
    end = p["front"][1]
    return f"""on_game_start = {{ on_actions = {{ fu_rw_start }} }}
weather_monthly_pulse = {{ on_actions = {{ fu_rw_month }} }}
on_storm_reached_location = {{ on_actions = {{ fu_rw_storm_here }} }}
fu_rw_start = {{ effect = {{
	{" ".join(f"add_extended_winter = area:{a}" for a in p["areas"])}
	region:france_region = {{ every_location_in_region = {{ limit = {{ has_owner = yes }} add_location_modifier = {{ modifier = fu_rw_harvest years = 1 mode = replace }} }} }}
	if = {{
		limit = {{ region:france_region = {{ any_location_in_region = {{ count >= {p["region_places"]} has_location_modifier = fu_rw_harvest }} }} }}
		{say("region", f"all {p['region_places']} places")}
	}}
	else = {{ {say("region", "not all")} }}
}} }}
fu_rw_storm_here = {{
	trigger = {{ has_global_variable = fu_rw_region region ?= global_var:fu_rw_region }}
	effect = {{
		{kinds}
		if = {{
			limit = {{ global_var:fu_rw_now = flag:front has_owner = yes NOT = {{ this = location:{end} }} NOT = {{ has_variable = fu_rw_left }} }}
			set_variable = {{ name = fu_rw_left value = 1 }}
			every_pop = {{ limit = {{ pop_type = pop_type:peasants }} split_pop = {{ fraction = 0.03 location = location:{end} }} }}
		}}
		if = {{
			limit = {{ has_global_variable = fu_rw_follow any_unit_in_location = {{ this = global_var:fu_rw_army }} }}
			{say("rain", "the storm falls on the army in [@.GetTag]")}
		}}
	}}
}}
fu_rw_month = {{ effect = {{ {begin}
	location:{end} = {{ {ladder("carried", "population", p["steps"])} }}
	{" ".join(winter(k, x) for k, v in p["winter"].items() for x in v)}
	if = {{
		limit = {{ OR = {{ current_month >= 8 current_year > 1337 }} NOT = {{ exists = global_var:fu_rw_army }} }}
		random_country = {{
			limit = {{ any_army = {{ unit_location = {{ has_owner = yes }} }} }}
			random_army = {{
				limit = {{ unit_location = {{ has_owner = yes }} }}
				add_unit_modifier = {{ modifier = fu_rw_rain months = 10 mode = replace }}
				{when("rain", "has_unit_modifier = fu_rw_rain", "the army has it", "the army does not have it")}
				set_global_variable = {{ name = fu_rw_army value = this }}
				set_global_variable = {{ name = fu_rw_follow value = 1 }}
			}}
		}}
	}}
	if = {{
		limit = {{ has_global_variable = fu_rw_follow exists = global_var:fu_rw_army }}
		clear_saved_scope = fu_rw_here
		clear_saved_scope = fu_rw_next
		global_var:fu_rw_army.unit_location = {{
			save_scope_as = fu_rw_here
			random_neighbor_location = {{ limit = {{ is_ownable = yes }} save_scope_as = fu_rw_next }}
			{say("rain", "the army stands in [@.GetTag]")}
			set_global_variable = {{ name = fu_rw_region value = scope:fu_rw_here.region }}
			set_global_variable = {{ name = fu_rw_now value = flag:army }}
		}}
		if = {{
			limit = {{ exists = scope:fu_rw_next }}
			start_weather_system = {{ width = 60 length = 60 strength = 0.8 speed = 2 type = cyclone location = scope:fu_rw_here location = scope:fu_rw_next }}
		}}
	}}
}} }}
"""


def main():
    if OUT.exists():
        if '"fantasia_universalis.fu_weather"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    files = {
        ".metadata/metadata.json": METADATA,
        "in_game/common/on_action/fu_weather.txt": script(pick()),
        "main_menu/common/static_modifiers/fu_weather.txt":
            "fu_rw_harvest = { game_data = { category = location } local_monthly_food_modifier = 0.25 }\n"
            "fu_rw_rain = { game_data = { category = unit } land_morale_modifier = -0.15 }\n",
        "main_menu/localization/english/fu_weather_l_english.yml": "l_english:\n" + "".join(
            f' STATIC_MODIFIER_{k}_fu_rw_{n}: "Trial"\n' for n in ("harvest", "rain") for k in ("NAME", "DESC")),
    }
    for rel, text in files.items():
        assert text.count("{") == text.count("}"), rel
        path = OUT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if rel.endswith(".json") else "utf-8-sig", newline="\n")
    print("built", OUT)


if __name__ == "__main__":
    main()
