"""Build mod/fu_advance_trial: do the countries of the computer research advances of our own?

    python experiments/unlocks/build_advances.py
    python tools/segment.py advances --mods fu_play fu_advance_trial --months 5 --limit 0.25 --old-build
    python experiments/unlocks/build_advances.py --read

A layer above fu_play (world 1), and no feature. Research takes long, so from the second month on a script pushes the current research of every country
forward, and the log says each month who knows which of ours. Six kinds of condition, the same advance with and without a weight for the computer.
"""
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/rewards")]
from build_probe import METADATA as META  # noqa: E402
from paths import MOD_DIR  # noqa: E402

OUT = MOD_DIR / "fu_advance_trial"
GIVES = "global_garrison_growth = 0.05"
WEIGHT = "ai_weight = { add = 100 }"
CONDITIONS = {  # name: (potential, weight)
    "race_plain": ("culture ?= { has_culture_group = culture_group:fu_goblin_group }", ""),
    "race_weight": ("culture ?= { has_culture_group = culture_group:fu_orc_group }", WEIGHT),
    "people": ("culture ?= { has_variable = fu_ad_gift }", WEIGHT),
    "past": ("has_variable = fu_ad_past", WEIGHT),
    "life": ("religion ?= { OR = { %s } }", WEIGHT),
    "custom": ("has_religious_aspect = religious_aspect:fu_ad_custom", WEIGHT),
    "deed": ("has_variable = fu_ad_deed", WEIGHT),  # the variable comes in the third month
}


def world():
    w = json.loads((ROOT / "worlds/1/export/world.json").read_text(encoding="utf-8"))
    c = w["countries"]
    faiths = ["faith_05", "faith_09"]
    tags = {"race_plain": [t for t in c if c[t]["race"] == "goblin"], "race_weight": [t for t in c if c[t]["race"] == "orc"]}
    peoples = sorted({f"{x['race']}_{x['people']}" for x in c.values()})[::10]
    tags["people"] = [t for t in c if f"{c[t]['race']}_{c[t]['people']}" in peoples]
    rest = [t for t in c if c[t]["race"] == "human"]
    tags |= {"past": rest[:100], "deed": rest[100:200], "life": [t for t in c if c[t]["faith"] in faiths], "custom": [t for t in c if c[t]["faith"] == "faith_05"]}
    return tags, peoples, faiths


def on_actions(tags, peoples):
    log = lambda name, cond: f'every_country = {{ limit = {{ {cond} }} debug_log = "FU_RW|{name}|[GetDateString]|[THIS.GetCountry.GetTag]" }}'  # noqa: E731
    start = "\n".join([*(f"culture:fu_{x} = {{ set_variable = {{ name = fu_ad_gift value = 1 }} }}" for x in peoples),
                       *(f"c:{t} ?= {{ set_variable = {{ name = fu_ad_past value = 1 }} }}" for t in tags["past"]),
                       *(f"c:{t} ?= {{ add_religious_aspect = religious_aspect:fu_ad_custom }}" for t in tags["custom"]), "set_global_variable = { name = fu_ad_wait value = 0 }"])
    deed = "\n".join(f"c:{t} ?= {{ set_variable = {{ name = fu_ad_deed value = 1 }} }}" for t in tags["deed"])
    watch = "\n".join([*(log(f"can {n}", f"can_research_advance = fu_ad_{n}") for n in CONDITIONS), *(log(f"has {n}", f"has_advance = fu_ad_{n}") for n in CONDITIONS),
                       *(log(f"advances {n}+", f"num_of_advances_researched >= {n}") for n in (0, 40, 55, 60, 62, 64, 66, 68, 70)), log("progress", "research_progress > 0")])
    return f"""on_game_start = {{ on_actions = {{ fu_ad_start }} }}
weather_monthly_pulse = {{ on_actions = {{ fu_ad_month }} }}
fu_ad_start = {{ effect = {{ {start} }} }}
fu_ad_month = {{ effect = {{
	change_global_variable = {{ name = fu_ad_wait add = 1 }}
	{watch}
	if = {{ limit = {{ global_var:fu_ad_wait = 3 }} {deed} }}
	if = {{ limit = {{ global_var:fu_ad_wait >= 2 }} every_country = {{ add_research_progress = 100 }} }}
}} }}
"""


def read():
    tags, *_ = world()
    seen = defaultdict(lambda: defaultdict(set))
    for line in (ROOT / ".run/results/advances/debug.log").read_text(encoding="utf-8", errors="replace").splitlines():
        if "FU_RW|" in line:
            name, date, value = line.split("FU_RW|", 1)[1].split("|", 2)
            seen[name][date].add(value.strip())
    dates = list(dict.fromkeys(d for v in seen.values() for d in v))  # the log is in order
    print("dates", dates)
    for name, by in seen.items():
        mine = set(tags.get(name.split()[-1], []))
        print(f"{name:18}", " ".join(f"{len(by[d])}" + (f"({len(by[d] & mine)} of {len(mine)})" if mine else "") for d in dates))


def main():
    if "--read" in sys.argv:
        return read()
    if OUT.exists():
        if '"fantasia_universalis.fu_advance_trial"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    tags, peoples, faiths = world()
    lines = []
    for name, (potential, weight) in CONDITIONS.items():
        potential = potential % " ".join(f"this = religion:fu_{f}" for f in faiths) if "%s" in potential else potential
        lines.append(f"fu_ad_{name} = {{ age = age_1_traditions requires = written_alphabet potential = {{ {potential} }} {weight} {GIVES} }}")
    files = {".metadata/metadata.json": META.replace("fu_rewards", "fu_advance_trial"), "in_game/common/on_action/fu_advance_trial.txt": on_actions(tags, peoples),
             "in_game/common/advances/fu_advance_trial.txt": "\n".join(lines) + "\n",
             "in_game/common/religious_aspects/fu_advance_trial.txt": "fu_ad_custom = { religion = religion:fu_faith_05 modifier = { global_monthly_food_modifier = 0.05 } }\n"}
    for name, text in files.items():
        path = OUT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if name.startswith(".metadata") else "utf-8-sig")
    print("built", OUT)


if __name__ == "__main__":
    main()
