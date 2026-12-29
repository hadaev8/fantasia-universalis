import copy

import pytest
import religion

KNOWN = religion.aspects()
MIGHTY, MIRACLES, PLACES = (religion.load(x) for x in ("mighty", "miracles", "holy_places"))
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
    (lambda d: d["sites"]["types"].pop("fate"), "fate: no type of holy site"),
    (lambda d: d["sites"]["types"].update(war=["local_levy_size_modifier", 0.1]), "war: a site of importance 5 gives 50%, more than 40%"),
    (lambda d: d["sites"]["covers"].pop(5), "a site needs what it covers for each importance"),
    (lambda d: d["buildings"]["temple"].update(covers="region"), "temple: covers region"),
    (lambda d: d["reach"].update(land="Some land"), "reach: land is vague: Some"),
])
def test_mistakes_in_the_holy_places_are_named(change, said):
    data = copy.deepcopy(PLACES)
    change(data)
    assert said in religion.place_problems(data)
