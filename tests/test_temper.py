"""Whims of the gods and the chance of a miracle (SPEC 5.3a, PLAN 6.12)."""
import re

import castbook
import content
import temperbook

TIERS = content.load("power")["tiers"]


def test_every_aspect_of_the_list_is_one_of_ours_and_stands_once():
    said = [a for names in content.load("temper")["aspects"].values() for a in names]
    assert len(said) == len(set(said)) and not set(said) - set(content.aspects())


def test_a_whim_comes_from_the_aspects():
    assert temperbook.whim(["order", "justice"]) == 0 and temperbook.whim(["chaos", "luck"]) == 30
    assert temperbook.whim(["light"]) == 10 and temperbook.whim(["wind"]) == 20


def test_the_examples_of_the_spec():
    chance = lambda *a: round(temperbook.chance(20, 60, *a))  # noqa: E731
    assert (chance(), chance("harm", -80), chance("harm", 0), chance("harm", 80)) == (87, 100, 83, 35)
    assert temperbook.chance(30, 80) == 100 and temperbook.chance(0, 20, "harm", 100) == 100


def test_what_a_miracle_is_for_the_country_that_it_concerns():
    assert temperbook.sort_of("fire", "province") == "harm_at" and temperbook.sort_of("shame", "country") == "harm_to"
    assert temperbook.sort_of("fleeting_crush", "country") == "help_to" and temperbook.sort_of("life", "character") == "own"
    assert not set(content.load("temper")["harms"]) - set(castbook.table())


def test_nobody_asks_in_vain_and_the_chance_is_seen():
    for name, e in castbook.read().items():
        tier = castbook.table()[castbook.base(name)]["tier"]
        text, sort = castbook.action(name, e, TIERS), temperbook.sort_of(castbook.base(name), e["kind"])
        assert f"fu_patron_can = {{ power = {TIERS[tier]['power']} }}" in text and f"custom_tooltip = fu_says_{sort}" in text
        assert (f'tooltip_msg_key = "fu_at_{sort}"' in text) == (sort != "own")


def test_a_great_miracle_takes_everything():
    assert TIERS["great"]["favour"] == content.load("power")["favour"]["most"]


def test_what_a_god_does_instead_harms_nobody_at_home():
    out = "\n".join(castbook.failures(castbook.read(), castbook.table(), TIERS))
    for tier in TIERS:
        for what in ("another", "stronger_than"):
            body = re.search(rf"^fu_{what}_{tier} = \{{(.*?)^\}}", out, re.M | re.S)[1]
            found = {castbook.base(k.replace("__", ".")) for k in re.findall(r"fu_work_(\w+) = yes", body)}
            assert len(found) >= 5 and not [m for m in found if castbook.table()[m]["unasked"] == "harm"], (what, tier)
    assert all(f"fu_mishap_{t} = {{" in out for t in TIERS)


def test_texts_are_in_both_languages():
    assert all(set(t) == {"en", "ru"} and "fu_chance_" in t["ru"] for t in temperbook.texts().values())
