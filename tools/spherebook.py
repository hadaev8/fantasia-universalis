"""Events of the spheres (SPEC 5.10, PLAN 6.6c): data/events.yaml, events_script.txt, event_texts.yaml.
The marks of the gods (SPEC 5.11) are traits of tools/castworld.py; what they do is in fu_marks.txt.

files(world) returns {path in the mod: text}. In events_script.txt an event is
    name = { when = { } pick = { } need = { scopes that pick must find } a = { } b = { } c = { } ok_a = { } ai_a = { } mod = { } }
when, ok and ai are triggers of the country; ai_a .. say when the computer wants that option. root = the country, also in what happens later.
Short words, written out by expand():
    MONTHS(8)          gold, in monthly incomes of at least 10            EST(peasants,10)   satisfaction of an estate in points
    DEEDS(1,10)        added to the deeds of ten years                    REIGNDEEDS(1)      as long as the ruler reigns
    VAL(innovative,25) a societal value                                   OP(-25,10)         opinion of this country about root, ten years
    MOD(x,10) LMOD CMOD  modifier x of the event on a country, place, person; -1: for ever     REIGN(x)  as long as the ruler reigns
    SITE(3)            this place becomes a holy site of the patron       CB(scope:x,10)     a reason for war against x
    PERSON(30,80,20,20,nobles)  a person in scope:ev_new                  MARK(growth)       this person gets the mark of a sphere
    SKILLED(30,85,10,nobles)    the same with one skill by chance at 85 and the others at 10
    FOOD(-0.4)         the stores of all own provinces            TRUST(50)          trust of this country in root, 50 or 100
    REBELS(peasants,0.5)  rebels of an estate with this progress  TAKE(scope:x,8)    eight monthly incomes of root, out of the treasury of x
    REGIMENTS(army_light_infantry,5)  here                        SHIP  ART          one ship, one work of art here
    SAY(good)          a window tells a player how it ended: good or bad
    LATER_3 = { }      after three years                                  EACH_10_5 = { }    for ten years a chance of 5% a year, once
"""
import re

import castbook
import content
import religion
from blocks import block, join, loc_file
from paths import ROOT

SCRIPT = ROOT / "data/events_script.txt"
HEAD = "# Written by tools/spherebook.py from data/events.yaml, events_script.txt and event_texts.yaml."
FIELDS = {"when", "pick", "need", "a", "b", "c", "ok_a", "ok_b", "ok_c", "ai_a", "ai_b", "ai_c", "mod"}
# direction: (value of the game, sign)
TOWARDS = {"innovative": ("traditionalist_vs_innovative", 1), "traditionalist": ("traditionalist_vs_innovative", -1), "aristocracy": ("aristocracy_vs_plutocracy", -1),
           "plutocracy": ("aristocracy_vs_plutocracy", 1), "free_subjects": ("serfdom_vs_free_subjects", 1), "centralization": ("centralization_vs_decentralization", -1),
           "decentralization": ("centralization_vs_decentralization", 1), "individualism": ("individualism_vs_communalism", -1), "communalism": ("individualism_vs_communalism", 1),
           "conciliatory": ("belligerent_vs_conciliatory", 1), "humanist": ("spiritualist_vs_humanist", 1)}

# What happens at once when a person gets the mark (this = root)
GIVEN = {"death": "trigger_event_silently = { id = fu_ev_more.3 years = 50 }", "feelings": "set_variable = { name = fu_beloved value = yes }",
         "knowledge": "scope:fu_marked_one = { add_dip = { value = 10 subtract = dip } } set_variable = { name = fu_read_years value = 0 }"}

# What a trial writes down before and after an option
SEEN = {"gold": "gold", "stability": "stability", "prestige": "prestige", "land": "num_locations", "favour": "religious_influence", "people": "total_population",
        "weary": "war_exhaustion", "persons": "num_characters", "subjects": "num_subjects", "tradition": "army_tradition"}
LOOKS = "|".join(f"[GetGlobalVariable('fu_before_{k}').GetValue]>[GetGlobalVariable('fu_after_{k}').GetValue]" for k in SEEN)


def key_of(n):
    return f"{'m' if n < 0 else 'p'}{abs(n):g}"


def expand(text, name, feelings):
    """The short words of one event; feelings collects the kinds of opinion that are needed."""
    def call(word, n, make):
        nonlocal text
        text = re.sub(rf"\b{word}\(" + ",".join([r"\s*([^(),]+?)\s*"] * n) + r"\)", lambda m: make(*m.groups()), text)

    def opinion(x, years):
        feelings.add((int(x), int(years)))
        return f"add_opinion = {{ target = root modifier = fu_op_{key_of(int(x))}_{years} }}"

    def towards(where, x):
        kind, sign = TOWARDS[where]
        return f"change_societal_value = {{ type = {kind} value = {sign * int(x)} }}"
    call("MONTHS", 1, lambda n: f"add_gold = {{ value = monthly_income_total min = 10 multiply = {n} }}")
    call("EST", 2, lambda who, x: f"add_estate_satisfaction = {{ type = estate_type:{who}_estate value = {int(x) / 100:g} }}")
    call("DEEDS", 2, lambda x, y: f"fu_extra_deeds = {{ by = {x} years = {y} }}")
    call("REIGNDEEDS", 1, lambda x: f"set_variable = {{ name = fu_reign_deeds value = {x} }}")
    call("VAL", 2, towards)
    call("OP", 2, opinion)
    for word, kind in (("MOD", "country"), ("LMOD", "location"), ("CMOD", "character")):
        call(word, 2, lambda m, y, kind=kind: f"add_{kind}_modifier = {{ modifier = fu_ev_{name}_{m} years = {y} mode = add_and_extend }}")
    call("REIGN", 1, lambda m: f"add_country_modifier = {{ modifier = fu_ev_{name}_{m} years = -1 mode = add_and_extend }}")
    call("SITE", 1, lambda n: f"fu_ev_site = {{ importance = {n} }}")
    call("CB", 2, lambda who, y: f"add_casus_belli = {{ target = {who} type = casus_belli:fu_grudge years = {y} }}")
    call("PERSON", 5, lambda age, a, d, m, who: f"create_character = {{ age = {age} adm = {a} dip = {d} mil = {m} estate = estate_type:{who}_estate culture = root.culture "
                                                "religion = root.religion save_scope_as = ev_new }")
    call("SKILLED", 4, lambda age, x, rest, who: "random_list = { " + " ".join(
        "1 = {{ create_character = {{ age = {} adm = {} dip = {} mil = {} estate = estate_type:{}_estate culture = root.culture religion = root.religion save_scope_as = ev_new }} }}".format(
            age, *(x if i == n else rest for i in range(3)), who) for n in range(3)) + " }")
    call("FOOD", 1, lambda x: f"every_province = {{ change_province_food_percentage = {x} }}")
    call("TRUST", 1, lambda x: f"add_trust_equilibrium = {{ target = root modifier = fu_ev_trust_{x} }}")
    call("REBELS", 2, lambda who, x: f"create_rebel = {{ category = estate estate = {who}_estate save_scope_as = ev_rebels }} scope:ev_rebels ?= {{ add_rebel_progress = {x} }}")
    call("TAKE", 2, lambda who, n: f"add_gold = {{ value = monthly_income_total min = 10 multiply = {n} }} {who} = {{ add_gold = {{ value = root.monthly_income_total min = 10 multiply = -{n} }} }}")
    call("REGIMENTS", 2, lambda kind, n: " ".join([f"create_sub_unit_of_category = sub_unit_category:{kind}"] * int(n)))
    call("SAY", 1, lambda how: f"root = {{ fu_ev_say = {{ how = {how} }} }}")
    call("MARK", 1, lambda s: f"add_trait = trait:fu_mark_{s} save_scope_as = fu_marked_one root = {{ set_variable = {{ name = fu_marked value = yes }} {GIVEN.get(s, '')} }}")
    text = re.sub(r"\bSHIP\b", "fu_launch_a_ship = yes", text)
    text = re.sub(r"\bART\b", "scope:ev_place = { create_art = { type = work_of_art_type:painting quality = 60 } }", text)
    return text


def read():
    """{event: {field: raw script}}"""
    text = re.sub(r"#.*", "", SCRIPT.read_text(encoding="utf-8"))
    out = {}
    for name, body in castbook.blocks(text):
        out[name] = dict(castbook.blocks(body))
    return out


def problems():
    table, script, texts = content.load("events")["events"], read(), content.load("event_texts")
    out = [f"{e}: no script" for e in table if e not in script] + [f"{e}: no texts" for e in table if e not in texts] + [f"{e}: not in events.yaml" for e in script if e not in table]
    for e, x in script.items():
        out += [f"{e}: unknown field {f}" for f in x if f not in FIELDS]
        options = "abc"[:len(table.get(e, {}).get("options", []))]
        out += [f"{e}: option {o} has no script" for o in options if o not in x]
        t = texts.get(e, {})
        out += [f"{e}: no {lang} {part}" for part in ("title", "desc") for lang in ("en", "ru") if not (t.get(part) or {}).get(lang)]
        out += [f"{e}: no Russian text for option {o}" for o in options if not {"ru", "does"} <= set(t.get(o) or {})]
    return out


def spheres_of(world):
    known = religion.aspects()
    return {g["id"]: set(religion.two_spheres(g["aspects"], known)) for g in world["gods"]}


# Whom an event is about: the rules promise that the player reads it before the choice
NAMES = {"ev_place": ("Location", "Where: ", "Где: "), "ev_there": ("Location", "A place of theirs: ", "Чужое место: "), "ev_land": ("Country", "Country: ", "Страна: "),
         "ev_third": ("Country", "Another country: ", "Ещё одна страна: "), "ev_man": ("Character", "Who: ", "Кто: ")}


def named(text, scopes):
    """The text with a line for each of these saved scopes; they have to exist."""
    lines = {s: f"[SCOPE.s{NAMES[s][0]}('{s}').GetName]" for s in NAMES if s in scopes}
    return {lang: text[lang] + "".join("\\n" + NAMES[s][1 + n] + x for s, x in lines.items()) for n, lang in enumerate(("en", "ru"))}


def straight(text):
    """The script of an option without what comes by chance, later, or under a condition."""
    while m := re.search(r"\b(?:random_list|random|if|else|else_if|LATER_\d+|EACH_\d+_\d+) = \{", text):
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        text = text[:m.start()] + text[i:]
    return text


def files(world, trial=False):
    """With trial: what comes later comes after two months, and every chance of a year is certain (tools/trial.py)."""
    import sites
    table, script, texts = content.load("events")["events"], read(), content.load("event_texts")
    feelings, later, words, mods = set(), [], {}, []
    gods = spheres_of(world)
    there = {s for x in gods.values() for s in x}

    def when(years):
        return "months = 2" if trial else f"years = {years}"

    def steps(name, text):
        """LATER_n and EACH_n_c become hidden events."""
        while m := re.search(r"\b(LATER|EACH)_(\d+)(?:_(\d+))? = \{", text):
            depth, i = 1, m.end()
            while depth:
                depth += {"{": 1, "}": -1}.get(text[i], 0)
                i += 1
            body, years = steps(name, text[m.end():i - 1]), m[2]
            later.append(None)
            n = len(later)
            if m[1] == "LATER":
                later[n - 1] = block(f"fu_ev_later.{n}", "type = country_event", "hidden = yes", "title = fu_told_so", "trigger = { num_locations > 0 }", block("immediate", body))
                new = f"trigger_event_silently = {{ id = fu_ev_later.{n} {when(years)} }}"
                if not trial:
                    new = f"set_variable = {{ name = fu_ev_waits value = yes years = {years} }} " + new
            else:
                v = f"fu_ev_each_{n}"
                later[n - 1] = block(f"fu_ev_later.{n}", "type = country_event", "hidden = yes", "title = fu_told_so", "trigger = { num_locations > 0 }", block("immediate", block(
                    "if", f"limit = {{ has_variable = {v} }}", block("random", f"chance = {100 if trial else m[3]}", f"remove_variable = {v}", body),
                    f"if = {{ limit = {{ has_variable = {v} }} trigger_event_silently = {{ id = fu_ev_later.{n} years = 1 }} }}")))
                new = f"set_variable = {{ name = {v} value = yes years = {years} }} trigger_event_silently = {{ id = fu_ev_later.{n} {when(1)} }}"
            text = text[:m.start()] + new + text[i:]
        return text

    tries, chosen = [], []
    events, effects, triggers, throws, reign = [HEAD, "namespace = fu_ev"], [HEAD], [HEAD], [], []
    for n, (name, e) in enumerate(table.items(), 1):
        if name not in script:
            continue
        x = {f: expand(v, name, feelings) for f, v in script[name].items()}
        if trial:                                                                   # a trial has no time for years of war or of peace
            x["when"] = x.get("when", "").replace("months_since_peace >= 24", "months_since_peace >= 2").replace("months_since_war >= 120", "months_since_war >= 1")
        t, heavy = {part: {"en": name, "ru": name} for part in ("title", "desc")} | texts.get(name, {}), e.get("heavy")
        for m, lines in castbook.blocks(x.get("mod", "")):
            mods.append(block(f"fu_ev_{name}_{m}", re.sub(r"category = (\w+)", r"game_data = { category = \1 }", lines, count=1)))
            words |= {f"STATIC_MODIFIER_NAME_fu_ev_{name}_{m}": t["title"], f"STATIC_MODIFIER_DESC_fu_ev_{name}_{m}": t["desc"]}
        reign += [f"remove_country_modifier = {m}" for m in re.findall(r"modifier = (\w+) years = -1 mode = add_and_extend", " ".join(x[o] for o in "abc" if o in x)) if "REIGN(" in str(script[name])]
        triggers.append(block(f"fu_ev_can_{name}", f"NOT = {{ has_variable = fu_ev_had_{name} }}", "NOT = { has_variable = fu_ev_heavy }" if heavy else "", x.get("when", "")))
        need = " ".join(f"exists = scope:{s}" for s in x.get("need", "").split())
        effects.append(block(f"fu_ev_start_{name}", *(f"clear_saved_scope = {s}" for s in x.get("need", "").split()), x.get("pick", ""), block(
            "if", f"limit = {{ {need or 'always = yes'} }}", f"set_variable = {{ name = fu_ev_had_{name} value = yes years = 60 }}",
            "set_variable = { name = fu_ev_heavy value = yes years = 50 }" if heavy else "", "set_local_variable = { name = fu_thrown value = yes }",
            f'debug_log = "FU_EVENT|[GetDateString]|[THIS.GetCountry.GetTag]|{name}|{e["sphere"]}"', f"trigger_event_non_silently = {{ id = fu_ev.{n} }}")))
        if e["sphere"] in there:
            throws.append(block("4", "modifier = { factor = 0.25 is_ai = yes }" if heavy else "", block("trigger", f"fu_ev_{e['sphere']}_$whose$ = yes", f"fu_ev_can_{name} = yes"), f"fu_ev_start_{name} = yes"))
        options = []
        for o, row in zip("abc", e["options"]):
            words[f"fu_ev_{name}_{o}"] = {"en": row["do"], "ru": (t.get(o) or {}).get("ru", row["do"])}
            words[f"fu_ev_{name}_{o}_does"] = {"en": row["gain"] + (f". Price: {row['price']}" if row.get("price") else ""), "ru": (t.get(o) or {}).get("does", row["gain"])}
            if o not in x:
                continue
            ok, ai = x.get(f"ok_{o}"), x.get(f"ai_{o}")
            new = {m for m in re.findall(r"^(?:.*[\s{])?exists = scope:(\w+)", ok or "", re.M)} - set(x.get("need", "").split())
            words[f"fu_ev_{name}_{o}_does"] = named(words[f"fu_ev_{name}_{o}_does"], {m for m in new if m in NAMES and f"scope:{m}" in x[o]})
            done = steps(name, x[o])
            if trial:
                flag, k = f"fu_tried_{name}_{o}", len(tries) + 1
                tries.append((flag, name, block(f"fu_ev_try.{k}", "type = country_event", "hidden = yes", "title = fu_told_so", block(
                    "immediate", *(f"clear_saved_scope = {s}" for s in x.get("need", "").split()), x.get("pick", ""), block(
                        "if", f"limit = {{ {need or 'always = yes'} {ok or ''} }}", f"set_global_variable = {{ name = {flag} value = yes }}", "fu_look_at_country = { when = before }",
                        done, "fu_look_at_country = { when = after }", f'debug_log = "FU_TRIED|[GetDateString]|[THIS.GetCountry.GetTag]|{name}|{o}|{LOOKS}"')))))
            options.append(block("option", f"name = fu_ev_{name}_{o}", f"custom_tooltip = fu_ev_{name}_{o}_does", f"trigger = {{ {ok} }}" if ok else "",
                                 block("ai_chance", "base = 1", f"modifier = {{ add = 50 {ai} }}" if ai else ""),
                                 block("hidden_effect", f'debug_log = "FU_EVDONE|[GetDateString]|[THIS.GetCountry.GetTag]|{name}|{o}"', done)))
        words |= {f"fu_ev_{name}_title": t["title"], f"fu_ev_{name}_desc": named(t["desc"], x.get("need", "").split())}
        events.append(block(f"fu_ev.{n}", "type = country_event", f"title = fu_ev_{name}_title", f"desc = fu_ev_{name}_desc", "outcome = neutral", "illustration_tags = { 10 = exterior }", *options))
    effects.extend((block(f"fu_throw_event_of_{whose}", block("random_list", *(t.replace("$whose$", whose) for t in throws))) for whose in ("patron", "others")))
    effects.append(block("fu_ev_reign_ends", *reign))
    for s in religion.load("behaviour")["spheres"]:
        mine = [g for g, x in gods.items() if s in x]
        triggers.append(block(f"fu_ev_{s}_patron", block("OR", *(f"var:fu_patron = god:fu_{g}" for g in mine)) if mine else "always = no"))
        triggers.append(block(f"fu_ev_{s}_others", block("OR", *(block("AND", f"NOT = {{ var:fu_patron = god:fu_{g} }}", block("OR", *(f"religion = religion:{f}" for f in sites.holy_to(g, world))))
                                                                 for g in mine)) if mine else "always = no"))
    # two_gods_one_prayer: the modifiers of two gods once more, beside those of the head and of the patron
    data, title = religion.load("religious_modifiers"), texts["two_gods_one_prayer"]["title"]
    for g in world["gods"]:
        mods.append(block(f"fu_ev_thanks_{g['id']}", "game_data = { category = country }",
                          *(f"{k} = {'yes' if v is True else v}" for k, v in religion.modifier(g["aspects"], religion.aspects(), data).items())))
        words |= {f"STATIC_MODIFIER_NAME_fu_ev_thanks_{g['id']}": {lang: f"{title[lang]}: {g['name'][lang]}" for lang in ("en", "ru")},
                  f"STATIC_MODIFIER_DESC_fu_ev_thanks_{g['id']}": texts["two_gods_one_prayer"]["desc"]}
    effects.append(block("fu_ev_modifiers_of_two", "save_scope_as = fu_thankful", block(
        "religion", block("ordered_god_in_religion", "limit = { is_target_in_global_variable_list = { name = fu_gods target = this } }", "order_by = { value = { 0 100 } }", "max = 2", "check_range_bounds = no",
                          "save_scope_as = fu_thanked", block("scope:fu_thankful", *(
                              block("if", f"limit = {{ scope:fu_thanked = god:fu_{g['id']} }}", f"add_country_modifier = {{ modifier = fu_ev_thanks_{g['id']} years = 20 mode = add_and_extend }}") for g in world["gods"]))))))
    c = "in_game/common"
    if trial:
        chosen = [block("if", f"limit = {{ NOT = {{ has_global_variable = {flag} }} fu_ev_can_{name} = yes }}", f"trigger_event_silently = {{ id = fu_ev_try.{k} }}")
                  for k, (flag, name, _) in enumerate(tries, 1)]
        return {"in_game/events/fu_spheres.txt": join(events), "in_game/events/fu_spheres_later.txt": join([HEAD, "namespace = fu_ev_later", *later]),
                "in_game/events/fu_spheres_try.txt": join([HEAD, "namespace = fu_ev_try", *(t for _, _, t in tries)]),
                f"{c}/scripted_triggers/fu_spheres_world.txt": join(triggers)}, chosen
    return {"in_game/events/fu_spheres.txt": join(events), "in_game/events/fu_spheres_later.txt": join([HEAD, "namespace = fu_ev_later", *later]),       # one namespace in a file
            f"{c}/scripted_effects/fu_spheres_world.txt": join(effects),
            f"{c}/scripted_triggers/fu_spheres_world.txt": join(triggers),
            f"{c}/biases/fu_spheres.txt": join([HEAD, *(f"fu_op_{key_of(x)}_{y} = {{ value = {x} months = {12 * y} }}" for x, y in sorted(feelings))]),
            "main_menu/common/static_modifiers/fu_spheres.txt": join([HEAD, *mods]),
            **loc_file("fu_spheres", words | {f"fu_op_{key_of(x)}_{y}": {"en": "An old story with the gods in it", "ru": "Давняя история с участием богов"} for x, y in feelings})}
