# Things of one's own instead of numbers

Tried on 30.12.2026 in world 1 without graphics, four runs of 3 to 9 months (`build_unlocks.py`). The question: can a race, a custom, a place and a mark from the history
each open a thing of their own, and does the computer use it? Nothing here is a feature. The kinds are listed in `data/kinds_of_rewards.yaml`.

## Every source can open every kind

Race (`culture ?= { has_culture_group = … }`), custom (`has_religious_aspect`), past (`has_variable`, set when the game starts) and place (a variable of the location) worked wherever
the file of the thing has a condition for the country or the place. Outside of the condition nobody could have the thing.

| Kind | Opens | The computer |
|---|---|---|
| Unit | yes, also by an own advance | recruited it: 5 of 208 countries in the first months |
| Law with two policies | yes | took it: 14 of 108 countries by custom, 29 of 150 by the past, 30 of 208 by race in 3 to 4 months |
| Task of the cabinet | yes | took it eagerly: 184 of 208 by race, 71 of 108 by custom (its weight was 50) |
| Town right | yes, by race and by place | gave one by itself |
| Ability of an army | yes | about one a month in 208 countries |
| Building | yes | none of the special ones in 9 months. One open to all with a recipe that only a race may use: 52 countries |
| Reform, privilege, order of succession | yes | **none in 9 months.** By script all three work at once, also without a free slot |
| Advance of our own | yes, it opens a unit and a building | nobody researched it in 4 months; given with `research_advance` it works |
| Levy | yes | in war all 20 countries that raised levies had ours among them |
| Own kind of subject, league of countries, hired company, order of knights, new name | by script | — |

## What to watch

- **Levies can be raised only in war.** In peace `raise_levies` did nothing for 36 countries. A miracle or an event may not count on it.
- **World 1 starts without a war,** so a race whose thing is a levy shows nothing in the first months.
- **`is_available_for` tells for whom a thing is open,** but not for levies, bureaucracies, orders and town rights that ask for the place: there it says yes to everybody.
- **`has_policy` and `is_subject_type` take the bare name,** without `policy:` or `subject_type:`.
- **A league needs a line of its own in `biases/`** (`io_opinion_…`), or the game complains.

## The second trial: peoples, ships, roads

`build_gifts.py`, four months, for what the tables of races and peoples (`race_features.yaml`, `people_gifts.yaml`) rest on.

| What | Result |
|---|---|
| Condition by people: `culture ?= { has_variable = … }`, set on the culture when the game starts | works for a unit and a law. The computer took the law: 32 of 246 countries in 4 months |
| Condition by the largest people of a place: `dominant_culture ?= { has_variable = … }` | works: the building stands where the people is the largest and is refused elsewhere |
| Own building abroad without good relations, given by script | stands and stays |
| Own light ship without lumber | works; 31 of 177 goblin countries had built one in the first month |
| Paved road by an own advance in the first age | building it begins; it takes longer than the four months of the trial |
| Heavy infantry with `bombard = yes` | loads and can be made. Whether it shells a fortress was not seen |
| Own advance | again nobody researched it by itself |

A town right answers `is_available_for` with yes for everybody, also if its `potential` asks for the country.

## The third trial: do computers research our advances?

`build_advances.py`, six months. Research takes long, so from the second month on a script pushed the current research of every country forward.

| Who may have it | Weight for the computer | Took it at the first chance | Later |
|---|---|---|---|
| Race | none | 58 of 177 | 149 three months later |
| Another race | `ai_weight = { add = 100 }` | 172 of 174 | 173 |
| People, by a variable on the culture | 100 | 244 of 246 | 246 |
| Past, by a variable on the country | 100 | 99 of 100 | 100 |
| Way of life, by the faith | 100 | 241 of 241 | |
| Custom, by `has_religious_aspect` | 100 | 108 of 108 | |
| A deed: the variable came in the third month | 100 | 13 of 100 a month later | 77 three months later |

So the trials before were only too short: no research was finished in four months. The weight makes the advance come first.
The trial forced the pace, so it says what computers choose, not how long it takes them.

## Not tried

New flags to the eye, what the windows show, and all sizes of the numbers.
