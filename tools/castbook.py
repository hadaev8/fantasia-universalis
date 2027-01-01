"""The miracles in the game: script and texts from data/miracles.yaml, data/miracle_script.txt and data/miracle_texts.yaml (SPEC 5.3; PLAN 6.3 to 6.5a).

files(world) returns {path in the mod: text}. For each block of miracle_script.txt it writes
    an action of the player               fu_m_<key>              generic_actions/fu_miracles.txt
    the choice of a target               fu_pick_<key>           scripted_effects/fu_miracles.txt
    whether it can happen                fu_can_<key>            scripted_triggers/fu_miracles.txt
    the miracle                          fu_work_<key>
    the answer to a request              fu_answer_<key>         takes the power, or gives the favour back
    what the player reads                messages fu_news_<good, gift, bad>
The rules that are the same for all are by hand in mod_src/play (fu_requests.txt).
"""
import re
from functools import cache

import yaml

import content
import temperbook
from blocks import block, chain, join, loc_file, static_modifiers
from paths import ROOT

SCRIPT = ROOT / "data/miracle_script.txt"
TEXTS = ROOT / "data/miracle_texts.yaml"
FIELDS = {"kind", "list", "ok", "asks", "ai", "ai_asks", "best", "second", "do", "price", "mod", "bias", "look", "goes", "later"}
GOES = {"up", "down", "change", "same"}
SHORT = {"@A": "scope:actor", "@T": "scope:target", "@U": "scope:target_2"}
COMMON = ("put_in_a_word", "mark_the_spot")

# Where candidates come from: script with ADD where one is found (this = candidate), ONCE where the same one may come twice.
OWN = "@A = { every_owned_location = { %s } }"
BORDER = ("@A = { every_political_border_location = { every_neighbor_location = { limit = { has_owner = yes NOT = { owner = @A } } %s } }\n"
          "every_owned_foreign_building_location = { limit = { fu_covers = yes NOT = { owner ?= @A } } %s }\n"
          # a monastery reaches over its whole area
          "every_owned_foreign_building_location = { limit = { fu_covers_area = yes } area = { every_location_in_area = { limit = { has_owner = yes NOT = { owner = @A } } %s } } }\n"
          "every_owned_location = { limit = { fu_covers_area = yes } area = { every_location_in_area = { limit = { has_owner = yes NOT = { owner = @A } } %s } } } }")
LISTS = {
    "own_places": OWN % "ADD",
    "own_towns": OWN % "limit = { NOT = { location_rank = location_rank:rural_settlement } } ADD",
    "own_provinces": "@A = { every_province = { ADD } }",
    "own_areas": "@A = { every_area_with_owned_province = { ADD } }",
    "own_regions": "@A = { every_area_with_owned_province = { region = { ONCE } } }",
    "border_places": BORDER % (("ONCE",) * 4),
    "foreign_places": BORDER % (("province_definition = { every_location_in_province_definition = { limit = { has_owner = yes NOT = { owner = @A } } ONCE } }",) * 4),
    "foreign_provinces": BORDER % (("province_definition = { every_province_in_province_definition = { limit = { NOT = { owner ?= @A } } ONCE } }",) * 4),
    "foreign_areas": BORDER % (("area = { ONCE }",) * 4),
    "places_in_reach": "@A = { every_owned_location = { ADD } every_subject = { every_owned_location = { ADD } } }\n"
                       + BORDER % (("province_definition = { every_location_in_province_definition = { limit = { has_owner = yes NOT = { owner = @A } } ONCE } }",) * 4),
    "towns_in_reach": "@A = { every_owned_location = { limit = { fu_town = yes } ADD } every_subject = { every_owned_location = { limit = { fu_town = yes } ADD } } }\n"
                      + BORDER % (("province_definition = { every_location_in_province_definition = { limit = { has_owner = yes fu_town = yes NOT = { owner = @A } } ONCE } }",) * 4),
    "areas_in_reach": "@A = { every_area_with_owned_province = { ONCE } }\n" + BORDER % (("area = { ONCE }",) * 4),
    "besieged_by_us": "@A = { every_country_at_war_with = { every_owned_location = { limit = { has_siege = yes siege = { any_besieging_unit = { owner = @A } } } ADD } } }",
    "enemy_armies": "@A = { every_country_at_war_with = { every_army = { limit = { exists = unit_location unit_location = { fu_in_reach = yes } } ADD } } }",
    "armies_in_reach": "@A = { every_neighbor_country = { every_army = { limit = { exists = unit_location unit_location = { fu_in_reach = yes } } ADD } }\n"
                       "every_country_at_war_with = { limit = { NOT = { is_neighbor_of = @A } } every_army = { limit = { exists = unit_location unit_location = { fu_in_reach = yes } } ADD } } }",
    "own_armies": "@A = { every_army = { ADD } }",
    "known_countries": "@A = { every_known_country = { limit = { is_real_country = yes num_locations > 0 NOT = { this = @A } } ADD } }",
    "neighbours": "@A = { every_neighbor_country = { limit = { num_locations > 0 } ADD } }",
    "allies": "@A = { every_known_country = { limit = { is_allied_with = { target = @A } } ADD } }",
    "subjects": "@A = { every_subject = { ADD } }",
    "enemies": "@A = { every_country_at_war_with = { ADD } }",
    "own_court": "@A = { every_character = { limit = { is_alive = yes } ADD } }",
    "own_house": "@A = { every_character = { limit = { is_alive = yes OR = { is_ruler = yes AND = { exists = @A.ruler.dynasty dynasty ?= @A.ruler.dynasty } } } ADD } }",
    "own_estates": "@A = { every_estate = { ADD } }",
    "own_rebels": "@A = { every_rebel = { ADD } }",
    "fu_hostile_gods": "every_in_global_list = { variable = fu_gods limit = { fu_hates_the_patron = yes } ADD }",
    "fu_friendly_gods": "every_in_global_list = { variable = fu_gods limit = { fu_likes_the_patron = yes } ADD }",
}
# What of a country a god may harm by itself, by the kind of the target (SPEC 5.6). The victim is in scope:fu_victim.
HARM = {
    "location": "scope:fu_victim = { every_owned_location = { ADD } }", "province": "scope:fu_victim = { every_province = { ADD } }",
    "unit": "scope:fu_victim = { every_army = { limit = { exists = unit_location } ADD } }", "country": "scope:fu_victim = { ADD }",
    "area": "scope:fu_victim = { every_area_with_owned_province = { ADD } }", "rebels": "scope:fu_victim = { every_rebel = { ADD } }",
    "estate_privilege": "scope:fu_victim = { every_estate_privilege = { ADD } }",
}


DEAF = {"location": "scope:{} = {{ fu_deaf = no }}",
        "unit": "NOT = {{ scope:{}.unit_location ?= {{ fu_deaf = yes }} }}"}


# --- reading -------------------------------------------------------------------------------------

def blocks(text):
    """[(key, raw text or word)] of the assignments on the top level of a piece of script."""
    out, i, n = [], 0, len(text)
    word = re.compile(r"\s*([\w.:@]+)\s*=\s*")
    while m := word.match(text, i):
        i = m.end()
        if i < n and text[i] == "{":
            depth, start = 0, i
            while True:
                depth += {"{": 1, "}": -1}.get(text[i], 0)
                i += 1
                if not depth:
                    break
            out.append((m[1], text[start + 1:i - 1].strip()))
        else:
            v = re.compile(r"\"[^\"]*\"|\S+").match(text, i)
            i = v.end()
            out.append((m[1], v[0]))
    if text[i:].strip():
        raise ValueError(f"cannot read: {text[i:i + 80].strip()!r}")
    return out


def base(name):
    return name.split(".")[0]


def key(name):
    return name.replace(".", "__")


def tidy(text, name, own=()):
    """@A.. to scopes, "chain.function(argument)" as one quoted string, and the modifiers of the miracle to their names."""
    text = re.sub(r"(@[ATU](?:\.[\w:]+)*)\.\"", r'"\1.', text)
    text = re.sub(r"@[ATU]", lambda m: SHORT[m[0]], text)
    if own:
        text = re.sub(rf"\b(\w*modifier) = ({'|'.join(own)})\b", lambda m: f"{m[1]} = fu_m_{base(name)}_{m[2]}", text)
    return "\n".join(line.strip() for line in text.split("\n") if line.strip())


@cache
def read(file=SCRIPT, prefix=""):
    """{name: {field: script}} of miracle_script.txt; the names of modifiers begin with fu_m_<prefix><miracle>."""
    text = re.sub(r"#(?!S).*", "", file.read_text(encoding="utf-8"))
    out = {}
    for name, body in blocks(text):
        if name in out:
            raise ValueError(f"{name} stands twice")
        entry = dict(blocks(body))
        own = [k for part in ("mod", "bias") for k, _ in blocks(entry.get(part, ""))]
        for part in ("mod", "bias"):
            if part in entry:
                entry[part] = {k: dict(blocks(v)) for k, v in blocks(entry[part])}
        for part, v in entry.items():
            if part in ("list", "ok", "asks", "ai", "ai_asks", "best", "do", "price", "look"):
                entry[part] = tidy(v, prefix + name, own)
        if "second" in entry:
            entry["second"] = {k: tidy(v, prefix + name, own) for k, v in blocks(entry["second"])}
        out[name] = entry
    return out


@cache
def table():
    data = content.load("miracles")
    return {**data["common"], **data["miracles"]}


@cache
def texts():
    """{miracle: {text, does, needs, price: {en, ru}, ways: {way: {en, ru}}}}: English from miracles.yaml, Russian from miracle_texts.yaml."""
    given, out = yaml.safe_load(TEXTS.read_text(encoding="utf-8")), {}
    for m, row in table().items():
        t = given.get(m, {})
        out[m] = {part: {"en": t.get("en", {}).get(part) or row[part], "ru": t.get(part)} for part in ("text", "does", "needs", "price") if row.get(part)}
        out[m]["ways"] = t.get("ways", {})
    return out


def problems():
    """What is wrong with the script of the miracles, as a list of sentences."""
    out, script, data, said = [], read(), table(), texts()
    out += [f"{m}: no script" for m in data if m not in script] + [f"{m}: no such miracle" for m in script if base(m) not in data]
    for name, e in script.items():
        if "building" in (e.get("kind"), e.get("second", {}).get("kind")):      # a building in a variable or a list crashed the game (30.12.2026)
            out.append(f"{name}: a building cannot be a target")
        out += [f"{name}: unknown field {k}" for k in e.keys() - FIELDS if k[0] != "_"]
        out += [f"{name}: no {k}" for k in ("kind", "do", "look", "goes") if k not in e]
        if e.get("goes") not in GOES:
            out.append(f"{name}: goes {e.get('goes')}")
        if (e.get("kind") != "none") != ("list" in e):
            out.append(f"{name}: a target needs a list, and only a target")
        for part in (e, e.get("second", {})):
            if "list" in part and "ADD" not in part["list"] and "ONCE" not in part["list"] and part["list"] not in LISTS:
                out.append(f"{name}: unknown list {part['list']}")
        if ("price" in e) != ("price" in data.get(base(name), {})) and base(name) == name:
            out.append(f"{name}: the price stands only in one of the two files")
        everything = " ".join(str(v) for v in e.values())
        if everything.count("{") != everything.count("}"):
            out.append(f"{name}: brackets do not match")
        if "scope:target_2" in everything and "second" not in e:
            out.append(f"{name}: uses a second target that nobody chooses")
        for lang in ("en", "ru"):
            t = said.get(base(name), {})
            out += [f"{name}: no {part} in {lang}" for part in ("text", "does", *(["price"] if "price" in e else []), *(["needs"] if e.get("asks") or e.get("ok") else []))
                    if not t.get(part, {}).get(lang)]
            if "." in name and not t.get("ways", {}).get(name.split(".")[1], {}).get(lang):
                out.append(f"{name}: no name for this way in {lang}")
    return out


# --- writing -------------------------------------------------------------------------------------

def candidates(text, variable=None):
    """A list of LISTS or script of its own, for a window (variable None) or for a choice by script."""
    text = tidy(LISTS.get(text, text), "")
    if variable is None:
        add, inside = "add_to_list = source", "is_in_list = source"
    else:
        add = f"add_to_local_variable_list = {{ name = {variable} target = this }}"
        inside = f"is_target_in_local_variable_list = {{ name = {variable} target = this }}"
    return text.replace("ONCE", f"if = {{ limit = {{ NOT = {{ {inside} }} }} {add} }}").replace("ADD", add)


def choose(part, variable, save, extra=""):
    """The best candidate of a list, saved as a scope."""
    limit = " ".join(x for x in (part.get("ok", ""), extra) if x)
    lines = [f"limit = {{ {limit} }}"] if limit else []
    order = [f"order_by = {{ {part['best']} }}"] if part.get("best") else []
    kind = "ordered" if order else "random"
    return [f"clear_local_variable_list = {variable}", f"clear_saved_scope = {save}", candidates(part["list"], variable),
            block(f"{kind}_in_local_list", f"variable = {variable}", *lines, *order, f"save_scope_as = {save}")]


def pick(name, e, lists=None, extra=""):
    if e["kind"] == "none":
        return ["clear_saved_scope = target", "clear_saved_scope = target_2"]
    first = {**e, **({"list": lists} if lists else {})}
    out = choose(first, "fu_candidates", "target", extra)
    if "second" in e:
        out.append(block("if", "limit = { exists = scope:target }", *choose(e["second"], "fu_candidates_2", "target_2")))
    else:
        out.append("clear_saved_scope = target_2")
    return out


def can(e, asked=True):
    """Trigger, this = the country."""
    out = [e["asks"]] if asked and e.get("asks") else []
    for scope, part in (("target", e), ("target_2", e.get("second"))):
        if part and part["kind"] != "none":
            out.append(f"exists = scope:{scope}")
            if part["kind"] in DEAF:                # no miracle in the Deaf Forest (SPEC 5.3)
                out.append(DEAF[part["kind"]].format(scope))
            if part.get("ok") and part["kind"] not in ("god", "estate_privilege"):
                out.append(f"scope:{scope} = {{ {part['ok']} }}")
    return out or ["always = yes"]


UNREADABLE = re.compile(r"fu_|variable|\bvar:|\bOR = |\bexists = ")


def shown(condition, text):
    """A condition for a window: the game prints it in its own words, unless a player could not read them (author, 1.1.2027)."""
    return f"custom_tooltip = {{ text = {text} {condition} }}" if UNREADABLE.search(condition) else condition


def select(e, which, name, needs=None, more=""):
    """A step of the window in which the player chooses. With `needs`, the key of a text, what does not suit stays in the list, grey and with the reason."""
    ok, order = [], [e["best"]] if e.get("best") else []
    if e.get("ok") and needs:
        ok = [f"enabled = {{ {shown(e['ok'], needs)} }}", "show_why_not_enabled = yes"]
        order = [*(order or ["value = 0"]), f"if = {{ limit = {{ {e['ok']} }} add = 1000000 }}"]         # a long list is cut, so what suits comes first
    elif e.get("ok"):
        ok = [f"visible = {{ {e['ok']} }}"]
    source = candidates(e["list"])
    order = [f"pre_evaluation_sort_value = {{ {' '.join(order)} }}", "pre_evaluation_number_to_evaluate_fully = 400", "max_targets_for_ui = 400"] if order else []
    nobody = f"{needs[:-len('_needs')]}_nobody" if needs else "fu_nothing_to_choose"
    return block("select_trigger", f"looking_for_a = {e['kind']}", block("interaction_source_list", source), f"target_flag = {which}",
                 f'name = "fu_choose_{e["kind"]}"', f'none_available_msg_key = "{nobody}"', "column = { data = name }", more, *order, *ok)


def action(name, e, tiers):
    tier, k = table()[base(name)]["tier"], key(name)
    say = f"fu_m_{base(name)}_needs"
    needs = [shown(e["asks"], say)] if e.get("asks") else []
    cost = tiers[tier]["favour"]
    pay, owes = f"custom_tooltip = fu_favour_minus_{cost}", f"fu_has_favour = {{ amount = {cost} }}"
    if tier == "minor":                         # a minor one may be free
        pay = f"if = {{ limit = {{ NOT = {{ has_variable = fu_free_miracle }} }} {pay} }}"
        owes = f"trigger_if = {{ limit = {{ NOT = {{ has_variable = fu_free_miracle }} }} {owes} }}"
    sort = temperbook.sort_of(base(name), e["kind"])
    steps = [select(e, "target", name, say if e.get("ok") else None, f'tooltip_msg_key = "fu_at_{sort}"' if sort != "own" else "")] if e["kind"] != "none" else []
    if "second" in e:
        steps.append(select(e["second"], "target_2", name))
    return block(
        f"fu_m_{k}", "type = religious", "icon = favor_god", "show_message = no", "sound = UI_action_religion_generic",
        f"potential = {{ scope:actor = {{ fu_points_by_hand = yes has_variable = fu_patron fu_grants_{base(name)} = yes }} }}",
        block("allow", block("scope:actor", owes, f"fu_patron_can = {{ power = {tiers[tier]['power']} }}", "fu_may_ask = yes", *needs)),
        # The window of a religious action wants a religion as its recipient
        'select_trigger = { looking_for_a = religion source = actor target_flag = recipient name = "choose_religion" column = { data = name } }',
        *steps, "ai_tick = never",
        block("effect", block("scope:actor", f"custom_tooltip = fu_m_{base(name)}_does",
                              *([f"custom_tooltip = fu_m_{base(name)}_price"] if "price" in e else []), pay, f"custom_tooltip = fu_says_{sort}",
                              f"hidden_effect = {{ fu_ask = {{ miracle = {k} favour = {tiers[tier]['favour']} power = {tiers[tier]['power']} }} }}")))


def place(e):
    """Where it happens, for the log: lines that save scope:fu_place."""
    t = "scope:target"
    return {"location": [f"{t} = {{ save_scope_as = fu_place }}"], "province": [f"{t}.province_capital ?= {{ save_scope_as = fu_place }}"],
            "unit": [f"{t}.unit_location ?= {{ save_scope_as = fu_place }}"], "country": [f"{t}.capital ?= {{ save_scope_as = fu_place }}"],
            "area": [f"{t}.capital ?= {{ save_scope_as = fu_place }}"],
            }.get(e["kind"], ["scope:actor.capital ?= { save_scope_as = fu_place }"])


def work(name, e, n):
    """The miracle itself. Its price only where somebody asked for it (local variable fu_paid)."""
    look = e.get("look")
    first = "c" if "fu_somebody_answers" in e["do"] or "fu_borrow" in e["do"] else "a"          # the miracle that is borrowed looks as well, and would write over "a"
    see = lambda v: block("set_global_variable", f"name = fu_look_{v}", f"value = {{ {look} }}")  # noqa: E731
    say = f'debug_log = "FU_LOOK|[GetDateString]|{name}|{e["goes"]}|[GetGlobalVariable(\'fu_look_{first}\').GetValue]|[GetGlobalVariable(\'fu_look_b\').GetValue]"'
    testing = "limit = { has_global_variable = fu_testing }"
    after = (block("if", testing, see("b"), say) if "later" not in e else block(
        "if", testing, "set_variable = { name = fu_look_before value = global_var:fu_look_a }", f"trigger_event_silently = {{ id = fu_look.{n} days = {e['later']} }}"))
    body = [block("if", testing, see(first)), e["do"], *([block("if", "limit = { has_local_variable = fu_paid }", e["price"])] if "price" in e else []), after]
    event = "" if "later" not in e else block(
        f"fu_look.{n}", "type = country_event", "hidden = yes", "title = fu_told_so", block(
            "immediate", block("if", "limit = { has_variable = fu_look_before }", "set_global_variable = { name = fu_look_a value = var:fu_look_before }", see("b"), say)))
    return block(f"fu_work_{key(name)}", *place(e), *body), event


# What a player reads when a miracle is done (author, 1.1.2027). Whoever asked for it knows what it does: a line in the log is enough. What somebody
# else did to us needs a pop-up: with a name when it helps, without one when it does not.
NEWS = {
    "good": {"popup": False, "called": {"en": "A miracle that we asked for", "ru": "Чудо, о котором мы просили"}},
    "other": {"popup": True, "called": {"en": "The god did something else than we asked for", "ru": "Бог сделал не то, о чём мы просили"}},
    "mishap": {"popup": True, "called": {"en": "A miracle went wrong at home", "ru": "Чудо не удалось и случилось у нас"}},
    "gift": {"popup": True, "called": {"en": "A miracle that another country did for us", "ru": "Чудо, которое для нас сделала другая страна"}},
    "bad": {"popup": True, "called": {"en": "A miracle that came from outside", "ru": "Чудо, которое пришло извне"}},
}


def outside(name):
    """How a player hears of this miracle when another country asked for it."""
    return "gift" if table()[base(name)]["unasked"] == "help" else "bad"


def news():
    """Messages of the game, which do not stop it and can be switched in its settings. {path: text}.

    No effect sends a message, but an action does when it is performed, and a script can perform one: fu_news in fu_requests.txt."""
    done, actions, names, types, words = list(dict.fromkeys(base(n) for n in read())), [], [], [], {}
    for way, how in NEWS.items():
        var = f"fu_news_{way}"
        rows = {text: [block("text", f"localization_key = {text}{base(n)}", f"trigger = {{ has_variable = {var} var:{var} = flag:{key(n)} }}") for n in read()]
                for text in ("fu_m_", "fu_told_")}
        names += [block(f"GetFuNews{part}_{way}", "type = country", *rows[text], block("text", "localization_key = fu_told_from_outside", "fallback = yes"))
                  for part, text in (("Title", "fu_m_"), ("Text", "fu_told_"))]
        says = [block("if", f"limit = {{ {block('OR', *(f'var:{var} = flag:{key(n)}' for n in read() if base(n) == b))} }}", f"custom_tooltip = fu_m_{b}_does") for b in done]
        actions.append(block(
            var, "type = religious", "icon = favor_god", "show_in_gui_list = no", "sound = UI_action_religion_generic", f"potential = {{ scope:actor = {{ has_variable = {var} }} }}",
            'select_trigger = { looking_for_a = religion source = actor target_flag = recipient name = "choose_religion" column = { data = name } }',
            'select_trigger = { looking_for_a = country interaction_source_list = { scope:actor = { var:fu_news_from ?= { add_to_list = source } } } target_flag = target name = "fu_choose_country" column = { data = name } }',
            "ai_tick = never",
            block("effect", block("scope:actor", *chain(says), f'hidden_effect = {{ debug_log = "FU_NEWS|[GetDateString]|[THIS.GetCountry.GetTag]|{way}" }}'))))
        m = f"PERFORM_{var}_ACTION"
        types.append(f"{m} = {{\nlog=yes\nonmap=no\npopup={'yes' if how['popup'] else 'no'}\nidle=no\noption=yes\npausepopup=no\nmessage_category = society\n}}\n")
        title, text = (f"[SCOPE.sCountry('actor').Custom('GetFuNews{part}_{way}')]" for part in ("Title", "Text"))
        who = "[SCOPE.sCountry('target').GetName]"
        desc = {"other": {"en": f"We asked for something else. The god says that this is better.\\n{text}", "ru": f"Мы просили о другом. Бог говорит, что так лучше.\\n{text}"},
                "mishap": {"en": f"The god sneezed in the middle of it. All of the favour comes back, with an apology, or something that looks like one.\\n{text}",
                           "ru": f"Посреди чуда бог чихнул. Вся милость возвращается, и с ней извинение или что-то похожее."f"\\n{text}"},
                "good": {"en": text, "ru": text}, "bad": {"en": "$fu_told_from_outside$", "ru": "$fu_told_from_outside$"},
                "gift": {"en": f"{who} asked its god to do this for us.\\n{text}", "ru": f"{who}: там попросили своего бога сделать это для нас.\\n{text}"}}[way]
        words |= {var: how["called"], f"{var}_desc": how["called"], m: how["called"], f"{m}_SETUP": how["called"], f"{m}_DESC": desc}
        words |= {f"{m}_{part}": {"en": t, "ru": t} for part, t in {"HEADER": "$MESSENGER$", "TITLE": title, "EFFECTS": "$EFFECT$", "LOG": title, "MAP": title,
                                                                 "BTN1": "OK", "BTN2": "OK", "BTN3": "$common_string_go_to$"}.items()}
    c = "in_game/common"
    return {f"{c}/generic_actions/fu_news.txt": join(actions), f"{c}/customizable_localization/fu_news.txt": join(names),
            "main_menu/gui/messagetypes/fu_messagetypes.txt": "\n".join(types), **loc_file("fu_news", words)}


def failures(script, data, tiers):
    """What a god does instead of what it was asked for (SPEC 5.3a): another miracle, a stronger one, or a mishap."""
    order, shares = list(tiers), content.load("temper")["fails"]
    verdict = lambda *names: block("random_list", *(f"{shares[v]} = {{ set_local_variable = {{ name = fu_verdict value = flag:{v} }} }}" for v in names))  # noqa: E731
    out = [block("fu_refuses_or_bargains", verdict("refuses", "bargains")), block("fu_fails", verdict(*shares))]
    kind = lambda n: data[base(n)]  # noqa: E731
    # Never one that harms the asker: what gods do as a gift, and of the great ones, which have no such mark, those for the own country
    safe = [n for n, e in script.items() if base(n) not in ("vacant_aspect", "belief_in_other_gods") and (
        kind(n)["unasked"] == "help" or kind(n)["tier"] == "great" and e.get("list", "own_").startswith("own_"))]

    def instead(tier, more):
        """random_list of the miracles of a tier that the patron grants; `more`: the power that they cost on top of what was set aside"""
        need = [f'"global_variable_map(fu_power|scope:fu_god)" >= {more}'] if more else []
        return block("random_list", *(block("10", block(
            "trigger", f"fu_grants_{base(n)} = yes", *need, f"NOT = {{ var:fu_request = flag:{key(n)} }}", script[n].get("_ai", "")), f"fu_pick_{key(n)} = yes", block(
            "if", f"limit = {{ fu_can_{key(n)} = yes }}", f"fu_add_power = {{ amount = -{more} }}" if more else "", f"fu_work_{key(n)} = yes",
            f"fu_did_another = {{ miracle = {key(n)} }}")) for n in safe if kind(n)["tier"] == tier))
    for i, t in enumerate(order):
        up = order[min(i + 1, len(order) - 1)]
        out += [block(f"fu_another_{t}", instead(t, 0)), block(f"fu_stronger_than_{t}", instead(up, tiers[up]["power"] - tiers[t]["power"]))]
    how = content.load("temper")["mishap"]
    for t in ("minor", "medium"):
        out.append(block(f"fu_mishap_of_{t}", "scope:actor = {", block("random_list", *(block(
            "10", *pick(n, e, HARM[e["kind"]]), block(
                "if", f"limit = {{ {' '.join(can(e, asked=False))} }}", f"fu_work_{key(n)} = yes", "set_local_variable = { name = fu_done value = yes }",
                f"scope:fu_asker = {{ set_variable = {{ name = fu_news_mishap value = flag:{key(n)} }} }}"))
            for n, e in script.items() if kind(n)["unasked"] == "harm" and kind(n)["tier"] == t and e["kind"] in HARM)), "}"))
    for t in order:
        weaker, stronger = ("medium", "medium") if t == "great" else ("minor", "medium")
        tries = lambda x: f"while = {{ count = 5 limit = {{ NOT = {{ has_local_variable = fu_done }} }} fu_mishap_of_{x} = yes }}"  # noqa: E731
        out.append(block(f"fu_mishap_{t}", "fu_mishap_begins = yes", block("random_list", f"{how['weaker']} = {{ {tries(weaker)} }}", f"{how['stronger']} = {{ {tries(stronger)} }}"),
                         "fu_mishap_ends = yes"))
    return out


def grants(world):
    """{miracle: gods of this world that grant it}; the common ones are granted by all."""
    out = {m: [] for m in table()}
    for g in world["gods"]:
        for a in [*g["aspects"], *COMMON]:
            out[a].append(g["id"])
    return out


def files(world):
    script, data, said, tiers = read(), table(), texts(), content.load("power")["tiers"]
    granted, names = grants(world), list(script)
    number = {name: i + 1 for i, name in enumerate(names)}
    head = "# Written by tools/castbook.py from data/miracles.yaml and data/miracle_script.txt."
    is_it = lambda k: f"limit = {{ var:fu_request = flag:{k} }}"  # noqa: E731
    triggers = [head, "# this = country: does its patron grant this miracle?"]
    for m, gods in granted.items():
        triggers.append(block(f"fu_grants_{m}", "always = yes" if m in COMMON else "always = no" if not gods else
                              block("OR", *(f"var:fu_patron = god:fu_{g}" for g in gods))))
    triggers += [block(f"fu_can_{key(n)}", *can(e)) for n, e in script.items()]
    effects, looks = [head], ["namespace = fu_look"]
    for name, e in script.items():
        k, m = key(name), data[base(name)]
        tier = tiers[m["tier"]]
        limits = " ".join(x for x in (e.get("ai", ""),) if x)
        effects.append(block(f"fu_pick_{k}", *pick(name, e, extra=limits)))
        asks = " ".join(x for x in (e.get("asks", ""), e.get("ai_asks", "")) if x)
        # The computer: this = country, scope:actor too
        sort = temperbook.sort_of(base(name), e["kind"])
        worth = f"fu_chance_{sort} >= fu_chance_computer" if sort != "own" else ""          # it does not ask a god to harm its friends
        effects.append(block(f"fu_try_{k}", f"fu_pick_{k} = yes", block(
            "if", f"limit = {{ fu_can_{k} = yes {worth} }}", f"fu_ask = {{ miracle = {k} favour = {tier['favour']} power = {tier['power']} }}")))
        text, event = work(name, e, number[name])
        effects.append(text)
        looks += [event] if event else []
        effects.append(block(f"fu_answer_{k}", block(
            "if", f"limit = {{ fu_can_{k} = yes }}",
            f"fu_decide = {{ chance = fu_chance_{sort} plain = {'fu_chance_plain' if sort != 'own' else '0'} kind = {sort.split('_')[0]} }}",
            block("if", "limit = { local_var:fu_verdict = flag:does }", "set_local_variable = { name = fu_paid value = yes }", f"fu_work_{k} = yes",
                  "remove_local_variable = fu_paid", f"fu_tell = {{ miracle = {k} outside = {outside(name)} }}"),
            block("else", f"fu_does_not = {{ tier = {m['tier']} }}")), block("else", f"fu_no_target = yes")))
        e["_ai"] = asks
        if m["unasked"]:
            effects.append(block(f"fu_unasked_{k}", *(
                pick(name, e) if m["unasked"] == "help" else pick(name, e, HARM.get(e["kind"]))), block(
                "if", f"limit = {{ fu_can_{k} = yes }}" if m["unasked"] == "help" else f"limit = {{ {' '.join(can(e, asked=False))} }}",
                f"fu_add_own = {{ amount = -{tier['power']} }}", f"fu_work_{k} = yes", "set_local_variable = { name = fu_done value = yes }",
                f"fu_tell_unasked = {{ miracle = {k} }}")))
    effects.append("# this = country, with var:fu_request")
    effects.append(block("fu_answer", *(f"{'else_' if i else ''}{block('if', is_it(key(n)), f'fu_answer_{key(n)} = yes')}" for i, n in enumerate(names))))
    effects.append("# The computer looks for a miracle that it can pay. this = country; local variable fu_tier: 1 minor, 2 medium, 3 great")
    effects.append(block("fu_look_for_a_miracle", block("random_list", *(
        block("10", block("trigger", f"local_var:fu_tier = {list(tiers).index(data[base(n)]['tier']) + 1}", f"fu_patron_can = {{ power = {tiers[data[base(n)]['tier']]['power']} }}", f"fu_grants_{base(n)} = yes", script[n]["_ai"]),
              f"fu_try_{key(n)} = yes") for n in names))))
    for what in ("help", "harm"):
        effects.append(block(f"fu_unasked_{what}", block("random_list", *(
            block("10", block("trigger", f"fu_god_grants_{base(n)} = yes", f'"global_variable_map(fu_own|scope:fu_god)" >= {tiers[data[base(n)]["tier"]]["power"]}',
                              *([script[n]["_ai"]] if what == "help" else [])), f"fu_unasked_{key(n)} = yes")
            for n in names if data[base(n)]["unasked"] == what))))
    effects += failures(script, data, tiers)
    # A god does the miracle of somebody: vacant_aspect (anybody's) and belief_in_other_gods (of scope:fu_god, who pays)
    lend = lambda n: [  # noqa: E731
        f"fu_pick_{key(n)} = yes", block("if", f"limit = {{ fu_can_{key(n)} = yes }}", "set_local_variable = { name = fu_done value = yes }",
                                         f"fu_work_{key(n)} = yes", f"fu_note_miracle = {{ miracle = {key(n)} }}", f"fu_say = {{ what = m_{key(n)} }}")]
    plain = [n for n in names if base(n) not in ("vacant_aspect", "belief_in_other_gods")]
    effects.append(block("fu_lend_minor", block("random_list", *(
        block("10", block("trigger", script[n]["_ai"]) if script[n]["_ai"] else "", *lend(n)) for n in plain if data[base(n)]["tier"] == "minor"))))
    effects.append(block("fu_lend_of_friend", block("random_list", *(
        block("10", block("trigger", f"fu_god_grants_{base(n)} = yes", f'"global_variable_map(fu_power|scope:fu_god)" >= {tiers[data[base(n)]["tier"]]["power"]}',
                          script[n]["_ai"]), *lend(n), block("if", "limit = { has_local_variable = fu_done }", f"fu_add_power = {{ amount = -{tiers[data[base(n)]['tier']]['power']} }}"))
        for n in plain if data[base(n)]["tier"] != "great"))))
    triggers.append("# Does scope:fu_god grant it?")
    triggers += [block(f"fu_god_grants_{m}", "always = yes" if m in COMMON else "always = no" if not gods else
                       block("OR", *(f"scope:fu_god = god:fu_{g}" for g in gods))) for m, gods in granted.items()]
    actions = [head, *(action(n, e, tiers) for n, e in script.items())]
    modifiers, bias, words = {}, {}, {}
    for name, e in script.items():
        b, m = base(name), data[base(name)]
        say = said.get(b, {})
        for mod, lines in e.get("mod", {}).items():
            category = lines["category"]
            modifiers[f"fu_m_{b}_{mod}"] = (category, m["name"], say.get("text", {"en": "", "ru": ""}), {x: v for x, v in lines.items() if x != "category"})
        for mod, lines in e.get("bias", {}).items():
            bias[f"fu_m_{b}_{mod}"] = {x: v for x, v in lines.items() if x != "trust"}
            words[f"fu_m_{b}_{mod}"] = m["name"]
        way = say.get("ways", {}).get(name.split(".")[1]) if "." in name else say.get("ways", {}).get("first")
        words[f"fu_m_{key(name)}"] = {lang: m["name"][lang] + (f": {way[lang]}" if way else "") for lang in ("en", "ru")}
        words[f"fu_m_{key(name)}_desc"] = {lang: say.get("text", {}).get(lang, "") for lang in ("en", "ru")}         # what it does and costs stands below it, under "Effects"
        if name == b:
            words[f"fu_told_{b}"] = {lang: say.get("text", {}).get(lang, "") for lang in ("en", "ru")}
            words[f"fu_m_{b}_does"] = {lang: say.get("does", {}).get(lang, "") for lang in ("en", "ru")}
            if "price" in e:
                words[f"fu_m_{b}_price"] = {lang: {"en": "Price: ", "ru": "Цена: "}[lang] + say.get("price", {}).get(lang, "") for lang in ("en", "ru")}
        if e.get("asks") or e.get("ok"):
            words[f"fu_m_{b}_needs"] = say["needs"]
        if e.get("ok"):
            words[f"fu_m_{b}_nobody"] = {"en": f"@trigger_no! Nothing suits this miracle. It needs: {say['needs']['en']}",
                                         "ru": f"@trigger_no! Ничего не подходит. Нужно: {say['needs']['ru']}"}
    text, names_of = static_modifiers(modifiers)
    c = "in_game/common"
    return {f"{c}/scripted_effects/fu_miracles.txt": join(effects), f"{c}/scripted_triggers/fu_miracles.txt": join(triggers),
            f"{c}/generic_actions/fu_miracles.txt": join(actions), **news(), "in_game/events/fu_look.txt": join(looks),
            f"{c}/biases/fu_miracles.txt": join([head, *(block(k, *(f"{x} = {v}" for x, v in b.items())) for k, b in bias.items())]),
            "main_menu/common/static_modifiers/fu_miracles.txt": text, **loc_file("fu_miracles", {**words, **names_of})}
