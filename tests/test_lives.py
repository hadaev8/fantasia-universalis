import json

import export
import lives
from eventlog import Event


def event(year, kind, who="", whom="", where="", details=""):
    return Event((year, 1, 1), kind, who, whom, where, details)


LOG = [
    event(1, "SPAWN", "AAA", where="old_town", details="start 1 orc_1 faith_a"),
    event(50, "SPAWN", "BBB", "AAA", "ford", "daughter 2 orc_1 faith_a"),
    event(60, "CAPITAL", "AAA", where="new_town", details="old_town 1 chosen"),
    event(90, "END", "AAA", "BBB", "new_town", "military 1 orc_2 7"),
    event(95, "SPAWN", "AAA", "BBB", "hill", "collapse 3 orc_2 faith_b"),
    event(99, "END", "BBB", details="landless 2 orc_1 12"),
]


def test_a_tag_used_again_is_another_country():
    found = lives.countries(LOG)
    assert [found[n]["tag"] for n in (1, 2, 3)] == ["AAA", "BBB", "AAA"]
    assert found[1]["ended"] == [90, 1, 1] and found[1]["by"] == 2 and found[1]["most"] == 7
    assert found[1]["people"] == "orc_1" and found[1]["last_people"] == "orc_2"
    assert found[1]["capitals"] == [[[1, 1, 1], "old_town"], [[60, 1, 1], "new_town"]]
    assert found[2]["parent"] == 1 and found[3]["parent"] == 2
    assert found[2]["how"] == "landless" and found[2]["by"] is None
    assert lives.living(found) == {"AAA": 3}


def test_the_number_in_the_save_decides():
    """A revolt that wins changes its tag, and a country of the last months has no number yet."""
    found = lives.countries(LOG[:5])
    saved = {"X1": (3, "BBB", "orc_2", "faith_b", "hill"), "X2": (2, "BBB", "orc_1", "faith_a", "ford"),
             "X3": (None, "DDD", "elf_4", "faith_a", "bay")}
    assert lives.settle(found, saved, [100, 1, 1]) == {"X1": 3, "X2": 2, "X3": 4}
    assert found[3]["tag"] == found[2]["tag"] == "BBB"
    assert found[4]["tag"] == "DDD" and found[4]["why"] == "other" and found[4]["capitals"] == [[[100, 1, 1], "bay"]]
    left = lives.countries(LOG[:5])
    assert lives.settle(left, {"X1": (3, "AAA", "orc_2", "faith_b", "hill")}, [100, 1, 1]) == {"X1": 3}
    assert left[2]["ended"] == [100, 1, 1] and left[2]["last_capital"] == "ford"
    assert [e.details for e in lives.until(LOG, (90, 1, 1))] == [e.details for e in LOG[:4]]
    assert lives.number({"variables": {"data": [{"flag": "fu_life", "data": {"type": "value", "identity": 1200000}}]}}) == 12
    assert lives.number({}) is None


def test_a_log_from_before_the_numbers_has_no_lives():
    assert lives.countries([event(1, "SPAWN", "AAA", where="x", details="start")]) == {}


def test_a_slot_used_again_is_another_people():
    log = [event(100, "PEOPLE", "orc_2", "orc_1", "hill", "born"), event(200, "PEOPLE", "orc_2", "orc_1", "hill", "gone"),
           event(300, "PEOPLE", "orc_2", "orc_1", "bay", "born"), event(400, "PEOPLE", "orc_1", "orc_2", "old_town", "gone")]
    first, second, third = lives.peoples(log, {"orc_1": "old_town"})
    assert first == {"slot": "orc_1", "born": [1, 1, 1], "parent": None, "home": "old_town", "ended": [400, 1, 1], "into": 2}
    assert second["parent"] == 0 and second["into"] == 0 and second["ended"] == [200, 1, 1]
    assert third["home"] == "bay" and "ended" not in third


def test_lives_can_be_written_and_read():
    found = lives.countries(LOG)
    assert json.loads(export.dump({"lives": found}))["lives"] == {str(n): v for n, v in found.items()}
