from collections import Counter, defaultdict
from copy import deepcopy

import pytest

import content
import mapdata
import raw_goods
from paths import GAME_DIR
from rng import Rng


def sample():
    """A strip of five landscapes, with some vanilla sheep even in the mountains."""
    terrain = [("mountains", "sparse"), ("flatland", "grasslands"), ("hills", "woods"),
               ("flatland", "farmland"), ("plateau", "grasslands")]
    goods = ["goods_gold", "wool", "wool", "wheat", "fish", "livestock", "wild_game",
             "iron", "clay", "silver", "fruit", "copper", "horses", "stone", "fur", "legumes"]
    land = {}
    for i in range(1600):
        topo, veg = terrain[i // 320]
        land[str(i)] = dict(topography=topo, vegetation=veg, climate="continental" if i % 3 else "oceanic",
                            coast=i % 4 == 0, region=str(i // 40), goods=goods[i % len(goods)],
                            neighbours=[str((i + d) % 1600) for d in (-1, 1)])
    return land


def check_map(land, made, include_new=False):
    data = content.load("raw_goods")
    assert made.keys() == land.keys()
    expected = Counter(p["goods"] for p in land.values())
    if include_new:
        expected.update(mammoths=40, fur=-20, wild_game=-20)
    assert Counter(made.values()) == expected
    regions = defaultdict(list)
    for k, p in land.items():
        rule = data["goods"][made[k]]
        for field, allowed in rule.get("only", {}).items():
            assert p[field] in allowed, (k, made[k])
        for field, forbidden in rule.get("exclude", {}).items():
            assert p[field] not in forbidden, (k, made[k])
        regions[p["region"]].append(k)
    food = set(data["food"])
    for region, keys in regions.items():
        if len(keys) >= 30:
            assert 2 * sum(made[k] in food for k in keys) >= sum(land[k]["goods"] in food for k in keys), region


def check_bias(land, made):
    def rate(good, topo, veg=None):
        places = [k for k, p in land.items() if p["topography"] == topo and (not veg or p["vegetation"] == veg)]
        return sum(made[k] == good for k in places) / len(places)

    assert rate("goods_gold", "mountains") >= 4 * rate("goods_gold", "flatland") > 0
    assert rate("wool", "flatland", "grasslands") >= 3 * rate("wool", "hills") > 0
    coastal = [p["coast"] for k, p in land.items() if made[k] == "fish"]
    assert 0.65 < sum(coastal) / len(coastal) < 1
    # A random permutation of the very same goods is the no-clustering baseline.
    n = len(made)
    chance = sum(c * (c - 1) for c in Counter(made.values()).values()) / (n * (n - 1))
    pairs = [(a, b) for a, p in land.items() for b in p["neighbours"] if a < b]
    assert sum(made[a] == made[b] for a, b in pairs) / len(pairs) > chance


def test_small_world():
    land = sample()
    original = deepcopy(land)
    one, two = (raw_goods.assign(seed, land) for seed in (1, 2))
    assert one == raw_goods.assign(1, dict(reversed(land.items())))
    assert land == original
    assert sum(one[k] != two[k] for k in land) > len(land) / 2
    for made in (one, two):
        check_map(land, made)
        check_bias(land, made)
    report = raw_goods.report(land, one)
    assert all(word in report for word in ("vanilla", "mountains", "oceanic", "wool", "goods_gold"))


def test_food_floor_rounds_up_and_keeps_the_donor_fed():
    land = {str(i): dict(region=str(i // 30), topography="flatland", vegetation="grasslands",
                         climate="continental", coast=i >= 30, goods="fish" if i < 29 or i == 30 else "iron",
                         neighbours=[]) for i in range(60)}
    made = raw_goods.assign(3, land)
    check_map(land, made)
    assert sum(made[str(i)] == "fish" for i in range(30)) >= 15


def test_food_can_need_a_three_way_trade():
    # The coastal grassland can donate fish but cannot take lumber in exchange.
    # Move iron there and lumber to the spare forest.
    land = {str(i): dict(region="a" if i < 30 else "b", topography="mountains" if i < 30 else "flatland",
                         vegetation="grasslands" if i == 30 else "forest", climate="continental",
                         coast=i == 30, goods="fish" if i == 0 else "iron" if i == 30 else "lumber",
                         neighbours=[]) for i in range(32)}
    check_map(land, raw_goods.assign(60, land))


def test_impossible_habitat_and_unknown_goods():
    assert raw_goods.assign(1, {}) == {}
    p = sample()["0"]
    for g in ("lumber", "unknown"):
        with pytest.raises(ValueError, match=g):
            raw_goods.assign(1, {"somewhere": {**p, "goods": g}})


def test_soft_limits_and_stacking():
    data = deepcopy(content.load("raw_goods"))
    p = dict(topography="mountains", vegetation="sparse", climate="subpolar", coast=True)
    scores = raw_goods._scores(data, p, data["goods"])
    assert scores["elephants"] == scores["lumber"] == 0
    assert 0 < scores["wool"] < raw_goods._scores(data, dict(p, topography="flatland"), ["wool"])["wool"]
    assert raw_goods.assign(1, {"hill": dict(p, region="a", goods="wool", neighbours=[])}) == {"hill": "wool"}
    # The same location matches both tundra and cold coast.
    base = raw_goods.weight(data["goods"]["ivory"], p, data["outside_weight"])
    types = data["province_types"]
    factors = types["tundra"]["goods"]["ivory"] * types["cold_coast"]["goods"]["ivory"]
    assert scores["ivory"] == pytest.approx(base * factors)
    data["province_types"]["cliffs"] = {"where": {"coast": [True]}, "goods": {"ivory": 0}}
    assert raw_goods._scores(data, p, ["ivory"])["ivory"] == 0


def test_optional_goods_on_small_maps():
    land = {str(i): dict(topography="flatland", vegetation="sparse", climate="tropical",
                         coast=False, region="a", goods="fur", neighbours=[]) for i in range(5)}
    assert set(raw_goods.assign(1, land, include_new=True).values()) == {"fur"}
    land["0"]["climate"] = "arctic"
    made = raw_goods.assign(1, land, include_new=True)
    assert made["0"] == "mammoths" and Counter(made.values()) == {"mammoths": 1, "fur": 4}


def test_rules():
    data = content.load("raw_goods")
    rules = data["goods"]
    assert set(data["food"]) <= rules.keys()
    assert {g for g, r in rules.items() if r.get("new")} == {"mammoths"}
    assert len(rules) == 54 and sum(r.get("count", 0) for r in rules.values()) == 20893
    assert {g for g, r in rules.items() if "only" in r or "exclude" in r} == {"lumber", "mammoths", "elephants"}
    assert set(rules["elephants"]["exclude"]["climate"]) == {"arctic", "subpolar", "cold_arid", "cold_semi_arid"}
    soft = {g for g, r in rules.items() if "prefer" in r or "avoid" in r}
    assert soft == set("wheat millet rice maize potato livestock wool horses olives beeswax wine "
                       "saffron pepper cloves chili cotton sugar tobacco cocoa coffee".split())
    for r in rules.values():
        for key in ("only", "exclude", "prefer", "avoid"):
            assert set(r.get(key, {})) <= set(raw_goods.FIELDS)
        assert r["coast"] > 0
        for field in raw_goods.FIELDS:
            assert all(w > 0 for w in r[field].values())
    for province in data["province_types"].values():
        assert province["where"].keys() <= set(raw_goods.FIELDS) | {"coast"}
        assert province["goods"].keys() <= rules.keys()
        assert all(x >= 0 for x in province["goods"].values())
    for anomaly in data["anomalies"].values():
        assert anomaly["good"] in rules
        assert 0 <= anomaly["count"][0] <= anomaly["count"][1]
        assert anomaly["where"].keys() <= set(raw_goods.FIELDS) | {"coast"}


def check_winter_rice(land, made, marks):
    cold = {"arctic", "subpolar"}
    warm = set("rice tea cotton camels chili incense sugar olives pepper tobacco cocoa coffee cloves silk".split())
    assert 1 <= len(marks) <= 2
    assert len({land[k]["region"] for k in marks}) == len(marks)
    assert {k for k, g in made.items() if g in warm and land[k]["climate"] in cold} == marks.keys()
    for k, name in marks.items():
        assert name == "winter_rice" and made[k] == "rice"
        assert land[k]["climate"] in cold
        assert land[k]["topography"] in {"flatland", "wetlands", "plateau", "hills"}


def test_winter_rice_seeds_and_order():
    land = {str(i): dict(topography="hills", vegetation="sparse", coast=False, neighbours=[],
                         region=str(i // 30), climate="subpolar" if i < 60 else "tropical",
                         goods="iron" if i < 60 else "rice") for i in range(90)}
    reverse = dict(reversed(land.items()))
    counts = set()
    for seed in range(16):
        made, marks = raw_goods.assign_with_anomalies(seed, land)
        assert (made, marks) == raw_goods.assign_with_anomalies(seed, reverse)
        assert made == raw_goods.assign(seed, land)
        check_map(land, made)
        check_winter_rice(land, made, marks)
        counts.add(len(marks))
    assert counts == {1, 2}


def test_anomaly_swap_needs_spare_food_and_a_home_for_the_displaced_good():
    land = {k: dict(region=k, topography="flatland", climate="tropical")
            for k in ("cold", "at_floor", "treeless", "eligible")}
    land["cold"]["climate"] = "arctic"
    data = content.load("raw_goods")
    for seed in range(12):
        out = dict(cold="lumber", at_floor="rice", treeless="rice", eligible="rice")
        weights = {k: {"lumber": int(k != "treeless"), "rice": int(k != "cold")} for k in land}
        surplus = dict(cold=0, at_floor=0, treeless=1, eligible=1)
        marks = raw_goods._add_anomalies(seed, land, weights, out, surplus, data)
        assert marks == {"cold": "winter_rice"}
        assert out == dict(cold="rice", at_floor="rice", treeless="rice", eligible="lumber")
        assert surplus == dict(cold=1, at_floor=0, treeless=1, eligible=0)


def test_anomalies_share_a_region_limit_across_types():
    data = deepcopy(content.load("raw_goods"))
    for name in ("winter_rice", "other"):
        data["anomalies"][name] = dict(good="rice", count=[1, 1], where={"climate": ["arctic"]})
    land = {k: dict(region=k[0], climate="tropical" if k.startswith("s") else "arctic")
            for k in ("a1", "a2", "b1", "s1", "s2")}
    weights = {k: {"fish": 1, "rice": int(k.startswith("s"))} for k in land}
    for seed in range(8):
        out = {k: "rice" if k.startswith("s") else "fish" for k in land}
        marks = raw_goods._add_anomalies(seed, land, weights, out, dict(a=0, b=0, s=0), data)
        assert set(marks.values()) == {"winter_rice", "other"}
        assert {land[k]["region"] for k in marks} == {"a", "b"}
        assert {k for k, g in out.items() if g == "rice"} == marks.keys()


def synthetic_world():
    """Shuffle aggregate counts independently onto an invented grid, without game files."""
    rng = Rng(0, "raw goods test grid")
    rules = content.load("raw_goods")["goods"]

    def shuffle(counts):
        return sorted(Counter(counts).elements(), key=lambda _: rng.random())

    goods = shuffle({g: r["count"] for g, r in rules.items() if not r.get("new")})
    terrain = shuffle(dict(flatland=9720, mountains=2409, hills=4567, plateau=2726,
                           wetlands=1384, atoll=83, mountain_wasteland=4))
    cover = shuffle(dict(grasslands=4594, woods=4262, forest=5333, jungle=2124, farmland=766,
                         desert=1194, sparse=2620))
    climate = shuffle(dict(continental=5022, oceanic=1740, mediterranean=720, tropical=3584,
                           subtropical=2943, arctic=247, arid=1365, cold_arid=929, subpolar=1840,
                           cold_semi_arid=1500, hot_semi_arid=1003))
    coast = shuffle({True: 4413, False: len(goods) - 4413})
    assert len(terrain) == len(cover) == len(climate) == len(goods)
    land = {}
    for i, g in enumerate(goods):
        neighbours = [str(j) for j in (i-145, i-1, i+1, i+145)
                      if 0 <= j < len(goods) and abs(i % 145 - j % 145) <= 1]
        land[str(i)] = dict(region=str(i // 200), topography=terrain[i], vegetation=cover[i],
                            climate=climate[i], coast=coast[i], goods=g, neighbours=neighbours)
    return land


def check_world(land, include_new):
    cold = {"arctic", "subpolar"}
    hot = {"tropical", "subtropical"}
    one, two = (raw_goods.assign_with_anomalies(seed, land, include_new=include_new) for seed in (1, 2))
    assert one[0] == raw_goods.assign(1, land, include_new=include_new)
    assert sum(one[0][k] != two[0][k] for k in land) > len(land) / 2
    for made, marks in (one, two):
        check_map(land, made, include_new)
        check_winter_rice(land, made, marks)
        check_bias(land, made)
        climates = defaultdict(set)
        for k, good in made.items():
            climates[good].add(land[k]["climate"])
        assert climates["mammoths"] <= cold
        assert climates["elephants"].isdisjoint(cold)
        assert climates["ivory"] & cold and climates["ivory"] & hot
        assert len(set(made.values())) == (54 if include_new else 53)


@pytest.mark.parametrize("include_new", [False, True])
def test_all_goods_without_game(include_new):
    check_world(synthetic_world(), include_new)


@pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")
@pytest.mark.parametrize("include_new", [False, True])
def test_real_map(include_new):
    land = mapdata.locations()
    vanilla = Counter(p["goods"] for p in land.values())
    rules = content.load("raw_goods")["goods"]
    assert vanilla == {g: r["count"] for g, r in rules.items() if not r.get("new")}
    check_world(land, include_new)
