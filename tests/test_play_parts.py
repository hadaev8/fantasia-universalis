"""The parts of the play build beside the miracles: mighty miracles, holy sites, weather, demands, deeds of the gods (PLAN 6.5b-6.6a)."""
import re

import pytest

import content
import demandbook
import export
import godplay
import mightybook
import playworld
import religion
from paths import MOD_SRC

PLAY = MOD_SRC / "play"


@pytest.fixture(scope="module")
def files():
    data = export.load(1)
    out = godplay.files(data, playworld.world_now(data))
    out |= {f.relative_to(PLAY).as_posix(): f.read_text(encoding="utf-8") for f in PLAY.rglob("*.txt")}
    return out


def test_nothing_is_missing_in_the_tables():
    assert not mightybook.problems()
    assert not demandbook.problems()


def test_every_sphere_has_a_mighty_miracle_a_demand_and_a_voice():
    spheres = set(religion.load("behaviour")["spheres"])
    assert set(mightybook.read()) >= spheres
    assert set(content.load("voices")["voices"] if "voices" in content.load("voices") else content.load("voices")) >= spheres


def test_every_text_of_an_event_exists(files):
    words = {lang: set() for lang in ("english", "russian")}
    for path, text in files.items():
        for lang in words:
            if path.endswith(f"_l_{lang}.yml"):
                words[lang] |= set(re.findall(r"^ ([\w.]+):", text, re.M))
    used = {m for path, text in files.items() if "/events/" in path for m in re.findall(r"(?:\b(?:title|desc|custom_tooltip)|\boption = \{\s*name) = (fu_\w+)", text)}
    for lang in words:
        assert not sorted(used - words[lang])[:5]


def test_no_effect_is_defined_twice(files):
    for kind in ("scripted_effects", "scripted_triggers", "script_values"):
        seen = {}
        for path, text in files.items():
            if f"/{kind}/" in path:
                for name in re.findall(r"^(\w+) = ", text, re.M):
                    assert name not in seen, (name, path, seen[name])
                    seen[name] = path
