# Fantasia Universalis: work plan

Based on [SPEC.md](SPEC.md) version 0.5. Approved 25.12.2026.

**How to use it**

- Tick a stage only after its command has passed.
- 🎮 means the stage needs the game. Claude launches it automatically; the author steps in only if desktop control fails or Steam asks for a sign-in. The command then checks the log or save.
- Before a stage, read [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md) and [KNOWN_ISSUES.md](KNOWN_ISSUES.md). After it, add what was learned.
- Commands run from the project root. The scripts do not exist yet: each is built in the stage that first uses it.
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

World acceptance needs necromancers, gods and schisms, so their basic versions are built here (3.7–3.9) and completed in M6 and M7.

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
- **3.11 Full run to 1337**: replaced by a run of 1000 years with more mixing (5.9). M3 was closed by the author on 25.12.2026.

## M4. Export

Can be built and tested on the save of the 100-year trial. The final world comes from 5.9, with other dates (337 to 1337), more people and more countries, so the export takes the years from the save and from the settings, not from constants.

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

Decided by the author on 25.12.2026: the history lasts 1000 years, and countries and peoples mix in it as much as in about 10,000. Research keeps its normal speed. Raw goods come from the seeded generator, and they come first, because food decides how people grow.

**One number for the mixing.** `mixing: 10` in `data/simulation.yaml` drives the rules below, so that chances, terms and growth cannot drift apart. The numbers are first guesses from the 100-year trial (12.1 to 25.6 million people, 695 to 2774 locations) and have to be measured.

| What | Now | With mixing | How |
|---|---|---|---|
| Settling, new countries, collapses, civil wars, disasters | Once a year | 10 times a year | Run these rules in 10 of the 12 months (`monthly_country_pulse`, `weather_monthly_pulse`). The chances stay as they are; multiplied by 10, some would pass 100% |
| Empty land after a disaster or a great cataclysm | 50 and 100–300 years | 5 and 10–30 years | Divide by the number. Otherwise the whole world would lie empty |
| Growth of people | +0.3% a year | About +2.5% | It has to pay for 10 times more disasters (about 3% a year) and still lead from 12 to about 260 million in 1000 years |
| Crowding | 0.5% at 18 people per location | Stronger, in step with growth | Otherwise people overshoot between disasters |
| Movement of peoples | Settlers only | To be tried | `global_migration_speed_modifier`; refugees who flee from disasters and collapses to other countries (`split_pop`) |
| Weak control | Our collapses look only at the number of locations | Land under weak control breaks away **[P]** | Two or more locations of one area with `local_control` below 25%, without the capital, become a country (`fu_found_country`, `fu_give_to_heir`). The chance has to be measured. The rebels of the game cannot do this, see below |

**Why not the rebels of the game (checked on 25.12.2026).** Nationalist rebels always belong to another race than the country, religious ones to another faith. But 89% of the people have the race and the faith of their country, and in 485 of 607 countries other races are under 5%. Weak control only speeds up rebels that exist. A new category of rebels is impossible, the list is fixed in the game. Nationalists of the country's own race can be made by script, but they are weak: of 15 such revolts 14 were over within a year. When the same kind of land became a country directly, 23 of 37 new countries were alive after 10 years and 18 after 20.

**Not changed:** research and institutions, quarrels of the gods, schisms and heresies (their reserve of faiths would run out), necromancers, wars, and the lives of people. Assimilation stays blocked, or races would merge.

**Calendar.** Years 337 to 1337, so that no date has to be converted. A start in a year other than 1 has not been tried with our world; if it fails, run years 1 to 1001 and shift the dates by 336 at export. At the pace of the trial 1000 years take about 2.3 hours, probably more with 10 times as many events.

- [x] **5.1 Raw goods generator**
  - Result: `data/raw_goods.yaml`, `tools/raw_goods.py` and their tests are in `main`; no warm goods in cold land except the anomalies.
  - Verify: `python -m pytest tests/test_raw_goods.py -q`
- [x] **5.2 🎮 Raw goods in the build**
  - Result: goods are chosen before the starting countries are placed; a save has the generated good in every location; no region loses half of its people in 25 years.
  - Verify: `python tools/validate.py goods --seed 1`
- [ ] **5.3 🎮 Anomalies and mammoths**
  - Result: 1–2 cold locations per world grow magical rice, with a modifier that explains it and raises its output, and a country starts nearby; mammoths are a good of the cold, and a building makes ivory from them. Goods from the brainstorm that the author chooses are added the same way.
  - Verify: `python tools/validate.py goods --seed 1 --special`
- [ ] **5.4 Mixing**
  - Result: `mixing` drives the table above; with `mixing: 1` the build is the same as before; the bookmark, `accept`, `tech` and `--trend` take the first and the last year from one place.
  - Verify: `python -m pytest tests/test_simscript.py tests/test_history.py -q`
- [ ] **5.5 🎮 Traits of the races**
  - Result: the traits that the author chooses after the brainstorm are in `data/races.yaml`, for a country, a location and a character; bonuses on a kind of land come from script, by the main race of a location. A run shows whether `location_modifier` and `character_modifier` of a culture work. No race fills the world in 100 years.
  - Verify: `python tools/validate.py data races`
- [ ] **5.6 🎮 New catastrophes and uneven times**
  - Result: the plain `cataclysm` and `doom` get causes and characters from the brainstorm, as chosen by the author; each kind has its own line in the log. Short and strong bonuses strike random countries, regions, kinds of land or goods, so that regions specialise; they exist only in the history, not in play. Spread between regions (people, towns, buildings, development) is measured with and without them.
  - Verify: `python tools/validate.py events DISASTER`
- [ ] **5.7 🎮 Weather**
  - Result: weather brings good harvests, floods and magical storms, in the history and in play. The game has `start_weather_system` (fronts, cyclones, tornadoes along a route) and calls `on_storm_reached_location` for every location that is reached; vanilla leaves that hook empty. Our effects go there, with `add_extended_winter` for long winters. First check what the game's own monsoons cost in time per year.
  - Verify: `python tools/validate.py events WEATHER`
- [ ] **5.8 🎮 Tuning, 100 years**
  - Result: people and land are on the way to the limits of SPEC 9.5; disasters are frequent and do not wipe out the world; land changes hands about 10 times as often as in the trial, and races and faiths are more mixed. Technology is on the way to 62 advances in 1000 years; if not, only `RESEARCH_COST` changes. Change one number at a time.
  - Verify: `python tools/validate.py accept --trend --name mixing`
- [ ] **5.9 🎮 The history, 1000 years**
  - Result: the world passes acceptance, with towns, at least 10 living races, 2 necromancer republics and at least one schism; the run time is measured. The world is exported again with the commands of M4. SPEC 9.2, KNOWN_ISSUES and DEVELOPMENT_NOTES describe this run.
  - Verify: `python tools/validate.py accept --seed 1`

## M6. Gods in play

- [ ] **6.1 🎮 Full power pool**
  - Result: yearly income matches the formula in SPEC 5.1.
  - Verify: `python tools/validate.py pools`
- [ ] **6.2 🎮 Favour and patron**
  - Result: favour rises and falls; changing patron halves it.
  - Verify: `python tools/validate.py favour`
- [ ] **6.3 🎮 Miracle requests**
  - Result: highest favour goes first; refusals return 75%.
  - Verify: `python tools/validate.py requests`
- [ ] **6.4 🎮 Miracles for 14 spheres**
  - Result: minor, medium and great versions all work.
  - Verify: `python tools/validate.py miracles --spheres`
- [ ] **6.5 🎮 25 special aspects**
  - Result: each has its own working miracle.
  - Verify: `python tools/validate.py miracles --special`
- [ ] **6.6 🎮 Demands**
  - Result: one every 4–8 years, with 4 possible answers.
  - Verify: `python tools/validate.py demands`
- [ ] **6.7 🎮 AI**
  - Result: follows SPEC 5.5; at most one request a year.
  - Verify: `python tools/validate.py ai`
- [ ] **6.8 🎮 Full necromancers**
  - Result: conversion, purity, shield and both movements work.
  - Verify: `python tools/validate.py necromancers`
- [ ] **6.9 🎮 Full vampires**
  - Result: blood tax and outcast penalties work.
  - Verify: `python tools/validate.py vampires`
- [ ] **6.10 🎮 100-year observation**
  - Result: the AI asks for miracles, some requests are refused, and no pool stays empty or full.
  - Verify: `python tools/validate.py balance --years 100`

## M7. Schism and release

- [ ] **7.1 🎮 Omens and rupture**
  - Result: the crisis starts by the rules; reconciliation cancels it.
  - Verify: `python tools/validate.py crisis --phases 1-2`
- [ ] **7.2 🎮 War of faiths and outcome**
  - Result: all outcomes are reachable.
  - Verify: `python tools/validate.py crisis --phases 3-4`
- [ ] **7.3 Texts**
  - Result: no missing Russian or English keys.
  - Verify: `python tools/validate.py loc`
- [ ] **7.4 🎮 Performance**
  - Result: at most 25% slower than vanilla.
  - Verify: `python tools/validate.py perf`
- [ ] **7.5 🎮 Full game**
  - Result: runs from 1337 to the end date without a crash.
  - Verify: `python tools/validate.py run --until 1836`
- [ ] **7.6 🎮 Choose worlds**
  - Result: 1–3 worlds pass acceptance; the author makes the final choice.
  - Verify: `python tools/validate.py accept --all`
- [ ] **7.7 Release**
  - Result: the package is complete; it is published only after the author approves.
  - Verify: `python tools/validate.py release`
