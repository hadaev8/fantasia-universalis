"""The mighty miracles in the game (SPEC 5.3, PLAN 6.5c): script and texts from data/mighty.yaml and data/mighty_script.txt.

files(data, world) returns {path in the mod: text}. The race, the prices and the longer effects are by hand in mod_src/play (fu_mighty.txt).
    fu_size_<sphere>                 the number of the age
    fu_mighty_pick_<sphere>          the choice of the computer; fu_mighty_can_<sphere>, fu_mighty_do_<sphere>
    fu_mighty.2                      the winner chooses one aspect of its patron
    fu_g_<sphere>                    an action: the player chooses the target
"""
import re

import castbook
import content
import godplay
import religion
from blocks import block, chain, join, loc_file, static_modifiers
from paths import GAME_DIR, ROOT

SCRIPT = ROOT / "data/mighty_script.txt"
FREE = ("later", "blind", "beaten")               # twists that cost nothing more
MOST_FALLEN = 300                                 # fallen countries that can return, the largest ones


def read():
    return castbook.read(SCRIPT, "mighty_")


def steps(text, sizes):
    """STEPS { line with #S } becomes an if for each age; @S is the number of the running age."""
    while (at := text.find("STEPS")) >= 0:
        start = text.index("{", at)
        depth, i = 0, start
        while True:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
            if not depth:
                break
        body = text[start + 1:i - 1]
        text = text[:at] + "\n".join(chain([block("if", f"limit = {{ global_var:fu_age = {n} }}", body.replace("#S", str(s)))
                                            for n, s in enumerate(sizes, 1)])) + text[i:]
    return text


def ready():
    """{sphere: entry} with the sizes written in."""
    out = {}
    for s, e in read().items():
        sizes = e["sizes"].split()
        fix = lambda v: steps(v, sizes).replace("@S", f"fu_size_{s}") if isinstance(v, str) else v  # noqa: B023, E731
        out[s] = {k: ({x: fix(y) for x, y in v.items()} if k == "second" else fix(v)) for k, v in e.items()} | {"sizes": sizes}
    return out


def problems():
    script, data, out = read(), content.load("mighty"), []
    out += [f"mighty {s}: no script" for s in data["spheres"] if s not in script]
    for s, e in script.items():
        out += [f"mighty {s}: {k} is missing" for k in ("sizes", "kind", "do", "look", "goes") if k not in e]
        if len(e.get("sizes", "").split()) != len(data["ages"]):
            out.append(f"mighty {s}: needs a size for each age")
        text = " ".join(str(v) for v in e.values())
        if text.count("{") != text.count("}"):
            out.append(f"mighty {s}: brackets do not match")
    return out


def farmed():
    """The raw goods that grow on fields."""
    out = []
    for f in sorted((GAME_DIR / "in_game/common/goods").glob("*.txt")):
        for m in re.finditer(r"^(\w+) = \{(.*?)^\}", re.sub(r"#.*", "", f.read_text(encoding="utf-8-sig")), re.M | re.S):
            if re.search(r"\bmethod = farming\b", m[2]):
                out.append(m[1])
    return out


def fallen(data):
    """[(old capital, people, faith)] of countries that fell and whose people still lives, the largest first, one for each place."""
    import peoples
    land, out = data["locations"], {}
    alive = {(p[2], p[5]) for v in land.values() for p in v["pops"]}
    faiths = {p[3] for v in land.values() for p in v["pops"]}
    capitals = {c["capital"] for c in data["countries"].values()}
    lives = sorted((v for v in data["lives"].values() if "ended" in v and v.get("last_people")), key=lambda v: (-v["most"], v["tag"], v["ended"]))
    for v in lives:
        race, n = v["last_people"].rsplit("_", 1)
        place = v["last_capital"]
        if v["how"] in ("military", "civil_war") and (race, int(n)) in alive and place in land and "owner" in land[place] \
                and place not in capitals and v["faith"] in faiths:
            out.setdefault(place, (place, peoples.key(race, int(n)), f"fu_{v['faith']}"))
    return list(out.values())[:MOST_FALLEN]


def first_day(data):
    out = ["set_global_variable = { name = fu_age value = 0 }"]
    for place, people, faith in fallen(data):
        out.append(f"location:{place} = {{ set_variable = {{ name = fu_fallen value = culture:{people} }} set_variable = {{ name = fu_fallen_faith value = religion:{faith} }} }} "
                   f"add_to_global_variable_list = {{ name = fu_fallen_places target = location:{place} }}")
    return out


def names():
    """{key: {en, ru}}: what the player reads about spheres and twists."""
    d, out = content.load("mighty"), {}
    ru = d.get("texts_ru", {})
    for s, m in d["spheres"].items():
        out[f"fu_m_mighty_{s}"] = m["name"]
        sizes = d["spheres"][s]["sizes"]
        for n, size in enumerate(sizes, 1):
            out[f"fu_mighty_does_{s}_{n}"] = {"en": m["does"].replace("{size}", str(size)), "ru": ru["does"][s].replace("{size}", str(ru["sizes"].get(s, sizes)[n - 1]))}
        out[f"fu_mighty_does_{s}"] = {lang: f"[ROOT.GetCountry.Custom('GetFuMighty_{s}')]" for lang in ("en", "ru")}
        out[f"fu_g_{s}"] = m["name"]
        out[f"fu_g_{s}_desc"] = {lang: f"[ROOT.GetCountry.Custom('GetFuMighty_{s}')]" for lang in ("en", "ru")}
        out[f"fu_mighty_needs_{s}"] = {"en": m["needs"], "ru": ru["needs"][s]}
    for t, m in d["twists"].items():
        out[f"fu_twist_{t}"] = {"en": f"{m['name']['en']}: {m['does']}", "ru": f"{m['name']['ru']}: {ru['twists'][t]}"}
    return out


def files(data, world):
    d, script, known = content.load("mighty"), ready(), religion.aspects()
    head = "# Written by tools/mightybook.py from data/mighty.yaml and data/mighty_script.txt."
    values, triggers, effects, actions, modifiers = [head], [head], [head], [head], {}
    triggers += ["# this = location: fields, not mines, woods or waters", block("fu_field", block("OR", *(f"raw_material = goods:{g}" for g in farmed())))]
    for n, (s, e) in enumerate(script.items(), 1):
        values.append(block(f"fu_size_{s}", f"value = {e['sizes'][0]}", *chain([block(
            "if", f"limit = {{ global_var:fu_age = {a} }}", f"add = {round(float(x) - float(e['sizes'][0]), 4)}") for a, x in enumerate(e["sizes"], 1) if a > 1])))
        triggers.append(block(f"fu_mighty_can_{s}", *castbook.can(e)))
        effects.append(block(f"fu_mighty_pick_{s}", *castbook.pick(s, e, extra=e.get("ai", ""))))
        effects.append(block(f"fu_mighty_pick_any_{s}", *castbook.pick(s, e)))
        text, look = castbook.work(f"mighty_{s}", {k: v for k, v in e.items() if k not in ("price",)}, 900 + n)
        effects.append(text)
        e["_look"] = look
        for mod, lines in e.get("mod", {}).items():
            modifiers[f"fu_m_mighty_{s}_{mod}"] = (lines["category"], d["spheres"][s]["name"], {"en": "A mighty miracle.", "ru": "Могучее чудо."},
                                                   {x: v for x, v in lines.items() if x != "category"})
        # The player: no reach, and with the twist "blind" only the three cards
        pick = {**e, "ok": " ".join(x for x in (e.get("ok", ""), "trigger_if = { limit = { scope:actor = { var:fu_mighty_twist = flag:blind } } "
                                                "scope:actor = { is_target_in_variable_list = { name = fu_cards target = prev } } }") if x)}
        chosen = [castbook.select(pick, "target", s)] if e["kind"] != "none" else []
        if "second" in e:
            chosen.append(castbook.select(e["second"], "target_2", s))
        actions.append(block(
            f"fu_g_{s}", "type = religious", "icon = favor_god", "show_message = no", "sound = UI_action_religion_generic",
            f"potential = {{ scope:actor = {{ is_ai = no has_variable = fu_mighty_won has_variable = fu_mighty_sphere var:fu_mighty_sphere ?= flag:{s} }} }}",
            "allow = { always = yes }",
            'select_trigger = { looking_for_a = religion source = actor target_flag = recipient name = "choose_religion" column = { data = name } }',
            *chosen, "ai_tick = never",
            block("effect", block("scope:actor", f"custom_tooltip = fu_mighty_does_{s}", "hidden_effect = { fu_mighty_begin = yes }"))))
    of = lambda what: chain([block("if", f"limit = {{ var:fu_mighty_sphere = flag:{s} }}", what.format(s) + " = yes") for s in script])  # noqa: E731
    triggers.append("# this = country, its choice in var:fu_mighty_sphere")
    triggers.append(block("fu_mighty_can", block("OR", *(f"AND = {{ var:fu_mighty_sphere = flag:{s} fu_mighty_can_{s} = yes }}" for s in script))))
    effects += ["# this = country, its choice in var:fu_mighty_sphere", block("fu_mighty_work", *of("fu_work_mighty_{}")),
                block("fu_mighty_pick", *of("fu_mighty_pick_{}")), block("fu_mighty_pick_any", *of("fu_mighty_pick_any_{}")),
                block("fu_mighty_deal", "# three cards by chance (blind)", "if = { limit = { has_variable_list = fu_cards } clear_variable_list = fu_cards }",
                      *chain([block("if", f"limit = {{ var:fu_mighty_sphere = flag:{s} }}", "clear_local_variable_list = fu_candidates",
                                    castbook.candidates(e["list"], "fu_candidates"),
                                    block("while", "count = 3", block(
                                        "random_in_local_list", "variable = fu_candidates",
                                        f"limit = {{ {e.get('ok', '')} NOT = {{ scope:actor = {{ is_target_in_variable_list = {{ name = fu_cards target = prev }} }} }} }}",
                                        "save_scope_as = fu_card", "scope:actor = { add_to_variable_list = { name = fu_cards target = scope:fu_card } }")))
                              for s, e in script.items() if e["kind"] != "none"]))]
    # What the winner may choose: an aspect of its patron, that is a sphere and a twist
    gods, options, tries = {}, [], []
    for g in world["gods"]:
        for a in g["aspects"]:
            gods.setdefault(a, []).append(godplay.key(g["id"]))
    for a, twist in d["aspects"].items():
        s = known[a]["sphere"]
        if a not in gods:
            continue
        mine = block("OR", *(f"var:fu_patron = {g}" for g in gods[a]))
        asks = [f"fu_mighty_asks_{s} = yes"] + (["fu_has_lost_a_war = yes"] if twist == "beaten" else [])
        choose = [f"set_variable = {{ name = fu_mighty_sphere value = flag:{s} }}", f"set_variable = {{ name = fu_mighty_twist value = flag:{twist} }}"]
        options.append(block("option", f"name = fu_mighty_by_{a}", block("trigger", mine, *asks), f"custom_tooltip = fu_mighty_does_{s}",
                             f"custom_tooltip = fu_twist_{twist}", block("hidden_effect", *choose, *(["fu_mighty_deal = yes"] if twist == "blind" else []))))
        tries.append(block("10", block("trigger", mine, *asks), *choose))
    triggers += [block(f"fu_mighty_asks_{s}", e.get("asks") or "always = yes") for s, e in script.items()]
    effects.append("# The computer: up to 8 tries, first with its own taste, then with any target. this = scope:actor")
    effects.append(block("fu_mighty_computer", "set_local_variable = { name = fu_try value = 0 }", block(
        "while", "count = 8", "limit = { has_variable = fu_mighty_won }", "change_local_variable = { name = fu_try add = 1 }", block("random_list", *tries),
        block("if", "limit = { has_variable = fu_mighty_sphere }",
              "if = { limit = { local_var:fu_try <= 6 } fu_mighty_pick = yes } else = { fu_mighty_pick_any = yes }",
              "if = { limit = { fu_mighty_can = yes } fu_mighty_begin = yes }"))))
    event = block("fu_mighty.2", "type = country_event", "title = fu_mighty_2_title", "desc = fu_mighty_2_desc", "outcome = positive",
                  "illustration_tags = { 10 = exterior }", "immediate = { save_scope_as = actor }", *options,
                  "option = { name = fu_mighty_2_wait custom_tooltip = fu_mighty_2_wait_effect }")
    words = names()
    for a in d["aspects"]:
        s = known[a]["sphere"]
        words[f"fu_mighty_by_{a}"] = {lang: f"{known[a]['name'][lang]}: {d['spheres'][s]['name'][lang]}" for lang in ("en", "ru")}
    static, said = static_modifiers(modifiers)
    custom = join(block(f"GetFuMighty_{s}", "type = country", *(block("text", f"localization_key = fu_mighty_does_{s}_{n}", f"trigger = {{ global_var:fu_age = {n} }}")
                                                                  for n in (2, 3, 4, 5)), block("text", f"localization_key = fu_mighty_does_{s}_1", "fallback = yes")) for s in script)
    c = "in_game/common"
    return {f"{c}/script_values/fu_mighty_sizes.txt": join(values), f"{c}/scripted_triggers/fu_mighty_spheres.txt": join(triggers),
            f"{c}/scripted_effects/fu_mighty_spheres.txt": join(effects), f"{c}/generic_actions/fu_mighty.txt": join(actions),
            "in_game/events/fu_mighty_choice.txt": join(["namespace = fu_mighty", event]),
            "in_game/events/fu_mighty_look.txt": join(["namespace = fu_look", *(e["_look"] for e in script.values() if e["_look"])]),
            f"{c}/customizable_localization/fu_mighty.txt": custom, "main_menu/common/static_modifiers/fu_mighty.txt": static,
            **loc_file("fu_mighty", {**words, **said})}

