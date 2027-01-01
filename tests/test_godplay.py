"""The gods in play (tools/godplay.py, mod_src/play): formulas and the script made from the tables."""
import re

import pytest

import content
import export
import godplay
import playworld
import religion
import vanilla
from paths import MOD_SRC

WRITTEN = MOD_SRC / "play/in_game/common"


@pytest.fixture(scope="module")
def made():
    data = export.load(1)
    world = playworld.world_now(data)
    return data, world, godplay.files(data, world)


def test_the_share_of_a_god_follows_spec_5_1():
    one, two, three = ({"gods": [f"god_0{i}" for i in range(1, n + 1)], "head": "god_01"} for n in (1, 2, 3))
    assert godplay.parts("god_01", one, "god_01") == 1
    assert (godplay.parts("god_01", two, "god_01"), godplay.parts("god_02", two, "god_02")) == (0.8, 0.6)
    assert (round(godplay.parts("god_01", three, "god_01"), 2), godplay.parts("god_02", three, "god_02")) == (0.67, 0.5)
    for faith in (one, two, three):                                 # nothing is lost, with a patron and without
        for patron in (None, faith["gods"][-1]):
            assert abs(sum(godplay.parts(g, faith, patron) for g in faith["gods"]) - 1) < 1e-9


def test_every_believer_feeds_a_god_whatever_the_faith_of_the_country(made):
    data, world, _ = made
    faiths, per = {f["id"]: f for f in world["faiths"]}, content.load("power")["power"]["per_million"]
    audience = {g["id"]: g["audience"] for g in world["gods"]}
    people = godplay.people(data)
    believers = sum(n for c in people.values() for f, n in c.items() if f in faiths) / 1000
    total = sum(godplay.incomes(data, world).values())
    assert believers * per * min(audience.values()) <= total <= believers * per * max(audience.values())


def test_likes_and_dislikes_have_a_condition_each():
    text = (WRITTEN / "scripted_triggers/fu_commandments.txt").read_text(encoding="utf-8")
    have = set(re.findall(r"^(fu_(?:like|dislike)_\w+) = \{", text, re.M))
    want = {f"fu_{what[:-1]}_{sphere}_{i}" for sphere, x in religion.load("behaviour")["spheres"].items()
            for what in ("likes", "dislikes") for i in range(1, len(x[what]) + 1)}
    assert have == want


def test_a_god_looks_at_its_two_heaviest_spheres(made):
    data, world, files = made
    known, table = religion.aspects(), religion.load("behaviour")
    for g in world["gods"]:
        likes, dislikes = godplay.lines_of(g["aspects"], known, table)
        assert (len(likes), len(dislikes)) in ((3, 2), (4, 3))
        said = religion.lines_of(g["aspects"], known, table)
        assert (len(likes), len(dislikes)) == tuple(map(len, said))
    assert files[godplay.EFFECTS].count("scope:fu_god = god:") == 2 * len(world["gods"])


def test_no_other_source_of_favour_is_left_in_the_play_build():
    play, history = vanilla.plan(build="fu_play"), vanilla.plan(build="fu_sim")
    assert "monthly_religious_influence" in play["drop"] and "monthly_religious_influence" not in history["drop"]
    assert "monthly_religious_influence" not in vanilla.plan()["drop"]


def test_the_head_gives_its_modifier_to_the_faith_and_the_temple_life_no_favour(made):
    data, world, _ = made
    import worldfiles
    gods = {g["id"]: g for g in world["gods"]}
    path = "in_game/common/religions/fu_religions.txt"
    text = worldfiles.faith_files(world, data["awake"], gift=godplay.faith_modifier)[path]
    old = worldfiles.faith_files(world, data["awake"])[path]
    assert "monthly_religious_influence" not in text
    for f in world["faiths"]:
        body = re.search(rf"^fu_{f['id']} = \{{(.*?)^\}}", text, re.M | re.S)[1]
        assert all(f"{m} = {v}\n" in body for m, v in godplay.faith_modifier(f, gods).items())
    assert old != text


def test_nobody_starts_with_more_than_half_of_the_favour(made):
    data = made[0]
    text = playworld.countries({**data, "countries": dict(list(data["countries"].items())[:300])})
    found = [float(x) for x in re.findall(r"religious_influence = ([\d.]+)", text)]
    assert found and max(found) == content.load("power")["favour"]["new_age"]


def test_texts_of_play_are_in_both_languages():
    texts = content.load("play_texts")
    assert all(set(v) == {"en", "ru"} and all(v.values()) for v in texts.values())
    script = "\n".join(f.read_text(encoding="utf-8") for f in WRITTEN.rglob("*.txt"))
    named = set(re.findall(r'(?:text|custom_tooltip) = "?(fu_\w+)"?', script)) | set(re.findall(r"^\t\tname = \"(fu_\w+)\"", script, re.M))
    named |= {k for k in re.findall(r"^(fu_\w+) = \{", (WRITTEN / "generic_actions/fu_gods.txt").read_text(encoding="utf-8"), re.M)}
    assert named and not named - set(texts), sorted(named - set(texts))


def test_a_fuller_pool_keeps_less_of_a_gift():
    """Without it the pools were full after twenty years (PLAN 6.10)."""
    import sys
    from paths import ROOT
    sys.path.insert(0, str(ROOT / "experiments/rewards"))
    import pools
    world = {"often": {1339: (0, 100)}, "seldom": {1339: (0, 100)}}
    countries = [(f"A{i}", "often", 50, 1.2) for i in range(60)] + [(f"B{i}", "seldom", 50, 0.3) for i in range(60)]
    line, _ = pools.run(world, countries, 1, 100, brake=True)
    often, seldom = (sum(line[g][50:]) / 50 for g in ("often", "seldom"))
    assert 0.05 < often < seldom < 0.95
    script = (MOD_SRC / "play/in_game/common/scripted_effects/fu_gods.txt").read_text(encoding="utf-8")
    assert script.index("name = fu_room") < script.index("fu_add_power = { amount = local_var:fu_part }")
