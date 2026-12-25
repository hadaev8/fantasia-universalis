from copy import deepcopy

import pytest

import checks
import mapdata
import raw_goods
import spawns
import worldgen
from paths import GAME_DIR

pytestmark = pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")


@pytest.fixture(scope="module")
def made():
    return [(w, spawns.make_countries(w)) for w in map(worldgen.make_world, range(1, 9))]


def test_countries_follow_the_rules(made):
    for world, countries in made:
        assert checks.check_countries(world, countries) == [], world["seed"]


def test_faiths_see_the_goods_of_the_world(made, monkeypatch):
    world, countries = made[0]
    monkeypatch.setattr(raw_goods, "of_world", lambda seed: {k: p["goods"] for k, p in mapdata.locations().items()})
    vanilla = spawns.make_countries(world)
    assert [c["location"] for c in vanilla] == [c["location"] for c in countries]
    assert [c["faith"] for c in vanilla] != [c["faith"] for c in countries]


def test_race_counts_follow_the_shares():
    counts = spawns.race_counts()
    assert sum(counts.values()) == spawns.COUNTRIES and counts["human"] == 120 and min(counts.values()) >= 5


def test_fits():
    place = {"topography": "hills", "vegetation": "woods", "coast": True, "landmass": 3}
    assert spawns.fits(place, {}) == 1
    assert spawns.fits(place, {"topography": ["hills"]}) == 1
    assert spawns.fits(place, {"topography": ["mountains"]}) < 1
    assert spawns.fits(place, {"vegetation": ["desert"], "island": True}) == 1
    assert spawns.fits({**place, "coast": False}, {"coast": True}) < 1


def test_mistakes_are_caught(made):
    world, countries = made[0]
    land = mapdata.locations()

    def broken(change):
        copy = deepcopy(countries)
        change(copy)
        return checks.check_countries(world, copy)

    assert broken(lambda c: c[0].update(location=c[1]["location"]))
    assert broken(lambda c: c[0].update(location=land[c[1]["location"]]["neighbours"][0]))
    assert broken(lambda c: [x.update(race="human") for x in c if x["race"] == "fairy"])
    assert broken(lambda c: [x.update(government="monarchy") for x in c])
    assert broken(lambda c: [x.update(faith="faith_01") for x in c if x["faith"] == "faith_02"])
    assert broken(lambda c: [c.remove(x) for x in list(c) if land[x["location"]]["continent"] == "oceania"])
