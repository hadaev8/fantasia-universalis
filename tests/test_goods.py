"""Our own goods: everything they refer to exists, in the game or among our files."""
import re

import pytest
import yaml

import content
import goods
import mapdata
import places
import raw_goods
from paths import GAME_DIR, ROOT

pytestmark = pytest.mark.skipif(not GAME_DIR.exists(), reason="the game is not installed")


@pytest.fixture(scope="module")
def files():
    return goods.generate(1)


def vanilla(folder, pattern=r"^(\w+)\s*="):
    return {k for f in (GAME_DIR / folder).glob("*.txt") for k in re.findall(pattern, f.read_text(encoding="utf-8-sig"), re.M)}


def test_raw_goods_are_defined_and_placed():
    data, rules = content.load("goods")["goods"], content.load("raw_goods")["goods"]
    raw = {k for k, g in data.items() if g["define"]["category"] == "raw_material"}
    assert raw == {k for k, r in rules.items() if r.get("new")}
    assert not {f"fu_{k}" for k in data} & vanilla("in_game/common/goods")


def test_recipes_use_real_goods(files):
    known = vanilla("in_game/common/goods") | {f"fu_{k}" for k in content.load("goods")["goods"]}
    text = files["in_game/common/building_types/fu_buildings.txt"]
    used = re.findall(r"^\t\t\t(\w+) = [\d.]+$", text, re.M) + re.findall(r"produced = (\w+)", text)
    assert len(used) > 10 and set(used) - {"output"} <= known
    recipes = set(re.findall(r"^\t\t(\w+) = \{$", text, re.M)) - {"OR"}
    assert recipes == set(content.load("goods")["methods"])
    for good in content.load("goods")["goods"]:                         # nothing is dug or made for nobody
        assert re.search(rf"^\t\t\tfu_{good} = ", text, re.M) or f"\tfu_{good} = " in files[goods.DEMANDS], good


def test_every_vanilla_modifier_of_a_good_has_its_twin(files):
    """A game update may add one."""
    folder = "main_menu/common/modifier_type_definitions"
    wanted = {k.replace("elephants", "fu_mammoths") for k in vanilla(folder) if re.search(r"(?<![a-z])elephants(?![a-z])", k)}
    assert wanted == set(re.findall(r"^(\w*fu_mammoths\w*) =", files[f"{folder}/fu_goods.txt"], re.M))
    known = vanilla(folder) | set(re.findall(r"^(\w+) =", files[f"{folder}/fu_goods.txt"], re.M))
    assert {m for x in content.load("goods")["modifiers"].values() for m in x["effects"]} <= known


def test_demand_keeps_the_vanilla_list(files):
    before = (GAME_DIR / goods.DEMANDS).read_text(encoding="utf-8-sig").replace("\r\n", "\n").splitlines()
    after = files[goods.DEMANDS].splitlines()
    assert [x for x in after if x not in before] == [
        "\tfu_mammoths = 1", "\tfu_grief_silk = 1", "\tfu_repair_set = 1"]


def test_only_the_undead_want_repair_sets(files):
    """A script value in pop_demands.txt counts as 1, and the whole world bought them (1.1.2027)."""
    name = "global_fu_repair_set_pop_demand"
    assert goods.wants("faith_apostate")[name] > 1 and all(-1 <= goods.wants(f)[name] < -0.9 for f in ("faith_01", "faith_blood"))
    assert f"{name} = {{" in files["main_menu/common/modifier_type_definitions/fu_goods.txt"]


def test_anomalies_have_a_modifier_and_a_place(files):
    text = files["in_game/common/on_action/fu_goods.txt"]
    for loc, name in raw_goods.anomalies_of(1).items():
        assert f"location:{loc} = {{ add_location_modifier = {{ modifier = fu_{name} " in text
        assert name in content.load("goods")["modifiers"]


def test_glass_is_found_in_a_few_places_of_any_kind(files):
    text, found, land = files["in_game/common/on_action/fu_goods.txt"], raw_goods.found_in(1), mapdata.locations()
    assert 4 <= len(found) <= 5 and len({land[k]["region"] for k in found}) == len(found)
    for loc, name in found.items():
        assert raw_goods.of_world(1)[loc] == "glass" and loc not in places.deposits(1)
        assert raw_goods.natural(1)[0][loc] not in content.load("raw_goods")["food"]
        assert f"location:{loc} = {{ add_location_modifier = {{ modifier = fu_{name} " in text
    assert sum(g == "glass" for g in raw_goods.of_world(1).values()) == len(found)
    assert len({land[k]["climate"] for seed in range(1, 6) for k in raw_goods.found_in(seed)}) > 4


def test_pictures_are_vanilla_pictures(files):
    pictures = {k: v for k, v in files.items() if k.endswith(".dds")}
    assert len(pictures) == 2 * len(content.load("goods")["goods"]) + len(content.load("goods")["buildings"])
    assert all(v.startswith(b"DDS ") for v in pictures.values())


def test_recipes_earn_what_the_game_expects(files):
    """The game reports a recipe whose profit at base prices is not 20%, give or take one."""
    text = "\n".join(f.read_text(encoding="utf-8-sig") for f in (GAME_DIR / "in_game/common/goods").glob("*.txt"))
    text += "\n" + files["in_game/common/goods/fu_goods.txt"]
    price = {k: float(v) for k, v in re.findall(r"^(\w+)\s*=\s*\{(?:(?!^\}).)*?default_market_price\s*=\s*([\d.]+)", text, re.M | re.S)}
    made = files["in_game/common/building_types/fu_buildings.txt"]
    recipes = re.findall(r"^\t\t\w+ = \{\n((?:\t\t\t.*\n)+?)\t\t\}", made, re.M)
    sold = [r for r in recipes if "produced" in r]
    assert len(sold) == 3
    for r in sold:
        good, output = re.search(r"produced = (\w+)", r)[1], float(re.search(r"output = ([\d.]+)", r)[1])
        cost = sum(price[k] * float(n) for k, n in re.findall(r"^\t\t\t(\w+) = ([\d.]+)$", r, re.M) if k != "output")
        assert 0.19 <= output * price[good] / cost - 1 <= 0.21, r


def test_the_trial_builds_some_of_each():
    starts = [c["location"] for c in yaml.safe_load((ROOT / "worlds/1/countries.yaml").read_text(encoding="utf-8"))]
    [text] = goods.generate_trial(1, starts).values()
    built = re.findall(r"location:(\w+) = \{ construct_building = \{ building_type = building_type:fu_(\w+)", text)
    assert len(set(built)) == 9 and {k for _, k in built} == set(content.load("goods")["buildings"])
    fed = {loc: set(re.findall(r"goods:(\w+)", body))
           for loc, body in re.findall(r"location:(\w+)\.market = \{(.*?)\n\t\t\}", text, re.S)}
    for loc, kind in built:
        if kind == "mammoth_hunting_grounds":
            assert raw_goods.of_world(1)[loc] == "fu_mammoths" and fed[loc] == {"fu_mammoths", "tools", "weaponry", "ivory"}
        else:
            assert loc in starts and "fu_gaitwood" in fed[loc]
