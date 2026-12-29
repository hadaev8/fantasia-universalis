import copy

import miracles
import pytest

ASPECTS, DATA = miracles.read()


def test_the_file_is_in_order():
    assert miracles.problems(ASPECTS, DATA) == []


@pytest.mark.parametrize("change, said", [
    (lambda d: d["miracles"].pop("rust"), "rust: no miracle"),
    (lambda d: d["miracles"]["rust"].update(tier="huge"), "rust: tier huge"),
    (lambda d: d["miracles"]["rust"].update(effects=["magic"]), "rust: unknown effect magic"),
    (lambda d: d["miracles"]["life"].update(unasked="help"), "life: a god does nothing great unasked (SPEC 5.6)"),
    (lambda d: d["miracles"]["rust"].update(does="A few walls are gone"), "rust: does is vague: A few"),
    (lambda d: d["miracles"]["rust"]["name"].update(en="One Dry Twig"), "the name One Dry Twig stands 2 times"),
    (lambda d: d["miracles"]["fire"].update(effects=["army_loss"]), "army_loss twice in elements"),
])
def test_mistakes_are_named(change, said):
    data = copy.deepcopy(DATA)
    change(data)
    assert said in miracles.problems(ASPECTS, data)


def test_unknown_commands_are_named():
    wrong = miracles.problems(ASPECTS, DATA, commands={"split_pop"})
    assert "effect road: no command add_road_to" in wrong and not any("split_pop" in w for w in wrong)


def test_a_god_that_does_the_same_twice():
    assert miracles.overlap(["fertility", "fire"], DATA) == ["stores"]
    assert miracles.overlap(["life", "rust"], DATA) == []


def test_only_life_heals():
    assert [a for a, m in DATA["miracles"].items() if "heal" in m["effects"]] == ["life"]


def test_the_page_has_every_miracle():
    page = miracles.page(ASPECTS, DATA, {"rust": 0.1})
    assert all(m["name"]["ru"] in page for m in DATA["miracles"].values()) and "| 43★ |" in page and "| 29 |" in page
