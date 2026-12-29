"""Advances of our own: the table is in order, and the counts are right."""
import copy

import pytest

import advances
import rewards
from religion import load, names

DATA, KINDS, CUSTOMS, RELIGIOUS = (load(n) for n in ("advances", "kinds_of_rewards", "customs", "religious_modifiers"))
NEEDED = advances.keys(load("race_features")["races"], load("people_gifts"), load("past_gifts"), RELIGIOUS, CUSTOMS)


def test_the_table_is_in_order():
    assert advances.problems(DATA, NEEDED, KINDS, names("modifiers", "Tag: ")) == []


@pytest.mark.parametrize("change, said", [
    (lambda d: d["races"].pop("orc"), "races: no advance for orc"),
    (lambda d: d["past"].update(gold=d["past"]["ploughs"]), "past: gold is unknown"),
    (lambda d: d["races"]["orc"].pop(), "races orc: not one advance in each of the ages [3, 5]"),
    (lambda d: d["past"]["ploughs"].update(age=3), "past ploughs 3: not in this age"),
    (lambda d: d["past"]["ploughs"].update(kind="miracle"), "past ploughs 2: unknown kind of reward miracle"),
    (lambda d: d["past"]["ploughs"].update(does="Some more fields"), "past ploughs 2: does is vague: Some"),
    (lambda d: d["past"]["ploughs"].update(kind="number", does="global_monthly_food_modifier +5%"),
     "past ploughs 2: global_monthly_food_modifier has a ceiling for all sources, no advance may add to it"),
    (lambda d: d["deeds"]["siege"].pop("when"), "deeds siege: no `when`"),
    (lambda d: d["goods"]["water"]["goods"].append("wheat"), "the good wheat stands 2 times, not once"),
    (lambda d: d["customs"]["land"]["name"].update(en="Two Teachers"), "the name Two Teachers stands twice"),
    (lambda d: [x.update(kind="number") for x in d["customs"].values()], "22 of 210 are plain numbers"),
])
def test_mistakes_are_named(change, said):
    data = copy.deepcopy(DATA)
    change(data)
    assert said in advances.problems(data, NEEDED, KINDS)


def test_a_raw_good_without_an_advance_is_named():
    assert "the good cheese stands 0 times, not once" in advances.problems(DATA, NEEDED, KINDS, raw_goods=["cheese", "wheat"])


def test_numbers_of_a_text():
    assert advances.numbers("global_food_capacity_modifier +25%, harbor_suitability −0.2 and 5 → 8 levels") == {"global_food_capacity_modifier": 0.25, "harbor_suitability": -0.2}


def small_draw(goods):
    god = {"id": "god_01", "aspects": [next(iter(advances.religion.aspects()))]}
    return {"world": {"countries": {"AAA": {"race": "halfling", "people": 1, "faith": "faith_01_a", "patron": "god_01"}}}, "life_of": {"faith_01_a": "farmers"},
            "made": {"gods": [god], "faiths": [{"id": "faith_01", "head": "god_01", "gods": ["god_01"]}]}, "chosen": {}, "goods": goods, "of_country": {"AAA": ["ploughs"]}}


def test_a_country_gets_one_from_each_source_and_the_sum_counts_all():
    got, sums = advances.of_countries(DATA, small_draw({"halfling_1": "wheat"}), CUSTOMS, RELIGIOUS, 1)
    assert {(3, "races", "halfling"), (5, "races", "halfling"), (2, "past", "ploughs"), (2, "lives", "farmers"), (6, "lives", "farmers"), (4, "goods", "fields")} <= set(got["AAA"])
    assert sum(source == "spheres" for _, source, _ in got["AAA"]) == 1
    assert sum(source == "customs" for _, source, _ in got["AAA"]) >= 1
    assert sums["AAA"]["global_monthly_food_modifier"] >= 0.3


def test_the_page_names_every_advance():
    text = "\n".join(advances.page(DATA, KINDS, []))
    assert all(x["name"]["ru"] in text for _, _, x in advances.entries(DATA))


def test_a_people_with_an_everyday_good_is_drawn_more_often():
    facts = {f"orc_{i}": {"places": [], "all": {f"v{i}"}, "n": 1, "life": rewards.Counter({"traders": 1}), "country": True, "few": False, "ended": 0} for i in range(400)}
    goods = {f"orc_{i}": "wheat" if i % 2 else "silk" for i in range(400)}
    chosen, _ = rewards.people_draw(load("people_gifts"), facts, {}, 1, goods)
    everyday = sum(goods[p] == "wheat" for p in chosen)
    assert everyday > 1.3 * (len(chosen) - everyday)
