# Customs that were not worth their slot

Draft of 01.01.2027; written into the mod on 02.01.2027 after the answer of the author, **without any test**: the game was in use. The author named the weak bonuses: cultural tradition, spying, defence against spies.
Names, texts, pulls and opinions stay as they are. Numbers about countries are from world 1 in 1337.

## Why these bonuses are weak

- **Cultural tradition** only helps a people to resist other cultures.
- **Defence against spies** does nothing that the player sees. The unmodded game gives everybody a cabinet task with +50%; our Door Kin gives +20%.
- **A spy network** is useful only to those who spend it on actions: a reason for war costs 20, to steal technology 75, and a network grows by about 1 a month.
- **As a price** they are weaker still: six customs pay with one of them and are nearly free.

## Five customs with a new gain

| No. | Custom | Now | New gain | New price |
|---|---|---|---|---|
| 16 | Door Kin | defence against spies +20% | **Another governor:** `num_local_governors` +1, the local governor of the game | `global_crown_estate_power` −20% (the author; the draft had −10%): the family that answers for the land rules it. The old price goes |
| 20 | The Telling Bench | cultural tradition +10%, spy networks +5% | On 1 January, if the country has a spy network of 50 or more in a country with more advances: progress of the current research +5 of 100. The network stays. Spy networks grow 10% faster | `global_institution_growth_modifier` −10%, as now |
| 31 | A Stone Each | reasons for war 25% faster | A lost war gives a reason for war against the winner for 30 years; in a war against that country `global_levy_size_modifier` +20%. Reasons for war stay 25% faster | `trade_land_efficiency` −10%, as now |
| 54 | The Listening Wage | task of the cabinet: defence against spies +30%; 10% a month that a foreign network falls to 0 | The same task with +50%, so that it is not worse than the one everybody has. The network that falls changes sides: when spies of A are caught here, they are gone here, and the country has a network of the same size in A. Nobody has a network in the own country | `global_estate_target_satisfaction` −2.5%, as now |
| 64 | The Last One Was Better | cultural tradition +10% | **The remembered ruler:** the last who reigned 10 years or more. When such a reign ends, the country chooses one ability of that ruler; a computer takes the highest. At 100 it gives: administration – `global_build_buildings_efficiency` +10%, `country_cabinet_efficiency` +5%; diplomacy – `diplomatic_reputation` +2, `global_estate_target_satisfaction` +5%; military – `discipline` +5%, `land_morale_modifier` +5%. Less ability gives less in proportion | `global_crown_estate_power` −5%, as now |

## Six customs with a new price

The gain stays. Each price follows from the text.

| No. | Custom | Gain | Price now | New price | Why |
|---|---|---|---|---|---|
| 18 | Straight Through | land trade +20% | defence against spies −20% | `global_defensive` −10% | An army may walk straight through as well |
| 48 | Guest's Page | institutions spread 20% faster | defence against spies −10% | `clergy_estate_target_satisfaction` −2.5% | Guests write about other gods too |
| 53 | Courtesy Thunder | satisfaction of burghers +5% | defence against spies −10% | `country_cabinet_efficiency` −2.5% | Nobody can talk quietly in the council |
| 55 | Agreed Forgetting | war exhaustion −0.05 a month | cultural tradition −10% | `global_monthly_literacy` −0.01 | Children learn the past from the pauses |
| 73 | The Thing's Last Day | production +2.5% | cultural tradition −10% | `global_build_buildings_efficiency` −5% | Buildings have their last day too |
| 77 | Where the Doors Look | regiments recruited 20% faster | defence against spies −20% | `antagonism_received_modifier` +5% | The neighbours see where the doors look |

## The governor

- **It is the one of the game.** The draft had a building of our own; the author does not want one (02.01.2027).
- **Our customs had none.** Kingdoms, empires and two advances give +1, and every country has one from the start.
- **The game allows him only in a city.** In world 1 89 of 1,732 countries have a city beside the capital, so the first governor mostly stands unused. 63 have two such cities, and only they can use a second governor.
- So only these get Door Kin at the start, and a computer takes it only with two cities beside the capital.
- If the governor could live in a town as well, 244 countries could use the first and 139 a second. That would change the building of the game and is not decided.

## To try in the game

1. Door Kin: whether the computers build the second governor.
2. Whether computers ever hold a spy network of 50. If not, The Telling Bench needs 25.
3. How long an advance takes, so that +5 a year is neither nothing nor too much.
4. The remembered ruler: `on_new_ruler` with `scope:old_ruler`, and the last ruler from the history for 1337 (1,475 countries have one).
5. Whether a military ruler is too much: with the way of life of the warriors the discipline can reach +7.5%, above the +5% of SPEC 5.9.

## Not in this draft

The religious modifier of Secrecy is also faster spy networks (+10%), and doubled for a patron who leads the faith. It reaches whole faiths and is a separate decision.
