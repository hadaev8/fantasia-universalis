"""The long life of elves and undead belongs to the character, by its own culture (SPEC 6.1), not to the country."""
import re

import pytest

import content
import races
import worldfiles
from paths import GAME_DIR

pytestmark = pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")
RACES = content.load("races")["races"]
LONG = {"elf": {"character_life_expectancy": 40}, "undead": {"character_life_expectancy": 1000, "character_fertility": -1000}}


def test_only_elves_and_undead_have_a_bonus_of_the_character():
    assert {k: r["character"] for k, r in RACES.items() if "character" in r} == LONG
    assert {k for k, r in RACES.items() if "global_life_expectancy" in r["modifiers"]} == {"vampire"}


def test_the_culture_group_gives_it():
    text = worldfiles.race_files()["in_game/common/culture_groups/fu_culture_groups.txt"]
    groups = dict(re.findall(r"^fu_(\w+)_group = \{(.*?)^\}", text, re.M | re.S))
    found = {k: re.search(r"character_modifier = \{(.*?)\}", v, re.S) for k, v in groups.items()}
    assert set(found) == set(RACES)
    assert {k: {a: int(b) for a, b in re.findall(r"(\w+) = (-?\d+)", m[1])} for k, m in found.items() if m} == LONG


def test_the_game_knows_these_bonuses_of_a_character():
    info = "".join(f.read_text(encoding="utf-8-sig") for f in (GAME_DIR / "in_game/common/culture_groups").glob("*.info"))
    assert "character_modifier" in info
    known = "".join(f.read_text(encoding="utf-8-sig") for f in (GAME_DIR / "main_menu/common/modifier_type_definitions").glob("*.txt"))
    for name in {m for one in LONG.values() for m in one}:
        body = re.search(rf"^{name}\s*=\s*\{{(.*?)^\}}", known, re.M | re.S)[1]
        assert re.search(r"category\s*=\s*character\b", body), name


def test_nobody_dies_at_a_hundred_any_more():
    """The game has a limit of its own, and it goes before every bonus."""
    limits = races.generate()["loading_screen/common/defines/fu_long_life.txt"]
    vanilla = (GAME_DIR / "loading_screen/common/defines/00_defines.txt").read_text(encoding="utf-8-sig")
    group = re.search(r"^NCharacter = \{(.*?)^\}", vanilla, re.M | re.S)[1]
    base = (GAME_DIR / "main_menu/common/static_modifiers/character.txt").read_text(encoding="utf-8-sig")
    born_with = int(re.search(r"character_life_expectancy = (\d+)", base)[1])
    found = re.findall(r"(\w+) = (\d+)", limits)
    assert {k for k, _ in found} == {"MAX_CHARACTER_AGE", "MAX_AGE_SETUP_ERROR_LOG"} and limits.startswith("NCharacter = {")
    for name, value in found:
        assert re.search(rf"^\s*{name} = \d+", group, re.M) and int(value) > born_with + 1000
