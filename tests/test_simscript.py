"""The script of the simulation: every name it uses exists."""
import re

import pytest

import accept
import common
import content
import eventlog
import goods
import history
import people_events
import peoples
import races
import simscript
import simworld
import kinds
import years
from paths import GAME_DIR, MOD_SRC

SIM = MOD_SRC / "sim"


@pytest.fixture(scope="module")
def made():
    return simscript.generate(simworld.load(1)[0])


@pytest.fixture(scope="module")
def script(made):
    """All script of ours: written by hand and generated."""
    by_hand = [f.read_text(encoding="utf-8") for part in ("sim", "common") for f in sorted((MOD_SRC / part).rglob("*.txt"))]
    shared = [t for f, t in (races.generate() | years.generate() | peoples.start_effects(simworld.load(1)[1])).items()
              if f.endswith(".txt")]
    text = "\n".join(by_hand + shared + [t for f, t in made.items() if "/fu_" in f and f.endswith(".txt")])
    return re.sub(r"#[^\n]*", "", text)


def test_numbers_are_defined_and_used(script):
    data = content.load("simulation")
    assert set(data["quick"]) <= set(data["rates"])
    for name in set(data["rates"]) - {"growth_bonus"}:                  # this one is in the modifier fu_young_world
        assert len(re.findall(rf"\bfu_{name}\b", script)) >= 2, name


def test_effects_exist(script):
    defined = set(re.findall(r"^(fu_\w+) = \{", script + goods.MOURN, re.M))
    called = set(re.findall(r"^\s+(?:.*\{ )?(fu_\w+) = (?:yes|\{)", script, re.M)) - {"fu_league_upkeep", "fu_order_upkeep"}    # production methods
    assert called and called <= defined, called - defined


def test_everybody_eats_in_the_history(made):
    """In the game tribesmen eat nothing, so hunger never bounded 40% of our people (2.1.2027)."""
    eats = lambda text: {k: float(v) for k, v in re.findall(r"^(\w+) = \{(?:(?!^\}).)*?pop_food_consumption = ([\d.]+)", text, re.M | re.S)}  # noqa: E731
    game, ours, data = eats((GAME_DIR / simscript.POPS).read_text(encoding="utf-8-sig")), eats(made[simscript.POPS]), content.load("simulation")["appetite"]
    assert len(game) == 8 and game["tribesmen"] == 0 and ours == {
        k: pytest.approx((data["tribesmen"] if k == "tribesmen" else v) * data["times"]) for k, v in game.items()}
    assert simscript.POPS not in common.generate()              # the player's world eats as the game does


def test_new_places_bring_food(script, made):
    """Eating twice as much, the countries of year 1 lost a third of their people before their farms fed them (2.1.2027)."""
    data = content.load("simulation")
    static = made["main_menu/common/static_modifiers/fu_young_world.txt"]
    assert "fu_stores = {" in static and data["appetite"]["times"] * (
        1 + data["stores"]["local_pop_food_consumption"] + data["young_world"]["global_pop_food_consumption"]) == pytest.approx(1)
    assert "change_province_food_percentage = 1" in script and "modifier = fu_stores years = $years$" in script
    assert script.count("fu_bring_food = { years = fu_stores_years }") == 2     # a settled place, and a new country
    hooks = (SIM / "in_game/common/on_action/fu_sim.txt").read_text(encoding="utf-8-sig")
    assert "every_owned_location = { fu_bring_food = { years = fu_stores_years_start } }" in hooks


def test_modifiers_exist(script, made):
    keys = set()
    for f in (GAME_DIR / "main_menu/common/modifier_type_definitions").glob("*.txt"):
        keys.update(re.findall(r"^(\w+)\s*=", f.read_text(encoding="utf-8-sig"), re.M))
    assert {m for effects in simscript.SPHERES.values() for m in effects} <= keys
    assert set(content.load("simulation")["young_world"]) | set(content.load("simulation")["every_age"]) <= keys
    shared = races.generate() | years.generate()
    static = made["main_menu/common/static_modifiers/fu_miracles.txt"] + made[
        "main_menu/common/static_modifiers/fu_young_world.txt"] + shared["main_menu/common/static_modifiers/fu_races.txt"] + shared[
        "main_menu/common/static_modifiers/fu_years.txt"] + made["main_menu/common/static_modifiers/fu_upheavals.txt"] + kinds.of_history()[
        "main_menu/common/static_modifiers/fu_kinds.txt"] + common.generate()["main_menu/common/static_modifiers/fu_room.txt"] + (
        SIM / "main_menu/common/static_modifiers/fu_sim.txt").read_text(encoding="utf-8")
    texts = made["main_menu/localization/english/fu_sim_l_english.yml"] + shared[
        "main_menu/localization/english/fu_race_traits_l_english.yml"] + shared[
        "main_menu/localization/english/fu_years_l_english.yml"] + made["main_menu/localization/english/fu_upheavals_l_english.yml"] + kinds.common_files()["main_menu/localization/english/fu_kinds_l_english.yml"] + common.generate()[
        "main_menu/localization/english/fu_room_l_english.yml"]
    for name in set(re.findall(r"\bmodifier = (fu_\w+)(?![\w$])", script)) | set(re.findall(r"^(fu_\w+) = \{", static, re.M)):
        assert f"{name} = {{" in static and f"STATIC_MODIFIER_NAME_{name}:" in texts


def test_a_parameter_never_touches_a_bar(script):
    """The game reads "map|$key$" wrongly: the argument is lost."""
    assert not re.search(r"\$\||\|\$\w+\$[^|\"]*\)", re.sub(r'"FU\|[^"]*"', "", script))


def test_an_argument_is_never_a_block(script):
    """The game does not pass "{ -30 -10 }" to an effect of ours; it drops the whole call."""
    calls = re.findall(r"\bfu_\w+ = \{((?:[^{}]|\{[^{}]*\})*)\}", re.sub(r"^fu_\w+ = \{", "", script, flags=re.M))
    assert not [c for c in calls if re.fullmatch(r"(?:\s*\w+ = (?:[^\s{}]+|\{[^{}]*\}))*\s*", c) and re.search(r"= \{", c)
                and re.search(r"\bamount = \{|\bfrom = \{", c)]


def test_at_least_half_of_the_reserve_sleeps_on(made):
    world = simworld.load(1)[0]
    asleep = sum(f["kind"] != "active" for f in world["faiths"])
    limit = int(re.search(r"fu_awake_limit value = (\d+)", made["in_game/common/scripted_effects/fu_world.txt"])[1])
    assert limit + 1 <= asleep / 2                      # a schism wakes two faiths at once


def test_log_lines_follow_the_format(script, made):
    import eventlog
    # The GUI calls this vanilla action by name; it cannot be in a fu_ file.
    script += made[people_events.ACTION]
    lines = re.findall(r'debug_log = "FU\|([^"]*)"', script)
    assert len(lines) >= 13
    seen = set()
    for line in lines:
        flat = re.sub(r"\[[^\]]*\]", "x", line).replace("$tier$", "x").replace("$why$", "x").replace("$kind$", "x").replace("$what$", "x").replace("$way$", "x")
        parts = flat.split("|")
        assert len(parts) == 6 and parts[1] in eventlog.TYPES, line
        assert "SCOPE" not in line and "ROOT" not in line and "|$" not in line     # the game loses these
        seen.add(parts[1])
    assert seen == set(eventlog.TYPES)


def test_only_advances_of_the_vanilla_start_are_open(made):
    text = made["in_game/common/advances/0_age_of_traditions.txt"]
    for name, body in re.findall(r"^(\w+) = \{(.*?)^\}", text, re.M | re.S):
        if accept.advances()[name] == "age_1_traditions":
            assert ("always = no" in body) != (name in simscript.open_advances()), name


def test_mixing_of_one_changes_nothing():
    """The history of the first trial can be made again."""
    data, first = content.load("simulation"), simscript.calendar()[0]
    before = {k: v + first - 1 if k in simscript.YEARS else v for k, v in data["rates"].items()}
    assert simscript.rates(mixing=1) == before
    assert before["refugee_chance"] == 0
    assert "yearly_country_pulse = { on_actions = { fu_mixing_country } }" in simscript.pulses(1)
    assert "current_month <= 1 " in simscript.pulses(1)


def test_mixing_drives_everything_together():
    one, ten = simscript.rates(mixing=1), simscript.rates(mixing=10)
    data = content.load("simulation")
    assert {k for k in one if one[k] != ten[k]} == set(data["per_step"]) | set(data["shorter"])
    assert all(ten[k] == one[k] / 10 for k in data["shorter"])
    assert all(ten[k] > one[k] for k in data["per_step"])
    assert "monthly_country_pulse = {" in simscript.pulses(10) and simscript.pulses(10).count("current_month <= 10") == 2
    assert all(v <= 100 for k, v in ten.items() if k.endswith("_chance"))
    for bad in (0, 13, 2.5):
        with pytest.raises(ValueError):
            simscript.rates(mixing=bad)


def test_years_come_from_the_calendar(made):
    first, last = simscript.calendar()
    assert 0 < first < last
    assert f"fu_schism_year = {first + 24}\n" in made["in_game/common/script_values/fu_rates.txt"]
    files = simworld.generate(1)
    assert f"start_date = {first}.1.1\n" in files["main_menu/common/bookmarks/00_bookmarks.txt"]
    assert f'START_DATE = "{first}.1.1"' in files["loading_screen/common/defines/fu_defines.txt"]


def test_no_chance_is_rounded_down():
    """The game drops the fraction of a chance: 0.9 never happened in 10,000 rolls, 1.8 happened as often as 1."""
    text = simscript.numbers(False)["in_game/common/script_values/fu_rates.txt"]
    for rate, number in simscript.rates().items():
        if "chance" in rate or rate.endswith("_alone"):
            assert (simscript.ROUNDING in simscript.script_value(rate, number)) == bool(number % 1), rate
    assert f"fu_doom_chance = {{ value = 0.5 add = {simscript.ROUNDING} }}" in text
    for f in MOD_SRC.rglob("*.txt"):
        for chance in re.findall(r"\bchance = (\{.*\}|\S+)", f.read_text(encoding="utf-8-sig")):
            assert re.fullmatch(r"\d+|fu_\w+|\$\w+\$|\{ base = 0 \}", chance) or simscript.ROUNDING in chance, (f.name, chance)


def test_sickness_grows_with_the_people_of_the_world():
    """Cataclysms do not: they take countries and markets with them."""
    rule = content.load("simulation")["crowding"]
    text = simscript.numbers(False)["in_game/common/script_values/fu_rates.txt"]
    grow = set(re.findall(r"^fu_(\w+) = .*fu_crowding", text, re.M))
    assert grow == set(rule["rates"]) and not grow & {"cataclysm_chance", "doom_chance", "doom_chance_full"}
    assert "fu_crowding = { value = global_var:fu_people subtract = 350000 divide = 125000 multiply = 2 add = 1 min = 1 max = 3 }" in text
    for bad in ({"from": 400, "to": 400}, {"times": 0.5}):
        with pytest.raises(ValueError):
            simscript.crowding(rule | bad)


def test_new_countries_get_named_colours(script, made):
    """Another country as the source of a colour gave the magenta of a missing one to 1500 countries."""
    named = re.findall(r"^\t(fu_map_\d+) = rgb \{ (\d+ \d+ \d+) \}", made["main_menu/common/named_colors/fu_map.txt"], re.M)
    assert len({c for _, c in named}) > 200 and "255 0 255" not in {c for _, c in named}
    assert set(re.findall(r"change_country_color = (\S+)", script)) == {n for n, _ in named}


def test_the_young_world_helps_the_poor(made):
    """Two modifiers: the size of the prices fades with the years, the growth of the people does not."""
    text = made["main_menu/common/static_modifiers/fu_young_world.txt"]
    assert "global_population_growth = 0.0255" in text and "create_market_cost_modifier = -0.75" in text
    assert "global_distance_from_capital_speed_propagation = 1" in text.split("fu_young_prices")[0]             # to the end
    assert "price" not in text.split("fu_young_prices")[0] and "cost_modifier" not in text.split("fu_young_prices")[0]
    rates = made["in_game/common/script_values/fu_rates.txt"]
    assert "fu_young_share = { value = 900 subtract = current_year divide = 300 min = 0 max = 1 }" in rates
    with pytest.raises(ValueError):
        simscript.fading({"from": 900, "to": 900})


def test_only_places_with_a_rank_shrink(script):
    """Seas and wasteland have none: with a plain negation 7,700 of them became towns."""
    rule = re.search(r"^fu_shrink_towns = \{(.*?)\n\t\tif = \{", script, re.M | re.S)[1]
    assert "is_ownable = yes" in rule and rule.count("location_rank ?= ") == 3 and "NOT" not in rule
    assert rule.count("multiply = 2 add = num_pop_type:tribesmen }") == 2 and script.count("num_pop_type:tribesmen") == 2   # only without an owner
    lower = re.search(r"^fu_lower_rank = \{(.*?)^\}", script, re.M | re.S)[1]
    assert lower.count("limit = {") == lower.count("change_location_rank") == 3


def test_a_shrunken_town_can_not_flip_back():
    """The game founds a city at 30 thousand people and a town at 5; ours sink well below that, or without an owner."""
    ranks = (GAME_DIR / "in_game/common/location_ranks/00_default.txt").read_text(encoding="utf-8-sig")
    rates = content.load("simulation")["rates"]
    for rank, least in (("city", rates["city_least"]), ("town", rates["town_least"])):
        body = re.search(rf"^{rank} = \{{(.*?)^\}}", ranks, re.M | re.S)[1]
        assert 2 * least == float(re.search(r"\bpopulation >= ([\d.]+)", body)[1]), rank


def test_modifiers_of_years_and_upheavals_are_real():
    known = set()
    for f in (GAME_DIR / "main_menu/common/modifier_type_definitions").glob("*.txt"):
        known.update(re.findall(r"^(\w+)\s*=", f.read_text(encoding="utf-8-sig"), re.M))
    for name in ("years", "upheavals", "windfalls"):
        data = content.load(name)
        for k, v in data.get("kinds", data).items():
            assert set(v["effects"]) <= known, k
            assert all(v[t][lang] for t in ("name", "desc") for lang in content.LANGUAGES), k


def test_every_upheaval_is_drawn_and_told(script):
    rules = (SIM / "in_game/common/scripted_effects/fu_upheavals.txt").read_text(encoding="utf-8")
    kinds = set(re.findall(r"fu_(?:upheaval_line|region_food) = \{ kind = (\w+)", rules))
    told = {k.removeprefix("up_") for k in content.load("chronicle")["events"] if k.startswith("up_")}
    assert kinds == told and len(kinds) == 16
    lands = (SIM / "in_game/common/scripted_effects/fu_lands.txt").read_text(encoding="utf-8")
    other = set(re.findall(r"fu_up_\w+", lands))
    assert other == {"fu_up_struck", "fu_up_unreached"}
    assert {f"fu_up_{k}" for k in content.load("upheavals")} - other == set(re.findall(r"fu_up_\w+", rules.replace("$kind$", "hunger"))) | {"fu_up_plenty"}


def test_the_place_of_an_army_is_its_unit_location(script):
    """A unit has no plain location, and the game would only leave the place empty."""
    battle = re.search(r"^fu_note_battle = \{.*?^\}", script, re.M | re.S)[0]
    assert "scope:actor.unit_location" in battle and not re.search(r"scope:(actor|target)\.location", battle)


def test_every_kind_of_subject_has_its_line(made):
    text = made["in_game/common/scripted_effects/fu_subjects.txt"]
    kinds = re.findall(r"is_subject_type = (\w+)", text)
    assert {"vassal", "tributary", "fiefdom"} <= set(kinds) and len(kinds) == len(set(kinds)) >= 20
    assert re.findall(r"what = (\w+)", text) == [*kinds, "other"]


def effect(name):
    """The body of a scripted effect or trigger of the history."""
    for path in SIM.glob("in_game/common/scripted_*/fu_*.txt"):
        found = re.search(rf"^{name} = \{{(.*?)\}}\s*(?=^\w|^#|\Z)", path.read_text(encoding="utf-8"), re.M | re.S)
        if found:
            return found[1]
    raise KeyError(name)


def test_control_comes_only_from_the_reach_of_the_capital(made):
    """A core had 20% at any distance, so land that the capital did not reach was never lost."""
    levels = made["main_menu/common/static_modifiers/integration.txt"]
    assert re.findall(r"local_max_control = (\S+)", levels) == ["-0.10"]                   # of conquered land
    assert [k for k in re.findall(r"^\ufeff?(\w+) = \{", levels, re.M)] == [
        "integration_none", "integration_conquered", "integration_colonized", "integration_integrated", "integration_core"]
    assert not list((MOD_SRC / "play").rglob("integration.txt")) + list((MOD_SRC / "common").rglob("integration.txt"))


def test_settlers_find_one_level_of_raw_goods():
    assert re.search(r"limit = \{ rgo_level < 1 \}\s+change_max_raw_material_workers = 1\s", effect("fu_settle_land"))


def test_settled_land_is_a_core_after_five_to_ten_years():
    assert "add_core" not in effect("fu_settle_land") and "change_integration_level = conquered" in effect("fu_settle_land")
    rates = simscript.rates()
    assert 100 / rates["root_step"] == 10 and 0 < rates["root_chance"] < 100
    assert effect("fu_take_root").count("change_integration_progress = fu_root_step") == 2
    assert "fu_take_root = yes" in (SIM / "in_game/common/on_action/fu_sim.txt").read_text(encoding="utf-8")


def test_a_country_forgets_the_land_that_left_it():
    """The AI wants its cores back, and would fight for land that it can not hold."""
    assert "fu_forget_land = yes" in effect("fu_found_country") and "fu_forget_land = yes" in effect("fu_give_to_heir")
    assert "remove_core = root" in effect("fu_forget_land")


def test_a_few_countries_learn_much_faster(made):
    rates, bonus = simscript.rates(), content.load("upheavals")["insight"]["effects"]
    assert bonus["research_speed_modifier"] >= 1
    at_once = rates["insight_tries"] * rates["insight_chance"] / 100 * rates["insight_years"]
    assert 40 <= at_once <= 160                                         # of about a thousand countries
    assert "modifier = fu_up_insight years = fu_insight_years" in effect("fu_insights")
    assert "fu_insights = yes" in (SIM / "in_game/common/on_action/fu_sim.txt").read_text(encoding="utf-8")


def test_a_cataclysm_leaves_tribesmen_behind():
    """Not everybody dies, and those who lose their country found societies at once (author, 27.12.2026)."""
    for rule in ("fu_start_doom", "fu_silence"):
        text = effect(rule)
        assert "area = { add_to_list = fu_struck_areas }" in text and text.index("fu_ruin = yes") < text.index("fu_gather_survivors = yes")
    dead = [float(x) for x in re.search(r"multiply = \{ (\S+) (\S+) \} multiply = -1", effect("fu_start_doom")).groups()]
    assert 0.5 <= dead[0] < dead[1] <= 0.9
    assert "fu_found_society = yes" in effect("fu_gather_survivors") and "fu_is_wild = yes" in effect("fu_gather_survivors")
    assert "change_pop_type = pop_type:tribesmen" in effect("fu_found_society")


def test_a_cataclysm_destroys_most_works_of_art():
    """Without this 17,264 works stood in 1337, and 12,592 of them had come through a great dying (author, 28.12.2026)."""
    text = " ".join(re.sub(r"#[^\n]*", "", effect("fu_start_doom")).split())
    rule = "every_work_of_art_in_location = { limit = { is_art_destroyed = no } random = { chance = fu_doom_art destroy_art = this } }"
    assert text.count(rule) == 1
    assert text.index("is_ownable = yes fu_is_spared = no") < text.index(rule) < text.index("fu_gather_survivors = yes")
    assert simscript.rates()["doom_art"] == 70
    assert "destroy_art" not in effect("fu_silence")        # there the people vanish and their things stay


def test_dice_break_only_the_mightiest():
    """Countries break where they lose their reach; chance alone may only strike one of a few that hold too much."""
    dice = effect("fu_break_up")
    assert dice.count("has_variable = fu_giant") == dice.count("random = {") == 2
    assert "has_variable = fu_giant" in effect("fu_shatter") and "has_variable = fu_giant" in effect("fu_idle_throne")
    assert "has_variable = fu_giant } fu_fall_apart" in effect("fu_fates")
    assert "fu_top_share > fu_top_limit" in effect("fu_weigh_powers")


def test_lost_land_becomes_a_people_before_a_country():
    rule = effect("fu_grow_apart")
    assert rule.index("dominant_culture = root.culture") < rule.index("fu_leave = yes") < rule.index("fu_own_people_chance")
    assert "fu_is_out_of_reach = yes" in effect("fu_become_free")
    rates = simscript.rates()
    assert rates["leave_weak_chance"] > rates["leave_chance"]
    assert "change_control = fu_struck_control" in effect("fu_do_kill")


def test_every_new_country_says_its_people_and_faith():
    calls = [c for p in SIM.glob("in_game/common/scripted_effects/fu_*.txt")
             for c in re.findall(r"fu_found_country = \{ (.*)", p.read_text(encoding="utf-8"))]
    assert len(calls) == 7 and all("why = " in c and "people = " in c and "faith = " in c for c in calls), calls


def test_gods_remember_the_dead_and_forget_them():
    """The numbers of 5.7e that the author agreed to: 30 thousand dead give -62, after ten years -44, after fifty -11."""
    rates, pair = simscript.rates(), ("god_01", "god_02")
    battles = [eventlog.Event((100, 1, 1 + k % 28), "GRUDGE", *pair, details="1000") for k in range(30)]
    after = [history.recounted({}, battles, (100, 1, 1), (year, 1, 1), rates)[pair] for year in (101, 110, 150)]
    assert after == pytest.approx([62 * 0.966, 44, 11], abs=1.5)
    assert history.grown(80, 50000, rates) == 80
    assert rates["quarrel_kept"] ** 100 == pytest.approx(0.5, abs=0.01)


def test_what_a_god_thinks_is_the_sum_of_its_parts(made):
    world = simworld.load(1)[0]
    text = made["in_game/common/scripted_effects/fu_world.txt"]
    for name in ("fu_change_opinion", "fu_add_grudge", "fu_forget", "fu_prepare_grudges"):
        assert len(re.findall(rf"^{name} = \{{", text, re.M)) == 1, name
    assert len(re.findall(r"name = fu_nature_\d+ key", text)) == len(world["gods"]) * (len(world["gods"]) - 1)
    assert "fu_change_opinion" not in effect("fu_gods_of_war")          # the fact of a war changes nothing, its dead do
    assert "fu_blame_gods = yes" in (SIM / "in_game/common/on_action/fu_sim.txt").read_text(encoding="utf-8")


def test_bonuses_strike_every_kind_of_target(made):
    """A country, a region, a kind of land, the places of one good; the player's world has none of it."""
    text, data = made["in_game/common/scripted_effects/fu_windfalls.txt"], content.load("windfalls")
    assert set(re.findall(r"what = \$kind\$_(\w+)", text)) == set(data["targets"]) == {"country", "region", "land", "good"}
    assert set(re.findall(r"fu_windfall = \{ kind = (\w+)", text)) == set(data["kinds"])
    assert "goods:wheat" in text and "vegetation = jungle" in text and "topography = hills" in text
    assert set(re.findall(r"^(fu_wf_\w+) =", made["main_menu/common/static_modifiers/fu_windfalls.txt"], re.M)) == {
        f"fu_wf_{k}" for k in data["kinds"]}
    assert not any("windfall" in f.read_text(encoding="utf-8") for part in ("common", "play") for f in (MOD_SRC / part).rglob("*.txt"))


def test_an_argument_of_an_effect_is_one_word(script):
    """The game takes no block there: the effect then does nothing, without an error in the log."""
    ours = "|".join(re.findall(r"^(fu_\w+) = \{", script, re.M))
    plain = re.sub(r"#[^\n]*", "", script)
    for name, inside in re.findall(rf"^[ \t]+(?:.*?[ \t{{])?({ours}) = \{{((?:[^{{}}]|\{{[^{{}}]*\}})*)\}}", plain, re.M):
        assert "{" not in inside, f"{name} = {{{inside}}}"


def test_empty_land_is_taken_with_its_people(script):
    """The people of a society stay with it when script gives the land to a country."""
    plain = re.sub(r"#[^\n]*", "", script)
    given = re.findall(r"change_pop_owner = (\S+)", plain)
    assert given == ["scope:fu_society"]
    for who in ("root", "scope:fu_horde"):
        assert plain.count(f"change_location_owner = {who}\n") == len(re.findall(rf"change_location_owner = {who}\s+fu_join_country = yes\n", plain)) > 0


def test_large_places_have_more_room(made):
    """In both worlds: the history has no files of its own for it since 2.1.2027, hunger bounds its people."""
    rel, shared = "main_menu/common/static_modifiers/fu_room.txt", common.generate()
    assert "local_population_capacity = 1\n" in shared[rel] and not [f for f, t in made.items() if "local_population_capacity = " in t]
    start = shared["in_game/common/on_action/fu_room.txt"]
    assert "on_game_start = { on_actions = { fu_room_start } }" in start
    rooms = content.load("simulation")["capacity_of_area"]
    given = dict(re.findall(r"vegetation = (\w+) \}\s+add_location_modifier = \{[^{]*"
                            r"size = \{ value = location_size multiply = location_size multiply = ([\d.]+) divide = 100 \}", start))
    assert {k: float(v) for k, v in given.items()} == rooms
    vanilla = (GAME_DIR / "in_game/common/vegetation/00_default.txt").read_text(encoding="utf-8-sig")
    capacity = {k: int(re.search(r"local_population_capacity = (\d+)", body)[1])
                for k, body in re.findall(r"^(\w+) = \{(.*?)^\}", vanilla, re.M | re.S)}
    assert rooms == {k: pytest.approx(1.6 * v / 50) for k, v in capacity.items()}
    text, number = shared["in_game/common/vegetation/00_default.txt"], re.compile(r"(?<=local_population_capacity = )[\d.]+")
    assert [float(x) for x in number.findall(text)] == [pytest.approx(0.7 * v) for v in capacity.values()]
    assert number.sub("", text) == number.sub("", vanilla)      # the rest of the file stays as in the game
    assert start.count("years = 2000") == len(rooms)            # a permanent one would colour the whole map of location modifiers
    for folder in ("english", "russian"):
        assert "STATIC_MODIFIER_NAME_fu_room:" in shared[f"main_menu/localization/{folder}/fu_room_l_{folder}.yml"]
