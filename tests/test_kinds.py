"""Countries that do not live by land, tribes and slaves in 1337 (PLAN 5.9)."""
import copy
from collections import Counter

import pytest

import content
import export
import blocks
import kinds
import mapdata
import naming
import peoples
import simworld
from paths import GAME_DIR, ROOT

pytestmark = pytest.mark.skipif(not (ROOT / "worlds/1/export/world.json").exists() or not GAME_DIR.exists(), reason="no exported world")


@pytest.fixture(scope="module")
def before():
    return export.history_end(1)


@pytest.fixture(scope="module")
def after(before):
    return kinds.place(copy.deepcopy(before))


@pytest.fixture(scope="module")
def old(before):
    """A world whose history knew none of this: the generator draws all of it."""
    data = copy.deepcopy({k: v for k, v in before.items() if k not in ("others", "slavers")})
    for c in data["countries"].values():
        c.pop("kind", None)
        if c["government"]["type"] == "tribe":
            c["government"] |= {"type": "monarchy", "heir_selection": simworld.HEIRS["monarchy"]}
    for v in data["locations"].values():
        for p in v["pops"]:
            p[0] = "peasants" if p[0] in ("slaves", "tribesmen") else p[0]
    return data


@pytest.fixture(scope="module")
def drawn(old):
    return kinds.place(copy.deepcopy(old))


def amounts(data, *at):
    out = Counter()
    for loc, v in data["locations"].items():
        for p in v["pops"]:
            out[(loc, *(p[i] for i in at))] += p[1]
    return out


@pytest.mark.parametrize("pair", [("before", "after"), ("old", "drawn")])
def test_nobody_is_lost_moved_or_converted(pair, request):
    before, after = map(request.getfixturevalue, pair)
    then, now = amounts(before, 2, 3, 5), amounts(after, 2, 3, 5)
    away = {k for k in set(then) | set(now) if abs(then[k] - now[k]) > 1e-6}
    camps = {o["capital"] for o in after["others"].values() if o["kind"] == "army"}
    left = {mapdata.hierarchy()[o["old"]][kinds.AREA] for o in after["others"].values() if o["kind"] == "army"}
    assert all(k[0] in camps or mapdata.hierarchy()[k[0]][kinds.AREA] in left for k in away)     # those who followed their army
    assert sum(now.values()) == pytest.approx(sum(then.values()))


def test_a_host_camps_on_empty_land_with_its_people(drawn):
    after = drawn
    seen = {k for o in after["others"].values() if o["kind"] == "pop" for k in o["places"]}
    for o in after["others"].values():
        if o["kind"] == "army":
            assert o["capital"] in o["land"] and not seen & set(o["land"])
            assert all("owner" not in after["locations"][k] for k in o["land"])
            assert any(p[2] == o["race"] and p[5] == o["people"] and p[1] > 0 for p in after["locations"][o["capital"]]["pops"])


def test_the_same_world_twice(before, after):
    assert export.dump(kinds.place(copy.deepcopy(before))) == export.dump(after)


def test_all_four_kinds(drawn):
    after = drawn
    number = Counter(o["kind"] for o in after["others"].values())
    s = content.load("kinds")
    assert 20 < number["pop"] <= s["societies"]["most"]
    assert number["league"] == s["buildings"]["league"]["count"] and number["order"] == s["buildings"]["order"]["count"]
    assert 0 < number["army"] <= s["armies"]["homeless"]
    assert not set(after["others"]) & set(after["countries"])


def test_societies_live_on_land_without_an_owner(after):
    land, seen = after["locations"], set()
    for o in after["others"].values():
        if o["kind"] == "pop":
            assert not seen & set(o["places"]) and o["capital"] in o["places"]
            seen |= set(o["places"])
            assert all("owner" not in land[k] for k in o["places"])
            assert len({mapdata.hierarchy()[k][kinds.REGION] for k in o["places"]}) == 1
    assert {p[0] for k in seen for p in land[k]["pops"]} >= {"tribesmen"}
    assert not any(p[0] == "peasants" for k in seen for p in land[k]["pops"])


def test_houses_stand_on_the_land_of_others(after):
    for o in after["others"].values():
        houses = o.get("houses", [])
        assert len(houses) == len(set(houses)) and all("owner" in after["locations"][k] for k in houses)
        if houses:
            worker = content.load("kinds")["buildings"][o["kind"]]["worker"]
            assert all(any(p[0] == worker for p in after["locations"][k]["pops"]) for k in houses)


def test_every_kind_with_houses_opens_new_ones():
    """The banks were once left out of the yearly rule, and a league with a full subcontinent stood still."""
    folder = ROOT / "mod_src/common/in_game/common"
    yearly = (folder / "on_action/fu_houses.txt").read_text(encoding="utf-8-sig")
    opening = (folder / "scripted_effects/fu_houses.txt").read_text(encoding="utf-8-sig")
    assert all(f"fu_is_{kind} = yes" in yearly for kind in kinds.HOUSES)
    steps = [opening.index(f"random_location_in_{x} ") for x in ("region", "sub_continent", "continent")]
    assert steps == sorted(steps)
    numbers = kinds.common_files()["in_game/common/script_values/fu_houses.txt"]
    assert "fu_bank_gold = " in numbers and "fu_bank_offices = " in numbers


def test_banks_need_towns(old):
    data = copy.deepcopy(old)
    places = [k for k, v in data["locations"].items() if "owner" in v and v["pops"]]
    for k in sorted(places, key=lambda k: -kinds.size(data["locations"][k]))[:400]:
        data["locations"][k]["rank"] = "town"
    banks = [o for o in kinds.place(data)["others"].values() if o["kind"] == "bank"]
    assert len(banks) == 3
    assert all(data["locations"][k]["rank"] in ("town", "city") for o in banks for k in o["houses"])


def test_tribes_are_small_and_poor(old, drawn):
    before, after = old, drawn
    owned = Counter(v["owner"] for v in after["locations"].values() if "owner" in v)
    new = [t for t, c in after["countries"].items() if c["government"]["type"] == "tribe" != before["countries"][t]["government"]["type"]]
    assert len(new) == round(len(after["countries"]) * content.load("kinds")["tribes"]["countries"])
    for t in new:
        g = after["countries"][t]["government"]
        assert owned[t] <= 5 and g["heir_selection"] in ("tribal_oldest_male", "fu_clan_mothers")
        assert "manorial_courts" not in g["privileges"]


def test_gods_that_forbid_slavery_are_obeyed(old, drawn):
    before, after = old, drawn
    seen = kinds.views(1)
    forbidden = {f for f, v in seen.items() if v.get("slavery_blocked")}
    assert forbidden
    slaves = lambda data, k: sum(p[1] for p in data["locations"][k]["pops"] if p[0] == "slaves")
    for k, v in after["locations"].items():
        if "owner" in v and after["countries"][v["owner"]]["faith"] in forbidden:
            assert slaves(after, k) == pytest.approx(slaves(before, k))
    faiths = {}
    for (_, race, faith, n), size in amounts(after, 2, 3, 5).items():
        faiths.setdefault(f"{race}_{n}", Counter())[faith] += size
    assert not [s for s in after["slavers"] if kinds.main(faiths[s]) in forbidden]
    assert 1 / 10 < len(after["slavers"]) / len([1 for f in faiths.values() if sum(f.values()) >= 1]) < 1 / 6


def test_victories_go_to_the_people_that_ruled_then():
    data = {"lives": {"1": {"tag": "AAA", "born": [1, 1, 1], "ended": [50, 1, 1], "people": "orc_1"},
                      "2": {"tag": "AAA", "born": [60, 1, 1], "people": "elf_2"}},
            "events": [[40, 1, 1, "WAR_END", "AAA", "BBB", "", ""], [70, 1, 1, "WAR_END", "AAA", "BBB", "", ""],
                       [71, 1, 1, "WAR_END", "AAA", "BBB", "", ""], [72, 1, 1, "TAKEN", "AAA", "BBB", "x", "1"]]}
    assert kinds.victories(data) == {"orc_1": 1, "elf_2": 2}


def test_hordes_have_regiments(after):
    text = kinds.armies(after)
    armies = [t for t, c in after["countries"].items() if c.get("kind") == "army"] + [t for t, o in after["others"].items() if o["kind"] == "army"]
    assert len(armies) > 10
    for t in armies:
        assert f"country = {t}\n" in text
        assert "unlock_horsemen_advance" in (after["countries"].get(t) or after["others"][t])["advances"]


def test_names_differ_and_can_be_declined(after):
    slots = {f"{o['race']}_{o['people']}" for o in after["others"].values()}
    named = {"peoples": {s: {"en": f"Hill {s}", "adjective": f"Hill {s}", "stem": f"холмово{i}ск"} for i, s in enumerate(sorted(slots))}}
    places = {k: {"en": f"Town {k}", "ru": f"Город{i}"} for i, k in enumerate(after["locations"])}
    names = kinds.names(after, named, places)
    assert len({n["en"] for n in names.values()}) == len({n["ru"][0] for n in names.values()}) == len(names)
    assert all(len(n["ru"]) == 6 and n["gender"] in naming.GENDERS and n["stem"] for n in names.values())


# --- the history -----------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def year_1():
    world, countries = simworld.load(1)
    return world, countries, simworld.population(countries, 1)


def test_year_1_has_tribes_and_wild_people(year_1):
    _, countries, pops = year_1
    s, homes = kinds.settings()["history"], {c["location"] for c in countries}
    tribes = [c for c in countries if c["government"] == "tribe"]
    assert len(tribes) == round(s["tribes"] * (len(tribes) + sum(c["government"] == "monarchy" for c in countries)))
    empty = set(pops) - homes
    assert empty and all({p[0] for p in pops[k]} == {"tribesmen"} for k in empty)
    everybody = sum(p[1] for v in pops.values() for p in v)
    assert 0.1 < sum(p[1] for v in pops.values() for p in v if p[0] == "tribesmen") / everybody < 0.3
    assert kinds.wild(countries, 1) == kinds.wild(countries, 1) != kinds.wild(countries, 2)


def test_nobody_has_slaves_in_year_1_whose_gods_forbid_it(year_1):
    _, countries, pops = year_1
    views, with_slaves = kinds.views(1), 0
    for c in countries:
        slaves = [p for p in pops[c["location"]] if p[0] == "slaves"]
        with_slaves += bool(slaves)
        assert not slaves or not views.get(c["faith"], {}).get("slavery_blocked")
        assert all(p[3] != c["faith"] for p in slaves)
    assert with_slaves


def test_one_people_in_eight_has_the_habit_in_year_1(year_1):
    _, countries, _ = year_1
    living = set(peoples.of_countries(countries).values())
    chosen = kinds.of_year_1(countries, 1)
    assert set(chosen) <= living and len(chosen) == round(len(living) * kinds.settings()["slaves"]["slavers"])


def test_houses_of_a_save_are_taken_and_the_societies_made_anew(before):
    data = copy.deepcopy(before)
    empty = sorted(k for k, v in data["locations"].items() if "owner" not in v and kinds.size(v) > 0.5)
    race, slot = kinds.main(kinds.people(data["locations"][empty[0]]))
    towns = sorted(k for k, v in data["locations"].items() if "owner" in v)[:3]
    faith = data["countries"][data["locations"][towns[0]]["owner"]]["faith"]
    data["others"] = [{"kind": "pop", "race": race, "people": slot, "faith": faith, "places": empty[:1]},
                      {"kind": "league", "race": race, "people": slot, "faith": faith, "capital": towns[0], "houses": towns}]
    data["slavers"] = []
    governments = {t: c["government"]["type"] for t, c in data["countries"].items()}
    after = kinds.place(data)
    others = list(after["others"].values())
    s = kinds.settings()["societies"]
    assert others[0]["houses"] == towns and others[0]["reform"] == "fu_trade_league"
    assert all(o["kind"] == "pop" and len(o["places"]) >= s["least_places"] for o in others[1:]) and 1 < len(others) <= s["most"] + 1
    assert governments == {t: c["government"]["type"] for t, c in after["countries"].items()}     # nothing is drawn any more
    assert not any(p[0] == "peasants" for v in after["locations"].values() if "owner" not in v for p in v["pops"])


def test_tribesmen_settle_down_only_on_core_land_of_settled_countries(before, after):
    then, now, share = amounts(before, 0), amounts(after, 0), kinds.settings()["tribes"]["settled"]
    seen = set()
    for loc, v in before["locations"].items():
        if not (n := then[loc, "tribesmen"]) or "owner" not in v:
            continue
        settled = v["status"] == "core" and before["countries"][v["owner"]]["government"]["type"] not in ("tribe", "steppe_horde")
        seen.add(settled)
        assert now[loc, "tribesmen"] == pytest.approx(n * (1 - share) if settled else n, abs=0.001 + 0.21 * settled), loc
    assert seen == {True, False}


def test_a_people_that_is_gone_gives_its_houses_to_the_largest_one(before):
    data = copy.deepcopy(before)
    one = next(o for o in data["others"] if o["kind"] != "pop")
    one["people"] = 9999
    made = kinds.from_history(data)
    group = kinds.largest(data["locations"][k] for k in one["houses"])
    assert (made[0]["race"], made[0]["people"], made[0]["faith"]) == group


def test_a_yes_in_the_data_is_a_yes_in_script():
    assert "auto_slave_raid = yes" in blocks.static_modifier("x", "country", {"auto_slave_raid": True})
