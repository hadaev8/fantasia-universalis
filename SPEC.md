# Fantasia Universalis: specification

A fantasy mod for Europa Universalis V. Document version: 0.8, 25.12.2026. Corrected after milestone M0; the evidence is in [tests/M0.md](tests/M0.md). Version 0.7 adds the rules that the generator of M1 needed, version 0.8 those of the export (9.4, 10.2); all of them are **[P]**.
Canon source: "Фиксированные точки сеттинга.txt" (hereafter "the draft"). The full lists of races and aspects are kept there.
This is the working version of the specification. The Russian original, version 0.4, is kept in `SPEC.ru.md` as an archive.

**Labels**

| Label | Meaning |
|---|---|
| **[D]** | Decision by the mod's author. Only the author may change it. |
| **[P]** | Proposal that fills a gap. It stands until the author objects. |
| **[?]** | Technical assumption. It must be tested in the game during M0. |

All numbers, except those given in the draft, are starting values and will change during balancing.

---

## 1. What we are making

A total conversion on the map of Earth. The gods are real, feed on the emotions of mortals and compete for followers. Every world is unique: an external program creates the gods and religions, then the game's own AI plays through history up to 1337, and the result becomes the player's starting point.

### 1.1. Key decisions [D]

| Topic | Decision |
|---|---|
| Map | Vanilla Earth, fully populated |
| Generation | Hybrid: external generator, in-game simulation, export back |
| Delivery | The player receives finished, hand-picked worlds and does not need the generator |
| First version | Vertical slice: the whole path from generation to play; few races, lifestyles and crises, but all aspects |
| Aspects in v1 | All 114 |
| Gods | Active forces with power, relations and demands |
| Magic | A god has a finite pool of power; countries spend favour to draw on it |
| Shared pool | Countries of the same god compete for its power |
| Race and culture | Separate parameters: race uses the game's culture slot, culture uses the religion slot |
| Undead | One separate race; conversion erases the original race |
| Races in v1 | 12 classic races and the undead |
| Necromancers | Not a race but an ideology: undead and living citizens with a shared faith. Playable, present from the start; no new ones appear during a game |
| Vampires | Outcasts among the sacral states; they have no gods |
| Crisis in v1 | Pantheon schism |
| Intuitive magic | Postponed; in v1 it appears only in texts |
| History | Years 1 to 1337; technology starts from zero and reaches the vanilla starting level by 1337 |
| Languages | Russian and English |

### 1.2. Not in v1

Intuitive magic of the masses, the necromantic revolution, man-made plague, public apotheosis, playing as a god, races from groups 2–10, demigods, artefacts and anomalous places, a generator for players, a custom map, new 3D models.

---

## 2. Canon: rules that must not be broken

Every mechanic and every text is checked against this list.

1. The gods used to be people, and they hide it. The game **never confirms** this to the player directly: there are only hints, heresies and necromancer propaganda.
2. The gods are neither good nor evil; each is true to its aspects. They lie, withhold things and do not admit ignorance.
3. Almost all magic comes from the gods. Only necromancer states study mystical magic.
4. Mortal emotions feed the gods and do mortals no harm.
5. Healing is extremely rare. The gods say that epidemics, crop failure and old age are beyond them.
6. The afterlife is unproven; neither priests nor necromancers have proof.
7. Nobody knows the future exactly.
8. There are no angels, demons or parallel worlds. Nobody has ever seen a living dragon.
9. There are no half-breeds: a child inherits the race of one of its ancestors.
10. There is no single universal language.
11. In sacral states, undead and life extension are forbidden. Elves are an unexplained exception.
12. Necromancers in total are weaker than the sacral states.
13. Whether anyone has achieved apotheosis since the first generation of gods is unknown.
14. The fate of the founder of the necromancers' teaching is unknown.

All states lean towards theocracy, but monarchy is the most common form. About 20% are non-monarchies: city-states, hordes, orders and necromancer republics.

---

## 3. Mapping the setting to the engine

### 3.1. What EU5 allows

According to the EU5 wiki (some of its pages are marked as outdated):

| Need | Possible? | How |
|---|---|---|
| Create a country during a game | Yes | `create_country_from_location`, `change_country_name`, `change_country_flag`, `change_country_color`, `change_government_type` |
| Populate a location, change its owner | Yes | `add_pop`, `split_pop`, `change_location_owner`, `abandon_location` |
| Change a population's race or faith | Yes | `change_pop_culture`, `change_pop_religion` |
| Create a religion or god during a game | **No way found** | Only enabling a prepared one: `enable_religion` |
| Store state | Yes, but not on a god | variables on countries, on religions and global ones, lists, maps; `ordered_in_list`. The state of a god goes into a global variable map with the god as the key, or onto its faith |
| Write a log | Yes | `debug_log`, `debug_log_date` |
| Run the game without a player | Yes | launch options `-handsoff`, `-timed_handsoff <months>`, `-handsoff_save_at_dates`, `-loadsavehandsoff`; console: `observe`, `run_until`, `save` |
| Read the result | Yes | launch option `-force_text_save`; a save is read in about 5 seconds |
| Move the start date | Yes, according to the game files | A bookmark (`bookmark`) has its own start date, end date and world folder. Starting from year 1 works; `START_DATE` must be changed as well (10.2) |

### 3.2. Race and culture

For a population, script sets only culture, religion, type, literacy and size. There is no separate race parameter, therefore:

| Mod concept | EU5 object | What it defines |
|---|---|---|
| **Race** | `culture` | Biology: population growth, climate, terrain, appearance, language, names |
| **Faith**: gods and lifestyle together | `religion` | Whom people worship and how they live: craftsmen, horde nomads, traders |
| Faith family | `religion_group` | Shared pantheon |
| God | `god` | Aspects, miracles |

Example: peaceful northern orc craftsmen and southern orc nomads belong to the same race but to different faiths.

**Consequences**

- Race does not change through assimilation. `culture_locked = yes` does **not** ensure this: it only protects people who have not yet taken the owner's faith. Instead, every faith gets `global_pop_assimilation_speed_modifier = -10` in its `definition_modifier`. With it, races stayed put for 25 years while faith changed freely.
- After a conquest the AI may change its primary race with the vanilla action `change_primary_culture` (`generic_actions/culture.txt`): 5 of 600 countries did so in 25 years. Other vanilla scripts do the same: the subject types `dominion` and `uc_bey`, `lordship_of_ireland` and a few event effects. All of them must be removed or overridden.
- Faith, and the lifestyle with it, can be changed. An orc can adopt the elven lifestyle and remain an orc.
- To the engine, two orc countries have the same primary culture. In M0 such countries allied more often (66 alliances against 11 in regions of mixed races) and survived longer (176 of 300 against 112), but still fought each other and did not merge through unions. Splitting a race into "peoples" is not needed.
- In the interface, "culture" is renamed to "race" and "religion" to "faith".
- The cultural schism from the draft becomes a schism of faith.

### 3.3. Dormant faiths

New faiths cannot be created on the fly, so the generator prepares a reserve in advance and disables it with the date `enable = 9999.1.1`. Script enables them during a schism or heresy.

For each active faith **[P]**: 2 successor faiths for a schism and 1 heresy. Once a family's reserve is used up, no schism is possible in it.

What they contain **[P]**:

- **Successors, when the pantheon has two or more gods able to lead it.** The gods part, the lifestyle stays. The two leaders are the pair with the worst relations when the world is made; every other god follows the leader it likes better.
- **Successors, when only one god can lead** (a sole god, or one with esoteric companions). The gods stay, and each successor has a different lifestyle.
- **Heresy.** The same gods and lifestyle with a different teaching, one of six in `data/heresies.yaml`. Faiths of one pantheon have different heresies.

---

## 4. Gods

### 4.1. Aspects and budget

A god's budget in points: normal distribution, mean 2.5, deviation 0.6, limits 1–4 **[P]**. The mean of 2–3 points comes from the draft.

The price depends on the aspect's group and falls from 1 to 0.25 **[D]**. The exact values in between are **[P]**.

| Draft group | Aspects | Price |
|---|---|---|
| I Fundamental | 15 | 1 |
| II Classical | 19 | 0.8 |
| III Metaphysical | 16 | 0.6 |
| IV Human experiences | 37 | 0.45 |
| V Strange and esoteric | 27 | 0.25 |

Algorithm: take the budget, choose the god's "strangeness profile", and pick random aspects weighted by the profile while there are enough points. One god will get 2–3 strong aspects, another a dozen strange ones. Only some of the 114 aspects occur in any one world, so worlds differ from each other.

**Audience coefficient `A`** is the average price of a god's aspects, from 0.25 to 1. It shows how wide a range of emotions feeds the god.

An **esoteric god** is one that spent more than half of its budget on group V **[P]**. It can only be a junior member of a pantheon, never its head or a country's patron **[D]**. A world has at most 4 of them out of 14 **[P]**.

### 4.2. Spheres and miracles [P]

v1 includes all 114 aspects **[D]**. To avoid making 114 separate mechanics, each aspect belongs to one of 14 spheres. A sphere provides a template: a commandment, a source of power, a minor and a great miracle. A medium miracle is a stronger minor one applied to the whole country. The full distribution is in Appendix A.

| Sphere | Aspects | Commandment | What feeds it | Minor miracle | Great miracle |
|---|---|---|---|---|---|
| **Growth** | 3 | Population growth, farming | Births, harvests | A fruitful year | Saving a region from famine |
| **Death and decay** | 5 | Funeral rites, respect for ancestors | Deaths, epidemics, decline | Laying to rest: a province stops rebelling after a war | Decline strikes enemy lands |
| **Elements** | 8 | Protect wild lands, honour places of power | Bad weather, the sea, wild nature | Favourable weather | A storm or fire in the enemy's path |
| **Paths** | 9 | Roads, border fortresses, guests | Travel, sieges, discoveries | A swift march | The border closes to the enemy |
| **Order** | 4 | Stability, legitimacy | Stability, enforced laws | Increased control over a province | Rebellions pacified across the country |
| **Change and strife** | 7 | Reforms, disputes, frequent changes of power | Rebellions, reforms, schisms | A cheaper reform | Unrest in another country |
| **War** | 7 | Wage war, answer insults | Battles, rivalry | An army's battle fury | A turning point in a losing war |
| **Concord** | 8 | Keep your word, preserve alliances | Years of peace, marriages, alliances | Growing trust from neighbours | Reconciling warring countries |
| **Prosperity** | 8 | Crafts, trade, honest debt | Production, trade, loans | A good trading year | A city flourishes |
| **Knowledge** | 11 | Schools, chronicles | Research, literacy | Faster research | Revelation: complete a research project |
| **Secrecy** | 13 | Stealth, espionage | Scandals, intrigues, forgotten things | Exposing another's scheme | Neighbours forget their grievances |
| **Fate** | 15 | Take risks, look for signs | Victories against the odds, coincidences | Luck in a single matter | A wager: a large reward or loss |
| **Feelings** | 11 | Festivals, rites, sincerity | The population's joy, grief and fear | Raised spirits in a province | Universal inspiration, or panic among the enemy |
| **Faith** | 5 | Tolerance, debates about the gods | Diversity of faiths, heresies | Tolerance between faiths | Borrow an allied god's miracle |

Rules:

- Every aspect has its own name, description and demand texts in two languages, even when the mechanic is shared.
- An aspect may replace any part of the template with its own. For v1 this is done for the 25 aspects in the table below.
- A country sees the miracles of its patron's spheres, at most 6 at a time: first the aspects' own miracles, then the template ones.
- A miracle is built only from effects available in the game. Its price, target and effect are set in `data/aspects.yaml`.
- Healing remains rare: only Life has it, and it costs as much as a great miracle.

**Aspects with their own mechanics**

| Aspect | Price | Commandment: what benefits the god | What feeds it | Miracle |
|---|---|---|---|---|
| Life | 1 | Population growth, ban on undead | Births | Stop a pestilence in a province; very expensive |
| Death | 1 | Funeral rites, ban on undead | Deaths | Weaken another country's undead |
| Nature | 1 | Preserve forests | Wild lands | A thicket delays the enemy |
| Water and seas | 1 | Navy, ports | Maritime trade | Favourable winds |
| Order | 1 | Stability, centralisation | Stability | Raise control over a province |
| Chaos | 1 | Frequent change | Rebellions, changes of power | Unrest in a neighbouring country |
| War | 0.8 | Wage war, do not linger in peace | Battles | An army's battle fury |
| Peace | 0.8 | Do not start wars | Years without war | Remove war exhaustion |
| Fertility | 0.8 | Farming | Harvests | Save a province from famine |
| Craft | 0.8 | Workshops, cities | Production | Inspire the craftsmen |
| Trade | 0.8 | Open markets | Trade volume | A good trading year |
| Knowledge | 0.8 | Literacy, schools | Research | Revelation: speed up research |
| Oblivion | 0.6 | Do not dig up the past | The fall of states | Neighbours forget their grievances |
| Borders and doors | 0.6 | Fortresses, control of crossings | Sieges | Strengthen the borderlands |
| Transformations | 0.6 | Reforms | Reforms, changes of faith | Make a reform cheaper |
| Anger | 0.45 | Answer insults | Rivalry | A casus belli |
| Hope | 0.45 | Never give up | Wars of the weak against the strong | Raise the defenders' morale |
| Shame | 0.45 | A modest court | Loss of prestige | Disgrace another country's ruler |
| Debt | 0.45 | Repay loans, keep alliances | Loans, honoured alliances | Collect an old debt |
| Gossip | 0.45 | Espionage | Scandals | Reveal others' secrets |
| Overcomplicated conspiracies | 0.25 | Intrigue for the sake of intrigue | Spy networks | A conspiracy with a random outcome |
| Bad ideas that worked | 0.25 | Take risks | Victories against the odds | A wager: a large bonus or penalty |
| Suspiciously good deals | 0.25 | Trade with anyone | Loans and treaties | Gold now, payment later |
| The number seven | 0.25 | Everything in sevens | Sevens in dates and counts | Seven years of luck |
| Belief in other gods | 0.25 | Tolerance | Diversity of faiths in the country | Borrow an allied god's miracle |

### 4.3. Relations between gods

The relation `R(a→b)` ranges from −100 to 100 and may be one-sided **[D]**.

`R(a→b) = aspect compatibility + kinship + history + random shift`

| Term [P] | Value |
|---|---|
| Compatibility | Average over aspect pairs: antagonists down to −60, kindred aspects up to +40. Strong feelings weigh more: the weight of a pair is the size of its value, otherwise War against Peace drowns among indifferent pairs. Based on a 14×14 table of spheres, with some pairs set by hand (War and Peace, Knowledge and Oblivion) |
| Same aspect | Equal chance of +40 (alliance) or −40 (rivalry), once per pair of gods however many aspects they share |
| Kinship and history | Spouses, relatives, friends: +20 to +50; former spouses, traitors: −50 to −20. Each pair of gods has a 10% chance of such a tie. A betrayal is felt only by the one betrayed |
| Random shift | ±15, separately for each direction |

With a 10% chance, antagonistic gods (compatibility −10 or lower) are friends anyway: negative compatibility is not applied and they get the bonus of friends.

During a game, `R` changes because of what the followers do: wars and persecution worsen it, alliances improve it **[D]**. Relations between faiths (`enemy`, `negative`, `neutral`, `positive`, `kindred`) are derived from the `R` of the pantheon heads using the thresholds −60, −20, 20, 60. The two sides of a schism are never better than `negative` to each other, whatever their gods thought in year 1 **[P]**.

### 4.4. Pantheons and faiths

1. The generator creates 14 gods **[P]**.
2. Gods with a mutual `R ≥ 20` join into pantheons of 1–5 gods, the warmest pairs first. A friend of a friend may join too, but not if any two members would have a mutual `R` of 0 or less. Joining stops at 6 pantheons, because 16 faiths need at least that many. The head is the god with the highest `A`, but never an esoteric one. A lone esoteric god joins the pantheon with which it has the best relations.
3. For each pantheon, 1–3 active faiths with different lifestyles are created. There are 16–24 faiths in total.
4. Each faith gets the dormant faiths described in section 3.3.

### 4.5. Lifestyles in v1 [P]

A lifestyle is the "culture" from the author's decision: the character of a people, built into its faith. The generator chooses it by the gods' aspects and the conditions at the spawn point.

| Lifestyle | Character | Typical government |
|---|---|---|
| Farmers | Growth, stability, weak expansion | Monarchy |
| Artisans | Cities, production | Monarchy, free city |
| Traders | Markets, navy, diplomacy | Republic, monarchy |
| Horde nomads | Raids, cavalry, weak control | Horde |
| Warrior nobility | Army, fortresses, strong aristocracy | Monarchy, order |
| Temple | Priests, literacy, favour | Theocracy, monarchy |

---

## 5. Power and favour

### 5.1. A god's pool of power

Each god has one number: `power`. All four sources fill it **[D]**. The formula **[P]**, one country's contribution per year:

`contribution = believers (millions) × A × god's share × (1 + temples + commandments) + events`

| Part | Value |
|---|---|
| Believers | The entire population of this faith in the country, not only where it is the state faith |
| God's share | The country's patron gets 50%, the rest is split equally among the gods of the pantheon. A sole god gets 100% |
| Temples and priests | From 0 to +0.3 |
| Commandments | From −0.3 to +0.3, depending on the country's laws and values |
| Aspect events | Credited immediately; per year no more than 50% of the god's normal income |

The pool is kept in a global variable map with the god as the key, because a god cannot hold variables. The pool's limit equals ten years of income. Gods do not die in v1: an empty pool means no miracles and harsher demands.

The calculation runs in each country's yearly event (`yearly_country_pulse`): the country adds its own contribution. This spreads the load better than walking through the whole world at once.

### 5.2. Favour

A country scale from 0 to 100: the **patron's** attitude to the country. A country chooses one god of its pantheon as patron, excluding esoteric ones. Changing patron halves favour **[P]**.

- **Rises with:** keeping the commandments, temples, fulfilled demands, war against the god's enemies and necromancers.
- **Falls with:** breaking the commandments, refusing demands, tolerating a hostile faith, undead and life extension.

It is based on the built-in religious currency `religious_influence`, renamed to favour, because that already has an interface. The faith needs `has_religious_influence = yes`, and the upper limit is set by the modifier `maximum_religious_influence = 100`. Checked in M0: it grows to 100 and stops.

### 5.3. Miracles and competition

| Tier [P] | Favour | God's power | Example |
|---|---|---|---|
| Minor | 20 | 10 | A province bonus for 5 years |
| Medium | 40 | 40 | A country bonus for 10 years |
| Great | 80 | 150 | Changes the course of a war or the fate of a region |

1. The country submits a request and pays favour.
2. Once a month the god goes through the requests, starting with the country that has the most favour.
3. If there is enough power, the miracle happens and the pool shrinks.
4. If not, the request is refused and 75% of the favour is returned. The god does not admit weakness: the player sees an enigmatic reply, not the exact reason.

This makes countries of the same faith rivals: a neighbour's miracle may leave you without an answer. The player sees a god's power in words ("mighty", "weakened"); the exact number is shown only in debug mode **[P]**.

### 5.4. Demands of the gods

Every 4–8 years the patron may order, ask or hint: start a war, build a temple, pass a law, expel another faith **[P]**. Possible answers: comply, bargain, refuse, pretend. A demand always follows from the god's aspects.

### 5.5. AI

The AI uses the same system. It asks for a miracle at favour 60 or above, or, in a losing war or a famine, as soon as it can afford one. It makes no more than one request a year. It weighs fulfilling a demand by the benefit and the ruler's character.

---

## 6. Races

### 6.1. The v1 set

Spawn shares **[P]**: the stranger the race, the fewer of them there are **[D]**.

| Race | Share | Prefers | Special trait |
|---|---|---|---|
| Humans | 20% | Any temperate land | Versatile, tolerate other faiths more easily |
| Orcs | 13% | Steppes, hills | Strong army, high cost of stability |
| Goblins | 12% | Any land, including poor land | Fast growth, low productivity |
| Dwarves | 10% | Mountains | Mining, fortresses; slow growth |
| Halflings | 10% | Plains | Food and trade, weak army |
| Elves | 9% | Forests | Long-lived rulers, very slow growth |
| Kobolds | 8% | Mountains, arid lands | Cheap defence, collective labour |
| Trolls | 5% | Swamps, cold | Recover losses quickly, few in number |
| Giants and ogres | 4% | Mountains, tundra | Powerful units, enormous food consumption |
| Werebeasts | 4% | Forests, hills | Strong at raiding, distrusted by neighbours |
| Fairies | 3% | Forests, islands | Diplomacy and treaties, tiny population |
| Vampires | 2% | Overcast and wooded lands | Outcasts, live off populations of other races |

The undead are not part of the general draw; see section 7.

### 6.2. Implementation

- Each race is one culture in its own culture group, with its own language and name lists.
- A culture has its own `country_modifier`, `location_modifier` and `character_modifier` (`00_cultures.info`). Country bonuses of a race go into `country_modifier`; M0 confirmed that it works. The other two have not been tested yet **[?]**. Script is needed only for what depends on terrain: a location modifier based on the dominant race and terrain, recalculated once a year and on a change of owner **[?]**.
- Appearance: the closest vanilla human models. This is a v1 limitation; an icon and a flag show the race in place of models **[P]**.

### 6.3. Vampires as outcasts

The gods declared them a heresy **[D]**.

- They have their own faith, the "Blood Covenant", without gods: no miracles and no favour **[D]**, and no contribution to anyone else's pools.
- All sacral countries have a permanent relations penalty towards them and a casus belli against them **[P]**.
- Vampires are a thin ruling layer; income and army strength depend on the number of subjects of other races (the "blood tax") **[D]**.
- They are a living race, not undead. Relations with necromancers are neutral **[P]**.

---

## 7. Necromancers

### 7.1. Concept

Republics of antitheists waging war on the gods. Their image is that of revolutionaries: purges, plebiscites, offices assigned by lot, a sincere belief in liberating the world. They are played as a fully fledged side, not as caricature evil.

### 7.2. Rules

- **Not a separate race.** The "Necromancers" from group 5 of the draft are the "undead" race plus an ideology and their own faith **[D]**.
- **Faith:** the "Teaching of the Apostate", without gods. Its followers contribute nothing to any pool.
- **Population** is mixed: living citizens of various races and undead.
- **Undead** are a separate race **[D]**. They do not reproduce, eat or fall ill. Conversion erases the original race **[D]**; for characters it remains in texts.
- **Conversion:** an action that turns part of the living citizens into undead through `change_pop_culture`. The larger the share of undead, the lower the country's growth.
- **Upkeep:** bodies need maintenance, so undead require money or goods instead of food.
- **Constructs:** mindless undead exist only as units, not as population.

### 7.3. Ideological purity [D]

A scale from 0 to 100 based on the built-in currency `purity`. The faith needs `has_purity = yes`; a country starts at 60. Checked in M0: it stops at 0 and at 100. The thresholds and sources below are **[P]**.

| Rises from | Falls from | Spent on |
|---|---|---|
| Plebiscites, schools, tribunals, victories over sacral countries | Tolerating belief in gods, defeats, long peace | Rituals: conversion, construct units, suppressing another's miracle |

- There is no shared pool: each republic relies on itself.
- At purity 50 or above a shield is active: hostile miracles do not affect the country.
- At purity below 25, the hunt for enemies of the people and a struggle between institutions begin.
- There are two movements: "apotheosis for all" and "apotheosis for none". A country chooses one, which changes its events and rituals.

### 7.4. Place in the world

- The gods demand that their followers fight the necromancers, but sacral countries are more occupied with each other.
- 5 republics appear at the start of the simulation. At least 2 must survive to the start of the game, with a combined population of no more than 15% of the world **[P]**.
- No new republics appear during a game in v1 **[D]**.

---

## 8. Crisis in v1: pantheon schism

Implemented as a situation (`situation`).

**Conditions:** at least 25 years have passed since the start of the game; the pantheon has 2 or more gods; two of them have `R ≤ −40` in at least one direction; dormant successor faiths are available.

| Phase | What happens |
|---|---|
| 1. Omens, 2–5 years | Contradictory demands from the gods. Countries can reconcile them or add fuel to the fire. `R ≥ 0` cancels the schism |
| 2. Rupture | Two successor faiths are enabled. Each country chooses a side or stays with the old faith |
| 3. War of faiths, up to 30 years | The population gradually moves to the new faiths, the sides get casus belli, the pool is divided by the number of believers |
| 4. Outcome | Victory of one side, coexistence or reconciliation |

The old faith survives with weakened gods. No more than one schism is active in the world at a time. The history simulation uses a simplified version without player events.

---

## 9. World generation

```
seed + data/*.yaml
      │
      ▼
[1] worldgen   gods, faiths, spawn points, names, flags
      ▼
[2] "sim" build: the simulation mod, bookmark at year 1
      ▼
[3] EU5 in debug mode, hands-off: one run with scheduled saves, log copies
      ▼
[4] export     parsing saves and the log, chronicle, quality check
      ▼
[5] "play" build: the player's mod, bookmark at 1337
```

### 9.1. Spawn points

- About 600 one-location countries **[P]**, on all continents **[D]**.
- Race is chosen by the shares in 6.1, the place by the race's preferences, the faith by place and race.
- A minimum distance between points. At least 5 points per race.
- Neighbouring points of the same race more often share a faith, so that regions form.
- Four countries of five are monarchies. The rest have the other government that suits the lifestyle of their faith, a republic, a theocracy or a horde; some lifestyles take one more readily than others (`data/lifestyles.yaml`) **[P]**.
- Vampires always follow the Blood Covenant and rule over people of a neighbouring race. Necromancers do not exist in year 1; the first ones appear during the run.

**Raw goods.** Every world has its own **[D]**. `tools/raw_goods.py` gives each location one good from the seed before the countries are placed, because miners and traders look for certain goods. Terrain, vegetation, climate and coast make a good more or less likely, but seldom forbid it: gold is more common in mountains, wool on grassy plains. The number of locations per good stays as in vanilla **[P]**. The weights are in `data/raw_goods.yaml`.

### 9.2. Simulation rules

| Rule | Description |
|---|---|
| Period | The first experiment is a full run from year 1 to 1337 **[D]**. Counting starts at year 1 because the first age begins then in the game files. A comfortable length will be determined in practice **[D]**; if the run takes too long, the fallback is to start at 837, for 500 years |
| Technology | Starts from zero. Research speed is tuned so that by 1337 countries know the same as vanilla countries do at the start **[D]**: 62 advances, measured in the unmodified game (`data/start_advances.yaml`). Advances that vanilla countries learn later are closed, and so are later ages |
| Institutions | Feudalism and legalism pass from neighbour to neighbour by script, because a third of those 62 advances needs them and the game spreads them too slowly **[P]** |
| Settlement | Script: a country with surplus population takes a neighbouring empty location. Vanilla colonisation is not designed for this **[P]** |
| New countries | Some settlers found a country of their own with the race, faith and government of the old one; a coastal country can do it across the sea **[P]** |
| Crowding | The more people per location, the slower they multiply, otherwise their number has no limit **[P]** |
| Against giants | The larger the country, the higher the chance of civil war and collapse. A fallen country breaks up by areas |
| Governments | When fewer than 18% or more than 22% of countries are non-monarchies, one country a year changes its government to one that suits its faith **[P]** |
| Growth | People multiply 0.3% a year faster than in the game, and disasters take it back **[D]** |
| Disasters | Pestilence, famine, eruptions, magical cataclysms. A location with fewer than a thousand people left loses its owner and stays empty for 50 years **[P]** |
| Great cataclysms | Empty about 85% of a whole subcontinent for 100–300 years **[D]**, a few times in the history. More likely while less than 30% of the land is empty **[P]** |
| Schisms and heresies | Enable dormant faiths. They use no more than half of the reserve; the rest is left for the player |
| Gods | The pool and favour work in a simplified form; demands are resolved automatically |
| Necromancers | Five republics appear from year 60 on. If only 2 are left alive, they receive hidden protection: a war against them ends at once. If fewer than 2 are left all the same, the teaching comes out of hiding in another country **[P]** |

The numbers of these rules are in `data/simulation.yaml`. The build `fu_quick` uses larger ones, so that everything happens within 25 years and can be checked in minutes.

### 9.3. Log

Each event is written as one line through `debug_log`:

`FU|<date>|<type>|<who>|<whom>|<where>|<details>`

Types in v1: `SPAWN`, `EXPAND`, `WAR_START`, `WAR_END`, `COLLAPSE`, `CIVIL_WAR`, `SCHISM`, `HERESY`, `CONVERT`, `MIRACLE`, `DISASTER`, `GOD_REL`, `RACE_EXTINCT`.

- Countries are written by tag, locations by their key, gods, faiths and races by their id in `data/` and `world.yaml`.
- `SPAWN` has the reason in the details: `start`, `daughter`, `overseas` or `collapse`. `CONVERT` has the old faith there, `SCHISM` the faith that split, `DISASTER` its kind.

**Risk of losing history.** The game cuts `error.log` into parts of about 1 MB and keeps only five old ones. `debug.log`, where our lines go, was not cut at 28.8 MB, and the whole of 1–1337 gave only 7.8 MB in the probe world. Its limit is unknown, so the copy stays as insurance:

- the `logcopy` script copies `debug.log` and all its rotated parts to `worlds/<seed>/log/` on a timer **[D]**;
- the interval is 1 minute. In M0 the copies had no gaps even when the game wrote more than 1 MB per second;
- `game.log` repeats every script error and is not cut either: the full probe run wrote 6.4 GB. Errors must be cleaned up before long runs, and the free disk space checked;
- the game stops by itself after the given number of months. Saves are made at given dates every 25 years, and an interrupted run continues from the last save.

### 9.4. Export

The last save provides location owners, population, countries, capitals, rulers and dynasties, development, buildings, diplomacy, enabled faiths, `R`, the gods' power and favour.

- **Chronicle.** Events are weighted by scale. The 100–200 most important go into the world's history, and 3–7 into each country's description, in both languages.
- **Where it is read.** The world's history is in the encyclopedia, in pages of 20 events; a country's is in its description before the start. The chronicler tells what mortals saw and does not know what the gods are **[P]**.
- **Names.** Locations, provinces and regions get names in the language of the dominant race. A location that was a country's first one keeps the name of that country. Earth names are not shown to the player **[P]**.
- **What is absent at the start.** Active wars are ended with a truce of 5 years; the land stays with its owners **[P]**. Armies, loans and constructions are not carried over. Literacy is set by the game itself.
- **What waits for M6.** The gods' power is kept in the exported data, but nothing in play uses it yet.

### 9.5. World acceptance [P]

A world that fails the check is discarded or reworked.

| Measure | Requirement |
|---|---|
| Living races out of 12 | At least 10 |
| Largest country | No more than 12% of the world's population |
| Number of countries | 300–1500 |
| Non-monarchies | 15–25% |
| Living active faiths | At least 10, none with more than 35% of the population |
| Necromancer republics | At least 2, no more than 15% of the population |
| World population | 50–120% of vanilla |
| Technology | Median within 10% of the vanilla start |
| Empty land | 20–45% of ownable locations have no owner, so that there is something to colonise (35% in vanilla) |

### 9.6. Reproducibility

Step 1 is fully determined by the seed. The game takes a seed too: launch option `-seed <number>`. In M0 two runs of 13 months with the same seed gave identical saves, apart from the file header and the playthrough id. Whether this holds over 1336 years, and after continuing from a save, is not known **[?]**, so the saves and the log are still the source of a world and must be kept. Steps 4 and 5 can be repeated from them with identical results.

---

## 10. Project structure

### 10.1. Folders [P]

This folder holds the sources; builds go into neighbouring folders in `mod/`.

```
fantasia universalis/
├─ SPEC.md
├─ SPEC.ru.md        Russian original, archive
├─ PLAN.md
├─ DEVELOPMENT_NOTES.md  how things work in practice
├─ KNOWN_ISSUES.md       open problems and unchecked assumptions
├─ Фиксированные точки сеттинга.txt
├─ data/            races, aspects, aspect_pairs, spheres, lifestyles, heresies, outcasts, names, simulation, start_advances (YAML)
├─ mod_src/
│  ├─ common/       shared by both builds
│  ├─ sim/          simulation only
│  ├─ quick/        simulation where everything happens within decades, for tests
│  └─ play/         game only: events, crisis, interface
├─ tools/           worldgen, build, logcopy, export, validate (Python)
├─ worlds/<seed>/   world.yaml (seed, gods, faiths), countries.yaml, report.md, saves, log, acceptance report
└─ tests/
```

### 10.2. Mod files

| Content | Path in the build |
|---|---|
| Metadata | `.metadata/metadata.json` |
| Races, languages | `in_game/common/cultures`, `culture_groups`, `languages` |
| Faiths, gods | `in_game/common/religions`, `religion_groups`, `gods` |
| Crisis | `in_game/common/situations`, `in_game/events` |
| Country definitions | `in_game/setup/countries` |
| Start date | `main_menu/common/bookmarks` |
| World start | `main_menu/setup/<bookmark folder>` |
| Texts | `localization` folders, Russian and English |

Script files are saved in UTF-8 with BOM. The exception is `main_menu/setup/<bookmark folder>`: files there must have **no** BOM, otherwise the game reports an unexpected token. All of the mod's keys begin with `fu_`.

A **bookmark** links a date and a world folder. For the simulation:

```
fu_bookmark_sim = {
	start_date   = 1.1.1
	end_date     = 1337.4.1
	setup_folder = "setup/fu_sim"
}
```

The "play" build has its own bookmark with the date 1337.4.1 and the folder `setup/fu_<seed>`. One mod holds one world **[P]**: raw goods, place names and country tags are in files that are common to all bookmarks. Several worlds have to be several mods. According to a comment in the game files, the bookmark's date takes priority over the date in `02_core.txt`. `START_DATE` in the defines must be changed too: `NGame = { START_DATE = "1.1.1" }` in `loading_screen/common/defines`. Without it the game still opens in year 1, but laws and ownership carry dates from 1337. The vanilla bookmark is hidden by our own file with the same name, `00_bookmarks.txt`.

### 10.3. Removing vanilla content

Historical countries, characters, religions, cultures, events, situations, missions, disasters and international organisations are removed through `replace_paths` in the metadata. The list goes into `game_custom_data` of `.metadata/metadata.json`. Paths are written without the `in_game` prefix, for example `common/religions` or `setup/countries`; with the prefix they are silently ignored. According to the wiki, replacing a folder does not affect its subfolders; they must be listed separately. M0 confirmed that the game starts and runs without vanilla countries, cultures, religions, gods and languages.

Vanilla code refers to specific countries and religions in many places: after their removal, a run of 13 months wrote 424 MB to `game.log`, nearly all of it errors. Removal therefore goes one category at a time, with a check of the errors after each.

What goes is listed by category in `mod_src/common/vanilla.yaml`: the historical world, parts of its religions, events and missions of real countries, situations, disasters of single countries, historical organisations, and everything that changes a country's race. `tools/vanilla.py` then copies every vanilla script that refers to removed content into the build with those references resolved: a condition becomes false, an effect is dropped **[P]**. General content stays: coalitions, leagues, unions, general disasters, laws, estates and buildings.

### 10.4. Performance

- Only miracle requests and an active crisis are processed monthly. Everything else is processed once a year, country by country.
- The whole world's population must not be walked through in a single event.
- Target **[P]**: a game no more than 25% slower than vanilla on the same computer.

---

## 11. Milestones

The next milestone begins after the previous one is accepted.

### M0. Testing the assumptions
Small probe mods. Each question gets an answer ("yes", "no" or a measurement) and an entry in `tests/M0.md`.

1. Does the game start with a bookmark at year 1? Does `START_DATE` have to be changed for this?
2. How much real time does a run from 1 to 1337 take in observer mode? Measured every 25 years.
3. Does `culture_locked` block assimilation without preventing a change of faith?
4. Do `enable_religion` and moving population to a dormant faith work?
5. Can variables be stored on a god? If not, use a map in global variables.
6. Are `religious_influence` and `purity` suitable for our scales?
7. How many parts of `debug.log` does the game keep, and how quickly do they fill up? This gives the copy interval.
8. Can the text save be read, and does it hold enough data?
9. How do countries with one shared culture behave?
10. Does the game start without vanilla countries and religions?

**Done when** all the questions are answered and the specification has been corrected for the negative answers.

### M1. God generator
**Done when** `worldgen --seed N` creates gods, faiths and a report; the same seed gives the same result; 1000 seeds pass the checks without errors; `data/aspects.yaml` describes all 114 aspects, and each has come up at least once in those 1000 worlds.

### M2. Empty Earth
Races, faiths, spawn points, vanilla content removed.
**Done when** the game starts, `error.log` has no errors from `fu_` files, and 10 years pass without a crash.

### M3. Simulation
Settlement, collapses, disasters, schisms, log, technology.
**Done when** the rules work in the game and a run of 100 years shows no crash. Closed by the author on 25.12.2026; the full history moved to M5.

### M4. Export
**Done when** the "play" build starts in 1337; owners, population and faiths match the save; every country has a chronicle.

### M5. Raw goods and a denser history
Raw goods of each world, traits of the races, weather, catastrophes and random events, faster mixing of countries and peoples.
**Done when** a history of 1000 years passes the acceptance check in 9.5 and is exported with the tools of M4.

### M6. Gods in play
Pools, favour, miracles, demands, AI, necromancers, vampires.
**Done when**, over 100 years of observation, the AI asks for miracles, some requests are refused, and no pool stays at zero or at its maximum the whole time.

### M7. Schism and release
The crisis, texts in two languages, selection of worlds.
**Done when** the schism goes through all four phases, a game can be played to the end without a crash, and 1–3 worlds have been published.

---

## 12. Risks

| Risk | Consequence | Response |
|---|---|---|
| 1336 years of simulation take too long: 4.6 hours in M0, with only Europe being settled and before our own scripts are added | One world per night | Shorten to 500 years; fewer spawn points |
| The AI cannot cope with an empty world | Extinction or stagnation | Scripted settlement and initial help |
| Assimilation is blocked by a modifier, which other bonuses could outweigh | Races assimilate | Check the race counts in each run; a yearly correction by script as a reserve |
| A shared culture brings countries of one race together | More alliances, slower conquest inside a race | Lower the opinion bonus for a shared culture; several "peoples" within a race as a reserve |
| 114 aspects: a lot of text in two languages | M1 and M7 drag on | Sphere templates; texts can be added in parts, as the mechanics do not depend on them |
| A game update breaks the mod | Rework | Pin the game version for the duration of a milestone |
| The development computer has about 16 GB of memory | The vanilla world with graphics takes about 13.5 GB and can crowd out other programs | Simulate without graphics (`-nographics`): 600 countries take about 4 GB. Check the play build with other programs closed |
| About 50 GB of free disk space | Not enough room for saves and logs | Save once every 25 years; delete intermediate saves after export |

The game was installed on 25.12.2026: Steam build 27086590, revision `42f8b31e`. M0 is carried out on it.

**Launching the game [D].** Claude may launch the game automatically, without asking each time: through Steam in debug mode, using the menus and console through desktop control. The author steps in if desktop control fails or Steam asks for a sign-in. Publishing the mod still needs the author's separate approval.

M0 showed that desktop control is not needed for runs: the game's own launch options start it, save, and close it. The fastest mode found is `-nographics` with the setting `Graphics.maximize_tick_speed` on.

---

## 13. After v1

1. Intuitive magic: rumours spread like movements and come true.
2. The necromantic revolution, man-made plague, public apotheosis.
3. The remaining races, first groups 2–4, then the strange ones.
4. Own miracles for the aspects that still use their sphere's template.
5. Demigods, artefacts, anomalous places, small cults within countries.
6. International orders and cults, small antitheist heresies.
7. A generator for players, a custom map.

---

## 14. Questions for the author

There are no open questions; all were closed on 25.12.2026. Proposals marked **[P]** stand until the author objects.

---

## Appendix A. Aspects by sphere [P]

Numbers and names come from the draft.

| Sphere | Aspects |
|---|---|
| **Growth** | 1 Life; 20 Fertility and harvest; 79 The last warm day of the year |
| **Death and decay** | 2 Death; 11 Time; 29 Diseases; 43 Rust and slow decay; 46 Endings |
| **Elements** | 5 Nature; 6 Fire; 7 Water and seas; 8 Earth; 9 Wind; 10 Thunderstorms; 103 An echo without a source; 106 The interval between lightning and thunder |
| **Paths** | 12 Space; 25 Roads and travel; 37 Borders, thresholds and doors; 47 The distance between two people; 72 Letters that never arrived; 85 Uninvited guests; 92 Doors nobody has opened; 94 Places that exist only on maps; 95 Maps of places that do not exist yet |
| **Order** | 13 Order; 23 Justice and law; 44 Symmetry; 84 Queues |
| **Change and strife** | 14 Chaos; 38 Contradictions; 41 Transformations; 50 Exceptions to the rules; 53 Casual dislike; 62 Petty revenge; 66 A grudge whose cause everyone has forgotten |
| **War** | 16 War; 28 Revenge; 55 Anger; 75 Bitterness after victory; 76 Silence after battle; 77 Respect for the enemy; 102 Symmetry of mistakes |
| **Concord** | 17 Peace; 18 Love; 26 Hearth and hospitality; 33 Oaths; 51 First love; 52 A fleeting crush; 63 Awkward silence; 64 The wish to be understood without explaining |
| **Prosperity** | 21 Craft and smithing; 22 Trade; 48 The memory of objects; 49 Useful emptiness; 82 Debt; 86 Lost things; 87 Unfinished works; 90 Suspiciously good deals |
| **Knowledge** | 3 Light; 19 Knowledge and wisdom; 32 Riddles; 34 Memory; 39 Names; 61 Curiosity; 68 A witty reply thought of too late; 105 Blank pages; 107 A wrongly asked question; 110 Names before they were given to anyone; 111 The last one who remembers |
| **Secrecy** | 4 Darkness; 24 Deceit; 35 Oblivion; 40 Secrets; 70 Unspoken words; 71 Words said to the wrong person; 73 White lies; 83 Gossip; 88 Overcomplicated conspiracies; 91 Secrets everyone knows; 101 False memories; 108 Shadows cast by nothing; 109 That which exists only while nobody is looking at it |
| **Fate** | 15 Fate; 27 Luck and chance; 36 Opportunities; 42 Inevitability; 45 The point of no return; 59 Hope; 67 Undeserved self-confidence; 74 A second chance; 80 "Almost"; 81 The second-to-last; 89 Bad ideas that worked; 93 Coincidences; 97 What never came to be; 112 Causes that arose after their effects; 113 The number seven (and its feud with the number eight) |
| **Feelings** | 30 Intoxication; 31 Dreams; 54 Nostalgia for what never was; 56 Shame; 57 Second-hand embarrassment; 58 Causeless anxiety; 60 Despair; 65 Relief after giving up a dream; 69 "Five more minutes"; 78 Inappropriate laughter; 96 The moment between waking and becoming aware of oneself |
| **Faith** | 98 The gods' doubts about their own existence; 99 The vacant aspect; 100 Weariness of infinity; 104 Translation losses; 114 Belief in other gods |
