# Known issues

Problems found but not solved, and things not yet checked. When one is solved, move the lesson to [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md) and delete the entry.

## To solve

| Issue | What was seen | Stage |
|---|---|---|
| **The history after year 101 has never been run at real rates** | The full run was replaced by one of 1000 years with more mixing (PLAN, M5). Great cataclysms start in year 200, and collapses, schisms and necromancers have hardly been seen at real rates: the 100-year trial had 0 collapses, 0 schisms, 1 heresy and 0 necromancer republics. They were checked only in the sped-up build. A model gives about 260 million people and 30% empty land in 1337, but nothing has confirmed it. Expect to tune `data/simulation.yaml` in 5.8 | 5.9, before the final export |
| No towns and almost no burghers | In year 101 all 2774 owned locations are rural and burghers are 0.01% of the people (0.6% in vanilla, with about 1000 towns and cities). A town needs `city_building_advance`, which nobody knows by then; 1690 locations already have the 5 thousand people it takes. Check in the first save after countries learn it that the AI really builds towns. If not, script has to (`change_location_rank`), or the world of 1337 has no cities to export | 5.9, before the final export |
| Civil wars grow in number | 20, 74, 120 and 167 in the four quarters of the 100-year trial, while the number of countries stood still at about 600; one country had 18. Our rule starts only from 8 locations and most countries have about 4, so most of them are probably the game's own; the log does not tell them apart. They may fill the log and the chronicle, and stop large countries from forming | 5.9, 4.4 |
| Small races shrink | From year 2 to 101 kobolds fell from 8.6% to 5.7% of the people, dwarves from 8.6% to 6.1%, ogres from 2.0% to 1.0%. No race takes over (humans 24%, goblins 19%, orcs 16%), but at least 10 of 12 must be alive in 1337 | 5.9 |
| Schisms start far from their condition | A pantheon is made of friends, so its worst pair starts at a mutual `R` of 13 to 44 (middle half of 1000 worlds). SPEC 8 needs −40 on one side, so the game has to spoil relations by 50 points or more. At real rates the trial had no schism in 100 years | 5.9, M6 |
| A schism is prepared for one pair of gods only | Successor faiths and their leaders are fixed by the generator (`rift` in `world.yaml`). The condition in SPEC 8 says "two of them", but the crisis can only use that pair. About half of the pantheons (3.9 of 7.5) have a single possible leader and no pair | M7 |
| Esoteric gods among gods they dislike | A lone esoteric god is put into the best pantheon available, which may still be a bad one. In 1000 worlds 153 of 1306 have a mutual `R` below 0 with a companion, 15 of them −40 or lower. The schism condition of SPEC 8 can therefore be true at the start because of a god who may not lead a faith | M7 |
| Countries of one race ally and survive more often | 66 alliances against 11; 176 countries left against 112. One run of the probe world, not measured again since | M6 |
| Trolls live in places that do not suit them | Only about 57–70% of their countries stand on land from their list of preferences; the other races have 88% or more. `python tools/spawns.py` prints the numbers | M7 |
| Necromancers come late | They may appear from year 60, with 5% a year, and in the trial there were none by 101. From year 250 a missing republic appears at once, so there should be five in the end | 5.9 |
| Some regions get poor food | The generator counts food locations, not how much food they give. In 25 years Persia fell from 430 to 309 thousand people (it grew from 442 to 454 on vanilla goods) and Tibet from 190 to 129 (185 to 140), without a disaster there. One run each, so chance is possible. If it repeats, the regional floor should count nutrition | 5.8 |
| Placeholder looks | Faiths have no icons of their own, and countries get random flags | M7 |
| The chronicle was not seen on the screen | The runs have no interface. The pages of the encyclopedia and the descriptions of countries load without errors, but nobody has looked at their length and layout yet | M6 |
| Countries without people of their own race | In 7 countries of the trial nobody belongs to the main race. All 7 were founded overseas (`SPAWN` with `overseas`), so the settlers are probably taken from a minority of the parent country while the race is that of the parent. The game reports it at the start and goes on | 5.4 |
| Patron gods are not in the build | `world.json` has the patron of each country and the power of the gods, but `fu_play` sets neither, and it has no scripts of the gods at all. They have to be set at the start, as `fu_play_start` does with gold | M6 |
| Buildings appear at the start | The export gives 633 buildings, and on the second day there are 2312: market and fishing villages, mansions, estates and others. The game adds them itself; how to stop it is not known | 5.9 |
| Institutions that are half spread are lost | The setup gets only locations where an institution is complete (50); in 143 others its progress starts from 0. The notation of a save (a number instead of `yes`) may work, not tried | 5.9 |
| Countries vanish quickly in play | 607 countries became 598 in the first 21 months; each of the 9 went whole to one neighbour, 30 locations changed hands. Not explained: `fu_play` writes no log of events, and a save forgets finished wars | M6 |
| Provinces share names with countries | A province is named after its most populous location, and that is often the first location of a country: 484 notices of `map.cpp`. A country born in play may take a name that exists already | M7 |
| Modifiers of races and lifestyles are first guesses | `modifiers` in `data/races.yaml` and `data/lifestyles.yaml`. Only checked to exist in the game | M6, M7 |
| Vanilla texts name what is gone | About 17,900 notices at each start (`language_names.cpp`) about names in removed languages, and one line for each unused vanilla modifier or religion icon. Harmless: they do not grow with the length of a run | M7 |

## Not explained

- `Scoped object of type 'country' is not valid (Country 'Country' (---))` with `Script location: <unknown>:0`: about 50 messages in 100 years, next to civil wars of hordes and pretenders. Runs without hordes do not have them. Harmless so far.
- One build of `fu_sim` crashed while loading, right after the messages of `building_type.cpp`. Conditions were half removed in it (empty `create_visible`, `has_special_status_in_international_organization = { }`), and `hre_buildings.txt` had lost its organisation. All three were corrected together and the crash did not return, so which one caused it is not known.
- The game crashed while loading when a year 1 bookmark used the vanilla folder `setup/1337`, with graphics. It happened once and was not repeated. Memory was also low at the time.
- With the flat modifier `global_pop_assimilation_speed = -10`, the orcs in a test group shrank from 10.4 to 3.0 thousand. We use the percentage modifier instead.
- After a `.gui` file is changed in a running game, its commands sometimes run again and sometimes do not.

## Not checked

- Whether the AI ever uses the game's own colonial charters. Our script does the settling, and every continent grows (America 143 to 418 locations in 100 years, Africa 70 to 346). The AI pays for charters only from a tax base of 100 (`AI_COLONIZE_TAX_BASE_THRESHOLD`), which matters for the played game after 1337.
- Whether the Campaign Timeline (replay) works on our saves. They hold its data, and a save of year 101 opened with graphics, but nobody has reported seeing the replay itself.
- Whether land emptied by a great cataclysm fills again when its 100–300 years are over. In `quick` it was still empty after 13–24 years.
- Whether general vanilla content that stayed (disasters, laws, casus belli, advances) works well without the historical part. Only errors were looked at, not what countries do.
- What our faiths lack without the removed parts: they have no religious aspects, schools, focuses, figures or holy sites, and actions that need those are closed.
- Whether a country can still change its race over a long run. None of 513 countries did in 100 years.
- Whether the texts in `data/` read well. The checks only see that both languages are filled in; the Russian and English wording needs the author's eye. Generated names can still match an ordinary word by accident.
- Whether the same `-seed` gives the same world over 1336 years, or after continuing from a save. Only 13 months were compared.
- Whether `location_modifier` and `character_modifier` of a culture work. Only `country_modifier` was seen working.
- Whether the block on assimilation holds for longer than 25 years, and against other bonuses.
- Whether several worlds with their own bookmarks can be shipped in one mod.
- How large `debug.log` can grow before the game cuts it: more than 28.8 MB.
- The game's console, opened by hand. Launch options were enough.
- The run time of the whole history. The trial took 8.2 seconds a year, which gives about 3.1 hours if the pace holds, but countries and people keep growing.
- Memory and speed of the "play" build with graphics on 16 GB of memory.
