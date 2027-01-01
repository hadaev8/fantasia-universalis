"""Events between gods and the schism of a pantheon (tools/riftbook.py, mod_src/play/.../fu_schism.txt)."""
import re

import pytest

import content
import export
import playworld
import riftbook
import simworld
from paths import MOD_SRC

PLAY = MOD_SRC / "play"


@pytest.fixture(scope="module")
def world():
    return playworld.world_now(export.load(1))


@pytest.fixture(scope="module")
def script(world):
    written = "\n".join(re.sub(r"#.*", "", f.read_text(encoding="utf-8")) for f in PLAY.rglob("fu_schism.txt"))
    return written, riftbook.files(world)


def test_the_table_is_complete(world):
    assert riftbook.problems(world) == []
    assert {k for e in riftbook.event_list().values() for k in [e.get("tie")] if k} == {
        "spouses", "former spouses", "parent", "betrayal", "unlikely friends", "allies in aspect", "rivals in aspect"}


def test_brackets_close(script):
    for text in (script[0], *script[1].values()):
        assert text.count("{") == text.count("}")


def test_the_first_day_gives_the_relations_of_1337(world):
    lines = "\n".join(riftbook.first_day(world, simworld.load(1)[0]["relations"]))
    found = {(n, a, b): float(v) for n, a, b, v in re.findall(r"name = fu_(nature|strife|grudge)_(\d+) key = god:fu_(god_\d+) value = (\S+)", lines)}
    for g, others in world["relations"].items():
        for other, now in others.items():
            n = riftbook.number(g)
            assert abs(found["nature", n, other] + found["strife", n, other] - now) < 0.02 and found["grudge", n, other] == 0


def test_only_a_faith_with_two_leaders_can_split(world):
    faiths = {f["id"]: f for f in world["faiths"]}
    for f, (a, b, rift) in riftbook.torn_faiths(world).items():
        assert {a["parent"], b["parent"]} == {f} and rift[0] != rift[1] and {a["head"], b["head"]} <= set(faiths[f]["gods"])


def test_everything_that_is_called_exists(script):
    written, made = script
    text = written + made["in_game/common/scripted_effects/fu_rift_world.txt"] + made["in_game/events/fu_between.txt"]
    known = set(re.findall(r"^(fu_\w+) = ", "\n".join(f.read_text(encoding="utf-8") for f in PLAY.rglob("*.txt")) + text, re.M)) | {"fu_add_power"}
    called = set(re.findall(r"(?<![\w:.|])(fu_[a-z]\w*) = (?:yes\b|\{)", text))
    assert not called - known
    assert set(re.findall(r"\bid = (fu_schism\.\d+)", written)) <= set(re.findall(r"^(fu_schism\.\d+) = ", written, re.M))


def test_texts(script):
    texts = content.load("play_texts")
    for key in set(re.findall(r"(?:name|title|desc|custom_tooltip) = \"?(fu_schism\w+)", script[0])) - {"fu_schism", "fu_schism_rests"}:
        assert set(texts[key]) == {"en", "ru"}, key
