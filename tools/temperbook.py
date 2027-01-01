"""Whims of the gods and the chance of a miracle (SPEC 5.3a, PLAN 6.12): numbers from data/temper.yaml.

Script values, each with scope:actor as the country that asks and scope:target as what it has chosen:
    fu_chance_own                       help at home, or a miracle without a country that it concerns
    fu_chance_harm_at, _harm_to         harm to the owner of the target, or to the target itself when it is a country
    fu_chance_help_at, _help_to         the same for help
"""
import content
from blocks import block, join, loc_file

AT = {"location": "scope:target.owner", "province": "scope:target.owner", "unit": "scope:target.owner", "country": "scope:target"}       # whom a target concerns
SORTS = {f"{what}_{how}": (what, whom) for what in ("harm", "help") for how, whom in (("at", "scope:target.owner"), ("to", "scope:target"))}


def whim(aspects):
    """0 to 30 in steps of 5: how often of 100 times the god has something else in mind."""
    t = content.load("temper")
    pull = {a: n for n, names in t["aspects"].items() for a in names}
    w = t["whim"]
    return min(w["most"], max(0, 5 * round((w["base"] + w["step"] * sum(pull.get(a, 0) for a in aspects) / len(aspects)) / 5)))


def sort_of(miracle, kind):
    """own, harm_at, harm_to, help_at or help_to"""
    import castbook
    if kind not in AT:
        return "own"
    harms = castbook.table()[miracle]["unasked"] == "harm" or miracle in content.load("temper")["harms"]
    return f"{'harm' if harms else 'help'}_{'to' if kind == 'country' else 'at'}"


def chance(whim, favour, sort="own", feeling=0):
    """The same sum in Python, for the checks. feeling: of the god for the country that it concerns."""
    t = content.load("temper")["chance"]
    k = min(1, max(0, (favour - t["favour"]["from"]) / (t["favour"]["to"] - t["favour"]["from"])))
    if not whim:
        return 100
    if sort == "own":
        return max(t["least"], 100 - whim + whim * k)
    row = t[sort]
    return min(100, max(t["least"], 100 - whim + t["abroad"] * k + (row["liked"] * feeling if feeling > 0 else -row["disliked"] * feeling) / 100))


def values(world):
    t, number = content.load("temper"), lambda g: g.removeprefix("god_")
    c, b = t["chance"], t["bargain"]
    low, high = c["favour"]["from"], c["favour"]["to"]
    asked = "if = { limit = { has_variable = fu_request has_variable = fu_request_favour } add = var:fu_request_favour } else = { add = fu_favour }"
    relation = [f"{'else_' if i else ''}if = {{ limit = {{ scope:fu_dear = god:fu_{g['id']} }} "
                f"add = \"global_variable_map(fu_opinion_{number(g['id'])}|scope:fu_other)\" }}" for i, g in enumerate(world["gods"])]
    out = ["# Written by tools/temperbook.py from data/temper.yaml.",
           f"fu_mishap_chance = {t['mishap']['chance']}", f"fu_chance_computer = {t['computer']}", f"fu_price_great = {content.load('power')['tiers']['great']['favour']}",
           block("fu_bargain_gold", "value = monthly_income_total", f"multiply = -{b['gold']}", "max = -5", "round = yes"),
           f"fu_bargain_prestige = -{b['prestige']}", f"fu_bargain_stability = -{b['stability']}", f"fu_bargain_computer = {b['computer']}",
           "# this = country that asks",
           block("fu_whim", "value = 0", 'if = { limit = { has_variable = fu_patron } add = "global_variable_map(fu_whims|var:fu_patron)" }'),
           block("fu_friendship", "value = 0", asked, f"subtract = {low}", f"divide = {high - low}", "min = 0", "max = 1"),
           "# this = any country: what scope:fu_dear feels for it. Outside its faith, half of what the god feels for the head god there",
           block("fu_feeling", "value = 0", "if = { limit = { religion ?= { any_god_in_religion = { this = scope:fu_dear } } } add = fu_favour_of_god }",
                 block("else_if", "limit = { religion ?= { has_variable = fu_head } }", "religion = { var:fu_head = { save_temporary_scope_as = fu_other } }",
                       block("add", "value = 0", *relation, f"multiply = {t['favour']['stranger']}"))),
           *(block(f"fu_{what}_part", "value = fu_feeling", f"if = {{ limit = {{ fu_feeling > 0 }} multiply = {c[what]['liked'] / 100} }}",
                   f"else = {{ multiply = {-c[what]['disliked'] / 100} }}") for what in ("harm", "help")),
           "# --- for the windows and for the answer: scope:actor asks, scope:target is chosen",
           block("fu_part_whim", "value = 0", "scope:actor = { add = fu_whim }", "multiply = -1"),
           block("fu_part_own", "value = 0", "scope:actor = { add = { value = fu_friendship multiply = fu_whim } }"),
           block("fu_part_abroad", "value = 0", "scope:actor = { add = { value = fu_friendship multiply = " + str(c["abroad"]) + " } }"),
           block("fu_chance_own", "value = 100", "add = fu_part_whim", "add = fu_part_own", f"min = {c['least']}", "max = 100"),
           block("fu_chance_plain", "value = 100", "add = fu_part_whim", "add = fu_part_abroad", f"min = {c['least']}", "max = 100")]
    for sort, (what, whom) in SORTS.items():
        home = f"limit = {{ exists = {whom} {whom} = scope:actor }}"
        abroad = f"limit = {{ exists = {whom} NOT = {{ {whom} = scope:actor }} scope:actor = {{ fu_whim > 0 }} }}"       # a god without whims does not ask itself
        out += [block(f"fu_part_{sort}", "value = 0", block(
                    "if", abroad, "scope:actor = { var:fu_patron = { save_temporary_scope_as = fu_dear } }", f"{whom} = {{ add = fu_{what}_part }}")),
                block(f"fu_friend_{sort}", "value = 0", block("if", home, "add = fu_part_own"), block("else_if", abroad, "add = fu_part_abroad")),
                block(f"fu_chance_{sort}", "value = 100", "add = fu_part_whim", f"add = fu_friend_{sort}", f"add = fu_part_{sort}", f"min = {c['least']}", "max = 100")]
    return join(out)


def texts():
    say = lambda name, f="0": f"[SCOPE.ScriptValue('{name}')|{f}]"  # noqa: E731
    out = {"fu_says_own": {"en": f"The god agrees with a chance of #V {say('fu_chance_own')}%#!: 100, its whim {say('fu_part_whim', '0+=')}, our favour {say('fu_part_own', '0+=')}",
                           "ru": f"Бог согласится с шансом #V {say('fu_chance_own')}%#!: 100, прихоть {say('fu_part_whim', '0+=')}, наша милость {say('fu_part_own', '0+=')}"}}
    for sort in SORTS:
        n = say(f"fu_chance_{sort}")
        out[f"fu_says_{sort}"] = {
            "en": f"The god agrees with a chance of #V {n}%#!: 100, its whim {say('fu_part_whim', '0+=')}, our favour {say(f'fu_friend_{sort}', '0+=')}, what it feels for them {say(f'fu_part_{sort}', '0+=')}",
            "ru": f"Бог согласится с шансом #V {n}%#!: 100, прихоть {say('fu_part_whim', '0+=')}, наша милость {say(f'fu_friend_{sort}', '0+=')}, чувства к той стране {say(f'fu_part_{sort}', '0+=')}"}
        out[f"fu_at_{sort}"] = {"en": f"The god agrees with a chance of #V {n}%#!", "ru": f"Бог согласится с шансом #V {n}%#!"}
    return out


def word(what, value):
    """Text that puts a word in the place of a number."""
    rows = content.load("temper")["words"][what]
    out = f"Localize('fu_{what}_word_{len(rows)}')"
    for i, (least, _) in reversed(list(enumerate(rows[:-1], 1))):
        out = f"Select_CString(GreaterThanOrEqualTo_CFixedPoint({value}, '(CFixedPoint){least}'), Localize('fu_{what}_word_{i}'), {out})"
    return f"[{out}]"


def cards(world):
    """Texts of the religion window: what a god feels, how whimsical it is, its aspects."""
    known = content.aspects()
    out = {f"fu_{what}_word_{i}": t for what, rows in content.load("temper")["words"].items() for i, (_, t) in enumerate(rows, 1)}
    for g in world["gods"]:
        names = {lang: [known[a]["name"][lang] for a in g["aspects"]] for lang in content.LANGUAGES}
        out[f"fu_aspects_{g['id']}"] = {lang: ", ".join(n) for lang, n in names.items()}
        out[f"fu_aspect_rows_{g['id']}"] = {lang: "\\n".join(n) for lang, n in names.items()}
    feels = lambda country: word("favour", f"GuiScope.SetRoot({country}.MakeScope).AddScope('fu_dear', God.MakeScope).ScriptValue('fu_feeling')")  # noqa: E731
    of_god = lambda key: f"[Localize(Concatenate('{key}_', GetVariableFromGlobalVariableMap('fu_ids', God.MakeScope).GetFlagName))]"  # noqa: E731
    whim_word, ours, theirs = word("whim", "GetVariableFromGlobalVariableMap('fu_whims', God.MakeScope).GetValue"), feels("Player"), feels("CountryReligionLateralView.GetCountry")
    return {**out, "fu_god_card_feels": {"en": theirs, "ru": theirs},
            "fu_god_card_aspects": {lang: of_god("fu_aspect_rows") for lang in content.LANGUAGES},
            "fu_god_has_aspects": {"en": f"Aspects: {of_god('fu_aspects')}", "ru": f"Аспекты: {of_god('fu_aspects')}"},
            "fu_god_feels": {"en": f"Attitude to us: {ours}\\nCharacter: #V {whim_word}#!", "ru": f"Отношение к нам: {ours}\\nХарактер: #V {whim_word}#!"},
            "fu_god_is_foreign": {"en": "Not a god of our faith. It judges us by what it thinks of the head of our gods",
                                  "ru": "Не бог нашей веры. Он судит о нас по тому, как относится к главе наших богов"}}


def files(world):
    return {"in_game/common/script_values/fu_temper.txt": values(world), **loc_file("fu_temper", {**texts(), **cards(world)})}
