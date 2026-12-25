# Development notes

How things work in practice: what is easy to forget and costs time to find again. Read this before starting a stage.
Answers to the M0 questions are in [tests/M0.md](tests/M0.md), open problems in [KNOWN_ISSUES.md](KNOWN_ISSUES.md), design in [SPEC.md](SPEC.md).

Everything here was seen in game version 1.4.10 (build 27086590), unless a line says otherwise.

## Running the game

```
python tools/build.py fu_probe
python tools/segment.py NAME --mods fu_probe --months 301 --saves "2|26" --option=-seed --option=4242
```

- `segment.py` starts the game through Steam, copies the log, guards memory, waits for the game to close and puts everything in `.run/results/NAME`. It **clears that folder first**, so use a new name for a result worth keeping.
- `.run` is outside git. `tools/probe.py` reads its results from there, so on a fresh copy of the project the runs have to be made again.
- Only one copy of the game can run at a time. The time limit is 6 hours by default; raise it with `--limit`.
- The first run of the real world: 10 years in 113 seconds, loading included, with 3,300 messages in `game.log`, nearly all from loading. `python tools/validate.py run --until 11` checks the run named `ten_years`; another one with `--name`.
- Loading takes 45–170 seconds. To compare speed, leave out year 1: it contains one-off work.
- `-handsoff_save_at_dates` accepts years, and full dates only with leading zeros: `1337.04.02` works, `1.2.1` gave no save. Several are separated by `|`; with a comma the run ends normally but writes no save at all. A save by year needs at least 13 months. A run without a save does not prove that time moved.
- `-userdir` points to `.run/userdir`, so the author's settings, playsets and saves are not touched. The game rewrites `playsets.json` there and adds the DLC itself.
- With `-nographics` the game creates no interface, so nothing in `.gui` files runs.
- The game's own timer, `logs/gametimer_*.tsv`, gives seconds per day; month and year rows are totals. It is not written when a run continues from a save.
- After a crash the window of `CrashReporter.exe` stays open and keeps the logs locked. `segment.py` closes it, but only when its crash folder is in our `.run/userdir`, and reports the state `crashed`.
- A crash while loading leaves the reason near the end of `game.log` and `debug.log`; `crashes/*/exception.txt` has no function names. Compare the build with the last good one.
- Do not build `fu_sim` while the game is loading it. `validate.py build`, `validate.py setup` and `removal.py` build it too. If `removal.py` is killed, the build may be left with only some categories removed: build it again.
- Logs are written in blocks, so the last lines appear with a delay.
- Useful options not used yet: `-profile_ticktasks` (which tasks take the time), `-validate_gs`.

## Memory

- 600 countries without graphics: 4–5.4 GB. With graphics: 12–13.4 GB. The computer has 16 GB.
- `segment.py` stops its own game when less than 5 GB can still be promised to programs, counting the growth of the page file.

## Files and setup

- Script files need UTF-8 with BOM. Files in `main_menu/setup/<bookmark folder>` must not have it. `tools/build.py` handles both.
- A file with the same path and name as a vanilla file replaces it completely.
- `replace_paths` goes into `game_custom_data` in the metadata, without the `in_game/` prefix. A wrong path gives no error, so always check a save with `python tools/probe.py strip`.
- Each country needs `discovered_areas` and all societal values, otherwise the game reports errors.
- **Empty land is not empty.** Each unowned location holds one or a few people, about 20,000 groups in total. Their race and faith come from `in_game/map_data/location_templates.txt`. That file has to be rewritten for our races and faiths, as the `strip` layer does. Otherwise vanilla cultures remain in the world and can even become the race of a country.
- Tags that begin with `AAA` belong to countries that the game creates during play. Our own tags must not use them.
- `in_game/map_data/definitions.txt` lists locations together with flags such as `not_eligible_for_dynamic_country_name`. Accept a word as a location only if `location_templates.txt` has it. Leave out seas, lakes, impassable and non-ownable land from `default.map`.

## Game rules

- A hands-off run uses the default of every rule in `main_menu/common/game_rules/00_game_rules.txt`. The rules in force are listed in the save under `game_rules`; check them there.
- Several defaults follow real history and do not suit our world: `ai_colonisation_rule`, `ai_exploration_rule`, `historical_ai`, `ai_personalities`, `ai_religious_conversion_rule` (only within a religion group), `black_death_date_rule`, `black_death_origin_rule`, `institution_spawn_rule`. All but the origin of the Black Death are changed.
- `RULES` in `tools/simworld.py` lists the defaults we change. The build copies the vanilla file with those defaults, and the save confirms them.

## Script

- `debug_log = "FU|[GetDateString]|TYPE|..."` writes a line to `debug.log`. The date looks like `1 January, 1`.
- To change a value in a global variable map, remove the key and add it again.
- Variables work on a country and on a religion, but not on a god. For gods use a global map with the god as the key.
- **Text in `debug_log` sees `THIS` and global variables, but neither `ROOT` nor saved scopes** (they give empty text without an error, or a data error). Put the sides of an event into global variables first: `[GetGlobalVariable('fu_who').GetCountry.GetTag]`.
- Keys in text: `Country.GetTag`, `Location.GetTag` (its `GetKey` is only a number, and so is that of a religion). A flag in a variable prints with `GetFlagName`, but is translated if the texts have a key with the same name: `flag:fu_faith_01` became "Loom of Namilia", so our ids go without `fu_`.
- `$argument$` of a scripted effect next to a bar is misread. `"global_variable_map($map$|$key$)"` loses the key, and in a text with bars a `$` stays behind the argument; `eventlog.py` drops it.
- An `if` inside the value of `chance` did not work, though the same formula in `set_variable` did. Write two branches with a plain chance.
- Ranks of locations: `change_location_rank` changes it, `construct_location_rank` starts a construction (from the game's own list, not tried yet). A town needs 5 thousand people, a city 30, and the country must know `city_building_advance`.
- Saved scopes live on after a failed search. Use `clear_saved_scope` before choosing and `exists = scope:x` after.
- Terrain is `topography = mountains`, but population is `pop_type = pop_type:peasants`.
- `weather_monthly_pulse` runs once a month for the whole world; with `current_month = 1` it is a yearly hook without a country.
- `change_institution_progress = { type = institution:x value = 100 }` works at once, and the country embraces the institution within two months.
- **Script docs.** The game's own lists are in `.run/docs`: `effects.log`, `triggers.log`, `event_targets.log`, `on_actions.log`, `modifiers.log`, and `data_types_*.txt` with the functions for texts and the interface. They are not in git. Make them again after a game update, about 3 minutes each: `python tools/script_docs.py`, then `python tools/script_docs.py dump_data_types`.
- Paradox's notes on file formats are the `readme.txt` files in the game's folders, mostly `game/in_game/common/<type>/readme.txt`.
- `religious_influence` and `purity` stop at their limits by themselves; script does not have to check.
- A faith's modifier protects only its own followers. A minority that converts to its ruler's faith gets the modifier of the new faith, so **every** faith must block assimilation.

## Interface and debug tools

- An interface file can run a console command: `on_start = "[ExecuteConsoleCommand('...')]"` in a `state` with `trigger_on_create = yes`. One state can run only one command. For several, use `ExecuteConsoleCommands('a;b')`. Example: `tools/fast_ticks.py`.
- `debug.log` records each command and its result, for example `console_success: Disabled`. Check it there, not by the effect.
- In debug mode the game reloads a changed `.gui` file while running. It takes several seconds, and a state set to run on creation did not always run again.
- `dump_tweakables` writes the names of all debug options to `tools/tweaker/tweakables.txt` in the user folder, without values. `tweak <filter>` shows the values in a window.
- Desktop control: screenshots of the game window work in the background, clicks on the map and interface do not. Prefer launch options and script.

## Reading results

- Saves are text of 35 MB in year 2 and 157 MB in 1337. `tools/worldread.py` gives countries, locations, races and faiths.
- A save keeps yearly population and tax for each country and the causes of population changes, which is useful for the chronicle.
- `game.log` holds every script error in full; `error.log` keeps only the last 6 MB or so. `python tools/errorlog.py NAME` groups them by file, and `--file PART` shows all errors of one file.
- `game.log` can reach gigabytes. Delete it once the errors have been counted.

## Measuring

- One run proves little. Repeat the default variant to see the noise: it was under 1% without graphics.
- With graphics, speed also depends on whether the window is visible, covered or minimized. During M0 this led to a wrong conclusion about a debug option until both were tested separately.

## World generator

```
python tools/worldgen.py --seed 1 --check-repeat
python tools/validate.py seeds --count 1000
```

- The result is `worlds/<seed>/world.yaml` for the next tools and `report.md` for reading. If the folder already has `saves` or `log`, a different world is not written over it.
- **Any change in `data/` or in the generator changes the worlds of all seeds.** From the first long run on, `world.yaml` of a played world is the source, not the seed.
- Use only `tools/rng.py` for random choices. Of Python's own functions only `random.random()` promises the same numbers in every version. Each part has its own key (`Rng(seed, "gods")`), so new parts, such as the spawn points, do not disturb the old ones.
- Do not go through a `set` where the order matters: text order in sets differs between processes. `--check-repeat` makes the world again in two processes to catch this.
- YAML reads the bare words `on`, `off`, `yes`, `no` as true and false. The syllable `"on"` in `names.yaml` has to stay in quotes.
- `tools/checks.py` repeats the limits of the spec instead of importing them from the generator. It also reads the tables of SPEC.md (4.1, 4.2, 4.5, 6.1, Appendix A) and the list of aspects in the draft, so a change there must be made in `data/` as well.
- Russian names are transliterated from the English spelling. Avoid silent English letters in `names.yaml`; samples: `python tools/names.py`. Set `PYTHONIOENCODING=utf-8` before sending the output of a tool to a pipe or a file, otherwise the Russian text is unreadable. The files that the tools write themselves are not affected.
- Names of gods must end in a consonant (gods) or -a (goddesses): the names of faiths need their genitive.
- The averages over 1000 worlds: 7.5 pantheons, 18.8 active faiths, 1.3 esoteric gods. A god has 1 to 16 aspects, mostly 2 to 5.
- 12% of worlds have no active faith of one or more lifestyles, so a script must not rely on, for example, a horde faith being there.

## Map and countries

```
python tools/validate.py map
python tools/validate.py spawns --seed 1
python tools/validate.py setup fu_sim
```

- `tools/mapdata.py` reads neighbours, coasts and distances from the map picture (about 10 seconds) and keeps them in `.run/cache/map.json`.
- `tools/spawns.py` places the countries. The quota of a place goes by subcontinent: by continent alone the tropics stayed almost empty.
- `countries.yaml` lists tag, name, location, race, faith and government. Like `world.yaml`, it is the source for a played world.
- `python tools/raw_goods.py --seed 1` compares the raw goods of a world with vanilla. `raw_goods.of_world(seed)` is what the build uses: without mammoths and anomalies until they have script of their own. `python tools/validate.py goods` compares the build and the saves of the run `goods` with it.
- The game accepts a good in a place where its `location_potential` is false: after 25 years all 20,893 locations still had ours, and there was no new message in the logs.
- After a change of `data/raw_goods.yaml` make the worlds again (`tools/worldgen.py`): the faiths of the countries depend on the goods.
- A law that a country may not have is removed at the start with a message in `government.cpp`. Theocracies need `celibacy` and `heir_special_succession`.
- A culture whose `tags` have no match for the sound of its people gives an error in `audio_culturetype.cpp`. Copy a whole set of tags from a vanilla culture.
- Every religion group needs texts for `_ADJ` and `_desc` as well.

## History simulation

```
python tools/segment.py quick --mods fu_quick --months 301 --saves "2|11|26"
python tools/segment.py trial --mods fu_sim --months 1201 --saves "2|26|51|76|101" --option=-seed --option=1
python tools/eventlog.py quick SCHISM
python tools/accept.py SAVE
python tools/validate.py events EXPAND
python tools/validate.py accept --trend
```

- The rules are in `mod_src/sim`, the numbers in `data/simulation.yaml`, and what depends on the world comes from `tools/simscript.py`.
- `events` and `outcasts` look at the run `quick`, `tech` and `accept --trend` at `trial`, `accept --seed 1` at `world_1`; another run with `--name`.
- `create_rebel` accepts only the game's own categories: an unknown one gives `Failed to read enum! Type: "ERebelCategory"`. With `category = nationalist` it takes the country's own culture too.
- A run with `--load` can end with the state `crashed` in `summary.json` although all saves were made: no `gametimer` file appears after a loaded save. Look for the last save and a new folder in `.run/userdir/crashes`.
- To try something once, put a file into `../fu_quick/in_game/common/on_action/` after the build. The next build removes it.
- `num_locations > 1` is false for everyone at the start: all countries have one location.
- Research goes at a steady pace, so its cost can be set from a century: at the vanilla cost of 25 the probe world learned 22 advances in 50 years and all of them by 200.
- `owner = { abandon_location = prev }` from a location makes it ownerless. A country that loses its last location is gone; if it was at war, the game's own hook complains about `scope:winner`. `errorlog.py` expects that message.
- **A run clears the folder of its name in `.run/results`.** Copy a save elsewhere before reusing a name. The saves in `world_1` (years 2–76) were made with older rules of growth, disasters and faith opinions: start the full run from year 1, do not continue it from them.
- Build `fu_sim` before a run, and not while the game is loading it or somebody is playing it. Run one game at a time: all runs use the same user folder.
- The full run (3.11): `python tools/segment.py world_1 --mods fu_sim --months 16033 --saves "2|26|51|...|1326|1337" --limit 10 --option=-seed --option=1` with every 25th year in `--saves`. An interrupted run goes on with `--load SAVE`; do not load a save of another build.
- Change one number at a time in `data/simulation.yaml` and look at `quick` first (6 minutes), then `trial` (15 minutes). `quick` shows that a rule works, not how often it will at real rates.
- Settling is quick at first and then steady: 960 `EXPAND` in the first 25 years, then 330–480 in each following 25. By year 101 countries own 2774 of 20,893 locations, with a median of 4 and at most 23.
- `accept.py` can be run on any save. Before 1337 it fails on people, technology, empty land and necromancers; that is expected. Use `accept --trend` there.
- A settlement of 1–5 thousand people grows by about 2% a year, a full location (10 thousand and more) by 0.2%. Without great cataclysms a model of the settlement gives only about 10% empty land in 1337.
- The game has its own replay, the Campaign Timeline (button in the right panel). By its description it shows how borders and rankings changed; every save keeps data for it in `timeline_manager`. Not yet seen working on our saves.
- To play from a save of a run: `-loadsave NAME` with our `-userdir`, without `-handsoff` and `-nographics`.
- A vanilla country knows 62 advances in 1337, not the 17 that `starting_technology_level` suggests.

## Export to 1337

```
python tools/export.py extract --seed 1 --check         save and log -> worlds/1/export/world.json
python tools/export.py build --seed 1 --check-repeat    world.json -> fu_play and chronicle.md
python tools/segment.py play_1 --mods fu_play --months 24 --saves "1337.04.02|1339"
python tools/export.py compare --seed 1                 the first day in the game against world.json
```

- `data/play.yaml` names the run and the dates. Another run: `extract --name RUN`. `worlds/<seed>/export` is not in git; `chronicle.md` there is the whole chronicle for reading.
- **The setup is read by the same code as a save**, so the notation of a save often works there although no vanilla file uses it: `researched_advances = { x = yes }`, or `royal_marriage` with `named_targets = { { flag = first target = { type = char identity = 5 } } ... }`. An unknown key is skipped without a message, so compare a save of the first day.
- `identity` of a person is their place in `05_characters.txt`, counted from 0. A save keeps our key as `script`.
- In `character_db` parents come before children, otherwise the game crashes, and `tag` comes last.
- `literacy` in `define_pop` is ignored: everyone starts with the most that the place allows (the sum is 23% off).
- The game gives every country some gold at the start. `set_gold` in `on_game_start` runs after that and restores the treasury.
- `-bookmark_debug_save` wrote no file in a hands-off run. A save of the second day (`1337.04.02`) shows the starting world instead.
- A `truce` in `16_wars.txt` does not appear under that word in a save. Both countries get `last_war = <start date>` in their relations, and the define `TRUCE_YEARS` (5) should do the rest. All 6 pairs had it, and the two sides had not fought again after 21 months.
- `compare` does not look at buildings, institutions, markets, rivals and currencies other than gold. Checked once by hand: markets and rivals are complete; of the other currencies only `political_influence` differs by more than 1, in 7 countries. For buildings and institutions see KNOWN_ISSUES.
- Countries born in a civil war have no `SPAWN` line in the log (12 in the trial), and the log calls rebels `X_REVOLT_n`. The game gives a tag of a dead country to a new one, so a tag means the last `SPAWN` before the event.
- The run `quick` is a quick test of the export without the game: it has schisms, collapses, republics and 19 faiths that woke, which the trial lacks. Extraction, names, chronicle and the files of `fu_play` were made from it without errors. Only the world of the trial was started in the game.
- `fu_play` needs 47 seconds to load and 3.1 GB; two years take less than half a minute.
- The laws of an international organisation are a plain list of policies, not pairs.
- Every country needs `marriage_law` and `heir_religion_law`; rebels that became countries do not have them in the save.
- A town that shrank keeps buildings that a village cannot have. The setup refuses them, so the export drops them (9 hospitals).
- Countries that were born during the history get tags of our own, because the game uses `AAA..` again in play.
- Do not run `export.py build`, `validate.py setup fu_play` or `validate.py build fu_play` while the game is reading the build.

## Removing vanilla content

```
python tools/vanilla.py                     what is removed and rewritten
python tools/vanilla.py --show in_game/common/casus_belli/ilkhanate.txt
python tools/vanilla.py --bare              names of removed things without a prefix
python tools/build.py fu_sim --categories world,religion
python tools/removal.py                     one category after another, the game started after each
```

- `mod_src/common/vanilla.yaml` lists what goes. Vanilla files that refer to it are rewritten at build time, so a game update needs only a new build. The result is kept in `.run/cache`.
- **A condition must never disappear.** An empty `potential` or `create_visible` is true for everyone: dropping one gave the advances of Morocco or Georgia to the whole world. A block of conditions that `TRIGGERS` in `tools/vanilla.py` does not know is treated as data, and its lines are dropped. `test_no_condition_becomes_empty` watches for this.
- A condition with arguments, such as `has_special_status_in_international_organization = { type = x }`, has to go as a whole. Half of it is an error.
- Whitelists work the other way round: `allowed_culture = swedish` without the line is open to all, so the thing itself is closed.
- An event with `dynamic_historical_event` and no tag would come to any country, so the whole block goes.
- The name patterns `TRIGGERS`, `EFFECTS` and `VALUES` decide what happens to a line, so a broad one does harm: `\w+_if` for `remove_if` also caught `else_if` and put conditions among effects. Add exact names and a test.
- Lines that name a thing without a prefix are found only through `bare`, `lists` and `arguments` in `vanilla.yaml`. After a game update run `--bare` again and look at `errorlog.py`.
- `validate.py errorlog` fails when `vanilla.py`, `vanilla.yaml` or the game files changed after the runs. Run `removal.py` again then (about 8 minutes).
- `replace_paths` also covers the files of the DLC: the game counted 0 situations, although a DLC adds two.
- A harmless notice about one of our own keys goes into `EXPECTED` in `tools/errorlog.py`, otherwise it counts as an error.
- Search game scripts only in `in_game/common`, `in_game/events` and `main_menu/common`. A search through the whole game folder reads the graphics as well and takes minutes.

## Gods and faiths in the game files

- One god can belong to several religions, each with its own `name_key`; `is_female` makes it a goddess.
- The government types are `monarchy`, `republic`, `theocracy`, `steppe_horde` and `tribe`. There is none for an order or a free city; the Teutonic Order is a `theocracy`.
