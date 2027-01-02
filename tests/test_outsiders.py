"""Necromancers, vampires and customs (PLAN 6.8 to 6.9a): the tables, and that the script fits them."""
import re
from collections import Counter

import pytest

import bloodbook
import custombook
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
    assert movebook.problems() == [] and bloodbook.problems() == [] and custombook.problems() == []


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


def test_a_faith_offers_customs_of_its_own_spheres(world):
    import spherebook
    can, customs, spheres = custombook.offers(world), custombook.table()["customs"], spherebook.spheres_of(world)
    for f in world["faiths"]:
        groups = Counter(customs[k]["group"] for k in can[f["id"]])
        mine = set().union(*(spheres[g] for g in f["gods"]))
        assert set(groups) == mine | {f["lifestyle"]} and groups[f["lifestyle"]] == 2
        assert len({groups[s] for s in mine}) == 1 and len(can[f["id"]]) >= 12
    assert len(can["faith_blood"]) == 4 and "faith_apostate" not in can


def test_every_country_starts_with_a_custom_and_neighbours_in_faith_differ(data, world):
    start, can = custombook.at_start(data, world), custombook.offers(world)
    assert custombook.at_start(data, world) == start
    assert {t for t, c in data["countries"].items() if c["faith"] != "faith_apostate"} == set(start)
    assert all(k in can[data["countries"][t]["faith"]] for t, k in start.items())
    for faith, n in Counter(c["faith"] for c in data["countries"].values()).items():
        if n >= 20:
            found = Counter(start[t] for t in start if data["countries"][t]["faith"] == faith)
            assert len(found) >= 5 and found.most_common(1)[0][1] <= n / 2, faith
    assert all(data["countries"][t]["government"]["type"] == "monarchy" for t, k in start.items() if k == "cradle_lots")


def test_a_governor_needs_two_cities_and_most_remember_a_ruler(data, world):
    start, room, memory = custombook.at_start(data, world), custombook.two_governors(data), custombook.remembered(data)
    assert room and {t for t, k in start.items() if k == "door_kin"} <= room
    assert len(memory) > 1000 and all(len(x) == 3 and max(x) <= 100 for x in memory.values())
    text = "\n".join(custombook.first_day(data, world))
    assert text.index("fu_last_adm") < text.index("fu_take_custom")


def test_a_pull_to_the_side_where_the_country_stands_is_likelier():
    custom = {"pulls": ["centralization"]}
    pair = "centralization_vs_decentralization"
    assert [custombook.weight(custom, {pair: v}) for v in (-50, 0, 50)] == [2, 1, 0.5]


def test_opinions_go_both_ways_except_for_one_kind():
    think = custombook.opinions()
    assert think[2][4] == think[4][2] == -10 and think[9][41] == think[41][9] == 5
    assert think[3][64] == -5 and 3 not in think[64]


def test_the_actions_of_the_game_have_our_prices():
    import vanilla
    text = vanilla.make(None, "fu_play")["files"]["in_game/common/generic_actions/general_religion.txt"]
    for word in ("fu_custom_taken", "fu_custom_dropped", "fu_custom_exchanged", "fu_take_custom", "fu_drop_custom", "fu_weight_of_custom", "fu_custom_slot_free", "ai_will_do = { add = fu_custom_drop }"):
        assert word in text, word
    assert "aspect_inti" not in text


def test_what_a_custom_opens_is_in_the_script():
    for key, folder in {"law_by_chorus": "estate_privileges", "two_laws_for_everything": "laws", "the_enemy_teaches": "unit_abilities", "the_listening_wage": "cabinet_actions",
                        "the_boat_in_the_attic": "levies"}.items():
        assert f"fu_cu_{key}" in (MOD_SRC / f"play/in_game/common/{folder}/fu_customs.txt").read_text(encoding="utf-8")


# --- the later customs (PLAN 6.9c) ---

def test_a_later_custom_opens_with_its_advance_and_is_asked_once(world):
    text, new = custombook.aspects(world), custombook.later()["customs"]
    for key in new:
        body = text[text.index(f"fu_cu_{key} = {{"):].split("\n}\n")[0]
        assert f"has_advance = {custombook.advance_of(key)}" in body and f"has_religious_aspect = {custombook.ref(key)}" in body       # who has it keeps it
        assert "fu_lived_" not in body and "culture_group:" not in body          # the advance asks that


def test_later_customs_belong_to_the_gods_or_to_nobody(world):
    gods, can, new = {g["id"]: set(g["aspects"]) for g in world["gods"]}, custombook.offers_later(world), custombook.later()["customs"]
    assert not {custombook.BLOOD, *custombook.NONE} & set(can)
    for f in world["faiths"]:
        for key in can.get(f["id"], []):
            assert "aspects" not in new[key] or any(gods[g] & set(new[key]["aspects"]) for g in f["gods"])


def test_nobody_has_a_later_custom_in_1337(data, world):
    assert not set(custombook.at_start(data, world).values()) & set(custombook.later()["customs"])


def test_who_stands_beside_a_later_custom():
    assert "the_last_one_was_better" in custombook.enemies("errata")                   # the same sphere
    assert "the_tenants_wall" in custombook.enemies("the_bed_comes_down")              # the same gain, once by a law
    assert "the_pike_through_two_houses" not in custombook.enemies("the_bed_comes_down")
    for key in custombook.every():
        assert all(key in custombook.enemies(k) for k in custombook.enemies(key))


def test_five_slots_one_in_a_hundred_years():
    assert custombook.table()["rules"]["slots"]["normal"] == [1337, 1437, 1537, 1637, 1737] and custombook.slots("faith_01") == 5 and custombook.slots(custombook.BLOOD) == 2
    text = (MOD_SRC / "play/in_game/common/script_values/fu_customs.txt").read_text(encoding="utf-8")
    assert all(f"current_year >= {y}" in text for y in (1437, 1537, 1637, 1737))


def test_a_later_custom_can_take_the_place_of_another():
    import vanilla
    text = vanilla.make(None, "fu_play")["files"]["in_game/common/generic_actions/general_religion.txt"]
    for word in ("fu_custom_fits = yes", "fu_custom_makes_room = yes", "value = price:fu_custom_for_a_later_one", "ai_will_do = { add = fu_custom_exchange }", "fu_may_exchange_for_later = yes"):
        assert text.count(word) == 1, word
    assert text.count("{") == text.count("}")


def test_what_a_later_custom_opens_is_in_the_script():
    hand = "".join(p.read_text(encoding="utf-8") for p in (MOD_SRC / "play/in_game/common").rglob("fu_*ustoms.txt"))
    for key, c in custombook.later()["customs"].items():
        assert ("opens" in c) == (custombook.ref(key) in hand), key
    schism = (MOD_SRC / "play/in_game/common/scripted_effects/fu_schism.txt").read_text(encoding="utf-8")
    assert all(f"fu_lived_{x}" in hand + schism for x in custombook.later()["lived"])


def test_each_later_custom_has_an_advance_of_its_own(world):
    import re
    out, new = custombook.files(world), custombook.later()["customs"]
    found = dict(re.findall(r"^(fu_cu_\w+_advance) = \{(.*?)^\}", out["in_game/common/advances/fu_customs.txt"], re.M | re.S))
    texts = [text for path, text in out.items() if "localization" in path]
    assert len(texts) == 2 and len(found) == len(new) == 24
    for key, c in new.items():
        body, name = found[custombook.advance_of(key)], custombook.advance_of(key)
        assert f"requires = {c['advance']['key']}" in body and f"age = age_{c['advance']['age']}_" in body and "potential = {" in body
        assert ("fu_lived_" in body.split("allow = {")[-1] and "allow = {" in body) == ("lived" in c) and ("culture_group:" in body) == ("race" in c)
        assert all(f" {name}:" in t and f" {name}_desc:" in t and f"ShowReligiousAspectName('fu_cu_{key}')" in t for t in texts)
    assert not any("fu_new_customs" in path for path in out)         # the tree shows it, no message


@pytest.mark.parametrize("change, said", [
    (lambda c: c["errata"]["advance"].update(key="chancery_records", age=2), "errata: nothing may come after the advance chancery_records"),
    (lambda c: c["errata"]["advance"].update(icon="no_such_thing"), "errata: no picture no_such_thing"),
    (lambda c: c["errata"]["advance"].update(age=4), "errata: no advance printing_press_advance in age 4"),
    (lambda c: c["errata"].update(race="ogre"), "errata: more than one condition besides the advance"),
    (lambda c: c["errata"].update(aspects=["shame", "no_such_thing", "white_lies"]), "errata: unknown aspect no_such_thing"),
    (lambda c: c["under_the_glue"].update(gives={"global_max_literacy": "medium"}), "under_the_glue: its main gain is the religious modifier of its own sphere"),
])
def test_mistakes_in_the_later_customs_are_named(change, said):
    import copy
    import religion
    later = copy.deepcopy(custombook.later())
    change(later["customs"])
    assert said in religion.later_problems(later, custombook.table(), religion.load("religious_modifiers"))
