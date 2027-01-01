"""Events of the spheres (tools/spherebook.py) and the descriptions of the gods (worlds/<seed>/gods.yaml)."""
import re

import pytest

import content
import export
import godcheck
import playworld
import spherebook
import worldfiles


@pytest.fixture(scope="module")
def world():
    return playworld.world_now(export.load(1))


@pytest.fixture(scope="module")
def made(world):
    return spherebook.files(world)


def test_every_event_has_script_and_texts():
    assert spherebook.problems() == []


def test_brackets_close_and_no_short_word_is_left(made):
    for name, text in made.items():
        assert text.count("{") == text.count("}"), name
        assert not re.search(r"\b(?:EST|DEEDS|MONTHS|MOD|LMOD|CMOD|OP|VAL|CB|SITE|PERSON|SKILLED|MARK|TAKE|FOOD|TRUST|REBELS|REGIMENTS|SAY|REIGN|REIGNDEEDS)\(", text), name
        assert not re.search(r"\b(?:LATER|EACH)_\d", text), name


def test_one_namespace_in_a_file(made):
    for name, text in made.items():
        assert text.count("namespace = ") == (1 if "/events/" in name else 0), name


def test_every_modifier_exists(made):
    there = set(re.findall(r"^(fu_\w+) = \{", made["main_menu/common/static_modifiers/fu_spheres.txt"], re.M))
    used = set(re.findall(r"modifier = (fu_ev_\w+) (?:years|months)", "".join(made.values())))
    assert used and not {m for m in used if m not in there and not m.startswith("fu_ev_land") and not m.startswith("fu_ev_trust")}


def test_a_trial_tries_every_option(world):
    files, chosen = spherebook.files(world, trial=True)
    options = sum(len(e["options"]) for e in content.load("events")["events"].values())
    assert len(chosen) == options == files["in_game/events/fu_spheres_try.txt"].count("FU_TRIED")


def test_straight_leaves_out_chance_and_later():
    assert spherebook.straight("a = 1 random = { chance = 5 b = { c = 2 } } LATER_3 = { d = 1 } e = 2").split() == "a = 1 e = 2".split()


def test_whom_the_event_is_about_is_named():
    text = spherebook.named({"en": "A.", "ru": "А."}, ["ev_land", "ev_army"])
    assert text["en"] == "A.\\nCountry: [SCOPE.sCountry('ev_land').GetName]" and text["ru"].startswith("А.\\nСтрана: ")


def test_gods_are_described():
    assert godcheck.check_gods(1)[0] == []


def test_a_description_belongs_to_its_god():
    god = {"id": "god_01", "name": {"en": "Somebody", "ru": "Кто-то"}}
    assert worldfiles.descriptions({"seed": 1, "gods": [god]}) == {}
    assert worldfiles.descriptions({"gods": [god]}) == {}
