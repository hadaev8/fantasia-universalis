"""The long life of elves and undead is a trait of the character (SPEC 6.1), not a bonus of the country."""
import re

import pytest

import build
import content
import peoples
import playworld
import races
from paths import GAME_DIR, MOD_SRC, RUN_DIR

pytestmark = pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")
HOOKS = MOD_SRC / "common/in_game/common/on_action/fu_long_life.txt"


@pytest.fixture(scope="module")
def made():
    return races.long_life()


@pytest.fixture(scope="module")
def hooks():
    return flat(re.sub(r"#[^\n]*", "", HOOKS.read_text(encoding="utf-8")))


def flat(text):
    return " ".join(text.split())


def test_each_race_has_a_trait_with_its_own_number(made):
    text = made["in_game/common/traits/fu_long_life.txt"]
    traits = dict(re.findall(r"^(\w+) = \{(.*?)^\}", text, re.M | re.S))
    assert {k: int(re.search(r"character_life_expectancy = (\d+)", v)[1]) for k, v in traits.items()} == {
        "fu_long_life_elf": 40, "fu_long_life_undead": 1000}
    for race in ("elf", "undead"):
        body = traits[races.life(race)]
        assert re.findall(r"culture_group:(\w+)", body) == [peoples.group(race)] and "category = health" in body
        assert ("character_fertility = -1000" in body) == (race == "undead")        # they do not reproduce (SPEC 7.2)
        assert "chance" not in body         # neither taken away by the game nor given at birth a second time


def test_the_bonus_of_the_country_is_gone():
    every = content.load("races")["races"]
    assert {k: r["modifiers"]["global_life_expectancy"] for k, r in every.items() if "global_life_expectancy" in r["modifiers"]} == {
        "vampire": 40}
    assert not set(content.load("race_traits")["long_life"]["of"]) & {"vampire"}


def test_the_trait_is_given_and_taken_by_the_culture_of_the_character(made):
    text = flat(made["in_game/common/scripted_effects/fu_long_life.txt"])
    for race in ("elf", "undead"):
        key, own = races.life(race), f"culture ?= {peoples.is_of(race)}"
        assert f"limit = {{ NOT = {{ has_trait = {key} }} {own} }} add_trait = trait:{key}" in text
        assert f"limit = {{ has_trait = {key} NOT = {{ {own} }} }} remove_trait = trait:{key}" in text
    assert text.count("add_trait") == text.count("remove_trait") == 2


def test_nobody_is_passed_by(hooks):
    everybody = "every_character = { limit = { is_alive = yes } fu_check_long_life = yes }"
    for hook, body in {"on_game_start": f"every_country = {{ {everybody} }}", "yearly_country_pulse": everybody,
                       "on_character_birth": "scope:character = { fu_check_long_life = yes }",
                       "on_character_created": "fu_check_long_life = yes"}.items():
        ours = re.search(rf"\b{hook} = \{{ on_actions = \{{ (fu_\w+) \}} \}}", hooks)[1]     # added to the game's own, not in its place
        assert f"{ours} = {{ effect = {{ {body} }} }}" in hooks, hook
    assert hooks.count("{") == hooks.count("}")


def test_the_history_and_the_played_world_both_have_it(made):
    assert all("common" in build.BUILDS[name] for name in ("fu_sim", "fu_play"))
    assert made.items() <= races.generate().items()


def test_nobody_dies_at_a_hundred_any_more(made):
    """The game has a limit of its own, and it goes before every trait."""
    limits = made["loading_screen/common/defines/fu_long_life.txt"]
    vanilla = (GAME_DIR / "loading_screen/common/defines/00_defines.txt").read_text(encoding="utf-8-sig")
    group = re.search(r"^NCharacter = \{(.*?)^\}", vanilla, re.M | re.S)[1]
    base = (GAME_DIR / "main_menu/common/static_modifiers/character.txt").read_text(encoding="utf-8-sig")
    born_with = int(re.search(r"character_life_expectancy = (\d+)", base)[1])
    most = max(v["years"] for v in content.load("race_traits")["long_life"]["of"].values())
    found = re.findall(r"(\w+) = (\d+)", limits)
    assert {k for k, _ in found} == {"MAX_CHARACTER_AGE", "MAX_AGE_SETUP_ERROR_LOG"} and limits.startswith("NCharacter = {")
    for name, value in found:
        assert re.search(rf"^\s*{name} = \d+", group, re.M) and int(value) > born_with + most


def test_texts_and_pictures(made):
    for lang, folder in (("en", "english"), ("ru", "russian")):
        text = made[f"main_menu/localization/{folder}/fu_long_life_l_{folder}.yml"]
        texts = dict(re.findall(r'^ (\w+): "(.+)"$', text, re.M))
        keys = [races.life(race) for race in content.load("race_traits")["long_life"]["of"]]
        assert set(texts) == {x for k in keys for x in (k, f"desc_{k}", f"{k}_born_with", f"{k}_die_desc")}
        assert all(bool(re.search("[а-яё]", t)) == (lang == "ru") for t in texts.values())
    for race in ("elf", "undead"):
        assert made[f"{races.ICONS}/{races.life(race)}.dds"][:4] == b"DDS "


def test_the_game_knows_every_word(made, hooks):
    """By its own scripts, and by its own lists where they are at hand."""
    known = "\n".join(f.read_text(encoding="utf-8-sig") for part in ("common/on_action", "common/traits", "common/advances", "common/scripted_effects", "events/character")
                      for f in (GAME_DIR / "in_game" / part).glob("*.txt"))
    script = "\n".join([made["in_game/common/traits/fu_long_life.txt"], made["in_game/common/scripted_effects/fu_long_life.txt"], hooks])
    words = {w for w in re.findall(r"([a-z_]+) \??= ", re.sub(r"\bfu_\w+", "", script))}
    assert {"add_trait", "remove_trait", "has_trait", "every_character", "is_alive", "on_character_birth"} <= words
    assert not {w for w in words if not re.search(rf"\b{w}\s*\??=", known)}
    docs = RUN_DIR / "docs"
    if docs.exists():
        lists = {name: (docs / f"{name}.log").read_text(encoding="utf-8", errors="replace") for name in ("effects", "triggers", "on_actions")}
        assert all(f"## {w}\n" in lists["effects"] for w in ("add_trait", "remove_trait", "every_character", "every_country"))
        assert all(f"## {w}\n" in lists["triggers"] for w in ("has_trait", "is_alive", "has_culture_group"))
        assert all(f"\n{w}:\n" in lists["on_actions"] for w in re.findall(r"(\w+) = \{ on_actions", hooks))


def test_an_export_leaves_the_trait_to_the_start_of_the_game():
    """The setup names only traits of the game; ours are given by on_game_start, also to a world exported before they existed."""
    assert "healthy" in playworld.trait_kinds() and not any(k.startswith("fu_") for k in playworld.trait_kinds())
