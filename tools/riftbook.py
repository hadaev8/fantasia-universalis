"""What the gods think of each other after 1337, the events between them (PLAN 6.7c) and the schism of a pantheon (SPEC 8; PLAN 6.7a, 6.7b).

What differs from god to god and from faith to faith is written here; the course of a schism is in mod_src/play/.../fu_schism.txt.
A god thinks of another: nature (the day the world was made) + strife (quarrels, events, schisms) - grudge (the dead of its people),
with the numbers of the history (data/simulation.yaml, 5.7e), so a war of the followers worsens it and time heals it.
Maps with a god as the key: fu_opinion_<n>, fu_nature_<n>, fu_strife_<n>, fu_grudge_<n>; n is the number of the god that thinks.
"""
import content
from blocks import block, join, loc_file
from godplay import key, number

C = "in_game/common"
LOG = ("[GetGlobalVariable('fu_log_m').GetFlagName]|[GetGlobalVariable('fu_log_n').GetFlagName]|[GetGlobalVariable('fu_log_a').GetValue]|"
       "[GetGlobalVariable('fu_log_b').GetValue]")


def numbers():
    return content.load("simulation")["rates"]


def of(name, n, other="scope:fu_second"):
    return f'"global_variable_map(fu_{name}_{n}|{other})"'


def put(name, n, *value):
    """The name of a map cannot be an argument, so this is written out for each god."""
    return "\n".join([block("set_local_variable", "name = fu_new", block("value", *value)),
                      f"remove_from_global_variable_map = {{ name = fu_{name}_{n} key = scope:fu_second }}",
                      f"add_to_global_variable_map = {{ name = fu_{name}_{n} key = scope:fu_second value = local_var:fu_new }}"])


def weigh(n):
    return put("opinion", n, f"value = {of('nature', n)}", f"add = {of('strife', n)}", f"subtract = {of('grudge', n)}", "min = -100", "max = 100")


def strife(n, *change):                         # never more than nature leaves room for, or it would be forgotten too late
    return put("strife", n, f"value = {of('strife', n)}", *change, f"min = {{ value = -100 subtract = {of('nature', n)} }}",
               f"max = {{ value = 100 subtract = {of('nature', n)} }}")


def feelings(gods, rules):
    """Effects for scope:fu_first, who thinks, and scope:fu_second."""
    def by_god(*body):
        return [block("if", f"limit = {{ scope:fu_first = {key(g)} }}", *(part(number(g)) for part in body)) for g in gods]

    def note(name):
        return lambda n: f"set_global_variable = {{ name = fu_log_{name} value = {of('opinion', n)} }}"

    names = [f'set_global_variable = {{ name = fu_log_{x} value = "global_variable_map(fu_ids|scope:{s})" }}' for x, s in (("m", "fu_first"), ("n", "fu_second"))]
    return [
        block("fu_change_opinion", *by_god(note("a"), lambda n: strife(n, "add = $amount$"), weigh, note("b")), *names,
              f'debug_log = "FU_FEEL|[GetDateString]|{LOG}"'),
        block("fu_add_grudge", *by_god(note("a"), lambda n: put(
            "grudge", n, "value = 1", f"subtract = {{ value = {of('grudge', n)} divide = {rules['grudge_limit']} }}", "multiply = local_var:fu_dead",
            f"multiply = {rules['grudge_per_thousand']}", f"add = {of('grudge', n)}", f"max = {rules['grudge_limit']}"), weigh, note("b")), *names,
            f'debug_log = "FU_GRUDGE|[GetDateString]|{LOG}"'),
        block("fu_forget_feelings", *(block(
            "every_in_global_list", "variable = fu_gods", f"limit = {{ NOT = {{ this = {key(g)} }} }}", "save_scope_as = fu_second",
            put("grudge", number(g), f"value = {of('grudge', number(g))}", f"multiply = {rules['grudge_kept']}"),
            strife(number(g), f"multiply = {rules['quarrel_kept']}"), weigh(number(g))) for g in gods)),
        "# what the two think of each other, in fu_felt_there and fu_felt_back",
        block("fu_read_feelings", *(block("if", f"limit = {{ scope:{a} = {key(g)} }}",
                                          f"set_global_variable = {{ name = {name} value = {of('opinion', number(g), f'scope:{b}')} }}")
                                    for g in gods for a, b, name in (("fu_first", "fu_second", "fu_felt_there"), ("fu_second", "fu_first", "fu_felt_back")))),
    ]


def first_day(world, nature):
    """Nature is what the generator gave; the rest of what a god thinks in 1337 is strife."""
    out = []
    for g in (x["id"] for x in world["gods"]):
        for other, now in world["relations"][g].items():
            born = nature[g][other]
            out += [f"add_to_global_variable_map = {{ name = fu_{name}_{number(g)} key = {key(other)} value = {round(value, 2)} }}"
                    for name, value in (("nature", born), ("strife", now - born), ("grudge", 0))]
    for f, (a, b, rift) in torn_faiths(world).items():
        out.append(block(f"religion:fu_{f}", f"set_variable = {{ name = fu_side_a value = religion:fu_{a['id']} }}", f"set_variable = {{ name = fu_side_b value = religion:fu_{b['id']} }}",
                         f"set_variable = {{ name = fu_rift_a value = {key(rift[0])} }}", f"set_variable = {{ name = fu_rift_b value = {key(rift[1])} }}"))
    return out


def torn_faiths(world):
    """{faith: (side a, side b, [leader of a, leader of b])} of the faiths whose two gods can still part."""
    found = {}
    for f in world["faiths"]:
        sides = [s for s in world["faiths"] if s["parent"] == f["id"] and s["kind"] == "successor"]
        if f["kind"] == "active" and len(sides) == 2 and sides[0]["head"] != sides[1]["head"]:
            found[f["id"]] = (*sides, [s["head"] for s in sides])
    return found


def schism(world):
    out = []
    for f, (a, b, rift) in torn_faiths(world).items():
        why = block("OR", *(f'"global_variable_map(fu_opinion_{number(x)}|{key(y)})" <= -40' for x, y in (rift, rift[::-1])))
        out.append(block("if", block("limit", why, block(f"religion:fu_{f}", "is_religion_enabled = yes", "num_countries_in_religion >= 4"),
                                     *(f"religion:fu_{s['id']} = {{ is_religion_enabled = no }}" for s in (a, b))),
                         f"religion:fu_{f} = {{ add_to_list = fu_torn }}"))
    return ["# The faiths whose two gods cannot stand each other any more, in the list fu_torn", block("fu_find_torn_faiths", *out)]


# --- events between gods -------------------------------------------------------------------------

def event_list():
    return content.load("god_events")["events"]


def pairs(world, e):
    """The pairs of gods that an event is about: those with its tie, in the order of the tie."""
    return [t["gods"] for t in world["ties"] if t["kind"] == e["tie"]] if "tie" in e else []


def possible(world, e):
    return "feel" in e or bool(pairs(world, e))


def event_script(world):
    """(effects, events, texts). Every event: two gods are found, what they think changes, and the countries of their faiths read it."""
    texts, events, effects, names = {}, [], [], []
    for n, (name, e) in enumerate(event_list().items(), 1):
        if not possible(world, e):
            continue
        names.append(name)
        if "tie" in e:
            find = block("random_list", *(block("1", f"{key(a)} = {{ save_scope_as = fu_first }}", f"{key(b)} = {{ save_scope_as = fu_second }}",
                                                "set_local_variable = { name = fu_found_pair value = yes }") for a, b in pairs(world, e)))
        else:
            least, most = {"friends": (40, 100), "enemies": (-100, -40), "strangers": (-15, 15)}[e["feel"]]
            find = block("while", "count = 40", "limit = { NOT = { has_local_variable = fu_found_pair } }",
                         "random_in_global_list = { variable = fu_gods save_scope_as = fu_first }",
                         "random_in_global_list = { variable = fu_gods limit = { NOT = { this = scope:fu_first } } save_scope_as = fu_second }", "fu_read_feelings = yes",
                         block("if", f"limit = {{ global_var:fu_felt_there >= {least} global_var:fu_felt_there <= {most} }}", "set_local_variable = { name = fu_found_pair value = yes }"))
        effects.append(block(
            f"fu_between_{name}", "remove_local_variable = fu_found_pair", find, block(
                "if", "limit = { has_local_variable = fu_found_pair }", "remove_local_variable = fu_found_pair",
                f'debug_log = "FU_BETWEEN|[GetDateString]|{name}"',
                f"fu_change_opinion = {{ amount = {e['change'][0]} }}", "fu_turn_round = yes", f"fu_change_opinion = {{ amount = {e['change'][1]} }}", "fu_turn_round = yes",
                f"fu_between_gods_told = {{ event = fu_between.{n} }}")))
        events.append(block(
            f"fu_between.{n}", "type = country_event", f"title = fu_between_{name}_title", f"desc = fu_between_{name}_desc",
            f"outcome = {'positive' if sum(e['change']) > 0 else 'negative'}", "illustration_tags = { 10 = exterior }", "immediate = { fu_our_god_of_two = yes }",
            block("option", "name = fu_between_mend", "trigger = { fu_has_favour = { amount = 10 } }", "fu_pay_favour = { amount = 10 }", "fu_mend_or_fan = { amount = 12 }", "ai_chance = { base = 30 }"),
            block("option", "name = fu_between_side", "fu_take_side_of_ours = yes", "ai_chance = { base = 30 }"),
            block("option", "name = fu_between_nothing", "custom_tooltip = fu_between_nothing_tt", "ai_chance = { base = 40 }")))
        texts |= {f"fu_between_{name}_title": e["title"], f"fu_between_{name}_desc": e["text"]}
    effects.append(block("fu_something_between_gods", block("random_list", *(f"1 = {{ fu_between_{name} = yes }}" for name in names))))
    return effects, ["namespace = fu_between", *events], texts


def problems(world):
    out = []
    for name, e in event_list().items():
        out += [f"{name}: {k} is not in both languages" for k in ("title", "text") if set(e.get(k) or {}) != {"en", "ru"}]
        out += [f"{name}: needs a tie or a feeling"] if ("tie" in e) == ("feel" in e) else []
        out += [f"{name}: changes nothing"] if len(e["change"]) != 2 or not any(e["change"]) else []
        for lang in ("en", "ru"):
            out += [f"{name}: {god} is not named in {lang}" for god in ("FIRST", "SECOND") if god not in e["text"][lang]]
    return out


def files(world):
    gods = [g["id"] for g in world["gods"]]
    effects, events, texts = event_script(world)
    say = lambda text: text.replace("FIRST", "[SCOPE.sGod('fu_first').GetNameWithNoTooltip]").replace("SECOND", "[SCOPE.sGod('fu_second').GetNameWithNoTooltip]")  # noqa: E731
    texts = {k: {lang: say(text) for lang, text in t.items()} for k, t in texts.items()}       # a copy: the table stays as it is
    return {f"{C}/scripted_effects/fu_rift_world.txt": join(["# Written by tools/riftbook.py: what the gods think of each other.", *feelings(gods, numbers()), *schism(world), *effects]),
            "in_game/events/fu_between.txt": join(events), **loc_file("fu_between", texts)}
