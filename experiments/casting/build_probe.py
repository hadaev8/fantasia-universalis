"""Build mod/fu_cast: a trial of a spell that is aimed by a click on the map. It works on the plain game.

    python experiments/casting/build_probe.py

One spell, Tea Rain: the chosen place gets a modifier for a year. Two buttons over the map cast it:
  world   any place that can be owned, anywhere
  own     only places of the own country; if "world" fails, this one tells whether aiming works at all
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import fast_ticks  # noqa: E402
from paths import GAME_DIR, MOD_DIR  # noqa: E402

OUT = MOD_DIR / "fu_cast"
SPELLS = {"world": "source = world", "own": "source = actor"}

METADATA = """{
	"name": "fu_cast",
	"id": "fantasia_universalis.fu_cast",
	"version": "0.0.1",
	"supported_game_version": "1.4.*",
	"short_description": "Trial of a spell aimed on the map",
	"tags": ["Overhaul"],
	"relationships": [],
	"game_custom_data": {}
}"""

# In the effect the log line proves that the click arrived, and names the place.
ACTION = """fu_cast_%(key)s = {
	type = owncountry
	show_message = no
	ai_tick = never
	potential = { scope:actor = { is_ai = no } }
	allow = { }
	select_trigger = {
		looking_for_a = location
		%(source)s
		target_flag = target
		name = "fu_cast_choose"
		none_available_msg_key = "fu_cast_nowhere"
		tooltip_msg_key = "fu_cast_at_cursor"
		column = { data = name }
		visible = { is_ownable = yes }
		enabled = {
			custom_tooltip = {
				text = fu_cast_already
				NOT = { has_location_modifier = fu_tea_rain }
			}
		}
		map_color = define:NMapColors|MAP_COLOR_HIGH
	}
	effect = {
		scope:target = {
			add_location_modifier = { modifier = fu_tea_rain years = 1 mode = replace }
			debug_log = "FU_CAST|%(key)s|[THIS.GetLocation.GetNameWithNoTooltip]"
		}
	}
}
"""

MODIFIER = """fu_tea_rain = {
	game_data = { category = location }
	local_population_growth = 0.0025
}
"""

TEXTS = {
    "english": {
        "fu_cast_world": "Tea Rain: anywhere",
        "fu_cast_own": "Tea Rain: own land",
        "fu_cast_choose": "Where shall it rain tea?",
        "fu_cast_nowhere": "There is no place to rain on",
        "fu_cast_at_cursor": "@population! Tea Rain falls here",
        "fu_cast_already": "It is not raining tea here yet",
        "desc": "It rains tea on one place for a year. Without sugar.",
        "modifier": "Tea Rain",
    },
    "russian": {
        "fu_cast_world": "Чайный дождь: где угодно",
        "fu_cast_own": "Чайный дождь: у себя",
        "fu_cast_choose": "Где пойдёт чайный дождь?",
        "fu_cast_nowhere": "Поливать негде",
        "fu_cast_at_cursor": "@population! Здесь пойдёт чайный дождь",
        "fu_cast_already": "Чайный дождь здесь ещё не идёт",
        "desc": "Год над выбранным местом идёт дождь из чая. Без сахара.",
        "modifier": "Чайный дождь",
    },
}


def texts(language):
    t = dict(TEXTS[language])
    desc, modifier = t.pop("desc"), t.pop("modifier")
    t |= {f"fu_cast_{key}_desc": desc for key in SPELLS}
    t |= {"STATIC_MODIFIER_NAME_fu_tea_rain": modifier, "STATIC_MODIFIER_DESC_fu_tea_rain": desc}
    return f"l_{language}:\n" + "".join(f' {k}: "{v}"\n' for k, v in t.items())


def buttons():
    rows = "".join(f"""
			targetted_button_regular = {{
				position = {{ {10 + i * 290} 10 }}
				size = {{ 280 40 }}
				datacontext = "[Player]"
				tooltip_enabled = yes
				visible = "[PdxGuiWidget.IsUberButtonVisible]"
				enabled = "[PdxGuiWidget.IsUberButtonEnabled]"
				scripted_action_tooltip = {{
					click_type = left
					click_mode = single
					action_name = "fu_cast_{key}"
					actor = "[Player]"
				}}
				tooltipwidget = {{ using = generic_action_tooltip }}
				text = "fu_cast_{key}"
			}}""" for i, key in enumerate(SPELLS))
    return f"""
		widget = {{
			name = "fu_cast_buttons"
			position = {{ 700 110 }}
			size = {{ 590 60 }}
			allow_outside = yes{rows}
		}}
"""


def files():
    rel = "in_game/gui/hud_topbar.gui"
    topbar = (GAME_DIR / rel).read_text(encoding="utf-8-sig")
    assert topbar.count(fast_ticks.ANCHOR) == 1, "hud_topbar.gui has changed"
    out = {
        ".metadata/metadata.json": METADATA,
        "in_game/common/generic_actions/fu_cast.txt":
            "\n".join(ACTION % {"key": k, "source": s} for k, s in SPELLS.items()),
        "main_menu/common/static_modifiers/fu_cast.txt": MODIFIER,
        rel: topbar.replace(fast_ticks.ANCHOR, fast_ticks.ANCHOR + buttons()),
    }
    for language in TEXTS:
        out[f"main_menu/localization/{language}/fu_cast_l_{language}.yml"] = texts(language)
    return out


def main():
    if OUT.exists():
        if '"fantasia_universalis.fu_cast"' not in (OUT / ".metadata/metadata.json").read_text(encoding="utf-8"):
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    for rel, text in files().items():
        path = OUT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8" if rel.endswith(".json") else "utf-8-sig", newline="\n")
    print("built", OUT)


if __name__ == "__main__":
    main()
