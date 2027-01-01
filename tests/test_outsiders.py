"""Necromancers, vampires and customs (PLAN 6.8 to 6.9a): the tables, and that the script fits them."""
import re
from collections import Counter

import pytest

import bloodbook
import export
import movebook
import playworld
from paths import GAME_DIR, MOD_SRC

pytestmark = pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")


@pytest.fixture(scope="module")
def data():
    return export.load(1)


@pytest.fixture(scope="module")
def world(data):
    return playworld.world_now(data)


def test_the_tables_have_no_mistakes():
    assert movebook.problems() == [] and bloodbook.problems() == []


def test_every_movement_has_a_trait_a_value_and_two_buttons():
    script, buttons, window = movebook.script(), movebook.buttons(), movebook.window()
    for m in movebook.table()["movements"]:
        assert f"fu_mv_{m} " in script and f"trait:fu_of_{m}" in script
        for rite in ("campaign", "purge"):
            assert f"fu_{rite}_{m} = {{" in buttons and f"GetScriptedGui('fu_{rite}_{m}').Execute" in window
    assert window.count("{") == window.count("}")


def test_the_shield_of_a_republic_follows_the_rule_of_300():
    assert "subtract = 300 divide = 3 min = 0 multiply = -1 add = 100" in movebook.script()


def test_the_estate_of_the_vampires_has_its_name_before_all_others():
    text = bloodbook.estate_names()
    for e in ("nobles", "burghers", "clergy"):
        body = text[text.index(f"\n{e}_estate = {{"):]
        assert re.search(r"localization_key = (\w+)", body)[1] == f"fu_blood_{e}"


def test_a_privilege_belongs_to_the_estate_that_rules():
    made = bloodbook.privileges()
    assert len(made) == 12 and Counter(e for e, *_ in made.values()) == {"nobles": 4, "burghers": 4, "clergy": 4}
    assert all("{" not in m for _, mods, *_ in made.values() for m in mods)
