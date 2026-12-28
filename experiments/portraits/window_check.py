"""Disposable 1.2 campaign: real event and end windows, no replacement GUI."""
import re
from datetime import date, timedelta

BOOKMARK = 'main_menu/common/bookmarks/00_bookmarks.txt'


def files(play, male_conditions):
    # Shadow the existing bookmark in the probe, keeping the world and setup folder intact.
    text = (play / BOOKMARK).read_text(encoding='utf-8-sig')
    dates = re.findall(r'(?m)^\s*(start|end)_date\s*=\s*(\d+\.\d+\.\d+)\s*$', text)
    if [key for key, _ in dates] != ['start', 'end']:
        raise ValueError('Window check requires one fu_play bookmark with start and end dates')
    start = date(*map(int, dates[0][1].split('.')))
    end = start + timedelta(days=7)
    finish = f'{end.year}.{end.month}.{end.day}'
    if not male_conditions:
        raise ValueError('Survey needs painted adult men')
    return {
        BOOKMARK: re.sub(r'(?m)^(\s*end_date\s*=\s*)' + re.escape(dates[1][1]), r'\g<1>' + finish, text),
        'loading_screen/common/defines/zz_fu_window_check.txt': f'NGame = {{ END_DATE = "{finish}" }}\n',
        'in_game/events/expeditions/fu_window.txt': EVENTS.replace('@covered@', ' '.join(male_conditions)),
        'in_game/common/on_action/fu_window.txt': AFTER_LOBBY,
        'in_game/common/expedition_types/fu_window.txt': TRIP,
        'main_menu/localization/english/fu_window_l_english.yml': LABELS,
    }


# Wait until the player has chosen a country. Never launch a survey for AI countries.
AFTER_LOBBY = '''on_game_started_after_lobby = { on_actions = { fu_window_after_lobby } }
fu_window_after_lobby = {
    effect = {
        every_country = {
            limit = { is_ai = no exists = ruler }
            debug_log = "FU_SURVEY|player selected"
            trigger_event_non_silently = { id = fu_window.1 days = 1 }
        }
    }
}
'''


# The real expedition hook supplies scope:expedition, unlike firing .2 from the console.
EVENTS = '''namespace = fu_window
fu_window.1 = {
    type = country_event
    title = fu_window.1.title
    hidden = yes
    immediate = {
        random_character = {
            limit = {
                is_alive = yes is_adult = yes is_ruler = no is_female = no is_expedition_leader = no
                OR = { @covered@ }
            }
            save_scope_as = fu_guide
        }
        if = {
            limit = { exists = scope:fu_guide }
            debug_log = "FU_SURVEY|guide selected"
            start_expedition = { type = expedition_type:fu_window_trip leader = scope:fu_guide }
        }
        else = { debug_log = "FU_SURVEY|no eligible painted guide" }
    }
}
fu_window.2 = {
    type = country_event
    title = fu_window.2.title
    desc = fu_window.2.desc
    outcome = neutral
    location_backdrop = { backdrop_preset = backdrop_field_survey }
    immediate = {
        ruler = { save_scope_as = fu_host }
        scope:expedition.expedition_leader = { save_scope_as = target_leader }
        scope:expedition.expedition_current_location ?= { save_scope_as = current_location }
        debug_log = "FU_SURVEY|event opened"
    }
    option = { name = fu_window.2.a }
}
'''

TRIP = '''fu_window_trip = {
    ai = no
    unique = yes
    origin = capital
    dynamic_first_waypoint = yes
    show_start_message = no
    show_end_message = no
    leader = { is_adult = yes is_expedition_leader = no }
    on_start = {
        debug_log = "FU_SURVEY|trip started"
        random_owned_location = {
            limit = { NOT = { this = root.capital } }
            scope:expedition = { add_new_waypoint = prev }
        }
        scope:expedition = { pause_expedition = 10 }
        trigger_event_non_silently = fu_window.2
    }
}
'''

LABELS = '''l_english:
 fu_window.1.title: "Preparing the Survey"
 fu_window_trip: "Portrait survey"
 fu_window_trip_desc: "A short trip for testing portraits."
 fu_window.2.title: "The Survey Party"
 fu_window.2.desc: "Our ruler meets the expedition leader before departure."
 fu_window.2.a: "Set out."
'''
