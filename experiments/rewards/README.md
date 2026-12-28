# Trials for rewards

Counts and small trials for the bonuses of religions, histories, races, customs and ages. Nothing here is a feature.

    python experiments/rewards/past.py             how many countries of 1337 a past event fits
    python experiments/rewards/reach.py            how many could use a ritual, a race feature or their favour
    python experiments/rewards/balance.py          a model of the gods' power, favour, and the race for 100 favour
    python experiments/rewards/goods_draw.py       ways to draw the good of a people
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

## What the models say

They are models on the export of world 1, not the game.

- **Power** (`balance.py`, 500 years): with the flat prices of SPEC 5.3 the gods grant 2% of the requests of 1,697 countries.
  With a price of 20 power for each million people of the country that asks they grant 81% (57% to 100% by god), and small and
  large countries wait equally long, about 20 years.
- **The race for 100 favour:** if favour is carried over the end of an age, the next one is won on its first day. If everybody
  begins with at most 50, it is won after about 17 years. The best possible player wins 41% of the ages against 14 rivals, 26%
  against 40 and 6% against 170.
- **Goods of the peoples** (`goods_draw.py`): 59% of 669 peoples have one of six everyday goods. Drawn with temperature 1 it is
  44%; with temperature 0.5 and more weight for goods that few peoples have, 32%.
