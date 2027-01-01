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
        assert f"fu_has_favour = {{ amount = {cost} }}" in a and f"custom_tooltip = fu_favour_minus_{cost}" in a, name


def test_spare_faiths_are_hidden_and_aspects_are_customs():
    out = windows.files({})
    for rel in content.load("windows")["gui"]:
        text = out[rel]
        assert ("IsEnabled]" in text or "fu_favours" in text) and text.count("{") == text.count("}"), rel
    assert ' add_religious_aspect: "Take Up a Custom"' in out["main_menu/localization/english/religion_l_english.yml"]


def test_a_text_changed_before_is_kept():
    rel = "main_menu/localization/russian/religion_l_russian.yml"
    before = windows.files({})[rel] + ' fu_mark: "here"\n'
    assert "fu_mark" in windows.files({rel: before})[rel]


def test_no_window_looks_through_all_people_of_all_countries():
    for name, a in actions().items():
        assert "every_known_country = { every_character" not in a and "every_character = { limit = { is_adult = yes is_married" not in a, name


def test_the_new_custom_is_chosen_first():
    import vanilla
    text = vanilla.generate(None, "fu_play")["files"]["in_game/common/generic_actions/general_religion.txt"]
    text = text[text.index("change_religious_aspect = {"):]
    assert text.index("target_flag = replacement_religious_aspect") < text.index("target_flag = existing_religious_aspect")


def test_a_miracle_is_told_by_a_message_and_not_by_a_window():
    out = castbook.news()
    actions, types = out["in_game/common/generic_actions/fu_news.txt"], out["main_menu/gui/messagetypes/fu_messagetypes.txt"]
    words = out["main_menu/localization/english/fu_news_l_english.yml"]
    for way in castbook.NEWS:
        assert f"fu_news_{way} = {{" in actions and f"PERFORM_fu_news_{way}_ACTION = {{" in types
        for part in ("HEADER", "TITLE", "DESC", "EFFECTS", "LOG", "BTN1", "SETUP"):
            assert f" PERFORM_fu_news_{way}_ACTION_{part}:" in words
    assert types.count("popup=no\nidle") == 1 and "pausepopup=yes" not in types and "show_message = no" not in actions
    for name in castbook.read():
        assert f"flag:{castbook.key(name)}" in actions, name


def test_the_patron_is_chosen_on_its_card_in_the_religion_window():
    text = windows.gui()["in_game/gui/panels/religion/religious_doctrine.gui"]
    assert text.count('action_name = "fu_new_patron"') == 1 and text.count('action_name = "select_omen_god"') == 1
    from paths import MOD_SRC
    action = (MOD_SRC / "play/in_game/common/generic_actions/fu_gods.txt").read_text(encoding="utf-8")
    assert "show_in_gui_list = no" in action[action.index("fu_new_patron = {"):action.index("potential")]
    both = text + windows.gui()["in_game/gui/shared/religion_tooltips.gui"]
    assert "GetGod.Self)" in both and "').GetGod)" not in both            # without Self the comparison fails: no banner, no button


def test_no_text_of_a_window_breaks_its_line():
    assert not [k for k, v in content.load("play_texts").items() if any("\n" in t for t in v.values())]


def test_every_country_is_given_the_gods_of_its_faith():
    """The window shows the gods of the country; without add_god it stayed empty (1.1.2027)."""
    from paths import MOD_SRC
    text = (MOD_SRC / "play/in_game/common/scripted_effects/fu_gods.txt").read_text(encoding="utf-8")
    assert "add_god = scope:fu_dear" in text and text.count("fu_show_gods = yes") == 2


def test_the_card_of_a_god_says_words_and_aspects():
    """Words instead of numbers, aspects on the card, and the feelings of foreign gods in the tooltip (author, 1.1.2027)."""
    import export
    import playworld
    import temperbook
    import vanilla
    t, world = content.load("temper"), playworld.world_now(export.load(1))
    texts = temperbook.cards(world)
    for what, lowest in (("favour", t["favour"]["least"]), ("whim", 0)):
        steps = [least for least, _ in t["words"][what]]
        assert what == "whim" or (steps[0], steps[-2]) == (t["favour"]["most"], t["favour"]["least"] + 1)           # both ends have their own word
        assert steps == sorted(steps, reverse=True) and steps[-1] == lowest and max(steps) <= (100 if what == "favour" else t["whim"]["most"])
        assert temperbook.word(what, "X").count("'(CFixedPoint)") == len(steps) - 1
    assert all(f"fu_aspects_{g['id']}" in texts and f"fu_aspect_rows_{g['id']}" in texts for g in world["gods"])
    assert not [k for k, v in texts.items() if any("\n" in x or x.count("(") != x.count(")") for x in v.values())]
    gui = windows.gui()
    card, tip = gui["in_game/gui/panels/religion/religious_doctrine.gui"], gui["in_game/gui/shared/religion_tooltips.gui"]
    assert "fu_god_card_feels" in card and "fu_god_card_aspects" in card and "GetValue|0]" not in card
    block = tip[tip.index("TooltipTextBlock", tip.index("fu_god_is_head")):tip.index('"fu_god_feels"')]
    assert "visible" not in block                       # also for a god that is not of our faith
    cleric = vanilla.generate(None, "fu_play")["files"]["in_game/common/generic_actions/invite_foreign_cleric.txt"]
    assert "potential = { always = no }" in cleric
