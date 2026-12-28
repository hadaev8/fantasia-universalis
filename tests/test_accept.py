"""Every limit of SPEC 9.5 has a world that keeps it and a world that breaks it."""
import re
from dataclasses import replace

import pytest

import accept
import content
from paths import ROOT

LIVING = [r for r, d in content.load("races")["races"].items() if d["share"]]
VANILLA = accept.content.load("start_advances")["median"]
GOOD = accept.Facts(
    year=1337, countries=700, people=300, races=dict.fromkeys(LIVING, 25000.0),
    faiths=dict.fromkeys([f"faith_{i:02}" for i in range(1, 17)], 18000.0) | {"faith_blood": 6000.0, "faith_apostate": 6000.0},
    largest=0.06, non_monarchies=0.2, necromancers=3, necromancer_people=0.03, tech=VANILLA, empty=0.35, markets=70)


def without(d, n):
    """The same people without the first n kinds."""
    return dict(list(d.items())[n:])


def test_a_good_world_passes():
    assert accept.failures(GOOD) == []


CASES = [  # (part of the message, a change that is still allowed, a change that is not)
    ("living races", {"races": without(GOOD.races, 24)}, {"races": without(GOOD.races, 25)}),
    ("largest country", {"largest": 0.12}, {"largest": 0.121}),
    ("countries", {"countries": 300}, {"countries": 299}),
    ("countries", {"countries": 1800}, {"countries": 1801}),
    ("non-monarchies", {"non_monarchies": 0.15}, {"non_monarchies": 0.14}),
    ("non-monarchies", {"non_monarchies": 0.25}, {"non_monarchies": 0.26}),
    ("living faiths", {"faiths": without(GOOD.faiths, 6)}, {"faiths": without(GOOD.faiths, 7)}),
    ("largest faith", {"faiths": GOOD.faiths | {"faith_01": 140000.0}}, {"faiths": GOOD.faiths | {"faith_01": 160000.0}}),
    ("necromancer republics", {"necromancers": 2}, {"necromancers": 1}),
    ("people of necromancers", {"necromancer_people": 0.15}, {"necromancer_people": 0.16}),
    ("people, millions", {"people": 197}, {"people": 196}),
    ("people, millions", {"people": 511}, {"people": 512}),
    ("technology", {"tech": 0.9 * VANILLA}, {"tech": 0.89 * VANILLA}),
    ("technology", {"tech": 1.1 * VANILLA}, {"tech": 1.12 * VANILLA}),
    ("later ages", {"late_tech": []}, {"late_tech": ["printing_press"]}),
    ("empty land", {"empty": 0.2}, {"empty": 0.19}),
    ("empty land", {"empty": 0.45}, {"empty": 0.46}),
    ("markets", {"markets": 50}, {"markets": 49}),
    ("markets", {"markets": 150}, {"markets": 151}),
]


@pytest.mark.parametrize("name,good,bad", CASES)
def test_limit(name, good, bad):
    assert accept.failures(replace(GOOD, **good)) == []
    found = accept.failures(replace(GOOD, **bad))
    assert len(found) == 1 and name in found[0]


def test_every_limit_has_a_case():
    names = [row[0] for row in accept.limits(GOOD)]
    assert all(any(case in n for case, _, _ in CASES) for n in names)


def test_the_table_of_the_spec_is_covered():
    text = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| ([^|]+) \| ([^|]+) \|$", text.split("### 9.5.")[1].split("### 9.6.")[0], re.M)[1:]
    assert len(rows) == 10, "the table has changed: compare it with accept.limits"


def test_a_handful_of_survivors_is_not_a_living_race():
    races = GOOD.races | {r: 1.0 for r in LIVING[:3]}
    assert accept.living_races(replace(GOOD, races=races)) == len(LIVING) - 3


def test_undead_and_godless_do_not_count():
    f = replace(GOOD, races=GOOD.races | {"undead": 5000.0})
    assert accept.living_races(f) == len(LIVING) == 49 and len(accept.living_faiths(f)) == 16


def test_vanilla_start_is_known():
    assert 50 <= VANILLA <= 70 and accept.advances()["written_alphabet"] == "age_1_traditions"
