"""The nine movements of the necromancers, their shield and their window (SPEC 7.3; PLAN 6.8).

data/movements.yaml holds names, bonuses and rates; what does not depend on the movement is in mod_src/play/.../fu_movements.txt.
A republic has a variable fu_mv_<movement> from 0 to 100 for each; fu_shield is 100 less a third of what all of them have above 300.
A person belongs to a movement by a trait, fu_of_<movement>, so the window of the person shows it.
"""
import content
import simscript
from blocks import block, join, loc_file, static_modifiers
from paths import ROOT

C = "in_game/common"


def table():
    return content.load("movements")


def problems():
    data, known, out = table(), (ROOT / ".run/docs/modifiers.log"), []
    tags = known.read_text(encoding="utf-8", errors="replace") if known.exists() else None
    if len(data["movements"]) != 9:
        out.append("there must be nine movements")
    for m, e in data["movements"].items():
        out += [f"{m}: {k} is not in both languages" for k in ("name", "motto", "why") if set(e.get(k) or {}) != {"en", "ru"}]
        out += [f"{m}: no bonus"] if not e["modifiers"] and "note" not in e else []
        out += [f"{m}: the game has no {k}" for k in e["modifiers"] if tags and f"Tag: {k}," not in tags]
    return out


def script():
    data = table()
    r, names = data["rates"], list(data["movements"])
    change = lambda m, n: f"fu_move = {{ movement = {m} amount = {n} }}"  # noqa: E731
    return join([
        "# Written by tools/movebook.py from data/movements.yaml. this = a republic of necromancers, unless it says otherwise.",
        block("fu_movements_begin", *(f"set_variable = {{ name = fu_mv_{m} value = {{ 15 45 }} }}" for m in names), "fu_movements_weigh = yes"),
        block("fu_movements_year",
              *(f"set_variable = {{ name = fu_mv_{m} value = {{ value = var:fu_mv_{m} multiply = {1 - r['fades']} }} }}" for m in names),
              *(block("if", f"limit = {{ {e['deed']} }}", change(m, r["deed"])) for m, e in data["movements"].items()),
              *(block("if", f"limit = {{ ruler ?= {{ has_trait = fu_of_{m} }} }}", change(m, r["ruler"])) for m in names),
              block("every_cabinet", "limit = { exists = cabinet_member }", "cabinet_member = { save_scope_as = fu_member }", block(
                  "root", *(block("if", f"limit = {{ scope:fu_member = {{ has_trait = fu_of_{m} }} }}", change(m, r["minister"])) for m in names)))),
        "# this = a person of the republic: the movement it joins, the strong ones more often",
        block("fu_join_a_movement", block("random_list", *(block("10", f"modifier = {{ add = {{ value = root.var:fu_mv_{m} multiply = 0.5 }} always = yes }}", f"add_trait = trait:fu_of_{m}") for m in names))),
        block("fu_leave_movement", *(f"if = {{ limit = {{ has_trait = fu_of_{m} }} remove_trait = trait:fu_of_{m} }}" for m in names)),
        block("fu_movement_of_winner", *(block("if", f"limit = {{ ruler ?= {{ has_trait = fu_of_{m} }} }}", change(m, r["won"]),
                                               f"set_variable = {{ name = fu_strongest value = flag:{m} }}", "fu_log_movement = { what = won }") for m in names)),
        "# the sum, the shield and the bonuses",
        block("fu_movements_weigh",
              block("set_variable", "name = fu_movements_sum", block("value", "value = 0", *(f"add = var:fu_mv_{m}" for m in names))),
              f"set_variable = {{ name = fu_shield value = {{ value = var:fu_movements_sum subtract = {r['limit']} divide = {r['over']} min = 0 multiply = -1 add = 100 min = 0 max = 100 }} }}",
              "set_purity = var:fu_shield",
              *(f"add_country_modifier = {{ modifier = fu_mv_{m} years = -1 mode = replace size = {{ value = var:fu_mv_{m} divide = 100 }} }}" for m, e in data["movements"].items() if e["modifiers"])),
        "# the strongest of all, in fu_strongest",
        block("fu_find_strongest", "set_local_variable = { name = fu_best value = -1 }", *(block(
            "if", f"limit = {{ var:fu_mv_{m} > local_var:fu_best }}", f"set_local_variable = {{ name = fu_best value = var:fu_mv_{m} }}", f"set_variable = {{ name = fu_strongest value = flag:{m} }}") for m in names)),
        block("fu_join_strongest", *(f"if = {{ limit = {{ root.var:fu_strongest = flag:{m} }} add_trait = trait:fu_of_{m} }}" for m in names)),
        block("fu_strongest_grows", *(block("if", f"limit = {{ var:fu_strongest = flag:{m} }}", change(m, 15)) for m in names)),
        block("fu_purge_strongest", *(f"if = {{ limit = {{ var:fu_strongest = flag:{m} }} fu_purge = {{ movement = {m} }} }}" for m in names)),
        block("fu_campaign_of_ruler", *(f"if = {{ limit = {{ ruler ?= {{ has_trait = fu_of_{m} }} }} fu_campaign = {{ movement = {m} }} }}" for m in names)),
    ])


def triggers():
    return join(["# Written by tools/movebook.py.", block("fu_in_a_movement", block("OR", *(f"has_trait = fu_of_{m}" for m in table()["movements"])))])


def buttons():
    """Two scripted GUIs for each movement: a campaign and a purge."""
    return join(["# Written by tools/movebook.py: the buttons of the window of the movements (gui/panels/situation/fu_movements.gui)", *(
        block(f"fu_{rite}_{m}", "scope = country", "is_shown = { fu_necromancer_republic = yes }", f"is_valid = {{ fu_can_{rite} = {{ movement = {m} }} }}",
              f"effect = {{ fu_{rite} = {{ movement = {m} }} }}") for m in table()["movements"] for rite in ("campaign", "purge"))])


def window():
    """A row for each movement: name, motto, value, bar and the two buttons."""
    def row(m):
        value = f"GetPlayer.MakeScope.GetVariable('fu_mv_{m}').GetValue"

        def button(rite):
            gui, root = f"GetScriptedGui('fu_{rite}_{m}')", "GuiScope.SetRoot(GetPlayer.MakeScope).End"
            return f"""
				button_regular = {{
					size = {{ 110 28 }}
					onclick = "[{gui}.Execute({root})]"
					enabled = "[{gui}.IsValid({root})]"
					tooltip = "fu_{rite}_tt"
					text_single = {{ parentanchor = center text = "fu_{rite}" }}
				}}"""
        return f"""
		vbox = {{
			layoutpolicy_horizontal = expanding
			spacing = 2
			tooltip = "fu_mv_{m}_tt"
			hbox = {{
				layoutpolicy_horizontal = expanding
				text_single = {{ text = "fu_mv_{m}" }}
				expand = {{}}
				text_single = {{ text = "[{value}|0]" }}
			}}
			progressbar = {{
				using = progressbar_bar_small
				layoutpolicy_horizontal = expanding
				minimumsize = {{ 440 10 }}
				maximumsize = {{ -1 10 }}
				min = 0
				max = 100
				value = "[FixedPointToFloat({value})]"
			}}
			hbox = {{
				layoutpolicy_horizontal = expanding
				spacing = 6
				expand = {{}}{button('campaign')}{button('purge')}
			}}
		}}"""
    text = lambda key: f"""
		text_multi = {{
			layoutpolicy_horizontal = expanding
			max_width = 460
			autoresize = yes
			text = "{key}"
		}}"""  # noqa: E731
    return ("# Written by tools/movebook.py.\nsituation_panel = {\n\tblockoverride \"situation_subheader_content\" {}\n\tblockoverride \"situation_panel_main_content\" {\n"
            "\tvbox = {\n\t\tlayoutpolicy_horizontal = expanding\n\t\tmargin = { 15 10 }\n\t\tspacing = 10"
            + text("fu_movements_shield") + "".join(map(row, table()["movements"])) + "\n\t}\n\t}\n}\n")


def files():
    data, texts = table(), {}
    r, traits, harvest = data["rates"], [], data["harvest"]
    values = {"fu_mv_campaign": r["campaign"], "fu_mv_purge": r["purge"], "fu_mv_months": r["months_campaign"], "fu_mv_stability": -r["stability_purge"], "fu_mv_pause": r["pause"],
              "fu_mv_changes_mind": r["changes_mind"], "fu_mv_barn": harvest["barn"], "fu_shield_holds": f"{{ value = scope:fu_victim.var:fu_shield add = {simscript.ROUNDING} }}", "fu_mv_second_petition": f"{{ value = var:fu_mv_radicals add = {simscript.ROUNDING} }}",
              "fu_mv_harvest_chance": f"{{ value = 100 subtract = var:fu_shield multiply = {harvest['by_shield']} add = {harvest['chance']} add = {simscript.ROUNDING} }}"}
    mods, more = static_modifiers({f"fu_mv_{m}": ("country", e["name"], e["motto"], e["modifiers"]) for m, e in data["movements"].items() if e["modifiers"]}
                                | {k: ("country", v["name"], v["desc"], v["modifiers"]) for k, v in harvest.items() if k.startswith("fu_")})
    for m, e in data["movements"].items():
        traits.append(block(f"fu_of_{m}", "category = general", "chance = { base = 0 }", "modifier = { }"))
        n = {lang: e["name"][lang] for lang in ("en", "ru")}
        texts |= {f"fu_mv_{m}": n, f"fu_mv_{m}_tt": {
            "en": f"{e['motto']['en']}\\nGrows when: {e['why']['en'][0].lower() + e['why']['en'][1:]}, and when its people rule or serve as ministers",
            "ru": f"{e['motto']['ru']}\\nРастёт, когда: {e['why']['ru'][0].lower() + e['why']['ru'][1:]}, а ещё когда у власти свои люди"},
            f"fu_of_{m}": {"en": f"Movement: {n['en']}", "ru": f"Течение: {n['ru']}"}, f"fu_of_{m}_desc": e["motto"],
            f"desc_fu_of_{m}": e["motto"], f"fu_of_{m}_die_desc": {"en": "Voted to the very end, and asked for it to be written down.", "ru": "До последнего голосовал и просил занести это в протокол."}}
    return {f"{C}/scripted_effects/fu_movements_world.txt": script(), f"{C}/scripted_triggers/fu_movements_world.txt": triggers(),
            f"{C}/script_values/fu_movements_world.txt": "\n".join(f"{k} = {v}" for k, v in values.items()) + "\n",
            f"{C}/scripted_guis/fu_movements.txt": buttons(), f"{C}/traits/fu_movements.txt": join(traits), "in_game/gui/panels/situation/fu_movements.gui": window(),
            "main_menu/common/static_modifiers/fu_movements.txt": mods, **loc_file("fu_movements", texts | more)}
