# Fantasia Universalis: work plan

Based on [SPEC.md](SPEC.md). Approved 25.12.2026, changed by the author since; the stages say when.

**How to use it**

- Tick a stage only after its command has passed.
- 🎮 means the stage needs the game. Claude launches it automatically; the author steps in only if desktop control fails or Steam asks for a sign-in. The command then checks the log or save.
- Before a stage, read [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md) and [KNOWN_ISSUES.md](KNOWN_ISSUES.md). After it, add what was learned.
- Commands run from the project root. A script that does not exist yet is built in the stage that first uses it.
- A new milestone starts after the previous one is accepted.

## M0. Test the assumptions

- [x] **0.1 Project skeleton**
  - Result: folders from SPEC 10.1, a git repository, ignore rules for saves and logs; an empty test passes.
  - Verify: `python -m pytest -q`
- [x] **0.2 Build script**
  - Result: a probe mod appears in `mod/fu_probe`, with metadata and UTF-8 BOM.
  - Verify: `python tools/validate.py build fu_probe`
- [x] **0.3 🎮 Automatic launch and logging**
  - Result: Claude starts the game in debug mode with the probe mod and uses its console; an `FU|` line appears in `debug.log`. Done through the game's own launch options; the console was not needed and was not tested.
  - Verify: `python tools/probe.py log`
- [x] **0.4 🎮 Year 1 bookmark (Q1)**
  - Result: the game opens on 1.1.1; it is known whether `START_DATE` must change.
  - Verify: `python tools/probe.py date`
- [x] **0.5 🎮 Read a text save (Q8)**
  - Result: countries, owners and population are extracted.
  - Verify: `python tools/probe.py save`
- [x] **0.6 🎮 `culture_locked` and dormant faiths (Q3, Q4)**
  - Result: race stays put, faith changes, a dormant faith gains followers.
  - Verify: `python tools/probe.py faith`
- [x] **0.7 🎮 Variables on gods, both currencies (Q5, Q6)**
  - Result: yes or no for each, with a fallback chosen.
  - Verify: `python tools/probe.py storage`
- [x] **0.8 🎮 Shared culture, no vanilla content (Q9, Q10)**
  - Result: the game starts; effects on diplomacy are recorded.
  - Verify: `python tools/probe.py strip`
- [x] **0.9 `logcopy`**
  - Result: rotated log parts are copied with no lost lines.
  - Verify: `python -m pytest tests/test_logcopy.py -q`
- [x] **0.10 🎮 Timed 25-year run (Q7)**
  - Result: log fill rate, copy interval, projected full run time, and whether Claude can chain segments unattended.
  - Verify: `python tools/probe.py timing`
- [x] **0.11 🎮 Full run, years 1–1337 (Q2)**
  - Result: a timing for every 25 years. This is an estimate, because the 600-country world does not exist yet.
  - Verify: `python tools/probe.py timing --full`
- [x] **0.11a 🎮 Speed options** (added at the author's request)
  - Result: seconds per year from the same save and years for: default; `maximize_tick_speed` on; the debug tweak `RenderFramesIfNeeded` off (debug mode, console command `tweak`); both; process priority High against the current Below normal. The fastest one is used for later runs.
  - Verify: `python tools/probe.py speed`
- [x] **0.12 Record the answers**
  - Result: `tests/M0.md` answers all 10 questions; SPEC.md is corrected.
  - Verify: `python tools/validate.py m0`

## M1. God generator

- [x] **1.1 `aspects.yaml`**
  - Result: 114 aspects with names and descriptions in both languages, price and sphere; group and sphere counts match the spec.
  - Verify: `python tools/validate.py data aspects`
- [x] **1.2 Spheres, compatibility, lifestyles**
  - Result: a 14×14 table, manual pairs, 6 lifestyles.
  - Verify: `python tools/validate.py data spheres`
- [x] **1.3 Races and name generators**
  - Result: 12 races plus undead; spawn shares total 100%.
  - Verify: `python tools/validate.py data races`
- [x] **1.4 Gods**
  - Result: 14 gods within budget, at most 4 esoteric.
  - Verify: `python -m pytest tests/test_gods.py -q`
- [x] **1.5 Relations and pantheons**
  - Result: `R` within ±100; pantheons of 1–5 gods; no esoteric heads.
  - Verify: `python -m pytest tests/test_pantheons.py -q`
- [x] **1.6 Faiths**
  - Result: 16–24 active faiths, each with 2 successors and 1 heresy.
  - Verify: `python -m pytest tests/test_faiths.py -q`
- [x] **1.7 `worldgen` command and report**
  - Result: the same seed gives identical files.
  - Verify: `python tools/worldgen.py --seed 1 --check-repeat`
- [x] **1.8 Bulk check**
  - Result: 1000 seeds pass; every aspect appears at least once.
  - Verify: `python tools/validate.py seeds --count 1000`

## M2. Empty Earth

- [x] **2.1 Map data from the game files**
  - Result: terrain, climate and neighbours for each land location.
  - Verify: `python tools/validate.py map`
- [x] **2.2 Spawn points**
  - Result: about 600 on all continents, at least 5 per race, minimum spacing kept.
  - Verify: `python tools/validate.py spawns --seed 1`
- [x] **2.3 Export races, languages, faiths and gods**
  - Result: valid script files; all keys start with `fu_`.
  - Verify: `python tools/validate.py build fu_sim`
- [x] **2.4 Export countries, population and bookmark**
  - Result: every spawn has a country, capital and population.
  - Verify: `python tools/validate.py setup fu_sim`
- [x] **2.5 🎮 Remove vanilla content, one category at a time**
  - Result: the game starts after each removal, with no new `fu_` errors.
  - Verify: `python tools/validate.py errorlog`
- [x] **2.6 🎮 10-year run**
  - Result: reaches year 11 with no crash or `fu_` errors.
  - Verify: `python tools/validate.py run --until 11`

## M3. Simulation

World acceptance needs necromancers, gods and schisms, so their basic versions are built here (3.7–3.9) and completed in M6.

- [x] **3.1 Event log format**
  - Result: all 13 types parse; duplicates are removed.
  - Verify: `python -m pytest tests/test_log.py -q`
- [x] **3.2 Acceptance checker**
  - Result: every limit in SPEC 9.5 has passing and failing tests.
  - Verify: `python -m pytest tests/test_accept.py -q`
- [x] **3.3 🎮 Settlement**
  - Result: countries expand into empty neighbouring locations.
  - Verify: `python tools/validate.py events EXPAND`
- [x] **3.4 🎮 Technology pace**
  - Result: the projected 1337 level is near vanilla; later ages are locked.
  - Verify: `python tools/validate.py tech`
- [x] **3.5 🎮 Collapses and civil wars**
  - Result: large countries break up more often.
  - Verify: `python tools/validate.py events COLLAPSE CIVIL_WAR`
- [x] **3.6 🎮 Disasters**
  - Result: they occur without wiping out the world.
  - Verify: `python tools/validate.py events DISASTER`
- [x] **3.7 🎮 Simplified gods**
  - Result: pools, relations and miracles change over time.
  - Verify: `python tools/validate.py events GOD_REL MIRACLE`
- [x] **3.8 🎮 Schisms and heresies**
  - Result: dormant faiths activate; at least half stay in reserve.
  - Verify: `python tools/validate.py events SCHISM HERESY`
- [x] **3.9 🎮 Basic necromancers and vampires**
  - Result: 5 republics appear; the last 2 are protected.
  - Verify: `python tools/validate.py outcasts`
- [x] **3.10 🎮 100-year trial**
  - Result: no crash; trends are heading towards the 9.5 limits; speed is measured again on the real world.
  - Verify: `python tools/validate.py accept --trend`
- **3.11 Full run to 1337**: replaced by a run with more mixing (5.10). M3 was closed by the author on 25.12.2026.

## M4. Export

Can be built and tested on the save of the 100-year trial. The final world comes from 5.10, with more people and more countries, so the export takes the years from the save and from the settings, not from constants.

- [x] **4.1 Save to world data**
  - Result: everything listed in SPEC 9.4 is extracted.
  - Verify: `python tools/export.py extract --seed 1 --check`
- [x] **4.2 World data to `play` build**
  - Result: a complete 1337 setup folder; active wars become truces; raw goods are those of the save.
  - Verify: `python tools/validate.py setup fu_play`
- [x] **4.3 Place names**
  - Result: every location is named in its main race's language.
  - Verify: `python tools/validate.py names --seed 1`
- [x] **4.4 Chronicle**
  - Result: 100–200 world events and 3–7 per country, in both languages.
  - Verify: `python tools/validate.py chronicle --seed 1`
- [x] **4.5 Repeatable export**
  - Result: two exports are identical.
  - Verify: `python tools/export.py build --seed 1 --check-repeat`
- [x] **4.6 🎮 Start in 1337**
  - Result: owners, population and faiths match the simulation save.
  - Verify: `python tools/segment.py play_1 --mods fu_play --months 24 --saves "1337.04.02|1339"`, then `python tools/export.py compare --seed 1`

## M5. Raw goods and a denser history

Decided by the author on 25.12.2026: the history runs from year 1 to 1337, and countries and peoples mix in it about 10 times as much as at the normal pace. Research keeps its normal speed. Raw goods come from the seeded generator, and they come first, because food decides how people grow.

**One number for the mixing.** `mixing: 10` in `data/simulation.yaml` drives the rules below, so that chances, terms and growth cannot drift apart. All rules of today and their numbers are in SPEC 9.2 and `data/simulation.yaml`.

| What | In the 100-year trial | Now |
|---|---|---|
| Settling, new countries, disasters | Once a year | In 10 of the 12 months (`monthly_country_pulse`, `weather_monthly_pulse`). The chances stay as they are; multiplied by 10, some would pass 100% |
| Collapses and civil wars by chance | Once a year, by the number of locations | In 10 of the 12 months, but only while the ten richest countries hold more than 30% of the tax base of the world |
| Empty land after a disaster or a great cataclysm | 50 and 100–300 years | 5 and 10–30 years. Otherwise the whole world would lie empty |
| Growth of people | +0.3% a year | +2.55%, because it has to pay for more disasters |
| Crowding | From 18 people per location | Food: everybody eats 2 to 2.5 times as much as in the game, tribesmen too (2.1.2027; until then each place had 40% of the population capacity of the game) |
| Movement of peoples | Settlers only | Also refugees, who flee from disasters to a neighbouring country |
| Weak control | No rule | Three or more places of one area with less than 5% control become a people of their own and leave as a country, see Separatists in 5.7b |

**Why land leaves as a country and not by a revolt.** Tried on 25.12.2026, before there were peoples: revolts of a country's own race were nearly always over within a year, while most new countries lived on. The numbers of that test are out of date, the conclusion stands.

**Not changed by the mixing:** research and institutions, schisms and heresies (their reserve of faiths would run out), necromancers, wars, and the lives of people. The quarrels of the gods have rules of their own (5.7a, 5.7e), and so has assimilation (5.7b).

**Calendar.** Years 1 to 1337 (author, 25.12.2026). `calendar` in `data/simulation.yaml` holds both years. A full run takes about 10 hours.

- [x] **5.1 Raw goods generator**
  - Result: `data/raw_goods.yaml`, `tools/raw_goods.py` and their tests are in `main`; no warm goods in cold land except the anomalies.
  - Verify: `python -m pytest tests/test_raw_goods.py -q`
- [x] **5.2 🎮 Raw goods in the build**
  - Result: goods are chosen before the starting countries are placed; a save has the generated good in every location; no region loses half of its people in 25 years.
  - Verify: `python tools/validate.py goods --seed 1`
- [x] **5.3 🎮 Anomalies and mammoths**
  - Result: 1–2 cold locations per world grow magical rice, with a modifier that explains it and raises its output, and a country starts nearby; mammoths are a good of the cold, and a building makes ivory from them. Goods from the brainstorm that the author chooses are added the same way.
  - Done: anomalies (both settled), four goods, three buildings, chosen by the author on 25.12.2026: Grief Silk, Gaitwood, Citizen's Repair Set. The hunters stood idle until they had a market: herds live where no market reaches. In the history the rule for new markets gives them one, in the test build the build itself.
  - Verify: `python tools/validate.py goods --seed 1 --special`
- [x] **5.3a 🎮 Rich deposits**
  - Decided by the author on 26.12.2026: some locations simply give more of their raw good, whatever it is. Many bonuses are small and a few are very large, along a normal distribution. The numbers are first guesses **[P]**:

    | Bonus to the raw good | Above, in standard deviations | Locations of 20,893 |
    |---|---|---|
    | +25% | 2 | about 345 |
    | +50% | 2.5 | about 100 |
    | +100% | 3 | about 23 |
    | +200% | 3.5 | about 5 |

  - Vanilla has 41 such bonuses in `location_historical_base_values.txt`, from +10% to +500%, most often +25%. A bonus of +10% is what an ordinary building gives, so the scale starts higher.
  - How **[P]**: four location modifiers with `local_raw_material_output`, drawn from the seed when the world is made. They have to be there before the history of 5.10 starts, so that countries grow around them. An anomaly of 5.3 gets no second bonus.
  - To check in the game: that the modifier raises the output of every kind of raw good, and whether it raises food too.
  - Result: a save has the drawn bonus in every chosen location; the same seed gives the same places.
  - Checked on 26.12.2026 in the save of year 233: all 487 deposits are in place. A worker brings 1.21 times as much at +25%, 1.45 at +50%, 1.79 at +100% and 2.64 at +200%, because the bonus adds to the others. Seen with 22 raw goods, wheat, maize, rice, livestock and fish among them.
  - Verify: `python tools/validate.py goods --seed 1` and `python tools/validate.py places --seed 1 --name RUN`
- [x] **5.3b 🎮 Eleven unique places**
  - Accepted by the author on 26.12.2026: plain and clear places, each once in a world, with a fixed bonus and a price, without counters, events or buildings. They take about 23 locations, 0.1% of the map. The numbers are first guesses **[P]**.

    | Place | Where | Bonus | Price |
    |---|---|---|---|
    | The King at Knee Height | 1 mountain pass | Defence +50% | Everybody takes twice as long to cross, the owner too |
    | The Headcount Wood | 3–5 forest locations side by side, with lumber | Lumber +100% | Development grows half as fast: a felled tree stands again by morning |
    | The Deaf Forest | 6–10 forest locations side by side | Defence +25%, hostile armies move more slowly | No miracle works there, the owner's neither (from M6) |
    | The Evening Pasture | 1 location with livestock, with fields to the east | Livestock +50% | Raw goods of these fields -25%, also across a border |
    | The Downhill Road | 1 location | Trade +30% | Defence -25% |
    | The Lake of Magic Fish | 1 location with fish | Fish +200%; neighbours with fish +25% | None: it is worth a war |
    | The Mill of a Thousand Axles | 1 plain with grain | Grain +100% | Raw goods of the neighbours -10% |
    | The Returning Shore | 1 ocean coast with fish | Raw goods +50% | Ships wear out near the shore |
    | The Hill of Seconds | 1 hill with five or more neighbours | Raw goods of all neighbours +15% | Its own -25% |
    | The Unseen Fortress | 1 open, flat location | A fort without a building | Development grows half as fast: the site is taken |
    | The Warm Lake | 3 cold locations | A warm good, as winter rice in 5.3, +50% | None: it is worth a war |

  - A bonus goes to the good that the location really has, and a price touches something that is really there. A forest needs several locations, or an army walks around it.
  - How **[P]**: chosen from the seed after the raw goods, together with the neighbours, before the history of 5.10; at least 10 locations between two places; no second bonus from 5.3a. The modifiers are `local_raw_material_output`, `local_defensive`, `movement_cost`, `hostile_movement_cost`, `local_monthly_development_modifier`, `fort_level` and `local_navy_attrition`. The map data has no lakes, so the two lakes are only names on coast or land. No effect changes a climate, so the Warm Lake only gets a warm good.
  - To check in the game: which modifier gives trade to a single location, and whether `fort_level` works without a building.
  - Result: a save has all eleven places with their names, descriptions and modifiers; the same seed gives the same places.
  - Verify: `python tools/validate.py places --seed 1`
- [x] **5.4 Mixing**
  - Result: `mixing` drives the table above; with `mixing: 1` the build is the same as before; the bookmark, `accept`, `tech` and `--trend` take the first and the last year from one place.
  - Verify: `python -m pytest tests/test_simscript.py tests/test_history.py -q`
- **Stages 5.5 to 5.7e** have to be ready before the full run of 5.10, like 5.3a and 5.3b.
- [x] **5.5 🎮 Traits of the races**
  - Decided by the author on 26.12.2026:
    - more room for a race on its home land (22 people per location instead of 18), less on bad land (14), and settlers choose home land twice as often;
    - no race has a bonus or a penalty to growth: with `mixing: 10` it changes almost nothing;
    - four races get a mechanic of their own first. Werebeasts: every 10 years the country chooses a shape, for crafts, for raids or for food and defence. Vampires: a blood tax on subjects of other races, at three levels. Undead: living citizens ask to be changed, one leaves for each one who joins. Humans: a craft learned from a friendly neighbour of another race.
  - Result: the traits that the author chooses after the brainstorm are in `data/races.yaml`, for a country, a location and a character; bonuses on a kind of land come from script, by the main race of a location. A run shows whether `location_modifier` and `character_modifier` of a culture work. No race fills the world in 100 years.
  - Done with country modifiers and script (`data/race_traits.yaml`, `fu_races.txt`). The room on home and bad land is a location modifier of ±0.5, about a fifth: the game counts it together with climate and development. The two culture modifiers for locations and characters are not used, so not tried.
  - Verify: `python tools/validate.py data races`
- [x] **5.5a 🎮 More races**
  - Decided by the author on 26.12.2026: nearly all races of the draft join the first version, the most esoteric ones stay out of the simulation. The stranger a race, the fewer countries it starts with. A race that dies out in the history is no loss. Needed before 5.10, because a new race needs a new history.
  - **37 new races** beside the 12 and the undead:
    - like people and of myth (6): witches, centaurs, minotaurs, satyrs and fauns, harpies, nagas;
    - beastfolk (12): ponies and small hoofed peoples, ratkin, thinking spiders, catfolk, gnolls, bearfolk, foxfolk, ravenfolk, molefolk, mothfolk, flightless birdfolk, hivefolk;
    - of water and shore (8): fishfolk, crabfolk, frogfolk, lizardfolk, otters, selkies, bogfolk, ash salamanders. Frogfolk, crabfolk and otters are much alike; the author lets the history choose among them;
    - plants, fungi and elements (6): dryads, mushroom folk, gardeners, snagfolk, glass people, cloud people;
    - other biology (5): antfolk, slimes, shellfolk, crawlers, knotfolk.
  - **The bench,** for a later version: homunculi, the bred caste, golems, candlefolk, porcelain dolls, bellfolk; mimics, shades, reflections, maskers, faceless changelings.
  - **Starts [P].** About 14 countries for each race of the first group, 9 for beastfolk, 8 for the shore, 6 for plants, 5 for other biology: 314 together. With 800 countries in year 1 instead of 600 the old races keep 486. A race with at most 20 countries has one homeland. Not measured: a run of 200 years has to show whether the world still ends below 1800 countries.
  - **Witches** are a people of human kind who live in forests and swamps (author). Women rule them. Their magic comes from the gods, as for everybody **[P]**: there is no third source of magic (SPEC 2). The game can keep men from the throne: `allow_male = no` in `heir_selections`, as in its `abbess_elective_female`. Done with four laws of our own; generals and ministers are women too. Not checked in the game, see `TODO.md`.
  - What a race needs: preferred and bad land, plain country modifiers, a description in both languages, syllables for names, words for its peoples, a craft that humans can learn. The land and the modifiers were brainstormed. Traits of their own, such as the winter sleep of bearfolk, wait for a later version **[P]**. All look like people, as the old races do.
  - Result: `data/races.yaml` has 49 living races and the undead, each starts mostly on land that suits it, and the names of all races read well in both languages. After 200 years the game runs as fast as before, within 20%.
  - Checked on 27.12.2026 in the years 1 to 204: all 50 races live in year 201, the smallest are the undead with 237 thousand. A year takes 27 to 29 seconds after year 201, as long as in the run before the new races. No man rules a country of the witches after a year with their law; a country that has just taken over a tag waits for the next yearly turn. In year 201 the number of countries was 1774 of at most 1800.
  - Verify: `python tools/validate.py data races`
- [x] **5.6 🎮 Random events of the history: upheavals, bonuses, good and bad years**
  - One system **[D]**: 5.6 and 5.7 were joined by the author on 26.12.2026. All of it exists only in the history, to shake the world up before 1337; nothing of it is for the game after 1337. Every kind has its own line in the log. The chronicle tells what happened, not why.

    | Part | What | Data | Log |
    |---|---|---|---|
    | Upheavals | Large and rare: borders and empty regions | `data/upheavals.yaml` | `UPHEAVAL` |
    | Bonuses | Short and strong: regions differ | `data/windfalls.yaml` | `WINDFALL` |
    | Good and bad years | Small and frequent: harvests, weather, luck | `data/years.yaml` | `WEATHER`, `FORTUNE` |

  - **Upheavals.** Decided by the author on 25.12.2026: stories and upheavals are two different things. An upheaval exists only in the history, has no story, choice or explanation, and may be crude. It is there to make unusual borders and empty regions and to give the AI something to play with, because at a normal pace little happens. The player looks at the map and thinks: something happened here. Catastrophes with a story are for the game after 1337, see the to-do list.
    - Kinds, the author's first, the numbers are guesses **[P]**:
      - a country grows about 10 times faster for some decades;
      - everybody in a region dies, not only in a province or a subcontinent as now;
      - food in a region is halved for some decades; the reverse too;
      - a country falls apart into areas, provinces or single locations;
      - **[P]** a country gets a much stronger army for a generation, and falls apart when that ends;
      - **[P]** a people leaves its land and founds its country anew in empty land far away;
      - **[P]** the borderland between two countries is emptied, or an area of small countries becomes one.
    - Accepted by the author on 26.12.2026, the numbers are guesses **[P]**:
      - the conqueror: a poor country of 1–5 locations gets a very strong army for 16 years;
      - the idle throne: a huge country grows rich in the middle and poor at the edge, and the edge breaks away as small warlike countries;
      - the empty march: the land between two enemies dies out;
      - the age of iron: for some decades war is cheap on one continent and dear on another;
      - the league of the small: tiny countries hold together against a big one;
      - the slow country: collapses and disasters spare one country for 200 years.
    - **The idle throne needs a condition too** (author, 26.12.2026): like the other collapses, it happens only while the ten richest countries hold too much of the tax base of the world. In the code since 26.12.2026; it takes one of these ten **[P]**. In the years 1 to 233 the ten held 9% to 17%, against the limit of 30%, so neither this nor the other two collapses can happen at such numbers. The author knows and keeps the limit (26.12.2026): their absence is not a fault of a run.
  - **Bonuses that make regions differ** (author, 26.12.2026): back in this stage, they were lost when it was rewritten. Short and strong bonuses strike random countries, regions, kinds of land or goods: for raw goods, crafts and cheaper buildings. Only in the history. In the code since 26.12.2026 (`data/windfalls.yaml`), the kinds and numbers are **[P]**: raw goods +50%, crafts +30%, buildings 40% cheaper, 20 years each, 60% chance of one a year, for a country, a region, a kind of land or a raw good. Checked in the game over 30 years: 19 bonuses, a fifth of all places has one at the end, and a worker brings 1.40 times as many raw goods under the first kind. The effect of the other two is not measured.
  - **Good and bad years, weather.** Decided by the author on 26.12.2026: the history needs a plain set of events first, such as a good and a bad harvest, and all of them are written to the log. Content for single countries is made from it later (see the to-do list). Magical weather with names and choices is for play.
    - The log has to be ready before the full run: what it does not record is lost. A `DISASTER` line has only the place, and the chronicle gives it to the country that owns the place at the end. The country of that time has to be in the line too, and good years, crafts and trade need lines of their own **[P]**.
    - Done and checked in the game: ten kinds of good and bad years in `data/years.yaml`. The monsoons cost nothing measurable. Floods and harvests are modifiers; only storms use the weather of the game.
    - How: the game has `start_weather_system` (fronts, cyclones, tornadoes along a route) and calls `on_storm_reached_location` for every location that is reached; vanilla leaves that hook empty. Our effects go there, with `add_extended_winter` for long winters.
    - **Only for the history** (author, 26.12.2026): moved good and bad years out of the common build on 27.12.2026. The play build and the full test suite passed.
      - Result: `fu_play` has no good and bad years of `data/years.yaml`, `fu_sim` has them as before.
      - Verify: `python tools/validate.py build fu_play`, then `python -m pytest -q`
  - More kinds may come from the brainstorm of random events.
  - Result: every kind strikes in a run of 200 years and has its line in the log. No kind wipes out the world or lets one country take it. The author dropped the comparison with a run without them on 27.12.2026 **[D]**.
  - Checked on 27.12.2026 in the years 1 to 201: 667 disasters, 25 upheavals of 9 kinds, 127 bonuses of all 12 kinds, 11,920 lines of weather, 996 of luck. The other 5 kinds of upheavals came in earlier runs. Good and bad years of the crafts need a town, and the first towns come around year 400; tried in a world with 400 towns.
  - Verify: `python tools/validate.py events DISASTER UPHEAVAL WINDFALL WEATHER FORTUNE`
- [x] **5.7a 🎮 Gods quarrel when their followers fight**
  - Decided by the author on 26.12.2026: as on earth, so in heaven. Now `fu_quarrels` picks two gods at random once a year.
  - How **[P]**: a quarrel takes a pair whose followers were at war with each other in that year, and peace between gods a pair whose followers were not. Keep the number of quarrels as it is: with far fewer of them almost no gods are enemies, and schisms disappear. Without a fitting pair the old random choice stays.
  - Result: most quarrels of a century have a war behind them; the numbers of quarrels and of schisms stay about the same.
  - Verify: `python tools/validate.py events GOD_REL`
- [x] **5.7b 🎮 Peoples inside the races**
  - Decided by the author on 26.12.2026: "race = culture" leaves no room for relations between groups of one race. A race becomes a culture group, and a culture becomes a people of that race.
  - **Slots.** Each race has a number of prepared cultures (`fu_orc_1`, `fu_orc_2`, ...), because the generator has to write them before the game starts. About 60 are in use in year 1, more for the numerous races, one for the undead; the rest are spare. A race has one language, and each people has a dialect of it with names of its own **[P]**.
  - **A new people** appears in the history only where a country has lost control of its land, see Separatists below (author, 26.12.2026). It takes a free slot of its race. The rule by distance (`fu_drift_apart`) was a misreading of the author's words and is gone since 26.12.2026. In the years 1 to 233 lost control made about 440 of the 855 new peoples, 2 a year.
  - **About 60 peoples in year 1** (author, 26.12.2026); from 27.12.2026 on one for each homeland of a race, about 150 (author), and about 250 since countries of one race no longer start near each other (author, later that day: one cataclysm took a whole race). **After 1337** nothing is added: no new peoples appear, assimilation inside a race stays faster, and small peoples may slowly disappear (author, 26.12.2026).
  - **A small people disappears.** When few of its members are left, a script turns them into the nearest other people, of the same race if there is one **[P]**, and the slot is free again. Before it is used again, the old views and the lists of accepted, tolerated and discriminated peoples are cleared **[P]**.
  - **Log.** The birth and the end of a people have a line each, with the slot, the date, the place and the parent. One slot can hold several peoples in a history, so the story belongs to the life of a people and not to the slot.
  - **Relations between peoples** change by a script of their own: living in peace side by side, wars, religion and chance. The game has five steps, from enemy to kindred (`change_cultural_view`).
  - **Assimilation is switched on**, between races too: an elf can become an orc in the second generation. This agrees with the canon, where a child inherits the race of one of its ancestors.
    - Between races it is slower. Checked in the files on 26.12.2026, not in the game: there is no separate speed for other groups, but a shared group has a bonus of its own, `ASSIMILATION_SHARED_CULTURE_GROUPS_MODIFIER` (0.3), and a shared language another, `ASSIMILATION_SAME_LANGUAGE_MODIFIER` (0.5). The game lists all bonuses as percentages of one sum. So `global_pop_assimilation_speed_modifier` of the faiths goes from -10 to about -0.9, and the bonus of a shared group up to about 1.2 **[P]**: before the other bonuses about 10% of the usual speed between races and 180% inside one.
    - Being discriminated adds 0.5 and views up to 0.6 more, so the real difference is smaller. A test has to measure it.
    - Exceptions **[P]**: nobody becomes a vampire or an undead this way, so their faiths keep -10; otherwise the subjects who pay the blood tax would turn into vampires. Undead in other countries do not come back to life: try `culture_locked` on their faith.
    - The main people of a country may change too, by the action of the game `change_primary_culture`; for now to a people of the same race only **[P]**.
  - **Names** are given after the history, by the generator, from what happened to the people:
    - a random word or a nickname: Battle Orcs;
    - the town or land where they began: orcs of such a town;
    - the kind of land: Mountain Orcs;
    - the way of life: Sly Orcs, if they lived in towns and traded.
  - **Bonuses.** The race gives the first one and the people the second: orcs are strong and get more raw goods; steppe orcs also breed horses well, mountain orcs also mine ore well.
    - By its description (`00_culture_groups.info`) a group takes `country_modifier`, `location_modifier` and `character_modifier`, like a culture. Vanilla uses it almost only for the demand for goods, so test it. If it does not work, each people carries both bonuses.
    - The modifiers of single goods, such as `local_horses_output_modifier` and `local_iron_output_modifier`, belong to a location, so they need `location_modifier`.
    - Bonuses are written in the files before the game starts, and during the history nobody knows yet who will live in the mountains. So in the history only the bonus of the race works, and a people gets its own at the export **[P]**.
  - To change in the mod: everything that asks for the culture of a race (home land, crafts, blood tax, undead, settlers) asks for its culture group; the export and the checks count races by group. The build for the history and the build for play use the same slots.
  - **Separatists** (author, 26.12.2026). Countries no longer break by chance, but where they lose their reach: land without control has more unrest, becomes a people of its own and leaves as a country, sooner after a disaster or in a civil war. Disasters lower the control of the places they strike. The old collapses by chance only happen while the ten richest countries hold too much of the tax base of the world. Numbers in SPEC 9.2.
  - **Checked on 27.12.2026** in the years 1 to 201: 251 births and 13 ends, one slot used twice, 312 peoples alive in 1333 slots. In 50 years 1.84% of a minority a year inside a race and 0.12% between races. 15 countries changed their main people. The export carries all 870 views into play. The trade of a people works in play: +10% gave 8% more per worker, +500% five times as much.
  - Result: a run of 100 years has births, ends and a reused slot in the log; peoples of one race are on different terms; people change inside a race several times faster than between races; no race disappears because of it, and there are still at least 10 living ones.
  - Verify: `python tools/validate.py events PEOPLE VIEW --name RUN` and `python tools/validate.py peoples --name RUN`
- [x] **5.7c 🎮 Names of countries and peoples**
  - Decided by the author on 26.12.2026. Now every country is called like a town. One generator with one dictionary names both the peoples of 5.7b and the countries, after the history, when the world is exported.
  - **Order of work.** The log lines below have to be ready before the full run of 5.10: what the log does not record is lost. The names themselves may be made later.
  - **Log, for M5, before the full run of 5.10.** Checked on 26.12.2026 on the logs of world 1; the hooks were only read in the files, not tried. The lines `PEOPLE`, `SCHISM`, `HERESY` and `CONVERT` are enough as they are.
    1. **A number for the life of a country.** The game gives the tag of a dead country to a new one: in the long run about 3 of 4 tags were used again, some 20 times. A counter gives every country a number at its birth; it is kept in a variable of the country, stands in the lines of its birth and end, and goes into `world.json`.
    2. **Every birth has a line.** 12 of the 607 countries of year 101 have none, because the game made them and not our script, and 6 more have a first ruler much younger than their line, so the tag seems to have changed hands. The yearly pulse can give a number and a `SPAWN` line with the reason "other" to each country without one.
    3. **People and faith of the country** in the line of its birth.
    4. **The end of a country:** number, people, last capital, who took it, how, and the largest number of locations it ever had. The last one is a variable that the yearly pulse raises. Hook: `on_annex`, which comes before the annexation (`scope:target` is the victim); to check whether it also comes for a civil war and for a country without land.
    5. **Moves of the capital:** `on_capital_moved`, with the old and the new place.
    6. **The ruling house** needs no line: the save of 1337 still has the first ruler, also of countries from year 1. Checked on 26.12.2026: for 1,598 of 1,803 countries the first ruler begins on the day of the birth line. The other 205 have no line of their own (9) or took over the tag of a dead country without a line (196: the first ruler is younger and the country began in another place). That is point 2. About 4% of the first rulers have no house.
    7. **Great battles and sieges,** for the works of art (see the ideas at the end): date, place, winner, loser, both commanders and the losses. Hooks: `on_great_battle_won` (scopes `actor` and `target` are the two armies, with the killed and the lost) and `on_siege_won` (country, place, leading general). Only read in the files. To check: how many lines 1,336 years give; if too many, only the battles above a number of dead and only the sieges of capitals **[P]**.
    8. **New towns and the terms of peace,** also for the works of art. A line when a village becomes a town or a town a city (`on_location_changed_rank`). `WAR_END` has only the winner and the loser: add how many places changed hands and one of them, the largest **[P]** (`on_took_location_in_peace_treaty`: root = winner, `scope:location`, `scope:loser`). Only read in the files.
    9. **Subjects** (author, 26.12.2026): a country becomes the subject of another, with the kind of subject; it gets a new overlord, or is free again. Hooks: `on_dependency_gained` (root = the subject, `scope:overlord`) and `on_transfer_subject`. No hook for freedom was found, so the yearly pulse has to notice it **[P]**. The destruction of a country is the line `END` of point 4. Only read in the files.
  - **Rules:**
    - peoples are named first, then countries, from the oldest to the youngest, also those that are gone, because heirs need their names;
    - a name is given once, from facts dated up to the founding, and the reason is stored as one sentence;
    - a fact gives a name only when the neighbours do not share it;
    - a country never has the bare name of a town (the kind "Capital" below makes an adjective of it), and made-up country words have endings that towns cannot have;
    - a name survives a new capital, dynasty, race, faith and rank. Two exceptions: a necromancer revolution renames the country, and one nickname or name after the capital may replace the first name before 1337.
  - **Kinds of the first step:**

    | Kind | Example | Who |
    |---|---|---|
    | Land | Salt Ford / Солебродье | Everybody |
    | Made-up word | Orremar / Орремар, from the syllables of its people | Everybody |
    | Family | First Field founds Sea Field / Первополье, Мореполье | Daughter countries and colonies |
    | Old name | Third Orremar / Третий Орремар; Undergimmar / Подгиммарье | Heirs of a dead country; a new race in its ruins |
    | People | Grukans / Груканы | A country where almost everybody is of one people; hordes more often |
    | Capital | Saltford Empire / Солебродская Империя, like the Roman Empire: the adjective of the city and the word of the state | A state that grew out of one city, or a large one whose capital stands far above its other towns; for the second this replaces the first name **[P]** |

  - Later, when the map of the first step is clear: names from the faith, from the ruling house (vampires), office words of the necromancers, events, nicknames of countries and dry clauses in long names.
  - **A rare fact nearly always wins** (author, 26.12.2026; the principle is from Stellaris). Every kind has a weight, and a special fact, such as a republic of necromancers, the rule of vampires or the ruins of a foreign capital, weighs many times more than the usual kinds. The limits on shares do not apply to it **[P]**.
  - **Word of the state** (author, 26.12.2026). The long name gets a word by the way of life and the government: Trade League / Торговая Лига for traders, Cloister / Обитель for a temple, Grukan Horde / Груканская Орда for a horde. The words are examples **[P]**. The name of the country stays when the word changes.
    - The game has this already: `customizable_localization/country_ranks.txt` picks the word by rank, government, reform, culture and religion, `country_name_construction.txt` the order of the words. Each word needs its Russian gender and cases.
    - Check first, in the game: whether a mod can add its own words without replacing the whole file, and whether the word changes after a change of government.
    - Descriptions such as Great or United are allowed only with a reason (author, 26.12.2026): Great for one of the largest countries, United for one that was put together from several.
  - **Names after the capital** (author, 26.12.2026). Such a name also stays when the city is lost: a Saltford Empire without Saltford is a story of its own. The game needs a short name too, for texts without the word of the state; which one is open.
  - The shares of the kinds are upper limits, not targets **[P]**: in world 1 only 46 of 607 countries have a known parent, so what is missing goes to land and made-up words.
  - **Russian.** The long name keeps the name in the nominative, as the game does. The adjective is a stem on -ск, to which the game adds the ending; now it is the bare name. The build writes the gender and the cases of every country, or the game says "Первополье объявила".
  - **Rude syllables stay** (author, 26.12.2026): they add flavour. `data/names.yaml` is not changed, and the generator does not reject a name because it sounds rude.
  - **How it is built.** `tools/facts.py` turns the world, the log and the map into one file of facts: lives of countries, peoples, faiths, places. `tools/naming.py` turns the facts into names and never reads a save, the log or the files of the game, so it can be written and tested without the game. It names peoples, countries and faiths (5.7d) in one go, and the same seed gives the same names.
  - **State on 27.12.2026.** The dictionaries, `tools/facts.py` and `tools/naming.py` are ready, and `tools/worldnames.py` puts the names of countries, their adjectives, genders and Russian cases into `fu_play`; the reason is the first sentence of the description of a country. Tried on the world of 1337 without the game. The peoples have their names in `fu_play` too. The words of the state are written too (`data/state_words.yaml`). Checked on 27.12.2026: the game itself builds the expected long name for all 1774 countries of year 201, in both languages. How the names read on the map is for the author’s eye.
  - Result: no country has the bare name of a town; no two names are the same in either language; every name has a stored reason, an adjective, a gender and all Russian cases. Every way of life has its own word of the state.
  - Verify: `python tools/validate.py names --seed 1`
- [x] **5.7d 🎮 Names of faiths**
  - Decided by the author on 26.12.2026. Now all faiths follow one pattern, "<object> of <god>" (Sheaf of Zarim, Forge of Zarim), so they look alike and do not show what is special about the god.
  - **Kinds:**

    | Kind | Which faith | Example |
    |---|---|---|
    | By the god | The largest faith of a god | Ostarianism / Остарианство |
    | By an aspect of the god | The other faiths of the god | Forgotten Grudge / Забытая Обида; Five More Minutes / Ещё Пять Минут |
    | By an object, as now | Some faiths, for variety | Campfire of Vornan / Костёр Ворнана |
    | By the quarrel | The sides of a schism | True Ostarianism, Other Ostarianism / Истинное Остарианство, Иное Остарианство |
    | By the teaching | Heresies | Silent Prayer / Тихая Молитва, without the name of the god |

  - **Rules:**
    - a name is given once. The name of a schism or its description shows from whom it parted;
    - the strangest aspect gives the name, not the strongest: "Useful emptiness" is better than "Death";
    - no two faiths of a world share a name in either language;
    - any number of names that are a whole phrase (author, 26.12.2026): `phrases_per_pantheon` in `data/naming_rules.yaml` is `null`;
    - no name after the god for goddesses called Sharia or Maria **[P]**;
    - names are given after the history, when the world is exported, like those of countries. Then it is known which faith is the largest. The spare faiths that may still wake up in play get names too **[P]**.
  - **Russian.** Every faith and pantheon needs an adjective in two forms: the whole word in `_ADJ` ("Орвимаитская"), because the map writes it bare, and its stem in `fu_creed_*`, to which the texts add the ending (`creed()` in `tools/worldfiles.py`, `tools/endings.py`). Vanilla has only a stem on -к in `_ADJ` (292 of 293 faiths). The stem of a name of several words is short and written by hand.
  - **State on 27.12.2026.** The dictionary and the generator are ready, and the names, adjectives and reasons are in `fu_play`. The adjectives of pantheons and outcast faiths are written too. Checked on 27.12.2026 in the game: every country’s faith shows its name and its adjective in both languages. The phrases for the aspects may also help with the descriptions of the gods (`TODO.md`).
  - Result: every faith, pantheon, heresy and outcast faith of a world has a name of its own and, in Russian, a whole adjective and its stem.
  - Verify: `python tools/validate.py names --seed 1`
- [x] **5.7e 🎮 Gods remember the dead**
  - Decided by the author on 26.12.2026: wars spoil the relations of two gods by the losses and not by the fact of a war; old wars are forgotten, recent ones weigh much. Two empires that fought a great war ten years before the start leave gods who dislike each other, and so do the followers of these gods in other countries.
  - Until then a war takes 0.1 and 0.2 (`war_anger`). With 1 and 2 the mean relation fell from +3 to -53 in 1337 years.
  - How, with numbers agreed by the author on 26.12.2026: after each battle the god of the dead blames the god of the other side, 4 points for a thousand dead, and the sum for a pair nears 80 more and more slowly. Half of it is forgotten in 20 years, and the relation returns by as much. Quarrels without a war are forgotten too, by half in 100 years; without that chance alone brings pairs to -100.
  - Counted outside the game on the battles of the years 1 to 230: 30 thousand dead of one side give -62, after ten years -44, after fifty -11. The relations of year 1337 would have a mean of about -7, about 24 of 182 at -40 or lower and none at -100. Of the 5 pantheons that can be torn by a quarrel, 4 reach the limit of a schism at some time. The patrons were unknown for 4 battles in 10, so the real numbers are higher.
  - The followers elsewhere need no rule of their own: the export already makes the opinions of faiths from the relations of their head gods in the last year. During the history the opinions stay as in year 1.
  - Result: after 200 years the pairs with the most dead in the last decades are the worst ones, and schisms are about as frequent as before.
  - Checked on 26.12.2026 in a run of the years 1 to 201: 3681 grudges from battles, and the save agrees with a recount of the log. Mean -6, 20 of 182 relations at -40 or lower, 7 at -60, none at -100. Of the eight pairs with the most dead in the last 30 years six are among the worst 22 of 182, the first two in places 2 and 3. One schism and two heresies, against two and one in the run before; that is within chance.
  - Verify: `python tools/validate.py events GOD_REL --name RUN`
- [x] **5.9 🎮 Other kinds of country, tribes and slaves**
  - Ordered by the author on 27.12.2026, before the gods. Three kinds of country that do not live by land, and tribes. The facts are in `TODO.md`.
  - **All of it is part of the history itself**, the three kinds of country too (author, 27.12.2026, instead of the first decision to add them at the export), so they have to be ready before the run of 5.10. A trial of about 30 years first **[P]**: tribesmen eat nothing and do not assimilate by the files of the game, and both touch rules that were tuned without them.
  - The export has to carry the three kinds: today `worldread.real()` takes only countries with land, and would lose them. Script can create extraterritorial and army based countries during the history; for a society of pops no such effect was found, so those of year 1 may be the only ones. Vanilla writes all of them into `10_countries.txt`: a society of pops has `type = pop` and `add_pops_from_locations`, the others `type = building` and `type = army`.
  - **Societies of Pops** on land without an owner: one for each people that lives side by side there, with the people of these places. Many of them are tribes.
    - They are in essence a placeholder for empty locations (author, 27.12.2026). So it is no loss when a country settles their land and they vanish, and nobody has to keep them alive. **[P]** What counts is the other direction: land that empties later should get one again. If script cannot do that during the history, the export gives one to the empty land of 1337 that has people.
    - Vanilla covers about 2800 of its 7200 locations that have people and no owner; half of its societies have at most 5 locations.
  - **Tribes** **[P]**: in year 1 part of the people are tribesmen, most of all on empty land and in poor countries, and some small countries have the government `tribe`. They settle down with time. Vanilla has 20% tribesmen in 1337.
  - **Extraterritorial countries** **[P]**: a few leagues, banks and orders in the richest market towns and in the places of a faith.
  - **Army based countries** **[P]**: a few hordes without a home, best the remains of a large country that has fallen.
  - **Slaves.** The views of the gods are ready (SPEC 4.6, `data/slavery.yaml`); the game starts with them without errors. Still to do: the same views in the build of the history, and a look at whether slaves appear there by themselves, from wars, raids and debts. Vanilla has 7.5% slaves in 1337.
  - **Slaves and peoples** (author, 27.12.2026): about one people in eight has the habit of taking slaves. It is drawn at random from the seed of the world, never for a people whose main faith forbids slavery, and more often for a warlike people. If it is drawn in year 1, nobody has won a war yet, and the way of life has to stand for it **[P]**. The bonus belongs to the culture, so the player sees which neighbour comes for captives.
  - Result: the world of 1337 has all three kinds, tribes and slaves; the numbers and the speed of the game are measured; after 10 years most of them still exist, and the AI does not leave them idle.
  - Checked on 27.12.2026. A trial of 30 years at real rates: 450 societies, 93 tribes, tribesmen 13% and slaves 1.5% of all people (51% tribesmen in tribes, 5% slaves among peoples that take them); 386 seconds, as before. After it raids take 15% of a place instead of 5%; in 15 fast years peoples that take slaves kept 7.4% and hordes 10%. Leagues, orders and homeless hosts came only in the fast runs, because the real rates found them later than year 30.
  - Ten years of play in the world of year 201, with these countries drawn at the export: 110 of 110 societies, 4 of 4 leagues (17 to 22 houses), 4 of 4 orders (13 to 14), 4 of 5 hosts without a home, 28 of 30 hordes; 25 seconds a year, as before. A world of 16 years with its own ones was exported and played too: all were still there.
  - Whether 1337 has all of them is seen in 5.10.
  - Verify: `python tools/validate.py kinds --seed 1`
- [x] **5.10 🎮 The history to 1337**
  - First run, 25–26.12.2026: years 1 to 1101 in 7 hours, without 5.5, 5.6 and 5.7a–5.7e. Year 1101 passes every limit of SPEC 9.5, after the author raised the one for countries from 1500 to 1800. The run was then taken on to 1337, about 10 hours in all, and ended with too many people and cities; the years 1201 to 1337 were made again with new rules. That world was exported on 26.12.2026 and passes every limit but the number of countries (1803 of 1800). Numbers in DEVELOPMENT_NOTES, "Results of 26.12.2026".
  - Second run, 27–28.12.2026: years 1 to 1337 with one set of rules in 15 hours. It has 48 races with a country, 2 necromancer republics, 9 schisms, 14 heresies, 614 cities and 720 towns, and 483 million people. It passes every limit of SPEC 9.5, after the author raised the one for people from 120% to 130% of vanilla (28.12.2026). The world is exported, and all checks of M4 pass. It ran ten years in the game without a crash, and `compare` finds the owners, peoples and faiths of the save. Numbers in DEVELOPMENT_NOTES, "Results of 28.12.2026".
  - Repaired after it, for the export and for later histories: tribesmen on settled land (42% of the people, now 18.5%), a limit for societies (1280, now 450), former rulers, the lost first day of each part, the habit of taking slaves. The new rules of the history ran 20 years in the game (`settle_try`), but no full history was made with them.
  - Result: the world passes acceptance, with towns, at least 25 living races, 2 necromancer republics and at least one schism; the run time is measured. The world is exported again with the commands of M4. SPEC 9.2, KNOWN_ISSUES and DEVELOPMENT_NOTES describe this run.
  - Verify: `python tools/validate.py accept --seed 1`

## M6. Gods in play

The whole pass over the features of religion (author, 28.12.2026): gods, miracles, holy sites, demands, schisms, the two outcast faiths and customs. Everything else is M7.

**Words** (author, 29.12.2026). Miracle, magic and ritual are the same thing, and this plan says miracle. So is a spell, the word of older notes. The patron is the god of its pantheon that a country has chosen; the author also calls it the favourite or favoured god. Religious modifiers are the permanent bonuses of the gods; some notes call them gifts.

- [x] **6.1 🎮 Full power pool**
  - **Power and favour get a new balance** (author, 29.12.2026). A model on the countries of 1337 (`experiments/rewards/balance.py`) says why: with the prices of SPEC 5.3 the gods could grant 2% of what is asked, and one country would see a miracle about every 200 years.
  - **The rule** (author, 29.12.2026): gods get their power from the countries that worship them. The share of a god depends on whether it is the head of the pantheon and whether the country chose it as its patron. Favour follows the same share. So a small country with one god gains favour faster and uses the power that large countries bring in.
  - Numbers **[P]**: each god of the pantheon has one part, the head one more, the patron two more, so a single god has 100% and a patron who is the head of two gods 80%. A miracle costs the same favour and the same power for all.
  - **Minors must not spam miracles** (author, 29.12.2026), so the people of a country count: with equal favour the smaller half of the countries, with 3% of the people, would get half of all miracles.
    - How **[P]**: favour grows with the square root of the people, from a tenth of the full speed at 10,000 people to the full speed at a million. The weight lies on favour and not on the price: a lower price for minors would only make their miracles cheap, not rare.
    - In the model, with ten times the power of today and the three tiers of 6.3, the world sees about 35 miracles a year (32 were rare enough: author, 29.12.2026). The 676 countries under 30,000 people get one in about 120 years, those of 100,000 to 300,000 one in about 40, those over a million one in 16. The gods grant 83% of the requests and keep a tenth of their income for miracles that nobody asked for (6.6a).
    - The advantage of a single god stays among countries of one size.
    - `pow = 0.5` works in a script value (checked in the game, 30.12.2026).
  - The rules are in SPEC 5.1 and 5.2; the numbers of the history stay as they are.
  - Result: yearly income matches the formula in SPEC 5.1.
  - Verify: `python tools/validate.py pools`
- [x] **6.2 🎮 Favour and patron**
  - Proposed with the new balance **[P]**: favour grows by 1 to 4.5 a year, by what the country does, times the share of its patron and the weight of its people (6.1), instead of a flat 3; and nobody enters an age with more than 50, or the race for the mighty miracle (6.5c) is won on the first day of each age.
  - What the country does is counted by `data/behaviour.yaml` (29.12.2026, **[P]**). The `monthly_religious_influence` of the Temple way of life goes when this is built: it gives every country the same favour, however small, and becomes +0.5 in that count.
  - Result: favour rises and falls; changing patron halves it.
  - Verify: `python tools/validate.py favour`
- [x] **6.2a 🎮 Religious modifiers**
  - The rule (author, 29.12.2026), SPEC 5.7: the main one comes from the head of the pantheon, the secondary one from the patron. If the patron is the head, it is doubled. Until now a god gives nothing in the game.
  - How **[P]**: each god has one modifier, a small number and a slow pull towards a societal value. The one of the head stands in the faith (`definition_modifier`), the one of the patron is a modifier of the country. Both have the same size, so the doubling comes by itself.
  - 824 of the 1,697 countries with a patron have a single god in 1337, so half of the world has a doubled one. Those with several gods get two different ones instead.
  - **The table** `data/religious_modifiers.yaml` has a number and a pull for each of the 14 spheres (29.12.2026, **[P]**); the heaviest sphere of a god gives the number, the second heaviest the pull. `python tools/religion.py` checks it and lists the gods of world 1 in `.run/religion.md`: 1,227 countries get a doubled modifier, 470 two different ones.
  - Result: every country with gods has the two modifiers with their names and causes; a change of the patron changes only the secondary one.
  - Verify: `python tools/validate.py modifiers --religion`
- [x] **6.3 🎮 Miracle requests and tiers**
  - Tiers by the power of the god and the favour paid (author, 29.12.2026). SPEC 5.3: minor 20 favour and 10 power, medium 40 and 40, great 80 and 150 **[P]**, mighty 100 (6.5c).
  - A negative modifier may be a part of the price, but not every time (author, 29.12.2026): it is a means to make the miracles differ.
  - Result: highest favour goes first; refusals return 75%; each tier takes its favour and its power; where a negative modifier belongs to the price, the player reads it before paying.
  - Verify: `python tools/validate.py requests`
- [x] **6.4 🎮 First miracles**
  - **The table** `data/miracles.yaml` has one miracle for each of the 114 aspects and two for every god (29.12.2026, **[P]**: the author is reading it). Each says exactly what to build: `does`, `needs`, `ai`, `price`; `text` is only a draft for the text of the game. `python tools/miracles.py` checks it and makes a page to read, `.run/miracles.md`.
  - A miracle does something one can see; a plain modifier is only its by-product or its price **[P]**.
  - The effects are the parts to build, about 100 of them; a miracle is then an effect with a target, a price and a text. Most were tried in the game: `experiments/miracles/`.
  - First the two common ones and "The King Talks in His Sleep" (Dreams), to try what all share: the price, the refusal, the choice of a target, the message **[P]**.
  - Result: these three work, for the player and for the computer.
  - Verify: `python tools/validate.py miracles --first`
- [x] **6.5 🎮 Miracles that world 1 uses**
  - 45 of the 114 aspects belong to a god of world 1, so only these can be seen in it **[P]**.
  - Result: each has its own working miracle and texts in both languages.
  - Verify: `python tools/validate.py miracles --seed 1`
- [x] **6.5a 🎮 Miracles of the other 69 aspects**
  - For the first version (author, 26.12.2026; the place in the plan is **[P]**, also for 6.6a, 6.6b and 6.9a).
  - Result: no two aspects have the same name, description or miracle, in both languages; tried in a small world whose gods have these aspects.
  - Verify: `python tools/validate.py miracles --aspects`
- [x] **6.5b 🎮 Casting on the map**
  - Asked for by the author on 27.12.2026: choose an effect, the cursor changes, click a province, it happens. The miracles and the more complex race features (7.3) need it.
  - Checked in the files of 1.4.10:
    - It can be done with a generic action: `select_trigger` with `looking_for_a = location` or `province`, conditions for the target, a price, a cooldown, any effect, and use by the AI (`ai_will_do`). While the player chooses, the map changes its mode or colours (`map_mode`, `map_color`), and a tooltip at the cursor shows the effect or says that the target is invalid. "Create market" in vanilla works this way, with one step. A button for it can stand in a window of ours.
    - The cursor itself cannot be changed by script: its kinds are fixed in the program, and only elements of windows can choose one. Instead the icon of the miracle goes into the tooltip that follows the cursor (`select_interaction_target_map_tooltip`) **[P]**.
  - Tried in the game on 28.12.2026 with one miracle, `experiments/casting/`: it works on own and on foreign places.
    - The order is: first the miracle, then the place (author, 28.12.2026).
    - A list of all places of the world hangs the game.
    - Miracles have a reach (author, 28.12.2026): own land and neighbours, and farther with a strong god. The place is chosen in one step. On the next day the author gave the reach to the holy buildings (6.5c); how the two rules go together is open **[P]**: a minor one by land, from medium on by the buildings, a mighty one anywhere, and only that asks for the region first.
    - Measure first how many places one step can bear without lag; the reach of the strong gods must stay below that. What counts as a strong god is open.
    - The list at the side needs at least one column.
    - No confirmation: the miracle happens as soon as the place is chosen (author, 28.12.2026).
    - Still to look at: our text at the cursor.
  - Result: a miracle cast by a click works once on the chosen place, with its price, and only within its reach; the AI can cast it too.
  - Verify: `python tools/validate.py casting`
- [x] **6.5c 🎮 Reach, targets and mighty miracles**
  - Was "Rituals" until 29.12.2026: the same thing as miracles (author). What was collected for both is one list now.
  - Strong effects for favour (author, 26.12.2026): gold in a province, a mine or fertile land for ever, a gifted character, harm to another country, an epidemic, new people, a healed heir. These are wishes for the great and medium miracles; the set is **[P]**.
  - Not every miracle needs a place (author, 29.12.2026): one may touch a character or a region, or be simply a good modifier for the own country or a bad one for an enemy.
  - **Mighty miracles, one an age** (author, 29.12.2026): whoever reaches 100 favour first gets it, the others wait for the next age. One winner takes one. Gold in any location belongs here.
    - The aim is one mighty miracle for each aspect and each age (author, 29.12.2026), if they can be made varied, interesting and balanced.
    - The way there **[P]**: `data/mighty.yaml` has one for each of the 14 spheres, its size in each age, and a twist for each of the 114 aspects from a list of 15 (29.12.2026). `python tools/religion.py` checks it: no twist stands twice in a sphere, and none is a bigger copy of a plain miracle. Names of their own for the aspects come with the texts. The balance is measured with pairs of runs, with and without it.
    - The race is only fair with few runners **[P]**: each god chooses one country when the age begins and stays with it. The favour of 6.1 decides, so minors hardly ever win. Once chosen, a large country that does everything right wins 90% of the ages with one god, 64% with two if the patron is the head, 40% with three. The first age ends in 1342, so there are five races and not six.
    - It takes all the favour and all the power that the god has **[P]**. Open: what the others see when somebody was faster; whether "any location" goes past the reach of the holy buildings below.
  - **Holy buildings carry the reach of a miracle** (author's idea, 29.12.2026): it reaches only the surroundings of the monasteries and similar buildings of a country. This gives the countries of cults that consist of buildings alone a feature of their own: their houses stand on the land of others, so they reach where no neighbour does.
    - The list of places then stays short, so the step "region first" of 6.5b may not be needed **[P]**.
    - What there is in world 1 in 1337: 337 `temple`, 859 `nobled_sponsored_temple`, 131 `local_shrine`; 4 holy orders with houses (`fu_order_house`). No monastery: those of the game belong to its own religions, so ours would be a new building.
    - By the files `every_owned_foreign_building_location` gives the places of the houses of a country, and `distance_to_squared` is the cheap way to compare distances. Not tried in the game.
    - **Decided as a proposal** (29.12.2026, **[P]**): SPEC 5.8 and `data/holy_places.yaml`. Provinces and areas instead of a radius, so a player can see them on the map and nothing has to be measured. The buildings alone cannot carry the reach, since only 238 of 1,732 countries have one (`experiments/miracles/reach.py`); foreign provinces at the border always belong to it. One rule for all tiers but the mighty one, which answers the open question of 6.5b.
  - Result: a miracle reaches the surroundings of a holy building of the country and nothing beyond, and cannot be repeated where it is allowed once; one country in the world gets the mighty one of an age.
  - Verify: `python tools/validate.py miracles --mighty`
- [x] **6.5d 🎮 Holy sites**
  - Added by the author on 28.12.2026; the place in M6 and the rules below are **[P]**. The 257 holy sites of vanilla went out with its religions, and our faiths have none, neither in the history nor in 1337.
  - By the files a site is a location with a type, an importance from 1 to 5, a list of religions and, if wanted, a god. It gives a bonus to the place where its faith prevails, to the country that owns it and to the whole religion. Our types and bonuses follow the 14 spheres.
  - Sites come from the history, so the export writes them and world 1 needs no new run: the oldest city of a faith, and the place where a god worked a miracle of medium size or the most miracles. The log has a place for every miracle; there were no great ones and only 14 medium ones. A schism has no place in the log.
  - In play the common miracle "The God Was Here" makes a small site and a mighty miracle one of the highest importance; the game has the effects `create_holy_site` and `destroy_holy_site`.
  - The 14 types with their bonuses, the four sources and what follows a loss: `data/holy_places.yaml` (29.12.2026, **[P]**). World 1 starts with about 50.
  - Result: every faith with land has a site that it can explain; who owns it gets the bonus and loses it with the place; the player sees it on the map mode of holy sites.
  - Verify: `python tools/validate.py sites --seed 1`
- [x] **6.5e 🎮 Magical weather**
  - Asked for by the author on 29.12.2026: weather as the effect of a miracle, or in another way. The number and the rules below are **[P]**.
  - One rule: weather is never made, only moved. Such a miracle has two ends, a place that loses and a place that gets; a front goes from one to the other, and all on the way see it. So nothing comes from nothing, and there is always a neighbour who knows where his harvest went.
  - Three ways in: sent by a miracle, wild (nobody sent it, seldom), and left behind by a deed, such as a battle whose dead were not buried.
  - Common weather opens no window: a law of the country answers it once for all. A window only for a siege, a fleet, the capital, or weather that somebody sent.
  - Seven aspects have weather as their miracle (`data/miracles.yaml`): Water, Wind, Thunderstorms, Lightning, Doors, Despair and Translation losses. First one, "Somebody Else's Rain" of Water: the harvest of one place goes to another. The other sent weathers of the old list may come as wild ones **[P]**.
  - Tried in the game on 29.12.2026 (`experiments/rewards/README.md`): fronts, cyclones and tornadoes go where the script sends them, people can move with them, and a small storm can follow an army. A winter can only be prolonged where there is one: no snow for warm lands.
  - Result: weather goes from the one place to the other, each place on the way feels it once, both ends get what the text says, and the AI sends it too.
  - Verify: `python tools/validate.py weather`
- [x] **6.6 🎮 Demands**
  - Result: one every 4–8 years, with 4 possible answers.
  - **What each demand asks and what follows** (29.12.2026, **[P]**): 17 kinds of tasks for the 114 texts, with half of each for a bargain, in `data/behaviour.yaml`; the four answers in SPEC 5.4.
  - Verify: `python tools/validate.py demands`
- [x] **6.6a 🎮 Gods act by themselves**
  - For the first version (author, 26.12.2026): the gods punish, help and remember unasked, and answer a fulfilled, bargained, refused or pretended demand in a voice of their own. Ideas: "How the gods behave" in `TODO.md`.
  - **With the same miracles** (author, 29.12.2026), SPEC 5.6: bad ones against countries the god does not like, such as the undead, good ones for those it likes. No favour is paid, the god pays its power. **[P]** Minor and medium ones only, about seven a year in the whole world, and the same country not again within ten years.
  - Result: in a test run gods act without a request, for a reason that the player can read; every answer has a text for every kind of god.
  - Whom, how often and what, and what the gods like and remember: `data/behaviour.yaml` (29.12.2026, **[P]**), SPEC 5.2 and 5.6. The commandments of the spheres are these likes and dislikes.
  - Verify: `python tools/validate.py deeds`
- [ ] **6.6b Descriptions of the gods**
  - For the first version (author, 26.12.2026): written by a language model for each world, after the author's samples. Rules: `TODO.md`.
  - Result: every god of the world has a description in both languages; the author reads them and approves.
  - Verify: `python tools/validate.py gods --seed 1`
- [x] **6.6c 🎮 Events of the spheres**
  - Agreed with the author on 27.12.2026. The faiths of a world are new each time, so the events belong to the 14 spheres and not to a faith, as the game does with its religious aspects. A country gets those of the gods of its pantheon; its patron's come more often **[P]**.
  - 5 or 6 events for each sphere, 70 to 85 in all, usually with two answers. A pantheon of 4 or 5 spheres then has 20 to 30 of its own.
  - The measure is the game itself (1.4.10, counted in its files): 767 of 8155 events are religious. A large religion has about 35 to 55 of its own, the Catholics 89 with the Western Schism; 250 of the 254 folk religions have none that names them. Demands, miracles, deeds of the gods and the schism bring our faiths to the level of a large one.
  - An event is not a demand (6.6) and not a deed of a god (6.6a): it is daily life among the believers. It follows from the commandment of the sphere and moves favour, estates or societal values **[P]**.
  - **The table** (29.12.2026, **[P]**): `data/events.yaml`, 75 events with options and exact effects, no texts yet; SPEC 5.10. Asked for by the author: less boring than those of the game, and with more impact. Of the 608 religious events of the game 161 have a single option, and most others weigh 10 points of one thing against 10 of another.
    - **Marks of the gods** (30.12.2026, **[P]**): 14 character traits of our own, one for each sphere, in `data/marks.yaml`; SPEC 5.11. One event of each sphere gives its mark in place of an effect that was there. Tried in the game: all load, and a trait works only in the role of its category. Still to come: icons, texts, the scripts.
    - Tried in the game: the commands that no trial had used (`experiments/miracles/README.md`). Open: who reigns while a regent stands beside a living ruler.
  - **Second pass on all religious rewards** (asked for by the author; the 20 changes are proposed by Claude, kept as a set by the author on 30.12.2026, not reviewed one by one; every entry stays open to change **[P]**): 114 of the 115 permanent ones were plain numbers. Now 6 customs, 4 types of holy site, 4 miracles, 3 options of events, 2 marks and 1 mighty miracle give a thing of their own instead: laws, a privilege, a reform, cabinet tasks, abilities, a unit, buildings, town rights, a league. Each replaces something weaker, nothing was added. The kinds are in `data/kinds_of_rewards.yaml`; what a computer does not take by itself, the script hands out (tried, `experiments/unlocks/README.md`).
  - Result: each sphere has its events in both languages; in a test run each of them can happen, and a country sees none of a sphere that its pantheon lacks.
  - Verify: `python tools/validate.py events --spheres`
- [x] **6.7 🎮 AI**
  - Result: follows SPEC 5.5; at most one request a year.
  - Verify: `python tools/validate.py ai`
- [x] **6.7a 🎮 Schism: omens and rupture**
  - Moved from the release by the author on 27.12.2026, also 6.7b and 6.7c: a schism is made of demands, power and favour, which are ready by now.
  - Result: the crisis starts by the rules of SPEC 8; reconciliation cancels it.
  - Verify: `python tools/validate.py crisis --phases 1-2`
- [x] **6.7b 🎮 Schism: war of faiths and outcome**
  - Result: all outcomes are reachable; the power of the old gods is divided by the number of believers.
  - Verify: `python tools/validate.py crisis --phases 3-4`
- [x] **6.7c 🎮 Events between gods**
  - Besides the quarrels over the wars of their followers (5.7a). The set of events is not chosen yet: `TODO.md`. A god who leaves its pantheon is not part of it; the author wants to discuss that later.
  - Result: in a test run the relations of the gods change through events that the player can read, in both languages.
  - Verify: `python tools/validate.py pantheons`
- [x] **6.8 🎮 Full necromancers**
  - Undead characters have no children, and the necromancer republics elect a ruler for five years instead of for life, or the oldest would rule for centuries (author, 28.12.2026: at once, not in stage 6.8). Age counts for nothing, and whoever ruled in the last ten years goes to the end of the list **[P]**. Built, not yet checked in the game: whether an election really comes every five years, and whether the small courts have enough candidates (7, 10 and 20 characters at the end of the first history).
  - Result: conversion works; nine movements with their bonuses, the limit of 300 points, the shield, elections and movements of characters work as in SPEC 7.3 and are shown in a window of their own.
  - Verify: `python tools/validate.py necromancers`
- [x] **6.9 🎮 Full vampires**
  - Now an estate and not a race, so the blood tax is not built twice; the place of this change in M6 is **[P]**.
  - **An estate instead of a race** (author, 27.12.2026). The nobles of a monarchy, the burghers of a republic and the clergy of a theocracy get another name and privileges of their own; the Blood Covenant may stay as their faith. Also to think about: a people's republic of vampires, where the commoners are the estate.
    - By the files: the name of an estate follows conditions of the country (`customizable_localization/estates.txt`, for example patricians), and a privilege can ask for a government and a faith.
    - To change with it **[P]**: the race leaves `data/races.yaml`, and a country of the Blood Covenant may be of any race; the blood tax is no longer paid by other races but by everyone outside the estate; the exceptions for vampires in assimilation and in the start of the world (SPEC 6.3, 9.1) go; so does the +40 years, which becomes a trait like that of the elves (`TODO.md`).
    - In the first history the last country of vampires fell in 908, so there is none in 1337 (`KNOWN_ISSUES.md`).
    - **Left for the next full history [P]:** taking the race out of `data/races.yaml` and its exceptions out of assimilation and the start of the world. World 1 was made with the race, so this has to go together with a new run (before 8.5). The people's republic is not built.
  - Result: blood tax and outcast penalties work.
  - Verify: `python tools/validate.py vampires`
- [x] **6.9a 🎮 Customs**
  - For the first version (author, 26.12.2026). They stand between culture and religion; for now they use the religious aspects of the game, to be reconsidered later.
  - So that countries of one race and one faith differ. Chosen by the author: archetypes built from the societal values of the game and the aspects of the gods.
  - A list per faith, from which a country picks up to 3 **[P]**; one custom may belong to several faiths, carries country modifiers, and likes or dislikes other customs. The game has a window and AI for the choice.
  - About 86 customs **[P]**: 5 for each of the 14 spheres, 2 for each of the 6 lifestyles, 4 for the vampires. The poorest faith of world 1 (two spheres) then has 12 to choose from.
  - Values open from the start: 11 pairs. Outward against inward opens in the third age, mercantilism against free trade in the fourth, absolutism against liberalism in the fifth.
  - To check in the game: that it works with our faiths, that the AI picks different customs, the effect on opinions, and the price: part of it is paid in `religious_influence`, our favour. A custom belongs to the country, not to its people, so it does not survive a conquest. Customs of single towns would be location modifiers.
  - One custom from a sphere at most, and one from the lifestyle; the second and the third open in later ages **[P]**. In 1337 the export hands them out by the past of the country, as it does with technology **[P]**.
  - First four customs on two faiths, to try the modifiers, the ban of one custom by another, the opinions and the choice of the AI; then all of them, since they are a table of data **[P]**.
  - Our faiths have no such aspects now, and the actions of the game for them are switched off (`KNOWN_ISSUES.md`): they have to come back.
  - **The numbers** (29.12.2026, **[P]**): `data/customs.yaml`, SPEC 5.9. Eleven of the drafts gave satisfaction of the peasants and nine stability as their main bonus; now the 86 have 66 different main bonuses, none twice in a sphere and none more than four times in all.
    - The price is stability, not favour, which answers the question above. The game knows such prices already: `add_religious_aspect_inti`.
    - Replaced: The Old Answer by Two Laws for Everything. Renamed: Second Apprenticeship, too near to the apprentices of the humans, to Halfway Through; Every Seventh, which is also a mighty miracle, to Every Seventh Goes Free.
    - Three customs made the people grow faster, which stays forbidden; they got other bonuses.
  - **Eleven customs that were not worth their slot** (asked for by the author, 01.01.2027; written 02.01.2027, `experiments/customs/weak_customs.md`): tradition and spying as gains and prices are gone. New: one more governor for 20% of the crown's power, a remembered ruler, research from travellers, a reason for war after a lost one, caught spy networks that change sides. **Nothing of it was tested**, by wish of the author: neither the tests of the tools nor the game.
  - The local governor stays as in the game: only in a city, no new building, and Door Kin gives one more **[D]** (author, 02.01.2027).
  - Result: countries of one faith pick different customs, and the AI picks them too.
  - Verify: `python tools/validate.py customs`
- [ ] **6.9b 🎮 Tastes: races, faiths and customs want different goods** (idea and go-ahead of the author, 27.12.2026 and 2.1.2027; the numbers are **[P]**)
  - Written 02.01.2027: 20 races, 40 aspects, 8 customs and 3 new ones (The King's Fish, The Soup Census, The Third Boot, so 89 customs now). Rules in SPEC 5.12, numbers in `data/tastes.yaml` and `data/customs.yaml`, tool `tools/tastes.py`.
  - A taste is no price of a custom **[D]** (author, 02.01.2027): six customs that had lost theirs have it back and keep the taste. The three new ones have no price.
  - For play only. The history of world 1 was made without tastes; whether the next one gets them is open **[P]**.
  - Still to do in the game: 1. whether race and faith multiply, in a trial of 13 months: `python tools/segment.py tastes --mods fu_play fu_trial_tastes --months 13`. 2. 100 years without a player, with tastes and without. If the prices show nothing, leave it there and do not raise the numbers **[P]**.
  - Result: the demand for a good depends on who lives there and what they believe, and no good runs short all over the world.
  - Verify: `python tools/validate.py tastes`
- [ ] **6.9c 🎮 Later customs: they open with advances** (idea and go-ahead of the author, 02.01.2027; the 24 customs and their numbers are **[P]**)
  - Written 02.01.2027: 24 customs, five slots in place of three, the exchange for 20 stability, what a country has lived through, and the computer's part. Rules in SPEC 5.9, numbers in `data/later_customs.yaml`, tool `tools/custombook.py`, scripts `fu_later_customs.txt`.
  - An advance of our own for each of the 24, so that the tree shows the new customs, and no message **[D]** (author, 02.01.2027). It stands behind one of the game that every country can reach. The Seal in Two Halves comes after the advance for a larger government and not after the chancery records, for the game lets nothing come after those.
  - Changed against the draft: Answer the Thunder opens a gun and no levy, for the game raises only one levy from a group of people, and the gun would have replaced the infantry. Under the Glue and Ask Again on the Way Home got another gain, because theirs was the religious modifier of their own sphere. For Comparison lowers the control of the province, since there is no modifier for the tax of a place.
  - To see in the game: whether the 24 advances stand in the tree and glow like those of a country; what they cost; whether one appears later when the faith or the race of the people changes; whether the computer researches them; whether a custom that is held stays when the condition is gone; the price of 20; five slots in the window; how many countries exchange a custom by 1600 (15 to 40% would be good, under 5% the computer does not find it); whether one of the six open customs is everywhere (more than 20%).
  - Not built: waiting for the current research before a slot is filled, and old customs that change where they stand (`IDEAS.md`, 6).
  - Result: a country of 1650 has other habits than in 1337, and one can tell why.
  - Verify: `python tools/validate.py customs`
- [ ] **6.10 🎮 100-year observation**
  - Result: the AI asks for miracles, some requests are refused, and no pool stays empty or full, also after a schism.
  - Verify: `python tools/validate.py balance --years 100`
  - Run of 1.1.2027 with 3 power for a million believers and one provoked schism: no pool empty for more than 2 years or full, 2,987 requests granted and 1,619 refused, some in every decade, one schism through all phases. The command still failed on two script errors of one delayed event in a dead country; fixed and tried in the trial of the events, but not in another 100 years. The run after 6.12 ticks this item.

- [x] **6.11 🎮 Favour for each god** (author, 1.1.2027; the place in the plan is **[P]**)
  - A country has a favour with every god of its pantheon, not one number with its patron. It is also what the god feels for the country: one number, from −100 to 100 (SPEC 5.2, 5.3a). Religious influence is a resource of its own again.
  - Result: prices, demands, deeds, the mighty miracle and the computer read the favour of the god in question; the player sees all gods of the pantheon in one window, the religion window of the game.
  - Verify: `python tools/validate.py favour`
- [x] **6.12 🎮 Whims, and no requests in vain** (author, 1.1.2027; the place in the plan is **[P]**)
  - A great miracle costs 100 favour instead of 80 (author, 1.1.2027).
  - SPEC 5.3a, numbers in `data/temper.yaml`, script by `tools/temperbook.py`.
  - Nobody can ask for what the god has no power for, so the refusals that 6.10 counts come from whims and feelings instead. The balance is run again after this item, once for 6.11 and 6.12.
  - Result: in a trial the gods agree as often as the chance says, for each kind of target; all four ways of failing happen, and mishaps as often as their chance says; nobody asks in vain; the computer does not ask a god to harm its friends.
  - Verify: `python tools/validate.py whims`

## M7. Features

Added by the author on 28.12.2026: a pass over what is not religion, such as art and races with more character. The order and the set of stages are **[P]**.

**Before the last long run.** What works in the history too (7.3, 7.4, 7.6, 7.7 and the vampires of 6.9) shows in 1337 only after a new run of about 10 hours. So it is finished before the world is chosen (8.5).

- [ ] **7.1 🎮 Art that remembers: the history**
  - From the author, 26.12.2026. Paintings, statues and chronicles show what happened in the history: "our army at A beats the army of B in the year C". Such facts are mixed with the general texts of the game.
  - Not only battles (author, 26.12.2026): the founding of a country or a town, a cataclysm, a peace treaty and so on.
  - Before 1337: the game places works of art at the start from `main_menu/setup/1337/11_art.txt` (type, place, origin, quality, date, key), so the export can give each one a name and a description of its own **[P]**. In play a work made by script (`create_art`) takes a key too; whether its text can name a country or a place is to be checked **[?]**.
  - The history of world 1 has what it needs: 62,000 battles, 913 sieges, the ends of wars and of countries.
  - It has real works too (counted in the save of 1337 on 28.12.2026): the game made 25,763, and 17,264 still stand, 5,085 of them in another place than where they were made. Since 28.12.2026 the export carries them all into play (place, origin, quality, date), and the game makes up their names; about 220 new ones come in ten years of play. 5,472 stand on land without a country: 5,243 among societies of pops and 229 where there is not even a society.
  - They pile up because our disasters do not touch them: of the works that stood in a subcontinent at a great dying, fewer than 1 in 1,000 were lost in the year after it, as in any other year. From the next run on a great dying destroys 70% of them (author, 28.12.2026; `doom_art` in `data/simulation.yaml`): by a count on world 1 about 6,300 would be left, 1,000 of them outside countries. Built, not yet checked in the game.
  - The log has the names of commanders in English only. The Russian name comes from the lists of names; one that is not there is transliterated by the script (author, 26.12.2026).
  - How many **[P]**: about 300 in the world, 100 of them about real events; vanilla has 160 in 1337. A general text never shows a battle, a siege, a treaty or a coronation, so whatever battle hangs on a wall did happen. The facts are true; only the artist may lie.
  - Result: works in 1337 name real events of the history, in both languages, and no template repeats too often.
  - Verify: `python tools/validate.py art --seed 1`
- [ ] **7.2 🎮 Art that remembers: the game**
  - Works about what happens after 1337, and decisions about them, such as to keep or to give back a map of lost land **[P]**. By the files a script can make, move and destroy a work.
  - Result: a great event of play leaves a work, and a conqueror can carry it away.
  - Verify: `python tools/validate.py art --play`
- [ ] **7.3 🎮 One thing that no other race does**
  - For each race (author, 27.12.2026), also those that rule no country in 1337, because later runs may have other shares (author, 29.12.2026). Every race gets something interesting. Example: dwarves believe that all treasures under the ground are theirs, so they have a free casus belli, but only for locations with gold, gems and the like. According to the files a casus belli can ask for such a province and a war goal can limit what may be taken (`allowed_locations`) **[?]**. It needs a brake: the game keeps its own casus belli for slave raids from the computer, because it led to many useless wars.
  - **Dwarves** stay as simple as in the example (author, 27.12.2026): no list of claims. The way in is a click on a foreign location with gold, which opens an event: tribute or a casus belli (author, 29.12.2026; the tribute replaces "no share to pay").
    - By the files it can be done: the menu of a location (`context_menu.gui`) already holds a scripted action that only Orthodox countries see (`periphora`) and gets the clicked location as its target. The window of a location can hold such a button too. Not tried in the game. The AI does not click, so it needs a pace and conditions of its own **[P]**.
  - The features of the 50 races: proposed by Claude, kept as a set by the author on 30.12.2026, not reviewed one by one; every entry stays open to change **[P]**. What the author decided before, such as the dwarves above, stays decided. They are built in groups that share their script: people who move, offers to a neighbour, places that remember, sieges, weather.
    - The table: `data/race_features.yaml` has exact effects, a limit and the behaviour of the computer for all 50, checked by `tools/rewards.py`; SPEC 6.4. The sizes of the numbers are first guesses **[P]**. The way into the action is still open for all of them, see the dwarves.
  - Common races first, because every game shows them **[P]**. Proposed, not chosen by the author: orcs feed the orphans of the enemy, so his people move to them after a war; halflings write their neighbours into a will; kobolds keep the hoard of a dragon that nobody has seen; lizardfolk leave a province behind like a tail and the war ends.
  - **Elves and undead:** elves live 40 years longer and undead 1,000 (author, 28.12.2026). It is the `character_modifier` of their culture group (`character` in `data/races.yaml`) and goes by the character's own culture. It replaces the +40 of the country, which went to every character of an elven or undead country and to nobody of the race elsewhere. First built as a trait given by events, replaced on the same day (author): the culture gives the years to everybody, and a trait is left for the exceptions (author): one with minus 40 or minus 1,000 takes them away, for example when a god is angry, and one with plus 20 would do for the child of an elf and a human **[P]**. Such a trait is given once, by the event itself, and needs no yearly look. Built, not yet checked in the game: vanilla has no culture that uses this block.
    - The game kills everybody at 100 (`MAX_CHARACTER_AGE`), whatever their life expectancy, so that limit is now 1,200.
  - Result: each race has its feature, the AI uses it, and it does not fill the world with wars.
  - Verify: `python tools/validate.py races --features`
- [ ] **7.4 🎮 Shapeshifters**
  - They take on a second race and get its bonuses (author, 27.12.2026). No effect of the game adds a culture group to a culture or takes it away: the groups are written before the start. So an event gives the country a modifier with the bonuses of the other race and can take it back **[P]**. A culture may belong to several groups from the start, but a slot for every pair of races would be far too many. They are not in the world yet: changelings and mimics are on the bench.
  - Result: a country of shapeshifters gets the bonuses of the race it has chosen and loses those of the last one.
  - Verify: `python tools/validate.py races --shapes`
- [ ] **7.5 🎮 Bonuses from the history of a country**
  - Content for a country from its own history (author, 26.12.2026). Example: famines struck a country in the history, so it learned to farm better and has an advance of its own with +10% food. The same for wars, crafts, trade and so on. The game has advances for single countries (`country_*.txt`), so the export can write them **[P]**.
  - The bonuses by people, language and customs, collected with the miracles (author, 26.12.2026), belong here too.
  - **The good of a people is drawn** (author, 29.12.2026) and is no longer always the one it makes most of; how sharply the draw follows the amounts is set by a temperature. It may keep its +10% and get a gift besides, if the balance allows it.
    - Counted for the 669 peoples of world 1 with `experiments/rewards/goods_draw.py`: 59% now have one of six everyday goods. With temperature 1 it is 44%, with temperature 0.5 and more weight for rare goods 32% **[P]**.
  - **The tables** (proposed by Claude, kept as a set by the author on 30.12.2026, not reviewed one by one; every entry stays open to change **[P]**; the +10% food after famines is the author's own example): 20 gifts for the past of a country and 3 for that of a place in `data/past_gifts.yaml`, 23 gifts for peoples in `data/people_gifts.yaml`. Counted on world 1 by `tools/rewards.py`: 295 of 1,732 countries fit nothing and get the Empty Drawer, 450 places have a gift, 223 of 669 peoples get one.
  - **Advances for the ages 2 to 6** (asked for by the author; the 210 entries are proposed by Claude, kept as a set by the author on 30.12.2026, not reviewed one by one; every entry stays open to change **[P]**): 210 from race, people, history, religion and customs in `data/advances.yaml`, checked by `tools/advances.py`; SPEC 6.5. An advance makes grow what a country has already, 137 of the 210 only change the numbers of a chosen feature. In world 1 a country meets 11 in the middle case, besides those opened by deeds.
  - Result: countries with a different past start with different bonuses, and the player can read why.
  - Verify: `python tools/validate.py past --seed 1`
- [ ] **7.6 🎮 More unique places**
  - With counters, buildings, goods and decisions of their own, from the list of ideas. The first eleven plain ones are stage 5.3b.
  - Result: each new place stands once in a world and does what its text says.
  - Verify: `python tools/validate.py places`
- [ ] **7.7 🎮 Finds after a great dying**
  - Set aside by the author on 27.12.2026, details in `TODO.md`; its place here is **[P]**.
  - Result: emptied land has a few finds with a cause, and settlers come back to it.
  - Verify: `python tools/validate.py finds`

**Could join this pass** (all in `TODO.md`, none chosen; magical weather went to 6.5e): catastrophes with a story, more goods, tastes of races and faiths.

- [ ] **7.8 🎮 Magical artifacts** (plan asked for by the author, 02.01.2027; the place in the plan and the contents are **[P]**)
  - The plan with its steps A1 to A8: `ARTIFACTS.md`. Four things first: a goose that is the perfect gift, a chest whose debt falls on the next owner, a statue that walks home, a tick that carries ore from one mountain to another. After the first two a run of 200 years says whether the computer plays along; if not, it ends there.
  - `SPEC.md` still has artifacts after v1. It is changed when the author agrees to have these four earlier.
  - Result: few things, each of them a matter between two countries, and they change hands without a player too.
  - Verify: `python tools/validate.py artifacts`

## M8. Release

Was M7 until 28.12.2026.

- [ ] **8.1 Texts**
  - Result: no missing Russian or English keys.
  - Verify: `python tools/validate.py loc`
- [ ] **8.2 🎮 Performance**
  - Result: at most 25% slower than vanilla.
  - Verify: `python tools/validate.py perf`
- [ ] **8.3 🎮 Full game**
  - Result: runs from 1337 to the end date without a crash.
  - Verify: `python tools/validate.py run --until 1836`
- [ ] **8.4 🎮 Tuning, 100 years** (at the end of the development: author, 26.12.2026)
  - Result: people and land are on the way to the limits of SPEC 9.5; disasters are frequent and do not wipe out the world; land changes hands about 10 times as often as in the trial, and races and faiths are more mixed. Technology is on the way to 62 advances in 1337; if not, only `RESEARCH_COST` changes. Change one number at a time.
  - So far: measured on the long run instead of a century. Land changes hands 2 to 3 times as often as in the trial, not 10. Still to tune: the number of countries, the swings of people and empty land, the cost of research. Numbers in KNOWN_ISSUES.
  - Verify: `python tools/validate.py accept --trend --name mixing`
- [ ] **8.5 🎮 Choose the world**
  - The first version has one world (author, 26.12.2026); others may follow later, each as a mod of its own.
  - Result: the world passes acceptance, and the author approves it.
  - Verify: `python tools/validate.py accept --all`
- [ ] **8.6 Release**
  - Result: the package is complete; it is published only after the author approves.
  - Verify: `python tools/validate.py release`

---

## To do: ideas not yet in a stage

Collected on 25.12.2026 from the author's draft of the setting. Nothing here is scheduled. An idea moves into a stage when the author chooses it.

**Being worked out**

- [ ] A god who leaves its pantheon: see `TODO.md`. The other events between gods are stage 6.7c.
- [ ] **Raw goods with a home** (author, 27.12.2026). Some goods are special to a certain geography, so that trade has a point. Measured the same day with `raw_goods.assign`, seed 1: twenty goods such as tea, pepper and ivory are missing in the regions that hold 80% of the land in vanilla, in our world 53%, because terrain repeats on every continent. Idea **[P]**: for every seed a special good gets one to three homes on land that suits it, with most of its locations; common goods stay everywhere. Built the same day (`special` in `data/raw_goods.yaml`): 76 to 78% in seeds 1 and 2. To check in a run: how the computer trades on such a map.

**Later**

- [ ] Rules of intuitive magic: which rumours come true, and how priests dilute them.
- [ ] Demigods, secret cults, international orders, small antitheist heresies.
- [ ] Great crises: man-made plague, necromantic revolution, public apotheosis.
- [ ] The races on the bench of 5.5a.
