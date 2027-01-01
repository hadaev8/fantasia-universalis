"""Build mod/fu_artifact_trial: can a work of art be a magical thing with effects of its own?

    python experiments/artifacts/build_artifacts.py
    python tools/segment.py artifacts --mods fu_play fu_artifact_trial --months 3 --limit 0.25 --old-build
    python experiments/artifacts/build_artifacts.py --read

A layer above fu_play (world 1), and no feature. The results stand in README.md.
"""
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/rewards")]
from build_probe import METADATA as META, ladder, when  # noqa: E402
from paths import MOD_DIR  # noqa: E402

OUT = MOD_DIR / "fu_artifact_trial"
WORTH = "woa_type_worth = 500 woa_age_gold_per_year = 0 woa_tradition_multiplier = 0 woa_influence_multiplier = 0 woa_age_tradition_per_year = 0 woa_age_influence_per_year = 0"
FILES = {
    "in_game/common/artist_work": f"""fu_at_ring = {{
	captured = yes
	allow = {{ always = no }}
	country_modifier = {{ monthly_prestige = 10 }}
	location_modifier = {{ local_defensive = 10 }}
	{WORTH}
}}
fu_at_belt = {{
	captured = yes
	allow = {{ always = no }}
	location_modifier = {{ local_defensive = 10 local_unrest = -10 }}
	{WORTH}
}}
fu_at_plain = {{
	captured = yes
	allow = {{ always = no }}
	{WORTH}
}}""",
    "main_menu/common/static_modifiers": """fu_at_script_country = { game_data = { category = country } monthly_prestige = 10 }
fu_at_script_place = { game_data = { category = location } local_defensive = 10 }""",
}
ARMS = {"good": "quality 100", "poor": "quality 10", "two": "two of quality 100", "both": "two different things of quality 100", "given": "given to another country in month 2", "taker": "gets it in month 2",
        "broken": "destroyed in month 2", "script": "effect by script, from a global variable that holds the work", "none": "nothing"}


def pick():
    c = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))["countries"]
    tags = [t for t, x in c.items() if x["rank"] in ("rank_kingdom", "rank_empire")][:len(ARMS)]
    assert len(tags) == len(ARMS)
    return dict(zip(ARMS, tags))


def make(name, kind, quality):
    return (f"capital = {{ create_art = {{ type = work_of_art_type:{kind} quality = {quality} key = fu_at_{name} save_scope_as = fu_art }} "
            f"set_global_variable = {{ name = fu_at_{name} value = scope:fu_art }} }}")


def on_actions(p):
    c = {arm: f"c:{tag} ?= " for arm, tag in p.items()}
    steps = [x / 2 for x in range(-20, 101)]
    read_all = "\n".join(f"{c[arm]} = {{ {ladder(f'country {arm}', 'modifier:monthly_prestige', steps)} capital = {{ {ladder(f'place {arm}', 'modifier:local_defensive', steps)} {ladder(f'unrest {arm}', 'modifier:local_unrest', steps) if arm in ('both', 'two') else ''} }} }}".replace("?=  =", "?=")
                         for arm in ARMS)
    first = "\n".join(f"{c[a]} {{ {make(n, kind, q)} }}" for a, n, kind, q in (
        ("good", "good", "fu_at_ring", 100), ("poor", "poor", "fu_at_ring", 10), ("two", "two_a", "fu_at_ring", 100), ("two", "two_b", "fu_at_ring", 100),
        ("both", "both_a", "fu_at_ring", 100), ("both", "both_b", "fu_at_belt", 100),
        ("given", "given", "fu_at_ring", 100), ("broken", "broken", "fu_at_ring", 100), ("script", "script", "fu_at_plain", 100), ("none", "walker", "fu_at_plain", 100)))
    work = lambda n, body: f"global_var:fu_at_{n} ?= {{ {body} }}"  # noqa: E731
    third = work("given", f"move_art = c:{p['taker']}.capital set_art_owner = c:{p['taker']}") + "\n" + work("broken", "save_scope_as = fu_gone") + "\ndestroy_art = scope:fu_gone\n"
    third += f"""c:{p['none']} = {{ random_owned_location = {{ limit = {{ NOT = {{ this = c:{p['none']}.capital }} }} save_scope_as = fu_to }} }}
		{work("walker", "start_periphora_towards = scope:fu_to")}"""
    monthly = work("script", """owner = { add_country_modifier = { modifier = fu_at_script_country months = 2 mode = replace } }
			location = { add_location_modifier = { modifier = fu_at_script_place months = 2 mode = replace } }""")
    also = "\n".join((
        when("found by its key", "exists = work_of_art:fu_at_good"),
        when("given: owner is the taker", f"global_var:fu_at_given ?= {{ owner = c:{p['taker']} }}"),
        when("broken: marked as destroyed", "global_var:fu_at_broken ?= { is_art_destroyed = yes }"),
        when("plain thing walks in a procession", "global_var:fu_at_walker ?= { has_periphora = yes }"),
        when("plain thing is at home", f"global_var:fu_at_walker ?= {{ location = c:{p['none']}.capital }}")))
    return f"""on_game_start = {{ on_actions = {{ fu_at_start }} }}
weather_monthly_pulse = {{ on_actions = {{ fu_at_month }} }}
fu_at_start = {{ effect = {{ set_global_variable = {{ name = fu_at_wait value = 0 }} }} }}
fu_at_month = {{ effect = {{
	change_global_variable = {{ name = fu_at_wait add = 1 }}
	{read_all}
	{also}
	if = {{ limit = {{ global_var:fu_at_wait = 1 }}
		{first}
	}}
	if = {{ limit = {{ global_var:fu_at_wait = 2 }}
		{third}
	}}
	{monthly}
}} }}
"""


def read():
    print(pick())
    seen, dates = defaultdict(dict), []
    for line in (ROOT / ".run/results/artifacts/debug.log").read_text(encoding="utf-8", errors="replace").splitlines():
        if "FU_RW|" in line:
            name, date, value = line.split("FU_RW|", 1)[1].split("|", 2)
            seen[name][date] = value.strip()
            dates += [date] * (date not in dates)
    print(f"{'':36}", *(f"{d:>14}" for d in dates))
    for name, by in seen.items():
        print(f"{name:36}", *(f"{by.get(d, '-'):>14}" for d in dates), ARMS.get(name.split()[-1], ""))
    lines = (ROOT / ".run/results/artifacts/game.log").read_text(encoding="utf-8", errors="replace").splitlines()
    for line in sorted({x.split("]", 2)[-1][:300] for x in lines if "fu_at_" in x or "fu_artifact" in x})[:30]:
        print("!", line)


def main():
    if "--read" in sys.argv:
        return read()
    if OUT.exists():
        if '"fantasia_universalis.fu_artifact_trial"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    files = {".metadata/metadata.json": META.replace("fu_rewards", "fu_artifact_trial"), "in_game/common/on_action/fu_artifact_trial.txt": on_actions(pick())}
    files |= {f"{folder}/fu_artifact_trial.txt": text + "\n" for folder, text in FILES.items()}
    for name, text in files.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if name.startswith(".metadata") else "utf-8-sig")
    print("built", OUT)


if __name__ == "__main__":
    main()
