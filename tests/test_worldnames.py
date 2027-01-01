"""Names of a history in the export (tools/worldnames.py). The whole world needs worlds/1/export/world.json."""
import re

import pytest

import export
import kinds
import placenames
import playworld
import worldfiles
import worldnames

EXPORTED = (export.folder(1) / "world.json").exists()
whole = pytest.mark.skipif(not EXPORTED, reason="no export of world 1")


def name(en, cases, gender, stem):
    return {"en": en, "adjective": en, "ru": cases.split(", "), "gender": gender, "stem": stem}


SECOND = name("Second Orremar", "Второй Орремар, Второго Орремара, Второму Орремару, Второй Орремар, Вторым Орремаром, Втором Орремаре", "m", "орремарск")
WOOD = name("White Wood", "Белолесье, Белолесья, Белолесью, Белолесье, Белолесьем, Белолесье", "n", "белолесск")
RUINS = name("Ruins of Umbar", "Руины Умбара, Руин Умбара, Руинам Умбара, Руины Умбара, Руинами Умбара, Руинах Умбара", "pl", "умбарск")


def test_verbs_and_prepositions_fit_the_name():
    second, wood, ruins = map(worldnames.forms, [SECOND, WOOD, RUINS])
    assert [f["end_fem"] for f in (second, wood, ruins)] == ["", "о", "и"]
    assert [f["end_etyut"] for f in (second, wood, ruins)] == ["ет", "ет", "ют"]
    assert (second["CL_GEN"], second["CL_INST"], second["CL_PREP"]) == ("Второго Орремара", "Вторым Орремаром", "Втором Орремаре")
    assert [second[f"predlog_{k}"] for k in ("kko", "sso", "obo", "vvo")] == ["ко", "со", "о", "во"]
    assert [wood[f"predlog_{k}"] for k in ("kko", "sso", "obo", "vvo")] == ["к", "с", "о", "в"]


@pytest.mark.parametrize("kind, word, right", [
    ("predlog_sso", "Снежным Берегом", "со"), ("predlog_sso", "Сандестовом", "с"), ("predlog_obo", "Орремаре", "об"),
    ("predlog_obo", "Ютландии", "о"), ("predlog_vvo", "Внутреннем Съезде", "во"), ("predlog_vvo", "Вольном Орремаре", "в")])
def test_preposition(kind, word, right):
    assert worldnames.preposition(kind, word) == right


def test_the_file_of_the_game_gets_our_countries():
    files = worldnames.grammar({"A2B": SECOND, "A3J": WOOD})
    script, texts = files[worldnames.GRAMMAR], files[worldnames.FORMS]
    assert script.count("trigger = { tag = A2B }") == 5 + 1 + 8 + 4     # cases, number, endings, prepositions
    assert "tag = SWE" not in script and "default_RU_GEN_CL fallback = yes" in script
    assert "trigger = { tag = PIR }" in script                          # pirates are in the game too
    assert "organization:hre" not in script and "type:coalition" in script      # only what the mod keeps
    assert "LR_GEN = {" in script and "IO_wntt_PREP = {" in script      # what is not about countries stays
    assert script.count("{") == script.count("}")
    assert ' A2B_FU_CL_tt: "3"\n' in texts and ' A3J_FU_CL_tt: "4"\n' in texts
    assert set(re.findall(r"localization_key = (\w+_FU_\w+)", script)) == set(re.findall(r"^ (\w+):", texts, re.M))


def test_a_life_is_found_by_its_line():
    line = [1, 1, 1, "SPAWN", "X01", "", "a"]
    events = [[*line, "start 7 orc_1 faith_01"], [1, 1, 1, "WAR_START", "X01", "X02", "a", ""], [*line, "other 9 orc_1 faith_01"]]
    assert worldnames.lives({"events": events, "lives": {"7": {}, "9": {}}}) == {0: "c7", 2: "c9"}
    assert worldnames.lives({"events": events}) == {0: "c1", 2: "c2"}


def test_faiths_take_their_new_names():
    import simworld
    world = simworld.load(1)[0]
    called = {f["id"]: ({"en": f"Faith {i}", "ru": f"Вера {i}"}, {"en": f"Faithish {i}", "ru": f"Верск{i}"}, {"en": "So.", "ru": "Так."})
              for i, f in enumerate(world["faiths"])}
    text = worldfiles.faith_files(world, (), called)["main_menu/localization/russian/fu_faiths_l_russian.yml"]
    first = world["faiths"][0]["id"]
    assert f' fu_{first}: "Вера 0"\n' in text and f' fu_{first}_ADJ: "Верск0ая"\n' in text and ' fu_creed_0: "Верск0"\n' in text
    assert re.search(rf'^ fu_{first}_desc: ".+ Так\.\\nБоги: \[ShowGodName.+"$', text, re.M)
    assert world["faiths"][0]["name"]["ru"] not in re.findall(rf'^ fu_{world["faiths"][0]["pantheon"]}_desc: "(.*)"$', text, re.M)[0]


# --- the whole world --------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def data():
    return export.load(1)


@pytest.fixture(scope="module")
def built(data):
    export_load, export.load = export.load, lambda seed: data           # one world in the memory is enough
    try:
        return playworld.generate(1)
    finally:
        export.load = export_load


@whole
def test_every_country_has_its_name_and_its_forms(data, built):
    named = worldnames.make(data)
    assert set(named["countries"]) == set(data["countries"])
    text = built["main_menu/localization/russian/fu_countries_l_russian.yml"]
    row = dict(re.findall(r'^ (\w+): "([^"]*)"$', text, re.M))
    forms = dict(re.findall(r'^ (\w+): "([^"]*)"$', built[worldnames.FORMS], re.M))
    order = re.findall(r"^(\w+) = \{", built["in_game/setup/countries/fu_countries.txt"], re.M)
    every = named["countries"] | kinds.names(data, named, placenames.make(data)[0])      # also those that do not live by land
    assert set(order) - {"DUMMY", "PIR", "MER"} == set(every)
    for i, tag in enumerate(order):
        n = every[tag]
        assert row[tag] == n["ru"][0] and row[f"{tag}_ADJ"].lower() == n["stem"]
        assert forms[f"{tag}_FU_CL_GEN"] == n["ru"][1] and forms[f"{tag}_FU_CL_tt"] == str(i + worldnames.FIRST_NUMBER)


@whole
def test_the_description_begins_with_the_reason(data, built):
    for lang, folder in [("en", "english"), ("ru", "russian")]:
        text = built[f"main_menu/localization/{folder}/fu_chronicle_l_{folder}.yml"]
        for tag, n in list(worldnames.make(data)["countries"].items())[::50]:
            begin = re.search(rf'^ country_history_{tag}: "(.*)"$', text, re.M)[1]
            assert begin.startswith(n["reason"][lang].replace('"', "'") + "\\n\\n")


@whole
def test_the_dead_have_one_name_everywhere(data):
    """The story tells of a dead country by the name that its heirs use."""
    import chronicle
    named = worldnames.make(data)
    teller = chronicle.Teller(data, {}, {t: worldnames.short(n) for t, n in named["countries"].items()})
    alive = {c["old_tag"] for c in data["countries"].values()}
    dead = [i for i in named["births"] if data["events"][i][4] not in alive]
    assert dead
    for i in dead[:200]:
        e = data["events"][i]
        assert teller.country(e[4], e[:3])[0] == worldnames.short(named["births"][i])


