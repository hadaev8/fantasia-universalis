import re

import content
import mapdata
import peoples
import races
import simworld
import spawns
from paths import GAME_DIR, MOD_SRC

RULES = MOD_SRC / "common/in_game/common/scripted_effects/fu_races.txt"


def test_every_race_knows_its_land():
    land = mapdata.locations().values()
    for key, race in content.load("races")["races"].items():
        home = {f: v for f, v in races.home(race).items() if f != "river"}               # the map tool knows no rivers
        good = [p for p in land if spawns.fits(p, home) == 1]
        bad = [p for p in land if any(p[f] in v for f, v in race["bad"].items())]
        assert not races.home(race) or len(good) > 200, key
        assert len(bad) < len(land) / 2, key
        for where in ({f: v for f, v in home.items() if isinstance(v, list)}, home.get("or", {}), race["bad"]):
            assert all(v in {p[f] for p in land} for f, values in where.items() for v in values), key


def test_land_that_is_not_a_list():
    assert races.condition({"by_sea": True, "climate": ["arid"]}) == ["is_coastal = yes", "OR = { climate = arid }"]
    assert races.condition({"river": True}) == ["has_river = yes"]
    either = " ".join("".join(races.condition({"climate": ["arid"], "or": {"topography": ["hills"]}})).split())
    assert either == "OR = { AND = { OR = { climate = arid } } AND = { OR = { topography = hills } } }"


def test_nobody_multiplies_faster_than_others():
    assert not any("global_population_growth" in r["modifiers"] for r in content.load("races")["races"].values())


def test_modifiers_exist_and_are_used():
    known = set()
    for f in (GAME_DIR / "main_menu/common/modifier_type_definitions").glob("*.txt"):
        known |= set(re.findall(r"^(\w+)\s*=", f.read_text(encoding="utf-8-sig"), re.M))
    made, rules = races.modifiers(), RULES.read_text(encoding="utf-8") + races.crafts()
    assert {a for _, _, _, effects in made.values() for a in effects} <= known
    for k in made:
        assert k in rules or k.startswith("fu_blood_") and f"= {k.removeprefix('fu_blood_')} " in rules, k
    assert set(content.load("race_traits")["crafts"]["of"]) == set(content.load("races")["races"]) - {"human"}


def test_brackets_match():
    for text in [RULES.read_text(encoding="utf-8"), *(v for k, v in races.generate().items() if k.endswith(".txt"))]:
        text = re.sub(r"#[^\n]*", "", text)
        assert text.count("{") == text.count("}")


def test_only_women_rule_the_witches():
    folder = MOD_SRC / "common/in_game/common"
    laws, types, triggers = (re.sub(r"#[^\n]*", "", (folder / part / "fu_women.txt").read_text(encoding="utf-8"))
                             for part in ("heir_selections", "government_types", "scripted_triggers"))
    bodies = dict(re.findall(r"^(\w+) = \{(.*?)^\}", laws, re.M | re.S))
    assert set(bodies) == set(simworld.WOMEN.values()) == set(content.load("race_traits")["laws_of_women"])
    assert all("allow_male = no" in x and "allow_female = yes" in x and "locked = { fu_women_rule = yes }" in x for x in bodies.values())
    offered = {k: re.findall(r"heir_selection = (\w+)", v) for k, v in re.findall(r"INJECT:(\w+) = \{(.*?)\}", types)}
    assert offered == {k: [law] + ["fu_five_years"] * (k == "republic") for k, law in simworld.WOMEN.items()}
    text, rules = "\n".join([laws, types, triggers]), RULES.read_text(encoding="utf-8")
    assert text.count("{") == text.count("}")
    assert all(rules.count(f"change_heir_selection = heir_selection:{law}") >= 1 and f"heir_selection:{law}" in triggers for law in bodies)

    who = {k for k, r in content.load("races")["races"].items() if r.get("rulers") == "women"}
    assert who == {peoples.race_of(g.removesuffix("_group")) for g in re.findall(r"culture_group:(\w+)", triggers)} == {"witch"}


def test_necromancers_elect_a_ruler_for_five_years():
    """An undead lives a thousand years: age must not count, and whoever has ruled goes to the end of the list, not off it."""
    folder = MOD_SRC / "common/in_game/common"
    law, trigger = (re.sub(r"#[^\n]*", "", (folder / part / "fu_five_years.txt").read_text(encoding="utf-8")) for part in ("heir_selections", "scripted_triggers"))
    assert law.count("{") == law.count("}") and "term_duration = 60" in law and "use_election = yes" in law and "allow_female = yes" in law
    assert "age" not in law.replace("languages", "") and "heir_is_allowed = { }" in law
    skills, penalty = 3 * 100, int(re.search(r"has_variable = fu_held_office.*?value = (-\d+)", law, re.S)[1])
    assert penalty < -skills and penalty > -1000        # below every newcomer, above those who may not rule
    assert "religion:fu_faith_apostate" in trigger and "fu_women_rule = no" in trigger
    rules = re.sub(r"#[^\n]*", "", RULES.read_text(encoding="utf-8"))
    keep = " ".join(rules[rules.index("fu_keep_terms = {"):rules.index("fu_forget_women = {")].split())
    assert "change_heir_selection = heir_selection:fu_five_years" in keep
    assert "ruler ?= { set_variable = { name = fu_held_office value = yes years = 10 } }" in keep
    hooks = " ".join((folder / "on_action/fu_races.txt").read_text(encoding="utf-8").split())
    order = [hooks.index(x) for x in ("fu_crown_women = yes", "limit = { fu_elects_for_five_years = yes } fu_keep_terms = yes",
                                      "succession_law ?= heir_selection:fu_five_years } } fu_forget_women = yes")]
    assert order == sorted(order)
    texts = races.generate()["main_menu/localization/russian/fu_race_traits_l_russian.yml"]
    assert all(f" {k}: " in texts for k in ("fu_five_years", "fu_five_years_desc", "FU_HELD_OFFICE_DESC"))


def test_countries_of_witches_begin_with_the_law_of_women():
    world, countries = simworld.load(1)
    styles = simworld.style_of(world)
    made = simworld.templates(countries, styles)
    for c in countries:
        law = re.search(r"heir_selection = (\w+)", made[simworld.template_name(*simworld.template(c, styles))])[1]
        assert law == (simworld.WOMEN if c["race"] == "witch" else simworld.HEIRS)[c["government"]], c["tag"]


def test_a_court_of_witches_is_never_without_women():
    rules = re.sub(r"#[^\n]*", "", RULES.read_text(encoding="utf-8"))
    crown = rules[rules.index("fu_crown_women = {"):rules.index("fu_forget_women = {")]
    assert "count >= 3 is_alive = yes is_female = yes is_adult = yes" in crown and crown.count("female = yes\n") >= 2
    assert "has_ruler = no has_heir = no" in crown          # a girl who is still a child keeps her throne
