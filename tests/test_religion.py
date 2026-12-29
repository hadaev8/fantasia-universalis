import copy

import pytest
import religion

KNOWN = religion.aspects()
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
