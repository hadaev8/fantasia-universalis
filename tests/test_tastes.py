"""Tastes of races and faiths (PLAN 6.9b): the table, the choice of each faith, the limit, and the script."""
import re

import pytest

import content
import custombook
import religion
import tastes
import worldfiles
import worldgen
from paths import GAME_DIR

pytestmark = pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")


@pytest.fixture(scope="module")
def world():
    return worldgen.make_world(1)


def test_the_table_has_no_mistakes():
    assert tastes.problems() == []
    assert len(content.load("tastes")["races"]) == 20


def test_what_people_buy_is_read_from_the_game():
    buys = tastes.household()
    assert buys["tools"] == {**dict.fromkeys(tastes.CLASSES, 0), "laborers": 0.001}
    assert buys["beer"]["nobles"] == pytest.approx(0.0024 * 5 * 2) and buys["beer"]["peasants"] == 0.0024 and not buys["beer"]["tribesmen"]
    assert buys["fruit"]["peasants"] == 0.001                       # half of it, as pop_demands.txt says
    assert "iron" not in buys and tastes.prices()["fur"] == 2


def test_a_faith_wants_what_most_of_its_aspects_want():
    made = {"gods": [{"id": "a", "aspects": ["useful_emptiness", "number_seven", "war"]}, {"id": "b", "aspects": ["war", "craft"]}, {"id": "c", "aspects": ["memory"]}],
            "faiths": [{"id": "one", "gods": ["a"]}, {"id": "two", "gods": ["b"]}, {"id": "three", "gods": ["c"]}, {"id": "four", "gods": ["a", "b"]}, {"id": "five", "gods": ["b", "c"]}]}
    got = tastes.favourites(made, "believers")
    assert got["one"] == "pottery" and "three" not in got
    assert got["two"] == got["five"] == "tools"                     # four of the faiths know war, three know the craft


def test_most_faiths_of_any_world_have_a_taste():
    found = []
    for seed in range(1, 7):
        w = worldgen.make_world(seed)
        _, believers, clergy = tastes.wishes(w)
        found += [f["id"] in believers or f["id"] in clergy for f in w["faiths"]]
    assert sum(found) / len(found) > 0.7


def test_the_world_never_wants_much_more_of_a_good(world):
    """A world where half of the people are goblins who believe in the craft."""
    faith = next(f for f, g in tastes.wishes(world)[1].items())
    good = next(iter(tastes.wishes(world)[1][faith]))
    race = next((r for r, g in tastes.wishes(world)[0].items() if g.get(good, 0) > 1), "goblin")
    cls = max(tastes.CLASSES, key=lambda c: tastes.household()[good][c])
    places = {"x": {"pops": [[cls, 50, race, faith], [cls, 50, "human", "faith_none"]]}}
    full, got = tastes.wishes(world), tastes.of_world(world, places)
    limit = tastes.table()["rules"]["limit"]
    assert tastes.extra(good, got, tastes.people(places)) <= limit or got[1][faith][good] == 1.05
    assert 1 < got[1][faith][good] <= full[1][faith][good] and got[0]["troll"]["medicaments"] == 0.6


def test_tastes_are_in_the_script_of_play_only(world):
    wanted = tastes.of_world(world, {})
    path = "in_game/common/culture_groups/fu_culture_groups.txt"
    with_them, without = worldfiles.race_files(wants=wanted[0]), worldfiles.race_files()
    assert "goods_demand_modifier = {\n\t\ttools = 2\n" in with_them[path] and "goods_demand_modifier" not in without[path]
    creeds = worldfiles.faith_files(world, wants=wanted[1:])["in_game/common/religions/fu_religions.txt"]
    assert len(re.findall(r"^\tgoods_demand_modifier", creeds, re.M)) == len(wanted[1]) and len(re.findall(r"^\tclergy_goods_demand_modifier", creeds, re.M)) == len(wanted[2])
    assert "goods_demand_modifier" not in worldfiles.faith_files(world)["in_game/common/religions/fu_religions.txt"]


def test_the_player_reads_the_taste():
    line = tastes.told({"cloth": 1.5, "medicaments": 0.6}, why={"en": "Why.", "ru": "Почему."})
    assert line == {"en": "Demand for goods: $cloth$ ×1.5, $medicaments$ ×0.6. Why.", "ru": "Спрос на товары: $cloth$ ×1,5, $medicaments$ ×0,6. Почему."}
    assert tastes.told({}, {"books": 2})["en"] == "Demand of the clergy: $books$ ×2."


def test_customs_with_a_taste(world):
    customs = custombook.table()["customs"]
    fond = {k: m for k, c in customs.items() for m in c["costs"] if religion.taste_of(m)}
    assert len(fond) == 10 and len(set(fond.values())) == 10
    effects = religion.effects_of(customs["the_kings_fish"], custombook.table())
    assert effects["global_fish_pop_demand"] == 0.1                 # more, not less
    free = {k for k, c in customs.items() if (k in fond or "craves" in c) and all(religion.taste_of(m) for m in c["costs"])}
    assert free == {"the_first_misuse", "the_kings_fish", "the_soup_census", "the_third_boot"}      # a taste is no price (author, 02.01.2027)
    script = custombook.script(world)
    for g in customs["what_the_god_craves_today"]["craves"]:
        assert f"fu_crave = {{ good = {g} }}" in script["scripted_effects"] and f"fu_craves_{g} = {{" in custombook.craving_modifiers()[0]
        assert f"global_{g}_pop_demand" not in fond.values()
    assert "goods = goods:fish value <= 0" in script["script_values"] and "value > 1.5 }" in script["script_values"]
