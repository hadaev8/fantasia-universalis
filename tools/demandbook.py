"""What the gods demand (SPEC 5.4, PLAN 6.6): the events, the tasks and their texts, from data/demands.yaml and data/behaviour.yaml.

files() returns {path in the mod: text}. How a task is watched and what an answer does is by hand in mod_src/play (fu_demands.txt).
A country with a demand has fu_demand (flag: aspect), fu_task (flag: kind), fu_task_n (N), and with a task under way fu_task_left (months).
"""
import content
import godplay
import religion
from blocks import block, chain, join, loc_file, static_modifiers

HEAD = "# Written by tools/demandbook.py from data/demands.yaml and data/behaviour.yaml."
BUILDINGS = {"castle": ("castle", "замок"), "tools_guild": ("tool guild", "цех инструментов"), "marketplace": ("marketplace", "рынок"), "granary": ("granary", "амбар"),
             "workshop": ("workshop of any kind", "мастерскую, любую"), "library": ("library", "библиотеку"), "scriptorium": ("scriptorium", "скрипторий"), "temple": ("temple", "храм")}
ESTATES = {"burghers": ("burghers", "горожан"), "nobles": ("nobles", "знати"), "clergy": ("clergy", "духовенства")}
WAYS = {"traditionalist": ("tradition", "традициям"), "communalism": ("communal life", "общинной жизни"), "decentralization": ("decentralization", "децентрализации"),
        "centralization": ("centralization", "централизации"), "traditional_economy": ("the traditional economy", "традиционному хозяйству"),
        "innovative": ("innovation", "новизне"), "spiritualist": ("the spiritual", "духовности"), "individualism": ("individualism", "жизни каждого для себя")}
# kind: (whole, half) in both languages; {n} the number, {h} its half, {b} what is asked for
WORDS = {
    "war": (("Declare war within 3 years, on the strongest neighbour that we may attack", "Declare war within 3 years, on anybody"),
            ("За 3 года объявить войну самому сильному соседу, на которого можно напасть", "За 3 года объявить войну кому угодно")),
    "peace": (("Declare no war for {n} years", "Declare no war for {h} years"), ("{n} лет не объявлять войн", "Не объявлять войн, лет: {h}")),
    "building": (("Build one {b} within 3 years", "Pay half of its price, 25 gold, and build nothing"), ("За 3 года построить {b}", "Отдать половину цены, 25 золота, и ничего не строить")),
    "road": (("Build roads in {n} places within 5 years", "Build roads in {h} places within 5 years"), ("За 5 лет проложить дороги, мест: {n}", "За 5 лет проложить дороги, мест: {h}")),
    "ship": (("Build {n} ships within 3 years", "Build {h} ships within 3 years"), ("За 3 года построить корабли: {n}", "За 3 года построить корабли: {h}")),
    "spies": (("Have a spy network of {n} in a foreign country within 3 years", "Have a spy network of {h} in a foreign country within 3 years"),
              ("За 3 года завести в чужой стране сеть шпионов: {n}", "За 3 года завести в чужой стране сеть шпионов: {h}")),
    "alliance": (("Keep all alliances for {n} years; without one, conclude one within 3 years", "Keep all alliances for {h} years; without one, conclude one within 3 years"),
                 ("Сохранить все союзы, лет: {n}. Если союзов нет, заключить один за 3 года", "Сохранить все союзы, лет: {h}. Если союзов нет, заключить один за 3 года")),
    "gold": (("Pay the income of {n} months today", "Pay the income of {h} months today"), ("Сегодня отдать доход за {n} мес.", "Сегодня отдать доход за {h} мес.")),
    "feast": (("Pay the income of {n} months today; satisfaction of all estates +5%", "Pay the income of {h} months today; only the nobles are invited, satisfaction +5%"),
              ("Сегодня отдать доход за {n} мес., довольство всех сословий +5%", "Сегодня отдать доход за {h} мес., звать только знать, её довольство +5%")),
    "law": (("Change one law within 2 years, at the usual price", "Pay the income of 2 months, and the law stays"), ("За 2 года сменить один закон, по обычной цене", "Отдать доход за 2 мес., и закон останется")),
    "wild": (("No new building and no new town in one wild province of ours for {n} years. It is marked", "No new building and no new town in one wild province of ours for {h} years. It is marked"),
             ("Ничего не строить в одной нашей дикой провинции, лет: {n}. Она отмечена", "Ничего не строить в одной нашей дикой провинции, лет: {h}. Она отмечена")),
    "rite": (("A rite for 10 years: the country is pulled to {b} by 0.1 a month, court costs +5%", "The same rite, for 5 years"),
             ("Обряд на 10 лет: страну тянет к {b} на 0,1 в месяц, расходы на двор +5%", "Тот же обряд, на 5 лет")),
    "minister": (("The god dismisses one minister; the empty chair stands there for {n} years, efficiency of the cabinet −10%", "The same, for half of the time"),
                 ("Бог увольняет одного министра; пустое кресло стоит там, лет: {n}, эффективность кабинета −10%", "То же, но вдвое меньше")),
    "court": (("Prestige −{n} today", "Prestige −{h} today"), ("Сегодня престиж −{n}", "Сегодня престиж −{h}")),
    "estate": (("Satisfaction of the {b} −10% for 5 years", "Satisfaction of the {b} −5% for 5 years"), ("Довольство {b} −10% на 5 лет", "Довольство {b} −5% на 5 лет")),
    "debt": (("Repay one loan within 3 years; without a loan, pay the income of 3 months", "Pay the income of 1.5 months"), ("За 3 года вернуть один заём; без займа отдать доход за 3 мес.", "Отдать доход за 1,5 мес.")),
    "tolerate": (("Let no minister convert anybody for {n} years", "Let no minister convert anybody for {h} years"), ("Не обращать иноверцев силами министров, лет: {n}", "Не обращать иноверцев силами министров, лет: {h}")),
}

SAYS = ("fulfilled", "bargained", "refused", "caught", "counted")          # events fu_voice.1 to 5; help and harm: tools/deedbook.py


def table():
    """{aspect: (task, N or "", name of a thing or "")}"""
    out = {}
    for a, (task, n) in content.load("behaviour")["demands"].items():
        out[a] = (task, n if isinstance(n, int) else "", "" if isinstance(n, int) else n)
    return out


def half(n):
    return f"{n / 2:g}"


def task_texts(task, n, thing):
    """[whole, half], each {en, ru}"""
    names = {**BUILDINGS, **ESTATES, **WAYS}.get(thing, ("", ""))
    out = []
    for part in (0, 1):
        out.append({lang: WORDS[task][i][part].format(n=n, h=(max(1, -(-n // 2)) if task in ("road", "ship") else half(n)) if n != "" else "", b=names[i])
                    for i, lang in enumerate(("en", "ru"))})
    out[1]["ru"] = out[1]["ru"].replace("1.5", "1,5").replace("2.5", "2,5").replace("7.5", "7,5")
    return out


def problems():
    asks, texts, aspects = table(), content.load("demands")["demands"], content.aspects()
    out = [f"{a}: no task" for a in aspects if a not in asks] + [f"{a}: no text" for a in aspects if a not in texts] + [f"{a}: unknown aspect" for a in asks if a not in aspects]
    out += [f"{a}: unknown task {t}" for a, (t, _, _) in asks.items() if t not in WORDS]
    out += [f"{a}: unknown {t} {x}" for a, (t, _, x) in asks.items() if x and x not in {"building": BUILDINGS, "estate": ESTATES, "rite": WAYS}.get(t, {})]
    return out


def possible(task, thing):
    """Triggers of the country: could it do this at all?"""
    return {"war": "save_temporary_scope_as = fu_asked any_neighbor_country = { fu_may_be_attacked = yes }", "peace": "", "road": "any_owned_location = { count >= 8 fu_without_road = yes }", "ship": "any_port_in_country = { count >= 1 }", "law": "num_locations > 0",
            "building": "any_owned_location = { fu_workshop_can_stand = yes }" if thing == "workshop" else f"any_owned_location = {{ can_build_building = building_type:{thing} }}",
            "wild": "any_owned_location = { location_rank = location_rank:rural_settlement fu_wild_wood = yes }", "minister": "any_cabinet = { exists = cabinet_member }",
            "spies": "any_known_country = { count > 1 }"}.get(task, "")


def files(world):
    asks, texts = table(), content.load("demands")["demands"]
    names = list(content.aspects())
    number = {a: i + 1 for i, a in enumerate(names)}
    events, words, mods = [HEAD, "namespace = fu_demand"], {}, {}
    for a in names:
        task, n, thing = asks[a]
        whole, part = task_texts(task, n, thing)
        words |= {f"fu_demand_{a}": texts[a], f"fu_demand_{a}_whole": whole, f"fu_demand_{a}_half": part}
        events.append(block(
            f"fu_demand.{number[a]}", "type = country_event", "title = fu_demand_title", f"desc = fu_demand_{a}", "outcome = neutral", "illustration_tags = { 10 = exterior }",
            block("option", "name = fu_demand_comply", f"custom_tooltip = fu_demand_{a}_whole", "custom_tooltip = fu_demand_comply_does", "hidden_effect = { fu_comply = yes }"),
            block("option", "name = fu_demand_bargain", "trigger = { fu_has_favour = { amount = 20 } }", f"custom_tooltip = fu_demand_{a}_half", "custom_tooltip = fu_demand_bargain_does", "hidden_effect = { fu_bargain = yes }"),
            block("option", "name = fu_demand_refuse", "custom_tooltip = fu_demand_refuse_does", "hidden_effect = { fu_refuse_demand = yes }"),
            block("option", "name = fu_demand_pretend", "custom_tooltip = fu_demand_pretend_does", "hidden_effect = { fu_pretend = yes }")))
    for e in ESTATES:
        name = {"en": "The God Looked at the " + e.capitalize(), "ru": "Бог посмотрел на них косо"}
        for key, v in (("whole", -0.1), ("half", -0.05)):
            mods[f"fu_task_estate_{e}_{key}"] = ("country", name, {"en": "A demand of the god.", "ru": "Требование бога."}, {f"{e}_estate_target_satisfaction": v})
    for w in WAYS:
        mods[f"fu_task_rite_{w}"] = ("country", {"en": "A Rite", "ru": "Обряд"}, {"en": "Everybody has to hum.", "ru": "Все должны подпевать."}, {f"monthly_towards_{w}": 0.1, "court_spending_efficiency": -0.05})
    mods["fu_task_empty_chair"] = ("country", {"en": "An Empty Chair", "ru": "Пустое кресло"}, {"en": "Everybody bows to it, just in case.", "ru": "Ему на всякий случай кланяются."}, {"country_cabinet_efficiency": -0.1})
    script, more = static_modifiers(mods)
    words |= more
    # --- which demand: one of the aspects of the patron that has not come yet and can be done
    choose = [block("if", f"limit = {{ scope:fu_god = {godplay.key(g['id'])} }}", *(
        block("if", f"limit = {{ NOT = {{ is_target_in_variable_list = {{ name = fu_demands_had target = flag:{a} }} }} {possible(asks[a][0], asks[a][2])} }}",
              f"add_to_local_variable_list = {{ name = fu_can_be_asked target = flag:{a} }}") for a in g["aspects"])) for g in world["gods"]]
    note = [block("if", f"limit = {{ var:fu_demand = flag:{a} }}", f"set_variable = {{ name = fu_task value = flag:{t} }}", f"set_variable = {{ name = fu_task_n value = {n if n != '' else 1} }}",
                  f"set_variable = {{ name = fu_task_thing value = flag:{x} }}" if x else "remove_variable = fu_task_thing") for a, (t, n, x) in asks.items()]
    ask = [block("if", f"limit = {{ var:fu_demand = flag:{a} }}", f"trigger_event_non_silently = {{ id = fu_demand.{number[a]} }}") for a in names]
    of_thing = lambda things, line: chain([block("if", f"limit = {{ var:fu_task_thing ?= flag:{x} }}", line(x)) for x in things])  # noqa: E731
    effects = [
        HEAD, "# The time of a task: fu_task_n years. The game takes no formula for the life of a variable.",
        block("fu_start_task_time", *chain([block("if", f"limit = {{ var:fu_task_n >= {n / 2:g} }}", f"set_variable = {{ name = fu_task_time value = yes months = {6 * n} }}")
                                            for n in range(60, 0, -1)])),
        "# this = country, scope:fu_god = its patron: fills the local list fu_can_be_asked", block("fu_look_for_demands", *chain(choose)),
        "# this = country with fu_demand", block("fu_note_task", *chain(note)), block("fu_ask_the_player", *chain(ask)),
        block("fu_task_of_estate", *of_thing(ESTATES, lambda x: block("if", "limit = { has_variable = fu_demand_half }", f"add_country_modifier = {{ modifier = fu_task_estate_{x}_half years = 5 mode = add_and_extend }}")
                                             + "\n" + block("else", f"add_country_modifier = {{ modifier = fu_task_estate_{x}_whole years = 5 mode = add_and_extend }}"))),
        block("fu_task_of_rite", *of_thing(WAYS, lambda x: block("if", "limit = { has_variable = fu_demand_half }", f"add_country_modifier = {{ modifier = fu_task_rite_{x} years = 5 mode = add_and_extend }}")
                                           + "\n" + block("else", f"add_country_modifier = {{ modifier = fu_task_rite_{x} years = 10 mode = add_and_extend }}"))),
        "# this = country of the computer: it builds what it promised, for 50 gold",
        block("fu_computer_builds", *of_thing([b for b in BUILDINGS if b != "workshop"], lambda b: block(
            "ordered_owned_location", f"limit = {{ can_build_building = building_type:{b} }}", "order_by = population", f"change_building_level_in_location = {{ building = building_type:{b} value = 1 }}",
            "owner = { add_gold = -50 }")),
              block("if", "limit = { var:fu_task_thing ?= flag:workshop }", block(
                  "ordered_owned_location", "limit = { any_buildings_in_location = { fu_workshop = yes is_max_level = no } }", "order_by = population",
                  "random_buildings_in_location = { limit = { fu_workshop = yes is_max_level = no } change_building_level = 1 }", "owner = { add_gold = -50 }")))]
    # --- the voices
    known, voices = religion.aspects(), content.load("voices")["voices"]
    sphere = {g["id"]: religion.two_spheres(g["aspects"], known)[0] for g in world["gods"]}
    effects += ["# this = country, scope:fu_god: whose voice speaks", block("fu_find_voice", *chain([block(
        "if", f"limit = {{ scope:fu_god = {godplay.key(i)} }}", f"set_variable = {{ name = fu_voice value = flag:{s} days = 60 }}") for i, s in sphere.items()]))]
    events.append("namespace = fu_voice")
    for n, what in enumerate(SAYS, 1):
        words |= {f"fu_voice_{s}_{what}": voices[s][what] for s in voices}
        events.append(block(f"fu_voice.{n}", "type = country_event", f"title = fu_voice_title_{what}", block("desc", block("first_valid", *(
            f"triggered_desc = {{ trigger = {{ has_variable = fu_voice var:fu_voice = flag:{s} }} desc = fu_voice_{s}_{what} }}" for s in voices))),
            f"outcome = {'positive' if what in ('fulfilled', 'counted') else 'neutral' if what == 'bargained' else 'negative'}", "illustration_tags = { 10 = exterior }",
            block("option", "name = fu_told_so", f"custom_tooltip = fu_voice_{what}_does")))
    effects.append(block("fu_say_about_demand", block("if", "limit = { is_ai = no }", "var:fu_patron = { save_scope_as = fu_god }", "fu_find_voice = yes", "fu_say_$what$ = yes")))
    effects += [block(f"fu_say_{what}", f"trigger_event_non_silently = {{ id = fu_voice.{n} }}") for n, what in enumerate(SAYS, 1)]
    count = [HEAD, "# this = country with a task: how many of them it has", block(
        "fu_buildings_of_task", "value = 0", *chain([block("if", f"limit = {{ var:fu_task_thing ?= flag:{b} }}", block(
            "every_owned_location", block("every_buildings_in_location", "limit = { fu_workshop = yes }" if b == "workshop" else f"limit = {{ building_type = building_type:{b} }}", "add = building_level")))
            for b in BUILDINGS]))]
    c = "in_game/common"
    return {"in_game/events/fu_demands.txt": join(events), f"{c}/scripted_effects/fu_demands_world.txt": join(effects), f"{c}/script_values/fu_demands_world.txt": join(count),
            "main_menu/common/static_modifiers/fu_demands.txt": script, **loc_file("fu_demands", words)}

