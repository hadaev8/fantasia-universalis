"""Peoples inside the races: slots, homes in year 1, and nothing that still takes a race for a culture."""
import re
from collections import Counter

import content
import mapdata
import peoples
import races
import simworld
import worldfiles
from paths import MOD_SRC

RACES = content.load("races")["races"]


def test_there_are_enough_slots():
    first, all_of_them = Counter(map(peoples.race_of, set(peoples.of_countries(simworld.load(1)[1]).values()))), peoples.slots()
    assert 200 <= sum(first.values()) <= 300 and min(first.values()) >= 1
    assert sum(all_of_them.values()) < 2087              # what the game carries of its own
    assert all_of_them["undead"] == 1
    assert all(all_of_them[r] >= 3 * first[r] for r in RACES if r != "undead")
    assert all_of_them["human"] == max(all_of_them.values())


def test_a_culture_knows_its_race():
    for r in RACES:
        assert peoples.race_of(peoples.key(r, 12)) == r and peoples.number_of(peoples.key(r, 12)) == 12
        assert peoples.race_of(f"fu_{r}") == r and peoples.number_of(f"fu_{r}") == 1       # saves made before the peoples


def test_every_people_of_year_1_is_a_region():
    countries, land = simworld.load(1)[1], mapdata.locations()
    of = peoples.of_countries(countries)
    assert set(of) == {c["tag"] for c in countries}
    where, reach = {}, content.load("peoples")["homeland"]
    for c in countries:
        where.setdefault(of[c["tag"]], []).append(c["location"])
    for r in RACES:
        mine = {k for k in where if peoples.race_of(k) == r}
        assert mine == {peoples.key(r, i + 1) for i in range(len(mine))}
    for culture, home in peoples.first_homes(countries).items():
        assert max(mapdata.distance(land[home], land[p]) for p in where[culture]) <= reach
    place = {c["tag"]: land[c["location"]] for c in countries}
    near = same = 0
    for c in countries:                         # the next country of the race is mostly of the same people, if it is not far
        others = [o for o in countries if o["race"] == c["race"] and o is not c]
        if others:
            friend = min(others, key=lambda o: mapdata.distance(place[c["tag"]], place[o["tag"]]))
            if mapdata.distance(place[c["tag"]], place[friend["tag"]]) <= reach / 2:
                near, same = near + 1, same + (of[friend["tag"]] == of[c["tag"]])
    assert near > 50 and same > 0.7 * near
    assert of == peoples.of_countries(list(reversed(countries)))


def test_files_of_the_peoples():
    files = worldfiles.race_files()
    cultures = files["in_game/common/cultures/fu_cultures.txt"]
    keys = re.findall(r"^(fu_\w+) = \{", cultures, re.M)
    assert len(keys) == len(set(keys)) == sum(peoples.slots().values())
    assert "country_modifier" not in cultures                       # the race gives it, through the group
    groups = files["in_game/common/culture_groups/fu_culture_groups.txt"]
    assert groups.count("country_modifier") == sum(bool(r["modifiers"]) for r in RACES.values())
    colors = re.findall(r"^\tcolor = (.*)", cultures, re.M)
    assert len(set(colors)) > 0.95 * len(colors)


def test_no_rule_takes_a_race_for_a_culture():
    text = "\n".join(f.read_text(encoding="utf-8-sig") for f in MOD_SRC.rglob("*.txt"))
    text += "\n".join(v for k, v in races.generate().items() if k.endswith(".txt"))
    used = set(re.findall(r"\bculture:(fu_\w+)", text))
    slots = {peoples.key(r, i + 1) for r, n in peoples.slots().items() for i in range(n)}
    assert used == {"fu_undead_1"} and used <= slots
    groups = set(re.findall(r"culture_group:(fu_\w+)", text))
    assert groups and groups <= {peoples.group(r) for r in RACES}


def test_every_slot_has_a_name_for_the_log_and_every_people_a_home():
    countries = simworld.load(1)[1]
    text = "\n".join(peoples.start_effects(countries).values())
    homes = re.findall(r"culture:(\w+) = \{ set_variable = \{ name = fu_home value = location:(\w+)", text)
    assert len(re.findall(r"name = fu_id value = flag:", text)) == sum(peoples.slots().values())
    assert {c for c, _ in homes} == set(peoples.of_countries(countries).values()) and len(homes) == len({p for _, p in homes})
    assert {p for _, p in homes} <= {c["location"] for c in countries}


def test_every_slot_has_a_name_in_the_world_of_the_player():
    """A living people is called as the generator says, an empty slot gets an invented word; no name is there twice."""
    import worldnames
    living = {"orc_2": {"en": "Mud Orcs", "adjective": "Mud Orcs", "stem": "грязнооркск", "reason": {"en": "Mud.", "ru": "Грязь."}}}
    called = worldnames.cultures({"peoples": living, "countries": {}})
    assert len(called) == sum(peoples.slots().values())
    assert called["orc_2"] == ({"en": "Mud Orcs", "ru": "Грязнооркск"}, {"en": "Mud.", "ru": "Грязь."})
    for lang in ("en", "ru"):
        assert len({name[lang] for name, _ in called.values()}) == len(called)
    assert all(name["ru"].endswith(("ск", "цк")) for name, _ in called.values())
    text = worldfiles.race_files(called)["main_menu/localization/russian/fu_races_l_russian.yml"]
    assert 'fu_orc_2: "Грязнооркская"' in text and "Грязь." in text
