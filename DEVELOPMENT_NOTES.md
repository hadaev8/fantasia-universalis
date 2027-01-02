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
- The page file grows on the disk, and the game itself makes it grow by 13–14 GB. So the free disk counts: with 20 GB kept free the guard ended two runs for nothing (26.12.2026); now it is 12 GB. In the night of 28.12.2026 other programs held 21 GB and 25 GB of disk were free, and the guard stopped the full history at year 1201; `long_run.py` waits for memory now and compresses its finished saves. `compact.exe /c "/s:<folder>" /exe:xpress16k /q /i` makes saves about 3 times smaller, and all tools still read them.
- A long history needs parts: the game had 10.3 GB in year 1125, 7.7 GB again 20 years after going on from a save, and 12.9 GB at the peak of the full run.
- **To start the game with graphics use `python tools/play.py`** (`--mods fu_sim` for another build). A launch can crash while it draws the map when other programs hold much memory (28.12.2026: `commit probe … Windows error 1455` in `error.log`, 2.4 GB were left to promise, the whole game takes 14 GB). The page file grows too slowly for the game and shrinks again as soon as memory is given back. What worked, and what `tools/play.py` does: a second process reserves memory (`VirtualAlloc`, nothing written into it) until the page file is large, the game starts with 7 GB free to promise, and the process gives its share back bit by bit whenever less than 6 GB is left. In another start, right after only 0.5 GB had been left, the game hung at the setup of Vulkan.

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
- A save keeps the numbers of a variable map times 100,000, and one below zero as 2**64 minus it. `fixed` in `tools/worldread.py` reads both; before 26.12.2026 the export turned every dislike between gods into a huge liking.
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
- **Modifiers.** `python tools/modifier_list.py` makes a page to search in all modifiers, `.run/modifiers.html`: Russian name, what it does, the numbers of the unmodded game. It opens with our own selection for aspects, customs and peoples, `data/modifier_ideas.yaml` (guesses, nothing in the mod reads it). Three of them are never used by the unmodded game. The second tab has bonuses that are more than a number, `data/bonus_ideas.yaml`: what the unmodded game gives to single countries, peoples and faiths through advances, events, laws and actions, and ideas for us.
- **Commands for miracles** (tried 29.12.2026, `experiments/miracles/README.md`). `remove_ruler` alone leaves the throne empty for a year; `change_siege_progress` does nothing; `lock_unit` and less speed only slow an army; `create_market` needs a `price` even when it is free; `split_pop` can change class, faith and people of a part.
- **Advances of our own** (tried 29.12.2026, `experiments/rewards/`). `potential` can ask for a culture group or a variable. An advance needs `requires`, otherwise `can_research_advance` stays false for everyone; one from an earlier age works and gives a notice in the log. `has_advance_available` ignores `potential`, so ask with `can_research_advance`. `research_advance = advance_type:x` gives it at once. Computers research them by themselves; with `ai_weight = { add = 100 }` nearly all take ours first (tried 30.12.2026, `experiments/unlocks/README.md`).
- **Things that only some may have** (tried 30.12.2026, `experiments/unlocks/README.md`). Units, laws, buildings, recipes, reforms, privileges, cabinet actions, abilities, orders of succession and town rights open by race (`culture ?= { has_culture_group = … }`), people (`culture ?= { has_variable = … }`, for a place `dominant_culture ?= { … }`), custom (`has_religious_aspect`) or past (`has_variable`), if their file has a condition for the country or the place.
  - **The computer takes by itself** units, laws, cabinet actions, abilities, advances, and recipes in buildings open to all. It took **no** reform, privilege, order of succession, bureaucracy or special building in 4 to 9 months, so a script has to hand those out: `add_reform`, `grant_estate_privilege`, `change_heir_selection`, `construct_building = { … instant = yes }`. The first two work without a free slot too. The kinds with this mark: `data/kinds_of_rewards.yaml`.
  - `x = { is_available_for = <country> }` tells for whom a thing is open, but says yes to everybody for levies, town rights, bureaucracies and chivalric orders.
  - Our own international organisation needs a line `io_opinion_<name>` in `biases/`.
- **Levies can be raised only in war.** In peace `raise_levies` did nothing. A levy of our own is chosen only if its unit has more `combat_power` than the usual one. World 1 starts without a war, so a trial has to declare one.
- **Magical things** (tried 01.01.2027, `experiments/artifacts/README.md`). A kind of work of art of our own can carry `country_modifier` for its owner and `location_modifier` for its place, both by quality; only one work counts in a place. A work cannot hold a variable: use `work_of_art:<key>` or a global variable. `start_periphora_towards` works for any kind and faith.
- **`add_country_modifier` and `add_location_modifier` take `modifier = x`.** The game's list of effects says `name`, which fails.
- **Traits of our own** (tried 30.12.2026, `experiments/miracles/README.md`). A trait counts only in the role of its category: `ruler`, `general`, `cabinet`; `health` counts for the person in every role. Without `chance = { base = 0 }` the game spreads it by itself. Its bonuses come some time after `add_trait`, not at once.
- **More on commands:** `add_to_cabinet` needs an empty seat (`random_cabinet` with `NOT = { exists = cabinet_member }`); `start_revolt` showed nothing, `start_civil_war` works; `transfer_gold_from_estate` gives at most half of the estate's gold.
- **Trials of research:** no research ends within a few months. `add_research_progress = 100` for every country each month shows at once what the computers choose.
- **Weather of our own** (tried 29.12.2026, `experiments/rewards/build_weather.py`). `start_weather_system` goes from the first `location` to the second and calls `on_storm_reached_location` several times for each place, so mark the places. `save_scope_as` works inside it. It cannot follow an army, but a short cyclone started every month at `unit_location` does the same. `add_extended_winter` only prolongs the winter of cold areas: no effect in mediterranean, subtropical and tropical climate, and never a severe winter.
- **The place of an army** is `unit_location`; `location` does not work for a unit.
- **What takes a bare name:** `has_trait = sickly` and `has_advance = x`, but `add_trait = trait:sickly`. The wrong form writes an error and is false. `has_policy` and `is_subject_type` take the bare name as well.
- `split_pop = { fraction = 0.5 location = location:x }` moves people to another place. `every_pop` and `random_pop` go through the groups of a place, and `random_pop` can catch a tiny one.
- **Unlocking by an event.** An advance shows itself only to those who meet its `potential`, and does not appear later when the condition becomes true (the game's readme). In our trial `can_research_advance` did become true in the middle of an age, within half a year of the variable; the window was not looked at. For something that an event gives, the unmodded game uses scripted effects such as `unlock_building_effect = { type = x }`: they set the variable `unlocked_building_x`, and the building asks for it in its condition. The same exists for units, laws, policies, reforms, privileges, religious aspects, cabinet actions and heir selections. Read in the files, not tried yet. A variable of our own in the condition works without them (see above).
- Paradox's notes on file formats are the `readme.txt` files in the game's folders, mostly `game/in_game/common/<type>/readme.txt`.
- `religious_influence` and `purity` stop at their limits by themselves; script does not have to check.
- **Favour** is the variable map `fu_favours` of a country, key: the god (since 1.1.2027). Read it with the script values `fu_favour` (the patron) and `fu_favour_of_god` (`scope:fu_dear`), change it with `fu_add_favour`, `fu_set_favour`, `fu_add_favour_of`; in a window `fu_win_favour`, `fu_pay_favour` and `fu_has_favour`, which have a text for each amount (`godplay.favour_texts`). `is_key_in_variable_map` writes an error when the country has no such map at all, so ask `has_variable_map` first.
- **Chance by script:** `value = { fixed_range = { min = 0 max = 100 } }` in `set_local_variable` rolls a number that several conditions can compare. A script value can save a scope with `save_temporary_scope_as`, and a text shows one with `[SCOPE.ScriptValue('x')|0]`, which knows `scope:actor` and `scope:target` of the action.
- **A script value in a window for two things:** `GuiScope.SetRoot(Player.MakeScope).AddScope('fu_dear', God.MakeScope).ScriptValue('fu_feeling')`. A god has no key that a text can read: take its flag from the map `fu_ids` and put it behind a prefix with `Localize(Concatenate(...))`.
- **Two gods are compared with `Self` on both sides:** `ObjectsEqual(God.Self, X.GetVariable('v').GetGod.Self)`. Without it the line fails, is taken for no, and at most `FetchData failed` is written (2.1.2027). In a window the script of an action is evaluated as a whole, so `has_variable` does not guard what stands beside it: write `var:x ?= y`.
- **The gods in the religion window** are those of the country (`add_god`, `any_current_gods`), not of its faith. Without `add_god` the whole part stays hidden and no error is written; `fu_show_gods` gives them (1.1.2027).
- A window reads a map with `Country.MakeScope.GetVariableFromVariableMap('fu_favours', God.MakeScope).GetValue`.
- A faith's modifier protects only its own followers. A minority that converts to its ruler's faith gets the modifier of the new faith, so the speed of assimilation has to be set in **every** faith: -1.9 in ordinary ones, because assimilation is on (SPEC 3.2), and -10, which blocks it, only in those of vampires and necromancers (`data/peoples.yaml`).
- **A `province` is only the part of one owner.** The province on the map is `province_definition`, with `every_location_in_province_definition` and `every_province_in_province_definition`. When all its land goes to somebody else, the `province` object is gone (30.12.2026).
- **A building without workers but with a production method crashes the game** at the start of a month ("Invalid Element Index", then an access violation). Give every building `pop_type` and `employment_size` (30.12.2026; three crashes, none since).
- **Numbers that are brought up to date later:** `population`, `province_population`, `province_average_control`, `max_rgo_workers`. To see at once what an effect did, add up `pop_size` over `every_pop` or `local_control` over the places. There is no `control` for a location, only `local_control`.
- Numbers in script have at most five digits after the point: `0.142857` is not read, `0.14286` is.
- `"variable_map(x|y)"` and `is_key_in_variable_map` write an error when the map does not exist: ask `has_variable_map = x` in an `if` around it. The same for `global_variable_list_size` and `has_global_variable_list`.
- In the `limit` of `random_country`, before `scope:actor` is saved, use `save_temporary_scope_as = actor`. A missing scope there wrote half a million errors in two years and slowed the run.
- Bare names, no scopes: `can_research_advance`, `has_advance`, `has_policy`, `is_subject_type`, `has_building_with_at_least_one_level`, `vegetation`. The current policy is found with `any_current_policy = { this = scope:x }`.
- `destroy_unit = yes` stands in the scope of the unit; `destroy_building_forcefully = scope:building` in that of the place.
- Saved scopes go with an event that is triggered with a delay, so it can finish what an action began.
- A foreign building needs `need_good_relation = yes` or one of its relatives, and `pop_size_created`: its people come from the capital of the builder.

## Interface and debug tools

- An interface file can run a console command: `on_start = "[ExecuteConsoleCommand('...')]"` in a `state` with `trigger_on_create = yes`. One state can run only one command. For several, use `ExecuteConsoleCommands('a;b')`. Example: `tools/fast_ticks.py`.
- `debug.log` records each command and its result, for example `console_success: Disabled`. Check it there, not by the effect.
- In debug mode the game reloads a changed `.gui` file while running. It takes several seconds, and a state set to run on creation did not always run again.
- A widget is drawn outside its parent but takes no clicks there. The top bar is 40 high: a button below it is seen, and the click goes to the map (28.12.2026).
- A button for a generic action needs `datacontext = "[GetGenericAction('key')]"`. Without it the tooltip is empty and the error log gets a line for every frame.
- A `select_trigger` cannot offer all places of the world: with `source = world` the button stays off, and with a list of all 20,900 places the game hangs. Ask for a region first (`experiments/casting/README.md`).
- `dump_tweakables` writes the names of all debug options to `tools/tweaker/tweakables.txt` in the user folder, without values. `tweak <filter>` shows the values in a window.
- **Changing a window or a text of the game** goes through `data/windows.yaml` (`tools/windows.py`), which writes a changed copy of the game's file. `Religion.IsEnabled` is false for a faith with `enable = 9999…` until `enable_religion`.
- **A message instead of a window:** no effect sends one, but `fire_generic_action` performs an action and the game reports it as `PERFORM_<action>_ACTION` (kind in `main_menu/gui/messagetypes`, texts `_TITLE`, `_DESC`, `_EFFECTS`, `_LOG`…). `castbook.news()` uses it. In the first game with it the actions were performed (1.1.2027).
- Desktop control: screenshots of the game window work in the background, clicks on the map and interface do not. Prefer launch options and script.

## Reading results

- Saves are text of 35 MB in year 2 and 157 MB in 1337. `tools/worldread.py` gives countries, locations, races and faiths.
- **A save leaves out an `identity` of 0**: `target = { type = char }` is person 0, not nobody. Read it with `.get("identity", 0)`. Plain fields such as `culture`, `religion` and `dynasty` do write their 0. An empty manager reads as a list; `entries` in `tools/worldread.py` takes care of that.
- A save keeps yearly population and tax for each country and the causes of population changes, which is useful for the chronicle.
- `game.log` holds every script error in full; `error.log` keeps only the last 6 MB or so. `python tools/errorlog.py NAME` groups them by file, and `--file PART` shows all errors of one file.
- `game.log` can reach gigabytes. Delete it once the errors have been counted.
- **What stays in the log of `fu_play`:** about 18,600 lines in ten years, nearly all at the start and none from a script of ours. Most are notices about vanilla content that is gone or unused; the others speak of our setup and do no harm: towns without a `town_setup`, buildings above their level (the game lowers them), countries of the same colour, and 349 countries with more accepted and tolerated cultures than they have room for.
- **Civil wars do not crowd the chronicle.** The history of 1337 has 16,739, 11 to 16 a year after the first century, only 3 or 4 of them from our rule against giants. None is among the 200 events of the world, and they are 192 of the 10,756 lines about countries.

## Measuring

- One run proves little. Repeat the default variant to see the noise: it was under 1% without graphics.
- With graphics, speed also depends on whether the window is visible, covered or minimized. During M0 this led to a wrong conclusion about a debug option until both were tested separately.

- cProfile makes small functions that are called very often look slower than they are. It put `names.cyrillic` first, but a rewrite saved almost nothing. Compare the CPU time (`time.process_time`) of the old and the new code before keeping a change.

- **A rule of the game can be tried without a new history** (2.1.2027). A save is text and keeps the game rules in `setting={ … }`, outside the header. Change the word there in a copy, and the matching values of the countries (such as `ai_personality`), and load the copy with `tools/segment.py --load`. 36 years from 1301 take about 28 minutes. Run a control from the same save and build: two runs from one save part within a few years.
- **What chance does to a probe of 36 years.** Three runs from `world_2` in 1301 ended with 354, 384 and 487 million people and 1,188, 1,494 and 1,401 countries. Pandemics made most of the first difference (three in 1309 and 1310 took 100 million), and land lost in a great disaster most of the second: the countries without land end together on the next first of January, 141 of them in 1310, up to 240 in one day of the full history. Look at the `DISASTER` and `END` lines before blaming a rule.
- **Vanilla to compare with:** saves of 1338 and 1362 and the log are in `.run/results/vanilla_25` (no mods, seed 1). Its log has no `FU|` lines, so compare saves. The names in `war_manager` count the wars by kind; civil wars and wars of independence are among them, so leave those out when the question is who attacks.
- **The whole test suite beside a running game** can end in `MemoryError` (the game takes 7 to 8 GB). Run the failed file again alone before looking for a fault.

## Changing the tools

- Tests do not show that the output stayed the same. For a change that should not alter anything, make all builds before and after with `build.build(name, mod_dir=FOLDER)` and compare the files byte by byte. `chronicle.md` and `world.json` are not in the builds, so compare them as well.
- The test files do not depend on each other and can run at the same time in separate processes: about 1 minute instead of more than 4 on 12 cores. Each process needs memory, so use fewer while the game runs.
- `tools/mapdata.py` is part of the stamp of its own cache: after any edit of it the next run reads the picture of the map again. For `tools/vanilla.py` see "Removing vanilla content".
- `segment.py` refuses a build that is older than its sources. `tools_of` in `tools/build.py` finds the tools of a build by following their imports, so a new module needs no entry anywhere.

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
- A race is only data: `races.yaml` (land, modifiers, description), `names.yaml` (syllables), `country_names.yaml` (`country_endings`), `naming_words.yaml` (Russian forms) and `race_traits.yaml` (what humans learn from it). `python tools/validate.py data races` and `tests/test_country_names.py` find what is wrong with a new one; the usual trouble is an ending of country words that is also an ending of a town of some other race.
- Towns and families of the newer races end in English words. `ENGLISH` in `tools/names.py` holds how to read them in Russian (Пиппастейбл); the rules look only at the end of a name, so the names of the older races did not change.

## Map and countries
- Races with few countries were scattered over the world: of 40 random places hardly one is near the last country of the race. With 300 places and less liking for far ones nearly all of them stand on land that suits them, and 63 of 800 countries are far from the home of their people instead of 167.
- A law of inheritance works only if the type of government lists it. `INJECT:monarchy = { heir_selection = ... }` adds it without a copy of the vanilla file; the DLC of the game use INJECT in the same way. Read in the files, not checked in the game yet.
- The map tool knows the coast but not the rivers. `river: true` in the home land of a race works only in the game (`has_river`).

```
python tools/validate.py map
python tools/validate.py spawns --seed 1
python tools/validate.py setup fu_sim
```

- `tools/mapdata.py` reads neighbours, coasts and distances from the map picture (about 10 seconds) and keeps them in `.run/cache/map.json`.
- `tools/spawns.py` places the countries. The quota of a place goes by subcontinent: by continent alone the tropics stayed almost empty.
- `countries.yaml` lists tag, name, location, race, faith and government. Like `world.yaml`, it is the source for a played world.
- `python tools/raw_goods.py --seed 1` compares the raw goods of a world with vanilla. `raw_goods.of_world(seed)` is what the build uses. `python tools/validate.py goods` compares the build and the saves of the run `goods` with it.
- The game accepts a good in a place where its `location_potential` is false: after 25 years all 20,893 locations still had ours, and there was no new message in the logs.
- After a change of `data/raw_goods.yaml` make the worlds again (`tools/worldgen.py`): the faiths of the countries depend on the goods.
- **Homes of raw goods** (`special` in `data/raw_goods.yaml`): 25 goods grow mostly in one to three compact places that the seed chooses. Each location is scored by itself; averages and borders of regions play no part. `choice` decides how many of the best locations may be chosen, and it works in jumps, because many locations have the same score. Among those the chance of a place grows with its score, so the weight of a climate is the way to move a home. Pearls over 24 worlds: tropical 47% of the homes (48% of the sources in vanilla), now and then Scandinavia or Britain. The report of `tools/raw_goods.py` names the homes. How the AI trades on such a map is not tested yet.
- A law that a country may not have is removed at the start with a message in `government.cpp`. Theocracies need `celibacy` and `heir_special_succession`.
- A culture whose `tags` have no match for the sound of its people gives an error in `audio_culturetype.cpp`. Copy a whole set of tags from a vanilla culture.
- Every religion group needs texts for `_ADJ` and `_desc` as well.

- An error of a vanilla hook can depend on the world: `location:venice = { owner = ROOT }` gave 30,000 errors in 25 years as soon as nobody lived in Venice. Such hooks go to `disable` in `mod_src/common/vanilla.yaml`.

## Goods of our own

- `goods.generate()` is shared by play and history. Only `simworld.generate()` adds the calendar of good and bad years, including storm hooks and texts. `fu_quick` inherits it too.

```
python -m pytest tests/test_goods.py -q
python tools/validate.py goods --seed 1 --special
```

- `data/goods.yaml` describes a good, its buildings and who wants it; `tools/goods.py` writes everything the game needs: the good, demand of the pops, ten modifier types with icons, buildings, texts. A raw good also needs an entry of the same name in `data/raw_goods.yaml`, which takes its locations from vanilla goods.
- The owner of the land cannot destroy a foreign building with the button of the game (`building_can_be_destroyed_by`, 1.1.2027), only its founder can: hence the action `fu_send_monks_away`.
- **`ai_construct_weight`** is added to the score that the game gives a building itself (no vanilla building uses it; tried on 1.1.2027): with 0 the computer built as many monasteries as with 10, with -1000 none.
- **A building in foreign land** needs one of the game's own relation rules (`need_good_relation`, which means opinion 100, `stronger_power_projection` or another), else the game reports an error. `total_building_levels_including_construction` does not count it while it is being built; `any_buildings_in_location` finds it from the first day.
- The vanilla file `pop_demands.txt` is replaced as a whole, because the demand for a good can only be written there. **Only numbers work in it:** a script value counts as 1. Who wants a good more or less is said by `global_<good>_pop_demand`, for us in the faith of a country (`faiths` in `data/goods.yaml`).
- **Tastes** (`data/tastes.yaml`, `tools/tastes.py`): `goods_demand_modifier` in a culture group and a religion, `clergy_goods_demand_modifier` in a religion, `global_<good>_pop_demand` in a custom. They only raise a demand that exists. `python tools/tastes.py` shows who wants what and by how much the demand of the world grows; it reads the demand of each class from the files of the game. In `data/customs.yaml` a taste stands under `costs`, so its sizes are negative there.
- Pictures are copied from the game into the build, never into git.
- **A good of the game that only buildings make can be dug up as well** when it is a raw material with a `method` (glass, `goods` in `mod_src/common/vanilla.yaml`); the buildings go on making it. `found` in `data/raw_goods.yaml` places it last, so the rest of the world and older histories stay as they are; `export.history_end` puts it into a history that did not know it.
- The game checks the profit of each recipe at base prices and reports it when it is not 20%, give or take one. A test does the same before the build.
- Countries build little in their first century (about 800 buildings on 6000 locations), so a missing building proves nothing. The build `fu_quick` starts with three of each of our buildings and feeds their markets; `goods --special` reads the run `quick` for them.
- Inputs that are missing leave a building standing with `input=0` in the save. Nobody makes tools at first, so vanilla farming villages stand idle too.
- While loading, the game lists the recipes of every building through `production_methods.cpp`. Those lines are not errors; `errorlog.py` knows them.
- A country that starts beside an anomaly is placed before all others, so any change there moves the other countries too.
- A place in harsh land cannot feed the usual number of people: in 25 years subpolar and arctic starts lost half of them, arid ones a quarter. `HARSH` in `tools/simworld.py` starts them with fewer.

## History simulation

- A language that has dialects cannot be a court language or a liturgical one, only its dialects can: "Failed to read key reference". The game then takes the dialect of the main people.
- **Paired minorities (5.7b, 27.12.2026).** `tools/assimilation.py` gives the commands. Two equal groups of peasants in one capital, one of another orc people and one of elves, both of the ruler’s faith. From year 2 to 5 the median losses of their shares under the old rule were 67.99% and 68.00% (`assim_rates`); even with a shared bonus of 2.4 and faith modifier of -1.9 they were 1.17% and 1.23% (`assim_slow`). With -1.9, the original 1.2 and a yearly split of 2.5% inside a race (`assim_split`), they were 7.50% and 0.23% in 60 capitals, 12.18% and 0.50% by year 7 in 59. The -10 control lost 0.33% and 0.78% by year 7. Share changes include growth and migration, not just assimilation; do not infer an exact between-race rate.

```
python tools/segment.py quick --mods fu_quick --months 301 --saves "2|6|11|26"
python tools/segment.py mixing --mods fu_sim --months 1201 --saves "2|26|51|76|101" --option=-seed --option=1
python tools/eventlog.py quick SCHISM
python tools/accept.py SAVE
python tools/validate.py events EXPAND
python tools/validate.py accept --trend --name mixing
```

- The rules are in `mod_src/sim`, the numbers in `data/simulation.yaml`, and what depends on the world comes from `tools/simscript.py`.
- `events` and `outcasts` look at the run `quick`, `tech` and `accept --trend` at `trial`, `accept --seed 1` at `world_1`; another run with `--name`.
- **Age of characters.** The define `MAX_CHARACTER_AGE` (100) goes before every bonus to life expectancy: in the export of year 801 elves die at 100 in a small crowd and nobody is older. So `oldest_age` in `data/race_traits.yaml` raises it for everybody. Whoever has no bonus still dies a few years after their expectancy (3% a month by the defines); vampires, who often came near 100, may live a little longer than before.
- **Works of art in a save** are in `work_of_art_manager`: each has `location`, `origin`, `creation_date`, `quality`, `type`, and `destroyed_date` when it is gone; a destroyed one stays in the list. The entries close with a brace at the start of the line, so a reader that stops at the first such brace sees only one work. `fu_silence` leaves the works alone on purpose: there the people vanish and their things stay.
- **Terms of the necromancers.** The law is `heir_selections/fu_five_years.txt`; the yearly look (`fu_keep_terms`) gives it to a republic of theirs and marks the ruler. A rule in `heir_is_allowed` would leave a small court without any candidate, so a former ruler only loses points, as in the vanilla law `diarchic_election`. Not yet checked in the game.
- **Long life** is the `character_modifier` of a culture group, from `character` in `data/races.yaml`. By the game's description of these files it goes to every character whose culture is in the group. Vanilla cultures have such blocks, but all of them are empty, so whether it works is still to be seen in the game: in a save, elves must live longer than the rest. If it does not, a trait of the character is the way back (commit 0ef1a90).
- `create_rebel` accepts only the game's own categories: an unknown one gives `Failed to read enum! Type: "ERebelCategory"`. With `category = nationalist` it takes the country's own culture too.
- A run with `--load` can end with the state `crashed` in `summary.json` although all saves were made: no `gametimer` file appears after a loaded save. Look for the last save and a new folder in `.run/userdir/crashes`.
- `calendar` in `data/simulation.yaml` holds the first and the last year. Saves are asked for by these years: `--saves "2|26|51|76|101"` for a century (1201 months end in January 101). Years of rules, such as `schism_year`, are counted from the start of the history.
- `mixing` runs settling, new countries, collapses, civil wars and disasters in so many months of a year (`fu_mixing.txt`, made by `tools/simscript.py`). `per_step` and `shorter` say how the rates follow it. With 1 the build has the old rates; `fu_quick` always uses 1.
- **The game makes a whole per cent of every chance.** It cuts the fraction off a plain number (0.9 never happened in 10,000 rolls, 1.8 happened as often as 1) and rounds a computed one to the nearest. `random_list` takes whole weights only. Up to M5 this silently switched off pandemics, collapses, our civil wars and one rule of the great cataclysms at real rates. `ROUNDING` in `tools/simscript.py` adds a random fraction, after which 0.3, 0.9 and 1.8 happened 29, 92 and 184 times in 10,000. A test refuses any other fraction of a chance.
- A country made by `create_country_from_location` on newly settled land gets the race that the map files give to that land, not the race of the settlers. `fu_found_country` sets it, and brings some people of the ruling race when all settlers are of a minority.
- `change_country_color` takes only a named colour (`main_menu/common/named_colors`). Given another country's colour it paints the country magenta (255 0 255), the sign of a missing colour: so it was with all new countries up to the first long run. `fu_new_color` picks one of 240 names of ours; after 25 quick years no colour had more than 12 countries, dead ones included.
- Raw goods: `rgo_level` is the built levels (`max_raw_material_workers` in the save, lowered by `change_max_raw_material_workers = -1`), `rgo_workers` the workers in thousands. `max_rgo_workers` is what a place could have, at least 1 everywhere, also in the sea.
- Without market access a location has no tax base. Look at the tax base and the number of markets as well as at people and land.
- A timed modifier in a save keeps its size. When its definition changes, give it a new key, or old saves apply the new effects at the old size (25.5 times here).
- The game's own population limit is far above any history: people use 18% of the capacity of owned land in 1101 and 27% in vanilla in 1338 (`.run/cap.py`, rivers left out). Above it growth is capped at zero, near it growth loses 0.5% a year. Food does not limit either: 2% of provinces had an empty store.
- **Food and the number of people (2.1.2027).** A peasant without other work grows 0.8 food a month (`SUBSISTENCE_AGRICULTURE`) times the food modifiers; raw goods that are food give the rest. Food made for each person is the same in small and large provinces, so fields do not get crowded: hunger is a switch more than a brake. And it moves: the AI builds farms and the land feeds more where people need more. Food made, in units of what the same people eat in the game: 1.45 at 1.4 times the appetite (year 1001), 1.6 at 1.6 (1051), 1.97 at 2 (1337). A province without food loses 5% of its people a year (`province_starving`).

| Appetite, tribesmen | Measured | People | For each owned place |
|---|---|---|---|
| 1.4, 1 | world 2, years 300 to 1000 | 370 to 570 M | up to 48 thousand |
| 1.6, 0.5 | 1001 to 1037 | 560 to 619 M, still growing | 53 thousand |
| 2, 0.5 | 1001 to 1038 (many cataclysms) | 300 M | 29 thousand |
| 2, 0.5 | world 2, 1051 to 1337 | 360 to 540 M, 487 M in 1337 | 32 to 41 thousand |
| 2.5, 0.5 | 1301 to 1337 | 329 M | 34 thousand |
| vanilla, setup files | 1337 | 394 M | 28 thousand |

  **A short run from a save of other rules misleads:** 1.4 seemed right from 1301 to 1337 (392 M), but that was the shock of 187 M tribesmen who began to eat. World 2 has three rules one after another (1.4 to year 1001, 1.6 to 1051, 2 to 1337); it passes `accept.py` with 495 M.
  **The young world** lost a third of its people in 15 years at 2 times the appetite, because farms come later than people, and a full store lasts the median province 2.5 months. With `fu_stores` nobody starves at first: 23 M in year 41 and not 13. 50% more construction speed did not help (22 M), so it is not there.
  **Tribesmen** were 42% of all people while they ate nothing, 3 to 6% in world 2. They multiply like peasants then, but a fifth of them settled every ten years.
  In save files: `base_food_consumption` and `cached_structural_food_change` of a province (without trade), made = both together.
- **Room for people, measured in vanilla on all 20,893 ownable locations (28.12.2026):** capacity = flat capacity x (1 + percentages of the location + percentages of the owner), at least 1 thousand. Size is not in it. `location_size` is the root of the pixels on the map, rounded down, and the game multiplies `location_size_impact` by it as it is, without another root. For a bonus by area `fu_room` is a location modifier of 2000 years with `size` = `location_size` squared x a number for the vegetation, given at `on_game_start`; an auto modifier with `type = location` and `scales_with` did nothing, without an error. A game that already runs does not get it. The map of location modifiers colours every place that has a permanent modifier (`years = -1`, also with `show_modifiers = no`) or one of its own, but none with an end, even after 5000 years; `[GetLocationModifiersMapModeDesc(THIS.GetLocation.Self)]` in `debug_log` tells what it shows. Checked in both built worlds: exact; the ownable land has room for 2,421 million people in `fu_play` and 624 in `fu_sim` at the start (01.01.2027), 3% more in both than with the numbers of the game (German regions −19%, Western Europe −16%, North Asia +94%). That is with 70% of the vegetation's own room (`capacity_of_vegetation`); with all of it the bonus gave 2,996 and 791, and the German regions, 767 places of 315 pixels, 10% more than the game does. A percentage instead of a flat number would be added to those of the climate, so it would help bad climates most, and it would multiply the room of towns.
- A test that reads the script catches `|$name$` in a log line; it did so three times in one day. Write `| $name$`, or write the word out.
- An argument of a scripted effect cannot be a block: `fu_x = { amount = { -30 -10 } }` fails with "failed for unknown arguments" in `error.log`, and the call is dropped. Until 26.12.2026 the quarrels of the gods were logged but changed no opinion. Put the number into a local variable first.
- The monsoons of the game cost no measurable time: months with them take 2.2 to 2.6 s in year 1165, the others the same.
- Script can be measured in a minute: a loop of 10,000 rolls in a file of its own in `../fu_quick`, one `debug_log`, and `segment.py --months 2`.
- To try something once, put a file into `../fu_quick/in_game/common/on_action/` after the build. The next build removes it.
- `num_locations > 1` is false for everyone at the start: all countries have one location.
- Research goes at a steady pace, so its cost can be set from a century: at the vanilla cost of 25 the probe world learned 22 advances in 50 years and all of them by 200.
- `owner = { abandon_location = prev }` from a location makes it ownerless. A country that loses its last location is gone; if it was at war, the game's own hook complains about `scope:winner`. `errorlog.py` expects that message.
- **A run clears the folder of its name in `.run/results`.** Copy a save elsewhere before reusing a name. The saves in `world_1` (years 2–76) were made with older rules of growth, disasters and faith opinions: start the full run from year 1, do not continue it from them.
- Build `fu_sim` before a run, and not while the game is loading it or somebody is playing it. `build.py` refuses a mod that a running game of ours was started with; it does not know about a game started from the launcher. `validate.py kinds` builds `fu_play` too. Run one game at a time: all runs use the same user folder.
- The full run: `python tools/long_run.py world_1 --mods fu_sim --last 1337 --step 200 --saves "2|26|51|101|151|...|1301|1337" --option=-seed --option=1`. It closes the game every 200 years and goes on from the last save, which frees memory; `--resume` goes on after an interrupted run. From year 1000 on it makes parts of 50 years by itself: with 100 years in a part the game reached 12.9 GB and was stopped twice while it wrote the last save, so 100 years were played twice. **Exit code 0 of a command with `| tee` says nothing**; look for `"parts"` in the last line. Do not build `fu_sim` until it ends: every part loads the build again, and `validate.py goods` builds it too.
- While a game of a late century runs, do not read a large save: the memory guard stops the game (it happened twice).
- What it needs: 9.7 seconds a year in the first century, 18 in the second, 25 to 27 from year 500 on, 7.0 hours to year 1101. Saves grow from 32 to 565 MB. Have 40 GB of disk free and close other programs.
- **Without internet a run goes on, but a new start does not:** Steam opens a window about cloud saves and waits for a click. A script that restarts the game after a stop cannot get past it. With Steam switched to its offline mode beforehand there is no window: one start and two restarts went through on 27.12.2026 (the internet itself was still on).
- `debug.log` has one line `FU_STATE` a year, the quickest look at a long run. It counts the people inside countries; `accept` counts everybody, about 10% more.
- Reading a save of 500 MB takes about 2 minutes and several GB of memory. Read them one after another; `accept --trend` holds three at once.
- The world of the long run (seed 1, `mixing: 10`):

| Year | 101 | 301 | 501 | 701 | 901 | 1101 |
|---|---|---|---|---|---|---|
| Countries | 1033 | 1804 | 1725 | 1563 | 1698 | 1743 |
| People, millions | 71 | 146 | 202 | 106 | 139 | 208 |
| Empty land, % | 66 | 45 | 44 | 62 | 54 | 39 |
| Advances, median | 4 | 18 | 32 | 48 | 62 | 63 |
| Towns and cities | 0 | 0 | 25 | 76 | 221 | 405 |
| People of another race than their country, % | 17 | 32 | 37 | 42 | 44 | 47 |
| Of another faith, % | 8 | 18 | 21 | 14 | 13 | 10 |

- All 12 races were alive at the end, the smallest are vampires (0.4%) and trolls (1.0%). No country had more than 1.3% of the people. In all 1125 years: 1223 collapses, 47 great cataclysms, 36 pandemics, 15 schisms.
- Land with a new owner in 25 years: 18% in 51–76 and 25% in 76–101; in the trial without mixing it was 7.8%.
- Change one number at a time in `data/simulation.yaml` and look at `quick` first (7 minutes), then a century (18 minutes). `quick` shows that a rule works, not how often it will at real rates.
- Settling is quick at first and then steady: 960 `EXPAND` in the first 25 years, then 330–480 in each following 25. By year 101 countries own 2774 of 20,893 locations, with a median of 4 and at most 23.
- `accept.py` can be run on any save. Before 1337 it fails on people, technology, empty land and necromancers; that is expected. Use `accept --trend` there.
- A settlement of 1–5 thousand people grows by about 2% a year, a full location (10 thousand and more) by 0.2%. Without great cataclysms a model of the settlement gives only about 10% empty land in 1337.
- The game has its own replay, the Campaign Timeline (button in the right panel). By its description it shows how borders and rankings changed; every save keeps data for it in `timeline_manager`. Not yet seen working on our saves.
- To play from a save of a run: `-loadsave NAME` with our `-userdir`, without `-handsoff` and `-nographics`.
- A vanilla country knows 62 advances in 1337, not the 17 that `starting_technology_level` suggests.

- **Results of 26.12.2026.** The full run 1–1337 took 10 hours in 8 parts and ended with 780 million people and 2305 cities, because the discounts of the young world let cities snowball. The years 1201–1337 again with disease growing with the population, shrinking towns and fading discounts: 421 million people, 684 cities, 951 towns, 75,329 building levels, tax base 34,336 (vanilla in 1338: 355 million, 265, 751, 49,404 and 12,671). No further tuning before the peoples of 5.7b (author).
- **Results of 28.12.2026: the history of 5.10.** Years 1 to 1337 with one set of rules, 15.1 hours in 12 parts, about 2 of them for years that were played twice; 12.9 GB at the peak, no gap in the log, Steam offline. In 1337: 1732 countries (643 with one place, the largest 2.3% of the people), 483 million people (123% of vanilla; after year 300 on average 388 million inside countries, above 120% in 42 of 1038 years, so the author raised the limit to 130%), 48 of 49 races with a country, 652 peoples, 54 faiths, 32% empty land, 125 markets, 614 cities, 720 towns, a median of 63 advances, tax base 38,433 (vanilla 12,671). Reach 62 on average, 10% of the land without any, control 0.38. In the whole history 13,000 wars (87% moved land or made a subject within ten years), 83 great cataclysms, 9 schisms, 14 heresies, 3089 vassals, 1045 fiefdoms. Table (people inside countries, millions):

| Year | 101 | 301 | 501 | 701 | 901 | 1101 | 1301 | 1337 |
|---|---|---|---|---|---|---|---|---|
| Countries | 871 | 1454 | 1369 | 1591 | 1697 | 1718 | 1749 | 1732 |
| People | 108 | 379 | 362 | 379 | 440 | 489 | 430 | 474 |
| Owned places | 9408 | 13987 | 12091 | 13438 | 13936 | 14243 | 12772 | 14173 |
| Awakened faiths | 1 | 7 | 13 | 22 | 24 | 27 | 32 | 32 |

- **What only this history showed.** The game saves at the end of the first of January, so the events of that day belong to the part before the save; `join` had dropped them. A former ruler or a regent can live in a society without land. A society can outlive its people when that one merges into another. Land settled after a cataclysm brings tribesmen, whom the game itself does not turn into peasants fast enough: 5% of the people in 201, 42% in 1337; with the new rule 42% became 31% in 20 years (`settle_try`). Survivors founded 1300 to 1600 societies without a limit.
- A `yes` in our YAML is `True` in Python; `blocks.static_modifier` writes it as `yes` again. The habit of taking slaves (`auto_slave_raid`) did nothing in the history until 28.12.2026.
- **First 200 years with peoples and separatists (26.12.2026).** 54 minutes, as long as without them, no gap in the log, 5.4 GB. In year 201: 1734 countries, 410 million people, 580 living peoples of 827 that ever were; half of them have more than 220 thousand people. The ten largest countries have 11.5% of the people (7.9% in the old history), 10 have more than 100 locations (7), and nothing collapsed by chance.
- **200 years with 50 races (`m5_seed1_part1`, 27.12.2026).** Year 201: 1774 countries, 496 million people, all 50 races, 312 peoples, 38% of the people of another race than their country. The run still had court languages the game refused. Other work on the computer made it 40% slower; measure speed with nothing else running.
- Land out of reach is common: in year 201 266 countries have three or more places below 5% control in one area, 425 such pieces in all. The chance that a piece leaves therefore decides the size of countries. With 3% a year, and 15% in a weakened country, 14 pieces a year left and the ten richest fell from 14% to 9% of the tax base; with 1% and 5% about 5 a year left, and they rose from 11% to 13–17% within 20 years. Two thirds of the separatists leave a country struck in the ten years before.
- In year 201 there is no town in the world, with or without the peoples; the first come around year 400. So `RANK` lines are missing in short runs. The hook works: tried with a town founded by a script.
- The game fills courts mostly with men. A law that only lets women rule needs grown women at the court, or the throne stays empty and a regency without an heir never ends. `fu_crown_women` sees to it once a year.
- A revolt that wins takes the tag of its country without a word in the log, and two countries of a save can have one tag. Match countries by `fu_life` in the variables of the save, never by tag. The game also goes on for some days after the last save, so leave out what the log says later than that.
- Two arguments of a scripted effect side by side in a log line (`$what$ $way$`) lose the space between them.
- `location_rank = location_rank:town` is also true or an error for seas and wasteland, which have no rank. The first rule for shrinking towns made 7700 of them into towns. Ask `is_ownable = yes` first.

### Countries that do not live by land (5.9)

- `create_building_country_in_location` and `create_army_country_in_location` work only in a place that has an owner. A country for empty land is made in the capital of another one, then `change_country_type` and `set_capital`.
- **A society of pops can be made during the history,** although no effect does it at once: a building country, `change_country_type = pop`, `set_capital`, then `change_pop_owner` for the people. 336 of them made on the first two days had their people a year later. A save keeps `owner` of such people, and `type` of a country: `location`, `pop`, `building`, `army`.
- When script gives the land of a society to a country, its people stay with the society, 297 thousand after 15 fast years; those of land that its country left stay with that country. `change_pop_owner` is no way out: that owner stays for good, also when the land is conquered. What works is a split of all of them into another class (`fu_join_country`). The emptied group is still there that day and takes in whoever becomes of its class.
- A country of the type `army` falls on its first day without an army. The setup needs units in `27_armies.txt`, script `create_sub_unit_with_owner`. The government `steppe_horde` has no footmen.
- An army country without land starves: five of them on empty land had 9% of their strength after a year and were gone in ten. With five places of empty land all five lived ten years, but their manpower fell by 0.05 to 0.12 thousand a month, and they withered; `fu_hosts.txt` hires men for gold.
- An army country that owns land is `Real` and lies in the same lists as the others. Societies and countries of houses have `num_locations = 0`, so our rules pass them by.
- **Idle banks and leagues (28.12.2026).** Two of three banks and two of four leagues opened nothing in ten years of 1337. The yearly rule of `fu_houses.txt` had left the banks out, and both leagues lay in subcontinents where every area with a great place had a house already (27 of 27 areas in one). Now a bank opens an office when it has more than 300 gold, up to 30 offices, and the search goes on from the subcontinent to the continent. In ten years (`play_2`) the banks grew from 3, 2 and 2 offices to 13, 10 and 8, and kept about 300 gold; the leagues from 27, 13, 13 and 6 houses to 36, 22, 23 and 10. No full history was made with it.
- The game trades and pays for a league of the AI but opens no houses for it in ten years; `fu_houses.txt` does it. In a world of 15 years no place had 30 thousand people and no league found room; test houses on an older world.
- A country of houses may exchange its reform, so it is known by a variable in script and by its houses in the export.
- An argument of a scripted effect is one word or number. A block, as in `units = { value = … }`, silently breaks the effect.
- The number of slaves does not grow by itself while the other people multiply: in 30 years of the young world peoples that take slaves fell from 7.6% to 4.3%. Hence the raids of `fu_kinds.txt`.
- A person can move to a society, whose persons are not exported. The build of play stopped at the marriage of one.
- Tribes cannot have the privileges `manorial_courts` and `elaborate_court_ceremonies`.
- Vanilla in 1337: 453 societies (median 5 places), 150 countries of buildings, 145 of them clans of Japan, 33 hordes of the type `army`. Tribesmen are 19.7% of the people (62% in tribes, 25% in hordes, 9% in settled countries, nearly all on empty land), slaves 7.5% (in 275 of 1566 countries).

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
- **The game puts up buildings of its own at each start. This is a harmless feature of the game, and we leave it as it is (author, 28.12.2026).** The export gives 25,175 buildings, day two has 57,425: 25 kinds of the estates (noble courts, mansions, toll castles, shrines and others) and the four kinds of village (market, fishing, farming, forest). The engine does it: `on_game_start` builds nothing, no script names noble courts or noble mansions, no setting stops it, and the setup of vanilla has not a single noble court either. The new estate buildings stand nearly empty for at least ten years, the villages have workers. Clearing them on the first day with `destroy_all_buildings_of_type` works (tried in `play_3`), but it takes away 11 million places of work in villages and all rotten boroughs, which give seats in a parliament.
- **Half-spread institutions:** `08_institutions.txt` takes any number for a complete institution. So the setup names only the complete ones, and `fu_play_start` gives the others their progress with `change_institution_progress = { type = institution:X value = N }`; 17 values in 1337, all exact on day two.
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
- **A world of 1337 is much larger than the trial:** `world.json` 75 MB, 62,444 persons, 1803 countries. Extraction takes 2 minutes (one of them for reading the save), the build 80 seconds, the start of the game 70 seconds and 4.9 GB.
- What only the large world showed: land status `colonized` (our `colony`); reigns in the save that end before they begin; a crash from the subject type `colonial_nation` in `12_diplomacy.txt`; and one person of 62,444, `fu_c_167799481`, whose key the game took for a word of its own (`Unexpected token: name` at the next line, and the person is lost). `compare` reports such places, the number goes into `unlucky_persons` of `data/play.yaml`.
- **Names after the history:** `placenames.make` names the places, then `tools/worldnames.py` lets `tools/facts.py` and `tools/naming.py` name countries, peoples and faiths once for each world. `python tools/worldnames.py --seed 1 --report names.md` writes all names with their reasons. `fu_sim` keeps the names of year 1.
- **Russian forms of a country** are not in its name. The texts call `Custom('CL_GEN')`, `Custom('end_fem')`, `Custom('predlog_vvo')` and others, 19 blocks in `customizable_localization/ru_EU5_custom_loc.txt` that look for the tag. Our file of the same name has our tags instead. A country without an entry becomes "державы X" and feminine. Not seen in the game yet.
- `CL_tt` in that file is the number of the country, for tooltips and clicks in Russian texts. It is the place in `setup/countries` after DUMMY, PIR and MER, checked in a save. So the order of `fu_countries.txt` and of the forms must be the same.
- The Russian `_ADJ` of a country is a stem with a capital letter (`Шведск`), the game adds the ending. **The `_ADJ` of a faith and of a pantheon is a whole word** ("Орвимаитская"), because the map writes it bare. The stem is in `fu_creed_<number>`, and `tools/endings.py` lets the texts of the game ask for that.
- **What the start sets by itself and the export has to put right:** gold; the levels of the raw-goods works (`works`, from `max_raw_material_workers`): without them 29,744 levels became 23,667 in other places. At loading a place gets levels for a tenth of its peasants (`RGO_LOAD_TIME_*` in the defines), and workers beyond that turn into peasants of the first people of the country, so `playworld.without_surplus` writes them as peasants of their own people. Raising the two defines to 1 is worse: 95 instead of 33 million workers; and the rights of towns (`townrights_manager`, kept as `rights`).
- **Works of art at the start.** `11_art.txt` takes a work without a `key`, and the game then makes up its name; a key gives it a text of ours (7.1). Only 4 of the 211 artists whom the save names are among the exported persons, so nearly all works have no artist. On the second day all 17,264 were there; vanilla has 161.
- **The bonuses of Earth are gone.** `location_templates.txt` of the game gives 105 places one of 45 modifiers for a good (`milan_weaponry_base`, `potosi_base`). `simworld.location_templates` drops them for the history and for play. The world of 1337 grew up with them. One more, `skane_herring_market`, is given only in the events of Denmark.
- **Another history for the world to play** (2.1.2027: `world_2` for `world_1`): change `run` in `data/play.yaml`, then extract, build, compare. Two things in the repository belong to one history and have to be looked at again: `unlucky_persons` in `data/play.yaml` (`compare` finds new ones), and the descriptions in `worlds/1/gods.yaml`. Their test finds a god that is named without a tie or strong feelings, but not a friend who has become an enemy: compare the feelings of every pair by hand. Two of 27 had to be written anew.
- **`export.py compare` can fail by chance.** It allows no change of an owner, but the computer acts on the first day: in one start of three with nearly the same build a country made a vassal of one of its places (Tanjin, owner `AAA00`). Look whether the new owner is a subject since 1337.4.2 before you search for a fault.
- **To follow one place through a history** read the saves of the run as a stream, not with `worldread` (a minute and little memory each, also while a game runs). The number of a place is its position in the list `locations={` near the top of the save. Its entry is under `locations={`, indented by two tabs, and has the rank, the levels of raw goods, the people by kind and all owners with dates (`ownership_history`, `---` is nobody). The buildings are in `building_manager`, which comes before it. A place that loses its owner loses its buildings, but not its rank.
- **To test a rule for a rare state** start from a save of the long run that has this state: `segment.py NAME --mods fu_sim --months 25 --load SAVE`. The save takes the rules of the new build, except what is given at `on_game_start`. Two years from 1251 or 1321 take 4 to 5 minutes. Each save has about 1 GB, so delete them after the count.
- **Cabinets.** The setup has no notation for them, so `fu_play_start` seats the ministers and sets their actions. Vanilla never uses `set_cabinet_action`; the form that works is `random_cabinet = { limit = { cabinet_member ?= character:X } set_cabinet_action = { type = cabinet_action:develop_province target = location:Y.province } }`, with the target flags of the action's own file. On the second day 3,422 of 3,432 ministers sat and 2,567 of 2,585 did what they did before. Not carried over: `change_societal_values` (357 ministers; no name for the value was accepted, the action then runs without one), the fight against rebels, and how far an action had come.
- **Mentality of a country** (`ai_personality` in the save and in the setup). The history draws one at random for each ruler and spreads the kinds evenly; the export forgot it, so on the second day 1,730 of 2,197 countries were `ai_balanced`, and about half of them still after ten years. Now `10_countries.txt` has it, and the rule `ai_personalities_random_per_ruler` leaves it alone: on the second day 1,726 of 1,732 countries had that of the history. Societies, leagues and the like get theirs from the game (nearly all `ai_cautious`).
- **Cities without buildings in 1337** (37 of 598, such as Kotri) are places that a great cataclysm emptied: tribesmen were left, more than 30,000, so the rank stayed while the buildings went. Without an owner tribesmen no longer count: in a run from 1251 Kotri became a town in January 1252 and a village in 1253, and the cities without an owner went from 15 to 1. The world of 1337 is older than this.
- **Why 60% of the owned places have no level of raw goods in 1337** (8,493 of 14,173, vanilla nearly none). Land without an owner loses one level a year, and settlers after a cataclysm start from nothing; the computer then hardly ever builds the first level again. Of the places that were never without an owner 3% have none, of those that were so after 1101 73%, before 1101 36%. Example: Ndele had 11 levels, all with workers, in 1101; the great cataclysm of April 1154 emptied it, its country came back in 1177, and in 1337 it has 212,000 people, 173,000 peasants without work, control 48%, market access 65%, and no level. The discount of the young world (−50%, as for buildings) is gone by year 900, so it does not help there.
- **The game can write its own texts into the log,** without a screen: `debug_log = "[THIS.GetCountry.GetLongNameWithNoTooltip]"` in a file of `../fu_play/in_game/common/on_action`, hung on `monthly_country_pulse`, and `segment.py --setting 'System.language="l_russian"'`. A name with a tooltip comes as `TOOLTIP:COUNTRY,693 L; Name!!`. The next build removes the file.
- To find what crashes a start: empty the files of `setup/fu_<seed>` one after another (`diplomacy_manager = { }`). One start is about a minute. The log ends too early to help, because the last lines are not written out at a crash.
- **Power in 1337 against vanilla in 1338:** the largest country has 1.3% of the people (China 23.3%), the ten largest 9.8% (45.8%), the hundred largest 45.9% (72.1%). Tax base: 3.1% (4.6%), 15.1% (16.9%), 65.1% (51.8%). 5 countries have 100 locations or more (15).
- One unread person breaks far more than itself: marriages name persons by their place in the file, so 506 of 669 were lost behind person 33583896. Look at `unlucky_persons` after every new export.
- `validate.py setup fu_play` writes the mod folder anew. Started together with the game, it made the game load half of vanilla and crash (26.12.2026).
- The world of year 233, the first one with peoples, passes `compare` in full: race off by 0.26%, all 669 marriages.
- The setup loads `suppress_no_pops_error` of a culture without a complaint, but the notice about cultures without people stays: about 1020 lines at a start, harmless.
- **The map writes the bare name of a culture, a group or a language.** In vanilla that is a Russian stem ("Шведск"), and about 1100 texts add the ending. Here the names are whole words ("Нагорнооркская"), and `tools/endings.py` rewrites those texts: a people has its stem in `fu_stem_<number>`, found by `Localize(Concatenate('fu_stem_',X.GetKey))`, because the key of a culture in the game is its place in `fu_cultures.txt`, counted from 0. Groups, languages and dialects have no key for texts, so there the noun goes first: языке «Оркский». Checked in the game for all 1774 countries of year 201.
- World 1 was made anew with 50 races and 800 countries (5.5a, 26.12.2026). Saves and exports from before belong to the old world: the export of year 233 is built with the code of commit 636bc33, not with today's.
- World 1 was made anew again with 400 countries and about 160 peoples (27.12.2026). The export of year 801 belongs to the start before that; its files are in `.run/world_1_of_801` and `.run/world_801.json`. **Build it only with the code of commit dd1bccb:** since the homes of special goods 17,847 of its raw goods differ from today's map, and the unique places and rich deposits would land on the wrong ones. In year 101 of a trial 91% of a people lived in one subcontinent (66% before); the world had 787 countries, 8,214 places and 93 million people against 1,072, 9,563 and 103, about eight years behind.
- **Control in the game:** at most 75% from the reach of the capital, 20% for a core, 20% for the capital itself, 5% more or 10% less by integration, up to 10% less for unhappy people. So a core has 10 to 20% at any distance. In the history integrated land and cores give nothing since 27.12.2026 (`loose_cores`), so 5% control means about 7% reach, less for unhappy people and after a disaster. A save keeps `proximity` (0 to 100) only where it is above 0. Before the change the capital did not reach 42% of the owned places at all in year 801, and 29% in year 101.
- **Vassals of the AI:** it releases an area of 6 places or more when it has more provinces to integrate than 4 for each member of the cabinet (`AI_MAX_PROVINCES_TO_INTEGRATE_PER_CABINET_MEMBER`); control plays no part. 35 of 231 vassals of the years 1–801 were born that way, the others were beaten or talked into it.
- **Capitals (2.1.2027).** In a war the game moves a capital away from the enemy and often leaves it there: in `world_2` 80% of 16,080 moves came within 5 years of a war and a third went back to the seat before. In 1337 only 31% of the countries with 30 places or more were ruled from their largest place, and 46% had a town or city of higher rank elsewhere (vanilla in 1338: 40% and 17%). Since then `fu_choose_seat` lets a country in peace move to a core place worth 1.5 times as much. A probe from 1301 to 1337 gave 62% and 30%; 215 capitals moved by the rule, none of them twice in one country. Few capitals of large countries are towns still (35%, vanilla 74%), because our towns are fewer. The reason of a move is the last word of its `CAPITAL` line.
- **Characters do not explain why our countries fight less (2.1.2027).** In 1301 to 1337 `world_2` had 42 ordinary wars (`NORMAL_WAR_NAME` and `AGRESSION_WAR_NAME`) per 100 countries and century, vanilla from 1338 to 1362 had 117. The rule `ai_personalities_random_per_ruler` looked guilty: an aggressive country begins 0.87 wars a century, a cautious one 0.16. But the same 36 years with every country `ai_balanced` and vanilla's rule `ai_personalities_historical` gave 253 declared wars instead of 266 (one run each). The cause is still unknown. One probe says little about people and the number of countries: a pandemic takes up to 100 million, and one month of a disaster can leave 200 countries without land.
- **Land or vassal:** in a peace the AI counts the whole loser as a subject at 0.8 of its worth, 1.2 times that for another main culture and again for another faith, and 1.5 times if it has too much to integrate already (`PEACE_MAKE_SUBJECT_*`). Reach plays no part in it; its wish for land falls with the distance to its capital (`AI_CONQUER_DESIRE_CAPITAL_DISTANCE`). A core adds 100 to that wish, which is also its limit, so a country fought again for land that had left it. In the years 601 to 801 of the first world 1: 2,140 wars, 13,560 places taken, 186 vassals; 83% of the wars moved land or made a subject, 7% were between the same two within 20 years.
- **The rules of 27.12.2026 over a century** (`start_reach` against `start400`, year 101, one run each): owned places without any reach 7% instead of 29%, mean reach 60 instead of 38, mean control the same (0.37 and 0.36), because cores give none now. 40 separatist countries instead of 84, 291 wars instead of 375, no vassal by war in either. Advances: median 3 instead of 2, spread 1.3 instead of 0.9, at most 8 instead of 6. Countries 760 and 800, people 88 and 94 million. Great cataclysms begin in year 200, so none is in it. The run took 19 minutes.
- **Resistance to diseases** belongs to each group of people and each disease (`disease_outbreak_manager` in a save, 1,000,000,000 = 100%). Survivors get it, at most 60%, and it leaks away: 0.07% a month for smallpox, 0.2% for influenza and measles. In year 801 smallpox was known to 10% of the people with a mean of 24%, the others to less; over the whole world 2.5% at most. Advances give a few per cent. The pestilences of our script (`fu_kill`) do not ask for it.
- The game makes a core of a colony within a year if its people are the country's own, and never of another one: at 100% it stays a colony. Conquered land goes on by itself from 100% to integrated and, with the right people, to core. `change_integration_progress` counts in per cent.
- To force a rule once, put an on_action with `trigger = { current_year = 3 current_month = 3 }` into the built `fu_quick` and run it with `--old-build`; saves on both sides show the effect in three minutes.
- `segment.py` does not build. After a change of `mod_src`, `data` or a generator run `validate.py setup fu_sim` first; since 26.12.2026 it stops when the build is older. Before that, 30 years were run on old rules for nothing.
- An institution opens its advances at once when the game starts, also those that the history kept closed. So only the subcontinent of its birthplace starts with Meritocracy (`home_only` in `data/play.yaml`); checked in the game: 99.8% of the advances agree with the export.
- Do not run `export.py build`, `validate.py setup fu_play` or `validate.py build fu_play` while the game is reading the build.

## Removing vanilla content

```
python tools/vanilla.py                     what is removed and rewritten
python tools/vanilla.py --show in_game/common/casus_belli/ilkhanate.txt
python tools/vanilla.py --bare              names of removed things without a prefix
python tools/build.py fu_sim --categories world,religion
python tools/removal.py                     one category after another, the game started after each
```

- `change` and `replace` in `mod_src/common/vanilla.yaml` alter single statements of the game's files and fail when the old text is gone. `errors` there makes scripts of the game ask with `?=`, which is "no" for a thing that is missing instead of a line in the log.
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

## The gods after 1337

```
python tools/build.py fu_play          the build; tools/godplay.py writes what differs from world to world, mod_src/play has the rest
python tools/build.py fu_trial         a layer above it that makes things happen early (tools/trial.py)
python tools/segment.py gods --mods fu_play fu_trial --months 33 --saves "1338|1340" --old-build
python tools/validate.py pools         also favour, modifiers --religion; they read the run "gods"
```

- **A god cannot hold variables,** so its numbers are in global maps with the god as the key. The name of a map cannot be an argument, and a line of `debug_log` sees only its own scope and global variables.
- **`$argument$` inside a quoted string is not replaced correctly.** Write `var:fu_$what$_year` without quotes.
- `pow = 0.5` gives a square root in a script value.
- `yearly_country_pulse` is spread over the year, about six countries a day. `weather_monthly_pulse` comes once a month for the whole world, before the countries; the game starts on 1 April, so the first year has nine months.
- `on_reform_change` also fires while the world is set up, before `fu_under_way` is there.
- A generic action of the type `religious` wants a religion as its recipient, and `show_message = no` or message types of its own.
- **Do not add script that asks every country about every known country each year.** The gods made a day of the game slower, from 0.09 to 0.12 seconds at worst.
- **A script can press the button of a generic action:** `fire_generic_action = { type = x actor = … recipient = … target = … }`, and ask first with `can_do_generic_action = { generic_action = generic_action:x … }`. The word is `type`, and `actor` has to be there.
- **The size of a raw good:** `change_max_raw_material_workers` adds levels that are built (`rgo_level`). The maximum moves with a location modifier `local_max_rgo_size`, given with `size =`.
- **A duration cannot be a formula** in `set_variable`; write a ladder of `if`s (`fu_start_task_time`). In `add_location_modifier` and `add_country_modifier` a script value is read.
- A holy site made today is not in `every_holy_site_in_country` of the same day.
- `marry_character_ignore_blocks` does nothing for a person who is not `is_eligible_for_marriage`.
- Every static modifier needs the texts `STATIC_MODIFIER_NAME_x` and `STATIC_MODIFIER_DESC_x`; a price needs the modifier type `<price>_cost_modifier`.
- `on_road_built`: the scope is the country; `on_building_built`: the building; `on_loan_repaid`: the country, with `scope:target` the loan; `on_ruler_death`: the country, with `scope:old_ruler`.
- **One bracket too many spoils everything that follows in the folder,** and the game starts all the same. `tests/test_castbook.py` counts the brackets of every file; run it before a run of the game.

What to try the parts of M6 with (run name, trial layer, months; then the command of `validate.py`): `miracles` fu_trial 36; `casting` fu_trial_casting 12; `whims` fu_trial_whims 11; `mighty` fu_trial_mighty 30; `sites` fu_trial_sites 17; `weather` fu_trial_weather 17; `demands` fu_trial_demands 20; `deeds` fu_trial_deeds 20.

More facts from the second half of M6:

- **`root` is not set in effects called from `weather_monthly_pulse`.** Use saved scopes, or a hidden event to make a country the root. A hidden event needs a title too, or the log complains.
- **A `$argument$` inside a quoted expression loses its `|`:** save the scope first and write `"global_variable_map(fu_power|scope:x)"`. A map has no entry for what was never put there, such as the opinion of a god about itself.
- **One wrong expression in an event file destroys every event after it,** and a file has one `namespace`.
- Calling a scripted effect with an argument that it does not use is an error; then it is called with `= yes`.
- `any_`, `every_` and `ordered_active_estate` give the kind of an estate, `random_estate` and `ordered_estate` the estate itself. `random_possible_privilege` needs the estate. `"estate_satisfaction(estate_type:x)"` fails where there is no such estate: ask `country_has_estate` first.
- A number on the left side of a comparison is not safe. `chance =` rounds a local variable down (`tests/test_simscript.py` looks for it).
- A province is no scope any more once its last place is gone: `?=`.
- Prestige does not go below 0. A new regiment or ship has no men, and `navy_size` goes by the men, so count units.
- A cabinet action needs the texts `_action`, `_active`, `_action_progress`, `_action_progress_wordier`, `_action_progress_long_wordier` and `_action_progress_tooltip`.
- A flag that is called like a word of the game prints as that word ("Ducats", "Law").
- **Situations:** the format is in `common/situations/readme.txt` of the game, the window is `gui/panels/situation/<name>.gui` of the type `situation_panel`. Ours only show; the work is done by monthly or yearly pulses. Buttons in a window call `scripted_guis`.
- **Customs are the religious aspects of the game.** Window and actions are its own; `mod_src/common/vanilla.yaml` (category `customs`) puts our prices, slots and conditions into `general_religion.txt`. The number of slots in a religion does not change with time, so the trigger `fu_custom_slot_free` counts the years.
- **Later customs** (`data/later_customs.yaml`): each has an advance `fu_cu_<key>_advance` (`custombook.advances`). Its `potential` asks for faith and race, its `allow` for the past; `visible` of the aspect asks only for the advance. An advance of the game with `allow_children = no` cannot be its parent. Who it may stand beside is asked in the actions (`fu_custom_fits`, `fu_custom_makes_room`), not in the aspect, or it could never take the place of a custom of its own sphere. `fu_lived_<what>` on a country remembers for 100 years.
- **The game raises one levy from a pop,** the strongest that it may use (`levies/readme.txt`). A levy of a few strong units takes the place of all infantry of that class. For some guns make a unit with a `limit`.
- **The name of an estate** is the first text in `customizable_localization/estates.txt` whose condition holds, so ours stand before those of the game (`tools/bloodbook.py`).
- **Before a run of 100 years (about 1.5 hours) look at the first 20 in its log,** and try other numbers in `experiments/rewards/pools.py`: it repeats the run in seconds.
- A trial layer that gives the gods power spoils every count of the pools; only a run of fu_play alone is good for it.
- **A policy whose `allow` is false is taken away the next day,** so a pause between changes must let the present policy through. On the first day of the game every law that is given by script is taken away.
- `has_law` and `has_trait` want the bare name; with `law:` or `trait:` they are errors.
- `"spy_network(this)"` inside an iteration reads the outer scope: save the scope first. `every_spy_network_built_in_us` knows only networks that are being built at the moment.
- There is no light ship in the first age. `create_sub_unit_of_category` then does nothing and says nothing (`fu_launch_a_ship`).
- Armies are nearly empty in peace, so compare `total_population`, not `army_size`.
- `marry_character` works with a condition `can_marry_character`.
- A border of a republic of necromancers: its citizens are undead, its main culture is not. Ask for the faith as well (`fu_of_the_dead`).
- While the game runs only about 1 GB of memory is free: at most one Python that loads the export.

More trials: `events` fu_trial_events 20; `deeds` fu_trial_deeds 17; `ai` without a layer, 30; `pantheons` fu_trial_pantheons 14; `crisis` fu_trial_crisis 73; `necromancers` fu_trial_necromancers 74; `vampires` fu_trial_vampires 20; `customs` fu_trial_customs 17.
