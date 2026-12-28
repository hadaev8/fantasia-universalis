"""Export of a history (tools/export.py, playworld.py, placenames.py, chronicle.py). Small made-up data where possible;
the tests of the whole world need worlds/1/export/world.json, which `python tools/export.py extract --seed 1` makes."""
import copy
import json
import re
from collections import Counter
from types import SimpleNamespace

import pytest

import chronicle
import content
import export
import mapdata
import placenames
import playworld
import raw_goods
import worldfiles
from paths import MOD_SRC

EXPORTED = (export.folder(1) / "world.json").exists()
whole = pytest.mark.skipif(not EXPORTED, reason="no export of world 1")


@pytest.fixture(scope="module")
def data():
    return export.load(1)


@pytest.fixture(scope="module")
def named(data):
    return placenames.make(data)


def test_dates_move_by_whole_years():
    assert export.shift_date("101.4.2", 1236) == "1337.4.2"
    assert export.shift_date("29.2.28", 0) == "29.2.28"


def test_known_land_is_summed_up():
    keys = ["a", "b", "c", "d", "e"]
    assert export.discovered([1, 2, 5, 0], keys) == {"a", "b", "c", "e"}
    tree = mapdata.hierarchy()
    loc = next(k for k in mapdata.locations())
    area, province = tree[loc][3], tree[loc][4]
    everything = {k for k, v in tree.items() if v[3] == area}
    assert export.summed_up(everything, set()) == ([area], [])
    assert export.summed_up({loc}, {loc}) in (([], [province]), ([area], []))


def reign(who, start, end, number=1):
    return {"character": who, "start": start, "end": end, "number": number}


def test_reigns_do_not_overlap():
    g = {"ruler": "c", "terms": [reign("a", "1.1.1", "9.1.1"), reign("b", "9.1.1", "9.1.1"), reign("c", "9.1.1", None)]}
    assert [re.search(r"character = (\w+)", t)[1] for t in playworld.terms(g)] == ["a", "c"]
    assert "end_date" not in playworld.terms(g)[-1]


def test_a_last_reign_that_ends_before_it_begins_is_left_out():
    g = {"ruler": "b", "terms": [reign("a", "1.1.1", "9.1.1"), reign("b", "9.1.1", None), reign("c", "10.7.4", "9.1.1")]}
    assert [re.search(r"character = (\w+)", t)[1] for t in playworld.terms(g)] == ["a", "b"]
    assert "end_date" not in playworld.terms(g)[-1]


def test_a_regency_ends_the_last_reign():
    g = {"regency": {"start": "9.1.1"}, "terms": [reign("a", "1.1.1", None)]}
    assert "end_date = 9.1.1" in playworld.terms(g)[0]


def test_wars_become_truces():
    text = playworld.truces({"wars": [[["A0A", "A0B"], ["A0C"]]]})
    assert text.count("attacker") == 2 and text.count("defender") == 1 and "truce = {" in text and "\twar = {" not in text
    assert f"months = {content.load('play')['truce_months']}" in text


def test_a_marriage_of_person_0_is_kept():
    """The save leaves the number 0 out; in the run bonus30 this stopped the export."""
    wed = {"first": 3, "second": 15, "start_date": "173.2.8", "named_targets": [
        {"flag": "first", "target": {"type": "char"}}, {"flag": "second", "target": {"type": "char", "identity": 50347961}}]}
    one = SimpleNamespace(save={"diplomacy_manager": {"royal_marriage": wed}}, tag={3: "A0A", 15: "A0B"}, date=lambda date: date,
                          home={0: 3, 50347961: 15})
    assert export.Extract.relations(one)["marriages"] == [["A0A", "A0B", "fu_c_0", "fu_c_50347961", "173.2.8"]]
    one.home = {0: 3}                                          # the other one lives in a society now
    assert export.Extract.relations(one)["marriages"] == []


def test_marriages_name_persons_by_their_place_in_the_file():
    text = playworld.marriage(playworld.numbers_of_persons({"characters": {"x": {}, "y": {}, "z": {}}}), "A0A", "A0B", "z", "x", "1.1.1")
    assert re.findall(r"flag = (\w+) target = \{ type = char identity = (\d)", text) == [("first", "2"), ("second", "0")]


def test_buildings_that_a_village_cannot_have():
    assert "rural_settlement" in playworld.unfit()["hospital"]
    assert "rural_settlement" not in playworld.unfit()["market_village"]


def test_gods_keep_their_enemies():
    """A save writes a number below zero as 2**64 minus it, times 100,000."""
    def variables(name, **values):
        return {"name": name, "list": [{"key": {"object": f"fu_{k}"}, "value": {"type": "value", "identity": v}}
                                       for k, v in values.items()]}
    save = {"variables": {"map_data": [
        variables("fu_power", god_01=855665, god_02=0), variables("fu_income", god_01=344),
        variables("fu_opinion_01", god_02=2**64 - 4000000), variables("fu_opinion_02", god_01=3100000)]}}
    assert export.Extract.gods(SimpleNamespace(save=save)) == {
        "god_01": {"power": 8.55665, "income": 0.00344, "relations": {"god_02": -40}},
        "god_02": {"power": 0, "income": 0, "relations": {"god_01": 31}}}


@whole
def test_opinions_of_gods_stay_in_their_range(data):
    opinions = [r for g in data["gods"].values() for r in g["relations"].values()]
    assert all(-100 <= r <= 100 for r in opinions)
    assert min(opinions) < 0 < max(opinions)


def test_faiths_that_woke_are_there_from_the_first_day():
    import simworld
    world = simworld.load(1)[0]
    rel = "in_game/common/religions/fu_religions.txt"
    before, after = (worldfiles.faith_files(world, awake)[rel] for awake in [(), ("faith_07_h",)])
    assert before.count("enable = ") == after.count("enable = ") + 1


def test_every_kind_of_event_has_its_sentences():
    s = content.load("chronicle")["events"]
    kinds = set(chronicle.FOUNDING.values()) | set(chronicle.SIMPLE.values())
    kinds |= {"rebels", "settled", "ruler", "size", "convert", "apostate", "quarrel", "peace"}
    kinds |= {"plague", "pandemic", "famine", "eruption", "cataclysm", "doom"}
    kinds |= {f"up_{k}" for k in re.findall(r"fu_(?:upheaval_line|region_food) = \{ kind = (\w+)", (
        MOD_SRC / "sim/in_game/common/scripted_effects/fu_upheavals.txt").read_text(encoding="utf-8"))}
    kinds |= {f"miracle_{t}" for t in ("minor", "medium", "great")}
    assert kinds == set(s)
    for kind, e in s.items():
        assert len(e["en"]) == len(e["ru"]), kind
        for en, ru in zip(e["en"], e["ru"]):
            assert re.search("[а-я]", ru) and not re.search("[а-я]", en), kind
            assert "—" not in en + ru, kind


def test_the_same_event_twice_is_told_differently():
    event = {"kind": "war", "variant": 0, "year": 1, "names": {"who": "A", "whom": "B", "where": "C"}}
    texts = [t["en"] for _, _, t in chronicle.in_order([event | {"date": (1, 1, d)} for d in (1, 2)])]
    assert texts[0] != texts[1]


def test_many_events_of_one_kind_give_way():
    many = [{"kind": "war", "world": 20, "date": (i, 1, 1)} for i in range(50)]
    rare = [{"kind": "heresy", "world": 15, "date": (60, 1, 1)}]
    assert rare[0] in chronicle.best(many + rare, "world", 20)


# --- the whole world ---------------------------------------------------------------------------------

@whole
def test_names(data, named):
    assert placenames.check(data, *named)[0] == []


@whole
def test_chronicle(data, named):
    story = chronicle.make(data, *named)
    assert chronicle.check(data, story)[0] == []
    broken = copy.deepcopy(story)
    broken["countries"][next(iter(data["countries"]))] = []
    assert chronicle.check(data, broken)[0]


@whole
def test_compare_sees_what_differs(data):
    """A state made of the export itself passes; a lost location and other believers do not."""
    land, countries = data["locations"], data["countries"]
    gov = {t: c["government"] for t, c in countries.items()}
    owned = {k: v for k, v in land.items() if "owner" in v}
    race, faith, literate, people = Counter(), Counter(), Counter(), Counter()
    for k, v in land.items():
        for kind, n, r, f, part, one in v["pops"]:
            race[k, r] += n
            people[k, (r, one)] += n
            faith[k, f] += n
            literate[k, kind] += n * part / 100
    camps = {k: tag for tag, o in data["others"].items() for k in o.get("land", [])}
    now = {"owner": {k: v["owner"] for k, v in owned.items()} | camps, "race": race, "faith": faith, "literacy": literate, "people": people,
           "good": {k: v["good"] for k, v in land.items()}, "rank": {k: v["rank"] for k, v in owned.items()},
           "rights": {k: v["rights"] for k, v in owned.items() if "rights" in v},
           "works": {k: v["works"] for k, v in owned.items()},
           "development": {k: v["development"] for k, v in owned.items()},
           "capital": {t: c["capital"] for t, c in countries.items()},
           "country faith": {t: c["faith"] for t, c in countries.items()},
           "ruler": {t: data["characters"][g["ruler"]]["name"] for t, g in gov.items() if "ruler" in g},
           "advances": {t: set(c["advances"]) for t, c in countries.items()}, "laws": {t: g["laws"] for t, g in gov.items()},
           "reforms": {t: set(g["reforms"]) for t, g in gov.items()},
           "privileges": {t: set(g["privileges"]) for t, g in gov.items()},
           "gold": {t: c["currencies"].get("gold", 0) for t, c in countries.items()},
           "marriages": {frozenset(m[:2]) for m in data["relations"]["marriages"]},
           "mutual": {frozenset(m[:2]) for m in data["relations"]["mutual"]},
           "unions": {frozenset(u["members"]) for u in data["unions"]}, "wars": 0}
    assert export.compare(data, dict(now))[0] == []
    lost = dict(list(now["owner"].items())[1:])
    assert export.compare(data, now | {"owner": lost})[0]
    assert export.compare(data, now | {"faith": Counter({(k, "faith_01"): n for (k, _), n in faith.items()})})[0]
    assert export.compare(data, now | {"wars": 1})[0]


def test_reigns_follow_one_another():
    def term(n, start, end):
        return {"character": f"fu_c_{n}", "start": start, "end": end, "number": None}
    held = [term(1, "849.3.1", "873.8.10"), term(2, "854.2.24", "849.3.1"), term(3, "873.8.11", "894.12.29"),
            term(4, "890.1.1", "900.1.1"), term(5, "900.1.1", "900.1.1"), term(6, "900.1.1", None)]
    text = "\n".join(playworld.terms({"terms": held, "ruler": "fu_c_6"}))
    assert re.findall(r"character = fu_c_(\d)", text) == ["1", "3", "4", "6"]
    assert re.findall(r"end_date = (\S+)", text) == ["873.8.10", "890.1.1", "900.1.1"]


def test_what_the_game_could_not_read_is_found(tmp_path):
    line = 'Error: "Unexpected token: name, near line: 251285" in file: "{}/05_characters.txt" near line: 251285\n'
    (tmp_path / "debug.log").write_text(line.format("setup/fu_1") + line.format("common/cultures"), encoding="utf-8")
    assert export.unread(tmp_path) == [("Unexpected token: name, near line: 251285", "setup/fu_1/05_characters.txt")]


def test_some_institutions_stay_at_home():
    tree = mapdata.hierarchy()
    home = next(k for k, v in tree.items() if v[2] == "crescent_region")
    near = next(k for k, v in tree.items() if v[1] == "middle_east" and v[2] != "crescent_region")
    far = next(k for k, v in tree.items() if v[1] != "middle_east")
    full = {"institutions": {"feudalism": 100, "meritocracy": 100}}
    text = playworld.institutions({"institutions": {"feudalism": far, "meritocracy": home},
                                   "locations": {home: full, near: full, far: full}})
    known = {loc: set(re.findall(r"(\w+) = yes", body)) for loc, body in re.findall(r"(\w+) = \{ ([^{}]*) \}", text)}
    assert known[home] == known[near] == {"feudalism", "meritocracy"} and known[far] == {"feudalism"}


def test_a_half_spread_institution_keeps_its_progress():
    place = next(iter(mapdata.hierarchy()))
    data = {"institutions": {}, "locations": {place: {"institutions": {"feudalism": 100, "legalism": 37.25, "banking": 0}}}}
    assert re.findall(r"(\w+) = yes", playworld.institutions(data)) == ["feudalism"]         # a number there means a complete one
    assert playworld.half_spread(data) == [f"location:{place} = {{ change_institution_progress = {{ type = institution:legalism value = 37.25 }} }}"]


def test_a_year_without_wars_can_be_exported():
    assert export.entries({"database": []}) == {}
    assert export.entries({"database": {"1": {"type": "war"}, "2": "none"}}) == {"1": {"type": "war"}}


def test_the_first_day_is_the_date_that_a_save_leaves_out():
    assert ({"birth_date": export.FIRST_DAY} | {"name": "x"})["birth_date"] == "1.1.1"
    assert export.shift_date(export.FIRST_DAY, 1306) == "1307.1.1"


def test_a_home_without_a_level_of_integration_is_core_land():
    place = {"owner": 3, "raw_material": "fu_x", "rank": "rural_settlement", "integration_data": [{"integration": "none", "integration_owner": 3}]}
    world = SimpleNamespace(locations={7: place, 8: place, 9: place | {"integration_data": [{"integration": "integrated", "integration_owner": 3}]}},
                            countries={3: {"capital": 7}}, location_pops=lambda i: [])
    one = SimpleNamespace(world=world, tag={3: "A0A"}, place=str, rights=lambda: {5: "staple_port", 6: "granary_town"})
    place |= {"town_rights": [5, 6], "max_raw_material_workers": 12}
    out = export.Extract.locations(one)
    assert {k: v["status"] for k, v in out.items()} == {"7": "core", "8": "conquered", "9": "integrated"}
    assert out["7"]["rights"] == ["granary_town", "staple_port"] and "rights" not in out["9"]
    assert out["7"]["works"] == 12 and out["9"]["works"] == 0


def test_workers_without_works_start_as_peasants_of_their_own_people():
    pops = [["laborers", 6.0, "orc", "f", 5, 1], ["laborers", 6.0, "elf", "f", 5, 2], ["peasants", 20.0, "elf", "f", 5, 2]]
    out = playworld.without_surplus({"pops": pops, "works": 8})             # 4 in buildings, 2 for a tenth of the peasants
    assert {(p[0], p[2]): round(p[1], 3) for p in out} == {("laborers", "orc"): 3, ("peasants", "orc"): 3, ("laborers", "elf"): 3, ("peasants", "elf"): 23}
    assert playworld.without_surplus({"pops": pops, "works": 1}) == pops == playworld.without_surplus({"pops": pops})


def test_the_first_day_sets_the_works_and_the_gold():
    data = {"countries": {"A0A": {"currencies": {"gold": 5}}}, "others": {}, "locations": {"here": {"owner": "A0A", "works": 12}, "wild": {}}}
    text = playworld.first_day(data)
    assert "location:here = { change_max_raw_material_workers = { value = 12 subtract = rgo_level } }" in text and "wild" not in text


def test_countries_keep_their_mentality(monkeypatch):
    monkeypatch.setattr(playworld.kinds, "setup", lambda data: [])
    one = {"government": {}, "capital": "here", "rank": None, "advances": [], "currencies": {}, "accepted": [], "tolerated": [],
           "court_language": "a", "liturgical_language": "b", "areas": [], "provinces": []}
    monkeypatch.setattr(playworld, "government", lambda g: "")
    text = playworld.countries({"locations": {}, "characters": {}, "countries": {"A0A": one | {"mentality": "ai_friendly"}, "A0B": one}})
    assert text.count("ai_personality") == 1 and "ai_personality = ai_friendly" in text


def test_works_of_art_that_still_stand():
    work = {"type": "statue", "location": 7, "origin": 8, "quality": 41.9, "creation_date": "900.1.1"}
    save = {"work_of_art_manager": {"database": {
        0: work, 1: work | {"destroyed_date": "950.1.1"}, 2: {"quality": 9.5},                      # the last entry is no work
        3: work | {"creation_date": "20.5.1", "artist": 5, "key": "a_key"}, 4: work | {"artist": 6}}}}
    one = SimpleNamespace(save=save, home={5: 3}, date=lambda d: d, place=lambda i: f"loc{i}")
    made = export.Extract.art(one)
    assert [w["made"] for w in made] == ["20.5.1", "900.1.1", "900.1.1"] and [w.get("artist") for w in made] == ["fu_c_5", None, None]
    assert ("statue = { artist = fu_c_5 location = loc7 origin = loc8 quality = 42 creation_date = 20.5.1 key = a_key }"
            in playworld.art({"art": made}))


def test_ministers_keep_their_seats_and_what_they_do():
    def seat(index, who, actor=3, targets=(), **done):
        return {"index": index, "character": who, "params": {"actor": actor, "named_targets": [
            {"flag": f, "target": {"type": k, "identity": i}} for f, k, i in targets]}, "implemented_government_action": done}

    save = {"provinces": {"database": {5: {"owner": 3, "capital": 7}, 6: {"owner": 4, "capital": 8}}}, "cabinet_manager": {"database": {
        1: seat(1, 21, date="1336.5.1", object="develop_province", targets=[("target", "prov", 5)]),
        2: seat(0, 20, date="1330.1.1", object="change_societal_values") | {"societal_values": "x_vs_y", "dir": 1},
        3: seat(2, 22, date="1336.5.1", object="develop_province", targets=[("target", "prov", 6)]),        # a province of another country
        4: seat(3, 23, date="1336.5.1"), 5: seat(0, 30, actor=9), 6: seat(4, 24), 7: "none"}}}
    people = {k: {"alive_data": {}} for k in (20, 21, 22, 23, 30)} | {24: {}}
    one = SimpleNamespace(save=save, tag={3: "A0A"}, home=dict.fromkeys((20, 21, 22, 23, 24), 3), people=people, date=lambda d: d,
                          place=lambda i: f"loc{i}", world=SimpleNamespace(religions={}, cultures={}))
    made = export.Extract.cabinet(one)
    assert made == {"A0A": [
        {"who": "fu_c_20", "does": "change_societal_values", "since": "1330.1.1", "targets": {}, "value": ["x_vs_y", 1]},
        {"who": "fu_c_21", "does": "develop_province", "since": "1336.5.1", "targets": {"target": ["province", "loc7"]}},
        {"who": "fu_c_22"}, {"who": "fu_c_23"}]}
    line = playworld.ministers({"cabinet": made})[0]
    assert line.startswith("c:A0A = { add_character_to_first_open_cabinet = { target = character:fu_c_20 }") and line.count("add_character") == 4
    assert line.count("set_cabinet_action") == 1 and "{ type = cabinet_action:develop_province target = location:loc7.province }" in line


def test_a_law_of_inheritance_fits_the_government():
    assert export.inheritance("tribe", "cognatic_primogeniture") == "tribal_oldest_male"
    assert export.inheritance("monarchy", "tribal_oldest_male") == "cognatic_primogeniture"
    assert export.inheritance("theocracy", "bishopric_elective") == "bishopric_elective"
    assert export.inheritance("republic", "fu_queens") == "fu_council_of_women"
    assert export.inheritance("monarchy", "fu_queens") == "fu_queens"
    assert export.inheritance("republic", "fu_five_years") == "fu_five_years"
    assert export.inheritance("monarchy", "fu_five_years") == "cognatic_primogeniture"


def test_glass_lies_in_a_world_whose_history_did_not_know_it(tmp_path, monkeypatch):
    found = raw_goods.found_in(1)
    (tmp_path / "world.json").write_text(json.dumps({"locations": {k: {"good": "sand"} for k in [*found, "elsewhere"]}}), encoding="utf-8")
    monkeypatch.setattr(export, "folder", lambda seed: tmp_path)
    made = export.history_end(1)["locations"]
    assert {k for k, v in made.items() if v["good"] == "glass"} == set(found) and made["elsewhere"]["good"] == "sand"
