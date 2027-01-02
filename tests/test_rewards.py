"""Features of races, gifts of peoples and bonuses from history: the files are in order, and the history is counted right."""
import copy

import pytest

import rewards

KINDS = rewards.load("kinds_of_rewards")
RACES, PEOPLES, PAST = (rewards.load(n) for n in ("race_features", "people_gifts", "past_gifts"))
ALL_RACES = rewards.load("races")["races"]


def test_the_three_files_are_in_order():
    assert rewards.race_problems(RACES, ALL_RACES, KINDS, rewards.names("modifiers", "Tag: "), rewards.names("effects", "## ")) == []
    assert rewards.people_problems(PEOPLES, KINDS, rewards.names("modifiers", "Tag: ")) == []
    assert rewards.past_problems(PAST, KINDS, rewards.names("modifiers", "Tag: ")) == []
    assert rewards.twice_named([RACES["races"], PEOPLES["gifts"], PAST["countries"], PAST["places"]]) == []


@pytest.mark.parametrize("change, said", [
    (lambda t: t.pop("orc"), "orc: no feature"),
    (lambda t: t.update(gnome=t["orc"]), "gnome: no such race"),
    (lambda t: t["orc"].update(kinds=["casus_belli"]), "orc: only the dwarves get a reason for war"),
    (lambda t: t["orc"].pop("brake"), "orc: nothing keeps it from filling the world"),
    (lambda t: t["troll"].update(ai="Builds one each 10 years"), "troll: no computer takes a abroad by itself, so the script has to give it"),
    (lambda t: t["orc"].update(does="Some peasants move"), "orc: does is vague: Some"),
    (lambda t: [x.update(kinds=["unit"]) for x in list(t.values())[:20]], None),
])
def test_mistakes_in_the_races_are_named(change, said):
    data = copy.deepcopy(RACES)
    change(data["races"])
    found = rewards.race_problems(data, ALL_RACES, KINDS)
    assert said in found if said else any("are of the kind unit" in x for x in found)


@pytest.mark.parametrize("change, said", [
    (lambda t: t["dykes"]["where"].update(river=True), "dykes: unknown condition river"),
    (lambda t: t["dykes"]["where"].pop("least"), "dykes: `least` is missing"),
    (lambda t: t["bell_ringers"]["where"].update(life="monks"), "bell_ringers: unknown way of life monks"),
    (lambda t: t["dykes"].update(kind="island"), "dykes: unknown kind of reward island"),
    (lambda t: t["dykes"]["name"].pop("ru"), "dykes: no name in ru"),
])
def test_mistakes_in_the_peoples_are_named(change, said):
    data = copy.deepcopy(PEOPLES)
    change(data["gifts"])
    assert said in rewards.people_problems(data, KINDS)


@pytest.mark.parametrize("change, said", [
    (lambda d: d["countries"]["ploughs"].update(test=["floods_here", 3]), "ploughs: unknown measure floods_here"),
    (lambda d: d["countries"]["ploughs"].update(test=["famines", 3, "land"]), "ploughs: the test is wrong"),
    (lambda d: d["countries"]["ploughs"].update(told="{who} famines"), "ploughs: `told` has to say why, with {n} and {year} only"),
    (lambda d: d["countries"].pop("empty_drawer"), "past: nothing for those who fit nothing"),
])
def test_mistakes_in_the_past_are_named(change, said):
    data = copy.deepcopy(PAST)
    change(data)
    assert said in rewards.past_problems(data, KINDS)


def small_world():
    """A parent that starved twice, its daughter that starved once and later lost a place, and a tag that is given again."""
    def born(year, **more):
        return {"born": [year, 1, 1], "parent": None, "capitals": [[[year, 1, 1], "home"]], "last_people": "orc_1", **more}
    return {
        "countries": {"AAA": {"life": 2, "capital": "home", "race": "orc", "people": 1}, "BBB": {"life": 3, "capital": "town", "race": "elf", "people": 1}},
        "lives": {"1": born(1, ended=[1000, 1, 1], most=40), "2": born(900, parent=1), "3": born(1001)},
        "relations": {"subjects": [["AAA", "BBB", "vassal", "1300.1.1"]]},
        "locations": {"home": {"owner": "AAA", "rank": "rural_settlement"}, "town": {"owner": "BBB", "rank": "town"}, "lost": {"owner": "BBB", "rank": "town"}},
        "events": [
            [1, 1, 1, "SPAWN", "BBB", "", "home", "start 1 orc_1 faith_01"],
            [800, 1, 1, "STRUCK", "BBB", "", "home", "famine"],
            [900, 1, 1, "SPAWN", "AAA", "BBB", "home", "daughter 2 orc_1 faith_01"],
            [950, 1, 1, "STRUCK", "BBB", "", "home", "famine"],
            [990, 1, 1, "STRUCK", "AAA", "", "home", "famine"],
            [1000, 1, 1, "END", "BBB", "", "", "military 1 orc_1 40"],
            [1001, 1, 1, "SPAWN", "BBB", "", "town", "other 3 elf_1 faith_01"],
            [1300, 1, 1, "TAKEN", "BBB", "AAA", "lost", "1.0"],
            [1301, 1, 1, "BATTLE", "BBB", "AAA", "lost", "land 15000 6000"]],
    }


def test_the_line_counts_the_parent_only_up_to_the_birth():
    world = small_world()
    dated, land = rewards.history(world)
    lives = {int(n): v for n, v in world["lives"].items()}
    found = rewards.measures_of("AAA", world, dated, lives, {"AAA": ["home"], "BBB": ["town", "lost"]}, {"BBB": 1300}, land)
    assert found[("famines",)] == (1, 990)
    assert found[("famines", "line")] == (2, 990)
    assert found[("lost_lately",)] == (1, 1300)
    assert found[("heir_of_the_dead",)] == (40, 1000)
    assert ("famines",) not in rewards.measures_of("BBB", world, dated, lives, {"AAA": ["home"], "BBB": ["town", "lost"]}, {"BBB": 1300}, land)


def test_each_country_gets_two_gifts_at_most_and_the_empty_drawer_only_alone():
    of_country, of_place, count = rewards.past_draw(PAST, small_world())
    assert of_country["AAA"] == ["old_name"]
    assert of_country["BBB"] == ["lodger"]
    assert of_place == {"lost": "powder"}
    assert count["empty_drawer"] == 0


def test_neighbours_never_share_a_gift():
    land = {f"p{i}": {"topography": "mountains", "vegetation": "sparse", "climate": "arid", "coast": True, "province": f"v{i // 3}"} for i in range(30)}
    facts = {f"orc_{i}": {"places": [f"p{i}"], "all": {f"v{i // 3}"}, "n": 1, "life": {"farmers": 1}, "country": True, "few": False, "ended": 0} for i in range(30)}
    facts = {k: {**v, "life": rewards.Counter(v["life"])} for k, v in facts.items()}
    chosen, _ = rewards.people_draw(PEOPLES, facts, land, 1)
    assert 9 <= len(chosen) <= 11
    pairs = [(gift, p) for people, gift in chosen.items() for p in facts[people]["all"]]
    assert len(pairs) == len(set(pairs))


def test_the_page_names_every_line():
    text = "\n".join(rewards.page(RACES, PEOPLES, PAST, KINDS, {}))
    for table in (RACES["races"], PEOPLES["gifts"], PAST["countries"], PAST["places"]):
        assert all(x["name"]["ru"] in text for x in table.values())


def test_an_advantage_is_counted_against_the_world():
    import importlib.util
    from collections import Counter
    spec = importlib.util.spec_from_file_location("advantage", rewards.ROOT / "experiments/rewards/advantage.py")
    advantage = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(advantage)
    pops = lambda n: [["laborers", n, "orc", "faith_01", 10, 1], ["nobles", 1, "elf", "faith_01", 50, 1]]  # noqa: E731
    data = {"countries": {"AAA": {"race": "orc"}, "BBB": {"race": "orc"}}, "buildings": [["mill", "AAA", "x", 2]],
            "locations": {"x": {"owner": "AAA", "good": "lead", "rank": "town", "pops": pops(10)}, "y": {"owner": "BBB", "good": "fish", "rank": "city", "pops": pops(30)},
                          "z": {"owner": None, "good": "fish", "pops": pops(5)}}}
    facts = advantage.facts(data)
    world = sum((c["goods"] for c in facts.values()), Counter())
    assert advantage.indices(facts["AAA"]["goods"], world) == {"lead": 4} and facts["BBB"]["people"] == 31
    assert advantage.size_of(11) == "up to 30,000" and advantage.size_of(31) == "30,000 to 100,000"
    assert facts["AAA"]["measures"]["buildings"] == 2 / 11
