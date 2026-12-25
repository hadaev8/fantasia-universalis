"""Export of a history (tools/export.py, playworld.py, placenames.py, chronicle.py). Small made-up data where possible;
the tests of the whole world need worlds/1/export/world.json, which `python tools/export.py extract --seed 1` makes."""
import copy
import re
from collections import Counter

import pytest

import chronicle
import content
import export
import mapdata
import placenames
import playworld
import worldfiles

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


def test_a_regency_ends_the_last_reign():
    g = {"regency": {"start": "9.1.1"}, "terms": [reign("a", "1.1.1", None)]}
    assert "end_date = 9.1.1" in playworld.terms(g)[0]


def test_wars_become_truces():
    text = playworld.truces({"wars": [[["A0A", "A0B"], ["A0C"]]]})
    assert text.count("attacker") == 2 and text.count("defender") == 1 and "truce = {" in text and "\twar = {" not in text
    assert f"months = {content.load('play')['truce_months']}" in text


def test_marriages_name_persons_by_their_place_in_the_file():
    text = playworld.marriage({"characters": {"x": {}, "y": {}, "z": {}}}, "A0A", "A0B", "z", "x", "1.1.1")
    assert re.findall(r"flag = (\w+) target = \{ type = char identity = (\d)", text) == [("first", "2"), ("second", "0")]


def test_buildings_that_a_village_cannot_have():
    assert "rural_settlement" in playworld.unfit()["hospital"]
    assert "rural_settlement" not in playworld.unfit()["market_village"]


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
    race, faith, literate = Counter(), Counter(), Counter()
    for k, v in land.items():
        for kind, n, r, f, part in v["pops"]:
            race[k, r] += n
            faith[k, f] += n
            literate[k, kind] += n * part / 100
    now = {"owner": {k: v["owner"] for k, v in owned.items()}, "race": race, "faith": faith, "literacy": literate,
           "good": {k: v["good"] for k, v in land.items()}, "rank": {k: v["rank"] for k, v in owned.items()},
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
