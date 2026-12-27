import re
from collections import Counter

import content
import mapdata
import places
import raw_goods
from paths import GAME_DIR


def test_the_same_seed_gives_the_same_places():
    land, (goods, marked) = mapdata.locations(), raw_goods.natural(1)
    assert places.draw(1, land, goods, marked) == places.of_world(1)
    assert places.of_world(1) != places.of_world(2)


def test_every_place_is_where_it_should_be():
    data, land = content.load("places"), mapdata.locations()
    for seed in (1, 2, 3):
        goods, (made, near) = raw_goods.natural(seed)[0], places.of_world(seed)
        assert set(made) == set(data["places"])
        for name, locs in made.items():
            rule = data["places"][name]
            assert rule["size"][0] <= len(locs) <= rule["size"][1]
            assert all(places.fits(k, rule, land, goods) for k in locs)
            assert set(locs) <= places.around(locs[0], len(locs), land)              # side by side
            others = {k for n, v in made.items() if n != name for k in v}
            assert not others & places.around(locs[0], data["gap"], land)
            assert bool(near[name]) == ("near" in rule)


def test_a_place_with_a_gift_has_a_warm_good_and_the_world_keeps_its_goods():
    before, after = raw_goods.natural(1)[0], raw_goods._world(1)[0]
    lake = places.of_world(1)[0]["warm_lake"]
    assert len({after[k] for k in lake}) == 1 and after[lake[0]] in content.load("places")["places"]["warm_lake"]["gives"]
    ready = raw_goods.found_in(1)                   # these are new to the world
    assert Counter(before.values()) == Counter(before[k] if k in ready else g for k, g in after.items())


def test_deposits_are_few_and_never_a_second_bonus():
    found, count = places.deposits(1), Counter(places.deposits(1).values())
    assert 250 < count[0] < 450 and count[0] > count[1] > count[2] > count[3] > 0
    made, near = places.of_world(1)
    assert not set(found) & ({k for v in [*made.values(), *near.values()] for k in v} | set(raw_goods.anomalies_of(1)))


def test_modifiers_exist_and_have_texts():
    known = set()
    for f in (GAME_DIR / "main_menu/common/modifier_type_definitions").glob("*.txt"):
        known |= set(re.findall(r"^(\w+)\s*=", f.read_text(encoding="utf-8-sig"), re.M))
    files, keys = places.generate(1), places.modifiers()
    assert {a for _, _, _, effects in keys.values() for a in effects} <= known
    used = set(re.findall(r"modifier = (fu_\w+)", files["in_game/common/on_action/fu_places.txt"]))
    assert used == set(keys)
    for lang in ("english", "russian"):
        text = files[f"main_menu/localization/{lang}/fu_places_l_{lang}.yml"]
        assert all(f"STATIC_MODIFIER_NAME_{k}:" in text and f"STATIC_MODIFIER_DESC_{k}:" in text for k in keys)


def test_every_seed_has_room_for_all_places():
    for seed in range(4, 9):
        assert len(places.of_world(seed)[0]) == 11 and len(raw_goods.of_world(seed)) == len(mapdata.locations())
