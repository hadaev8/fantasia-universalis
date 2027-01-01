import copy

import pytest
import religion
from paths import MOD_SRC

KNOWN = religion.aspects()
MIGHTY, MIRACLES, PLACES, BEHAVIOUR, CUSTOMS, EVENTS, MARKS = (
    religion.load(x) for x in ("mighty", "miracles", "holy_places", "behaviour", "customs", "events", "marks"))
MODIFIERS = religion.load("religious_modifiers")


def test_the_modifiers_are_in_order():
    assert religion.modifier_problems(MODIFIERS) == []


@pytest.mark.parametrize("change, said", [
    (lambda d: d["spheres"].pop("war"), "war: no religious modifier"),
    (lambda d: d["spheres"]["war"].update(towards="innovative"), "the pull innovative stands 2 times"),
    (lambda d: d["spheres"]["paths"].update(towards="outward"), "paths: outward is not open from the start"),
    (lambda d: d["spheres"]["war"].update(number=["army_initiative", 0.1]), "the number army_initiative stands 2 times"),
])
def test_mistakes_in_the_modifiers_are_named(change, said):
    data = copy.deepcopy(MODIFIERS)
    change(data)
    assert said in religion.modifier_problems(data)


def test_unknown_modifiers_are_named():
    assert "war: no modifier land_morale_modifier" in religion.modifier_problems(MODIFIERS, {"monthly_towards_belligerent"})


def test_the_heaviest_sphere_gives_the_number():
    # Nature costs 1, Knowledge 0.8
    assert religion.modifier(["nature", "knowledge"], KNOWN, MODIFIERS) == {"land_unit_attrition": -0.1, "monthly_towards_humanist": 0.05}
    # one sphere gives both
    assert religion.modifier(["war"], KNOWN, MODIFIERS) == {"land_morale_modifier": 0.025, "monthly_towards_belligerent": 0.05}


def test_equal_spheres_go_by_the_number_of_the_aspect():
    a, b = sorted(("craft", "war"), key=lambda x: KNOWN[x]["number"])
    assert religion.two_spheres([b, a], KNOWN) == (KNOWN[a]["sphere"], KNOWN[b]["sphere"])


def test_head_and_patron():
    war, peace = ["war"], ["peace"]
    assert religion.of_country(war, war, KNOWN, MODIFIERS) == {"land_morale_modifier": 0.05, "monthly_towards_belligerent": 0.1}
    both = religion.of_country(war, peace, KNOWN, MODIFIERS)
    assert both == {"land_morale_modifier": 0.025, "improve_relation_impact": 0.1}  # the pulls cancel out


def test_the_mighty_miracles_are_in_order():
    assert religion.mighty_problems(MIGHTY, KNOWN, MIRACLES) == []


@pytest.mark.parametrize("change, said", [
    (lambda d: d["aspects"].pop("rust"), "rust: no twist"),
    (lambda d: d["aspects"].update(rust="later"), "twist later twice in death"),
    (lambda d: d["spheres"]["war"]["sizes"].pop(), "war: a size for each age is missing"),
    (lambda d: d["spheres"]["order"].update(commands=["change_control"]), "order: a bigger copy of a plain miracle of the sphere"),
    (lambda d: d["twists"]["gold"].update(does="Costs a few coins"), "twist gold: does is vague: a few"),
    (lambda d: d["spheres"]["war"]["name"].update(en="By the Coats"), "the name By the Coats stands 2 times"),
])
def test_mistakes_in_the_mighty_miracles_are_named(change, said):
    data = copy.deepcopy(MIGHTY)
    change(data)
    assert said in religion.mighty_problems(data, KNOWN, MIRACLES)


def test_two_gods_of_one_sphere_offer_different_things():
    for sphere in MIGHTY["spheres"]:
        twists = [t for a, t in MIGHTY["aspects"].items() if KNOWN[a]["sphere"] == sphere]
        assert len(twists) == len(set(twists)) > 0


def test_the_holy_places_are_in_order():
    assert religion.place_problems(PLACES) == []


@pytest.mark.parametrize("change, said", [
    (lambda d: d["sites"]["types"].pop("fate"), "fate: 0 types of holy site, not 1"),
    (lambda d: d["sites"]["types"].update(fate=["local_levy_size_modifier", 0.1]), "fate: a site of importance 5 gives 50%, more than 40%"),
    (lambda d: d["sites"]["types"].update(war=["local_levy_size_modifier", 0.05]), "war: 2 types of holy site, not 1"),
    (lambda d: d["sites"]["opens"]["order"].update(ai="Builds it"), "order: no computer takes a building by itself, so the script has to give it"),
    (lambda d: d["sites"]["covers"].pop(5), "a site needs what it covers for each importance"),
    (lambda d: d["buildings"]["temple"].update(covers="region"), "temple: covers region"),
    (lambda d: d["reach"].update(land="Some land"), "reach: land is vague: Some"),
])
def test_mistakes_in_the_holy_places_are_named(change, said):
    data = copy.deepcopy(PLACES)
    change(data)
    assert said in religion.place_problems(data)


def test_the_behaviour_is_in_order():
    assert religion.behaviour_problems(BEHAVIOUR, religion.aspects()) == []


@pytest.mark.parametrize("change, said", [
    (lambda d: d["spheres"]["war"]["likes"].pop(), "war: not 3 likes and 2 dislikes"),
    (lambda d: d["demands"].pop("rust"), "rust: no task"),
    (lambda d: d["demands"].update(rust=["court", ""]), "rust: court needs a number"),
    (lambda d: d["demands"].update(rust=["war", 3]), "rust: war takes no number"),
    (lambda d: d["demands"].update(rust=["rite", "outward"]), "rust: outward is not open from the start"),
    (lambda d: d["demands"].update(water=["gold", 1]), "task ship is not used"),
])
def test_mistakes_in_the_behaviour_are_named(change, said):
    data = copy.deepcopy(BEHAVIOUR)
    change(data)
    assert said in religion.behaviour_problems(data, religion.aspects())


def test_a_year_of_deeds_stays_within_its_limits():
    assert religion.deeds(BEHAVIOUR) == 1
    assert religion.deeds(BEHAVIOUR, likes=4, monastery=True, sites=5, book=["fulfilled"] * 3) == 4.5
    assert religion.deeds(BEHAVIOUR, dislikes=3, book=["caught"]) == -1.5            # a god can come to hate a country


def test_a_god_of_two_spheres_takes_one_line_from_the_second():
    known, spheres = religion.aspects(), BEHAVIOUR["spheres"]
    likes, dislikes = religion.lines_of(["war"], known, BEHAVIOUR)
    assert (len(likes), len(dislikes)) == (3, 2)
    likes, dislikes = religion.lines_of(["life", "gossip"], known, BEHAVIOUR)
    assert (len(likes), len(dislikes)) == (4, 3)
    assert likes[-1] == spheres[religion.two_spheres(["life", "gossip"], known)[1]]["likes"][0]["does"]


def test_the_customs_are_in_order():
    assert religion.custom_problems(CUSTOMS, religion.load("religious_modifiers")) == []


@pytest.mark.parametrize("change, said", [
    (lambda c, d: c.pop("faces_of_ash"), "death: 4 customs, not 5"),
    (lambda c, d: c["faces_of_ash"].update(gives={"court_spending_efficiency": "medium"}), "death: two customs with the main gain court_spending_efficiency"),
    (lambda c, d: c["faces_of_ash"].update(gives={"peasants_estate_max_tax": "medium"}), "faces_of_ash: no size for peasants_estate_max_tax"),
    (lambda c, d: c["faces_of_ash"].update(pulls=["naval", "land"]), "faces_of_ash: pulls to both sides of a value"),
    (lambda c, d: c["it_sprouted_here"].update(gives={"global_monthly_food_modifier": "small"}),
     "it_sprouted_here: its main gain is the religious modifier of its own sphere"),
    (lambda c, d: c["weather_answerer"].update(gives={"discipline": "medium"}), "discipline: a country can get 0.075, more than 0.05"),
    (lambda c, d: c["cradle_lots"].pop("opens"), "cradle_lots: gives nothing or pulls nowhere"),
    (lambda c, d: c["cradle_lots"]["opens"].update(kind="disaster"), "cradle_lots: unknown kind of reward disaster"),
    (lambda c, d: c["law_by_chorus"]["opens"].update(does="Many things"), "law_by_chorus: does is vague: Many"),
    (lambda c, d: d["opinions"]["like"].append([16, 18]), "customs [16, 18] stand twice in the opinions"),
])
def test_mistakes_in_the_customs_are_named(change, said):
    data = copy.deepcopy(CUSTOMS)
    change(data["customs"], data)
    assert said in religion.custom_problems(data, religion.load("religious_modifiers"))


def test_a_cost_is_the_gain_with_the_other_sign():
    effects = religion.effects_of(CUSTOMS["customs"]["debts_die_too"], CUSTOMS)
    assert effects == {"peasants_estate_target_satisfaction": 0.05, "bank_interest": 0.01}


def test_the_events_are_in_order():
    assert religion.event_problems(EVENTS) == []


@pytest.mark.parametrize("change, said", [
    (lambda e: e.pop("foundling"), "growth: 4 events, not 5 or 6"),
    (lambda e: e["tree_in_the_hall"]["options"].pop(), "tree_in_the_hall: 1 options, not 2 or 3"),
    (lambda e: [o.pop("price") for o in e["foundling"]["options"][::2]], "foundling: more than one option without a price"),
    (lambda e: [o.update(commands=["add_gold"]) for o in e["foundling"]["options"]], "foundling: moves only numbers"),
    (lambda e: e["province_on_a_coin"].pop("heavy"), "province_on_a_coin: heavy is missing"),
    (lambda e: e["foundling"].update(heavy=True), "foundling: heavy is wrong"),
    (lambda e: e["foundling"]["options"][0].update(gain="Some gold"), "foundling 1: gain is vague: Some"),
    (lambda e: e["foundling"]["options"][0].update(gain="Gold: 40 months"), "foundling 1: 40 months of gold, more than 30"),
])
def test_mistakes_in_the_events_are_named(change, said):
    data = copy.deepcopy(EVENTS)
    change(data["events"])
    assert said in religion.event_problems(data)


def marks_wrong(marks=MARKS, events=EVENTS):
    return religion.mark_problems(marks, MODIFIERS, events, religion.modifier_kinds())


def test_the_marks_are_in_order():
    assert marks_wrong() == []


@pytest.mark.parametrize("change, said", [
    (lambda m: m.pop("war"), "war: no mark"),
    (lambda m: m["war"].update(category="health"), "war: a trait of the category health does not work for the role general"),
    (lambda m: m["change"].pop("deed"), "change: does nothing"),
    (lambda m: m["fate"].pop("hook"), "fate: no hook for what the script does"),
    (lambda m: m["war"].update(modifier={"siege_ability": 0.1}), "two marks have the main gain siege_ability"),
    (lambda m: m["war"].update(modifier={"land_morale_modifier": 0.05}), "war: has the religious modifier of its own sphere"),
    (lambda m: m["knowledge"].update(modifier={"research_speed_modifier": 0.1}), "knowledge: research_speed_modifier 0.1 is above 0.05"),
    (lambda m: m["war"].update(deed="Wins many battles"), "war: deed is vague: many"),
    (lambda m: m["war"].update(event="foundling"), "war: foundling is no event of its sphere"),
])
def test_mistakes_in_the_marks_are_named(change, said):
    data = copy.deepcopy(MARKS)
    change(data["marks"])
    assert said in marks_wrong(data)


def test_a_mark_comes_from_its_own_event_only():
    events = copy.deepcopy(EVENTS)
    events["events"]["foundling"]["options"][1]["gain"] += ", with the mark of war"
    assert {"war: 2 events give its mark, not 1", "foundling: gives the mark of war, which belongs to another event", "foundling: gives a mark without add_trait"} <= set(marks_wrong(events=events))


def test_a_mark_works_on_what_its_role_can_reach():
    data = copy.deepcopy(MARKS)
    data["marks"]["growth"]["modifier"] = {"siege_ability": 0.1}
    if religion.modifier_kinds():
        assert "growth: siege_ability is of the kind Unit, not Character" in marks_wrong(data)


def test_monasteries_are_ordinary_buildings():
    """The player builds them in the window of buildings, as many as they like; so does the computer (1.1.2027)."""
    common = MOD_SRC / "play/in_game/common"
    text = (common / "building_types/fu_miracles.txt").read_text(encoding="utf-8-sig")
    for name in ("fu_monastery", "fu_monastery_abroad"):
        body = text[text.index(f"\n{name} = {{"):].split("\n}\n")[0]
        assert "always = no" not in body and "is_ai" not in body, name
        assert "price = fu_monastery_price" in body and "ai_construct_weight = fu_wants_monastery" in body, name
        assert "is_capital" not in body, name                # only its favour hangs on the capital
    assert "religious_influence = 20" in (common / "prices/fu_play.txt").read_text(encoding="utf-8-sig")
    assert "fu_found_" not in (common / "generic_actions/fu_monasteries.txt").read_text(encoding="utf-8-sig")
    weights = (common / "script_values/fu_monasteries.txt").read_text(encoding="utf-8-sig")
    assert weights.count("value = -1000") == 2                    # a weight of 0 does not stop the computer
