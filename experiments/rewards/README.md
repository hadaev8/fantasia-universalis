# Trials for rewards

Counts and small trials for the bonuses of religions, histories, races, customs and ages. Nothing here is a feature.

    python experiments/rewards/past.py             how many countries of 1337 a past event fits
    python experiments/rewards/reach.py            how many could use a miracle, a race feature or their favour
    python experiments/rewards/balance.py          a model of the gods' power, favour, and the race for 100 favour
    python experiments/rewards/goods_draw.py       ways to draw the good of a people
    python experiments/rewards/advantage.py        what countries are better at than others: goods, towns, estates (REWARDS.md, 5)
    python experiments/rewards/build_probe.py      builds mod/fu_rewards, a layer above fu_play (world 1)
    python tools/segment.py rewards --mods fu_play fu_rewards --months 65
    python experiments/rewards/read_probe.py       what the trials wrote
    python experiments/rewards/build_weather.py    builds mod/fu_weather: weather sent from one place to another
    python tools/segment.py weather --mods fu_play fu_weather --months 13
    python experiments/rewards/read_weather.py weather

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

Not tried: anything one must see or click, the size of the numbers. A bad modifier on
another country gave no error, but its effect was not measured.

## What the weather trials showed

Three runs of 13 to 21 months on 29.12.2026.

- **Weather can be sent from one place to another.** A front of 350 pixels passed about 120 places in 18 days and reached its end;
  a cyclone about as many, a tornado 24. `on_storm_reached_location` runs for each place several times, so a mark is needed.
- **People can go with it:** 3% of the peasants of each place on the way moved to its end, which grew by about a third.
- **A storm can follow an army:** a cyclone of two neighbouring places, started anew each month where the army stands
  (`unit_location`), was over it in every one of ten months, also while it marched. The modifier on the army works.
- **A long winter by script does nothing in warm lands.** In the continental and oceanic climate it only makes the winter that is
  there longer: in December 84% of the places against 67%, in April 62% against 38%; none became severe. In the
  mediterranean, subtropical and tropical climate there was no winter at all, with it or without it.
- One modifier on all 422 owned places of a region works with `every_location_in_region`.

## What the models say

They are models on the export of world 1, not the game. Miracle and ritual are the same thing; older notes say ritual.

- **Power** (`balance.py`, 500 years): with the numbers of SPEC 5 the gods grant 2% of the requests of 1,697 countries. The model
  adds shares for the head and the favourite, and lets the people of a country count in one of two ways:

  | People count for | Power of the gods | Granted | Miracles a year in the world | Of them by the smaller half of the countries |
  |---|---|---|---|---|
  | Nothing | x20 | 76% | 91 | 50% |
  | The price in power | x7 | 81% | 93 | 51% |
  | The speed of favour | x8 | 81% | 32 | 20% |

  Only the last one makes the miracles of minors rare: up to 30,000 people one in 148 years, up to 100,000 75, up to 300,000 42,
  up to a million 24, more 17.
- **Tiers:** minor 20 favour and 10 power, medium 40 and 40, great 80 and 150, wished for in the ratio 45 to 40 to 15. With ten
  times the power of today, a tenth of it kept for miracles that nobody asked for, 83% are granted: 17 minor, 14 medium and 5
  great ones a year in the world, and about 7 medium ones unasked. Great ones take half of the power.
- **The pools over the years** (`pools.py`, from the log of a run of fu_play): all countries together gain about 1,300 favour a year,
  which pays for 35 miracles. With 10 power for a million believers the gods got four times what those cost: after 20 years all
  pools were full and nobody was refused. No single number suits all, because the believers of one god ask for 22% of its income
  and those of another for 60%. A pool that keeps less of a gift the fuller it is lets each god
  find its level. In the game with 6: 58% on average after 1390, 28 miracles a year, but no refusal after 1386. The model meets that with
  four fifths of the favour; with 3 it then gives the same 28 miracles, pools at 30% and about 3 refusals a year.
  In the game: about 28 miracles, pools at 20% on average over the century, and about 5 refusals a year after 1350.
- **The race for 100 favour:** if favour is carried over the end of an age, the next one is won on its first day. Everybody begins
  with at most 50. If each god chooses one country at the beginning, more often one with fast favour, a player who does everything
  right wins 90% of the ages with the full speed of favour, 64% with 80% of it, 40% with 67%, 13% with half and none with a fifth.
- **Goods of the peoples** (`goods_draw.py`): 59% of 669 peoples have one of six everyday goods. Drawn with temperature 1 it is
  44%; with temperature 0.5 and more weight for goods that few peoples have, 32%.
