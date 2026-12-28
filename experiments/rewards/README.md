# Trials for rewards

Counts and small trials for the bonuses of religions, histories, races, customs and ages. Nothing here is a feature.

    python experiments/rewards/past.py             how many countries of 1337 a past event fits
    python experiments/rewards/reach.py            how many could use a ritual, a race feature or their favour
    python experiments/rewards/build_probe.py      builds mod/fu_rewards, a layer above fu_play (world 1)
    python tools/segment.py rewards --mods fu_play fu_rewards --months 65
    python experiments/rewards/read_probe.py       what the trials wrote

`pick.py` chooses the countries and places of the trials. Run in the game 1.4.10 on 29.12.2026, three times, about five
minutes each, without graphics.

## What the trials showed

- **These work from script:** gold in any place, a holy site, town rights, a trait given and taken, a country that joins another
  without a war, a war that ends at once with one place and a truce, half of the peasants of a place moved to another, a new
  subject with a name of our own, literacy that goes down through a modifier of the place (from 20 to under 1 in three to four years at -1 a month).
- **One winner an age:** a global variable shuts the action, `on_new_age_global` opens it again. The computer uses it within weeks.
- **An action can reach the places with a foreign building of the country and their neighbours:** `every_owned_foreign_building_location`
  in `interaction_source_list`.
- **Religious aspects as customs:** `religious_aspects = 3` in the religion gives the slots, `enabled` shuts out the opposite.
  The computer took the one with a good number about 40 times and never the one with only a bad one.
- **A reason for war for one mine** works, but the computer never went to war with it by itself: 27 times it had it, looked at twice a year for five years.
- **Advances:** see "Script" in [DEVELOPMENT_NOTES.md](../../DEVELOPMENT_NOTES.md).

Not tried: anything one must see or click, a modifier on all places of a region, the size of the numbers. A bad modifier on
another country gave no error, but its effect was not measured.
