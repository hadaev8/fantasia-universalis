import re

import pytest

import errorlog
import mapdata
import raw_goods
import removal
import simworld
import spawns
import vanilla
from paths import GAME_DIR

pytestmark = pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")


@pytest.fixture(scope="module")
def files():
    return simworld.generate(1)


@pytest.fixture(scope="module")
def countries():
    return simworld.load(1)[1]


def test_every_country_is_complete(files, countries):
    setup = files[f"{simworld.SETUP}/10_countries.txt"]
    pops = files[f"{simworld.SETUP}/06_pops.txt"]
    for c in countries:
        assert f"capital = {c['location']}\n" in setup and re.search(rf"^\t{c['location']} = {{$", pops, re.M), c["tag"]
    used = set(re.findall(r'include = "(\w+)"', setup))
    assert used == {f.split("/")[-1][:-4] for f in files if "/templates/" in f}


def test_vampires_rule_people_of_other_races(countries):
    for c in countries:
        if c["race"] == "vampire":
            peasants = [p for p in simworld.population([*countries])[c["location"]] if p[0] == "peasants"]
            assert max(peasants, key=lambda p: p[1])[2] != "vampire"
            break
    else:
        pytest.fail("no vampires")


def test_markets_are_spread(countries):
    chosen = simworld.markets(countries)
    assert len(chosen) == len(set(chosen)) == simworld.MARKETS


def test_wild_people_are_ours(files):
    text = files["in_game/map_data/location_templates.txt"]
    for kind in ["religion", "culture"]:
        assert all(k.startswith("fu_") for k in re.findall(rf"\b{kind} = (\w+)", text))


def test_no_place_has_a_bonus_of_earth(files):
    text = files["in_game/map_data/location_templates.txt"]
    assert "modifier" not in text and re.search(r"^milano = \{ topography = flatland", text, re.M)


def test_raw_goods_are_those_of_the_world(files):
    text = files["in_game/map_data/location_templates.txt"]
    built = dict(re.findall(r"^(\w+)\s*=\s*\{[^}\n]*\braw_material = (\w+)", text, re.M))
    goods, land = raw_goods.of_world(1), mapdata.locations()
    assert {k: built[k] for k in land} == goods
    assert sum(g != land[k]["goods"] for k, g in goods.items()) > len(land) / 2
    assert {f"fu_{g}" for g in ("mammoths", "grief_silk", "gaitwood")} <= set(built.values())
    assert {k for k, g in goods.items() if g == "rice" and land[k]["climate"] in ("arctic", "subpolar")} == set(
        raw_goods.anomalies_of(1))


def test_a_country_starts_beside_each_anomaly(countries):
    homes = {c["location"] for c in countries}
    for site in raw_goods.anomalies_of(1):
        assert homes & set(spawns.around(site, spawns.NEAR)), site


def test_game_rules(files):
    text = files[simworld.RULES_FILE]
    for rule, choice in simworld.RULES.items():
        assert re.search(rf"^{rule} = \{{[^}}]*?\bdefault = {choice}\b", text, re.M), rule


def test_errors_are_grouped(tmp_path, monkeypatch):
    monkeypatch.setattr(errorlog, "RESULTS", tmp_path)
    (tmp_path / "x").mkdir()
    (tmp_path / "x/game.log").write_text(
        "[10:00:00][trigger.cpp:12]: Script system error!\n  Error: bad fu_orc\n"
        "  Script location: common/on_action/a.txt:7\n" * 2
        + "[10:00:01][names.cpp:3]: Dynamic name loc key 'x'\n"
        + f"[10:00:01][bookmark.cpp:3]: {errorlog.EXPECTED[0]}\n", encoding="utf-8")
    groups = errorlog.group("x")
    assert sum(groups["common/on_action/a.txt"].values()) == 2 and [k[0] for k in groups["common/on_action/a.txt"]] == [7]
    assert sum(errorlog.own("x").values()) == 2


def test_steps_add_one_category_each():
    steps = removal.steps()
    assert [len(c) for _, c in steps] == list(range(1, len(vanilla.settings()["categories"]) + 1))
    assert steps[0][1] == ["world"]
