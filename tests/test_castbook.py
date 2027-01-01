"""The miracles as script (tools/castbook.py, tools/castworld.py): data/miracles.yaml, miracle_script.txt and miracle_texts.yaml fit together."""
import re

import pytest

import castbook
import content
import export
import godplay
import playworld
import religion
from paths import MOD_SRC

PLAY = MOD_SRC / "play"


@pytest.fixture(scope="module")
def made():
    data = export.load(1)
    world = playworld.world_now(data)
    files = godplay.files(data, world)
    for f in PLAY.rglob("*.txt"):
        files[f.relative_to(PLAY).as_posix()] = f.read_text(encoding="utf-8")
    return data, world, files


def test_every_miracle_has_script_and_texts_in_both_languages():
    assert not castbook.problems()
    assert {castbook.base(m) for m in castbook.read()} == set(castbook.table())


def test_reading_of_script():
    assert castbook.blocks("a = { b = 1 } c = up") == [("a", "b = 1"), ("c", "up")]
    assert castbook.tidy('value = @A."spy_network(@T)"', "x") == 'value = "scope:actor.spy_network(scope:target)"'
    assert castbook.tidy("modifier = talk", "dreams", ["talk"]) == "modifier = fu_m_dreams_talk"
    with pytest.raises(ValueError):
        castbook.blocks("a = { b = 1 } }")


def test_brackets_of_every_file(made):
    for name, text in made[2].items():
        if name.endswith(".txt"):
            plain = re.sub(r"#.*|\"[^\"]*\"", "", text)
            assert plain.count("{") == plain.count("}"), name


def test_everything_that_is_called_exists(made):
    script = {n: re.sub(r"#.*", "", t) for n, t in made[2].items() if n.endswith(".txt")}
    common = [f.read_text(encoding="utf-8-sig") for f in (MOD_SRC / "common").rglob("*.txt")]
    known = {m for t in [*script.values(), *common] for m in re.findall(r"^(fu_[\w.]+) = ", t, re.M)}
    called = {m for t in script.values() for m in re.findall(r"(?<![\w:.|])(fu_[a-z]\w*) = (?:yes|no)\b", t)}
    assert not called - known
    events = {m for t in script.values() for m in re.findall(r"\bid = (fu_\w+\.\d+)", t)}
    assert events and not events - known
    ours = {m for t in script.values() for m in re.findall(r"modifier = (fu_m_\w+)", t)}
    assert ours and not ours - known


def test_every_text_exists_in_both_languages(made):
    for lang in ("english", "russian"):
        words = {k for n, t in made[2].items() if n.endswith(f"l_{lang}.yml") for k in re.findall(r"^ ([\w.]+):", t, re.M)}
        for name, text in made[2].items():
            if name.endswith(".txt") and "/events/" in name or "generic_actions" in name:
                named = set(re.findall(r'\b(?:title|desc|name|text|custom_tooltip) = "?(fu_\w+)"?', text))
                named -= set(re.findall(r'(?:variable|_list|_map) = \{\s+name = (\w+)', text))
                assert not named - words, (lang, name, sorted(named - words)[:5])
        assert all(f"fu_m_{castbook.key(m)}" in words and f"fu_m_{castbook.key(m)}_desc" in words for m in castbook.read())


def test_who_grants_what(made):
    _, world, files = made
    granted = castbook.grants(world)
    assert all(len(granted[m]) == len(world["gods"]) for m in castbook.COMMON)
    text = files["in_game/common/scripted_triggers/fu_miracles.txt"]
    for m, gods in granted.items():
        body = re.search(rf"^fu_god_grants_{m} = \{{(.*?)^\}}", text, re.M | re.S)[1]
        assert set(re.findall(r"god:fu_(god_\d+)", body)) == (set() if m in castbook.COMMON else set(gods)), m


def test_prices_follow_the_tier(made):
    text, tiers = made[2]["in_game/common/scripted_effects/fu_miracles.txt"], content.load("power")["tiers"]
    for m in castbook.read():
        k, tier = castbook.key(m), tiers[castbook.table()[castbook.base(m)]["tier"]]
        body = re.search(rf"^fu_answer_{k} = \{{(.*?)^\}}", text, re.M | re.S)[1]
        name = castbook.table()[castbook.base(m)]["tier"]
        assert "fu_decide = {" in body and f"fu_does_not = {{ tier = {name} }}" in body
        assert f"power = {tier['power']} }}" in re.search(rf"^fu_try_{k} = \{{(.*?)^\}}", text, re.M | re.S)[1]          # set aside when it is asked for


def test_the_kinds_of_holy_sites_follow_the_spheres(made):
    text = made[2]["in_game/common/holy_site_types/fu_sites.txt"]
    assert set(re.findall(r"^fu_site_(\w+) = ", text, re.M)) == set(religion.TITLES)


def test_a_vanished_people_is_really_gone(made):
    import castworld
    data = made[0]
    lost = castworld.lost_peoples(data)
    alive = {f"fu_{p[2]}_{p[5]}" for v in data["locations"].values() for p in v["pops"]}
    assert len(lost) > 100 and not {c for _, c in lost} & alive
