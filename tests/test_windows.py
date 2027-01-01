"""Windows: the game prints conditions itself, prices are seen, and spare faiths are hidden."""
import content
import castbook
import windows


def actions():
    tiers = content.load("power")["tiers"]
    return {n: castbook.action(n, e, tiers) for n, e in castbook.read().items()}


def test_a_plain_condition_is_printed_by_the_game():
    assert castbook.shown("satisfaction <= 0.75", "key") == "satisfaction <= 0.75"
    assert "text = key" in castbook.shown("has_variable = fu_pear", "key")
    a = actions()["put_in_a_word"]
    assert "enabled = { satisfaction <= 0.75 }" in a and "visible" not in a
    assert 'none_available_msg_key = "fu_m_put_in_a_word_nobody"' in a


def test_every_miracle_shows_its_price():
    for name, a in actions().items():
        cost = content.load("power")["tiers"][castbook.table()[castbook.base(name)]["tier"]]["favour"]
        assert f"religious_influence >= {cost}" in a and f"show_as_tooltip = {{ add_religious_influence = -{cost} }}" in a, name


def test_spare_faiths_are_hidden_and_aspects_are_customs():
    out = windows.files({})
    for rel in content.load("windows")["gui"]:
        text = out[rel]
        assert "IsEnabled]" in text and text.count("{") == text.count("}"), rel
    assert ' add_religious_aspect: "Take Up a Custom"' in out["main_menu/localization/english/religion_l_english.yml"]


def test_a_text_changed_before_is_kept():
    rel = "main_menu/localization/russian/religion_l_russian.yml"
    before = windows.files({})[rel] + ' fu_mark: "here"\n'
    assert "fu_mark" in windows.files({rel: before})[rel]
