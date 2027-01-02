# Fantasia Universalis: specification

A fantasy mod for Europa Universalis V. Document version: 0.10, 29.12.2026. Corrected after milestone M0; the evidence is in [tests/M0.md](tests/M0.md). Version 0.7 adds the rules that the generator of M1 needed, version 0.8 those of the export (9.4, 10.2); all of them are **[P]**. Version 0.9 follows the author's decisions of 26.12.2026: peoples inside the races, more races.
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
| First version | Vertical slice: the whole path from generation to play; few lifestyles and crises, but all aspects and nearly all races |
| Aspects in v1 | All 114 |
| Gods | Active forces with power, relations and demands |
| Magic | The same as miracles (see 5.3). A god has a finite pool of power; countries spend favour to draw on it |
| Shared pool | Countries of the same god compete for its power |
| Race and culture | Separate parameters: a race is a culture group of the game, a people of that race is a culture, and the way of life belongs to the faith, the religion slot |
| Undead | One separate race; conversion erases the original race |
| Races in v1 | 49 living races and the undead **[D]**; the most esoteric ones of the draft stay out |
| Necromancers | Not a race but an ideology: undead and living citizens with a shared faith. Playable, present from the start; no new ones appear during a game |
| Vampires | Outcasts among the sacral states; they have no gods |
| Crisis in v1 | Pantheon schism |
| Intuitive magic | Postponed; in v1 it appears only in texts |
| History | Years 1 to 1337; technology starts from zero and reaches the vanilla starting level by 1337 |
| Languages | Russian and English |

### 1.2. Not in v1

Intuitive magic of the masses, the necromantic revolution, man-made plague, public apotheosis, playing as a god, the most esoteric races, demigods, artefacts, a generator for players, a custom map, new 3D models.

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
| **Race** | `culture_group` | Biology: climate, terrain, appearance, language, bonuses |
| **People** | `culture` | A part of a race with a name of its own; relations with other peoples |
| **Faith**: gods and lifestyle together | `religion` | Whom people worship and how they live: craftsmen, horde nomads, traders |
| Faith family | `religion_group` | Shared pantheon |
| God | `god` | Aspects, miracles, a religious modifier |

Example: peaceful northern orc craftsmen and southern orc nomads belong to the same race but to different faiths.

**Consequences**

- **Peoples [D].** A race has several peoples, about 250 in the whole world in year 1: countries of one race that start far from each other are different peoples, so Europe may have its own humans and South America others (author, 27.12.2026). A new one is born only where a country has lost control of its land, and none after 1337. The rules are in stage 5.7b of `PLAN.md`.
- **Assimilation is on [D]**, between races too: an elf can become an orc in the second generation. A shared group alone did not speed it up in the paired trial. Ordinary faiths now give `global_pop_assimilation_speed_modifier = -1.9` and the shared group bonus remains 1.2. Once a year 2.5% of each minority pop over 100 of the same race joins the primary people where they already live **[P]**. The faiths of vampires and necromancers keep -10 and their countries skip this rule. See `data/peoples.yaml` and the measurements in DEVELOPMENT_NOTES.
- `culture_locked = yes` does not stop assimilation: it only protects people who have not yet taken the owner's faith.
- **The main people of a country** can change to another people of the same race only **[P]**: the vanilla action `change_primary_culture` is limited to that, and all other vanilla scripts that change it are removed (10.3). The AI does it in peace when the other people is larger by 10 percentage points.
- **What peoples think of each other** changes in five steps, by war with a neighbour, by peace and by faith **[P]**, in the history and in play. The export carries it over.
- Faith, and the lifestyle with it, can be changed. An orc can adopt the elven lifestyle and remain an orc.
- In M0, when a race was one culture, countries of one race allied more often and survived longer. Whether that still holds with several peoples in a race is not measured.
- In the interface, "culture group" becomes "race", "culture" becomes "people" and "religion" becomes "faith". Not done yet: no text of the mod renames them.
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

**Forms of the gods.** About 90% of the gods look like people, men or women **[D]** (author, 26.12.2026). In each world two do not: one looks like a beast and one has no body **[P]**. A god is chosen by its aspects, and one of them gives the look (`data/god_forms.yaml`). A beast is "he" or "she"; a bodiless god is "it", with a name on -o that Russian does not decline. The form changes no rule of the game.

**Audience coefficient `A`** is the average price of a god's aspects, from 0.25 to 1. It shows how wide a range of emotions feeds the god.

An **esoteric god** is one that spent more than half of its budget on group V **[P]**. It can only be a junior member of a pantheon, never its head or a country's patron **[D]**. A world has at most 4 of them out of 14 **[P]**.

### 4.2. Spheres and miracles [P]

v1 includes all 114 aspects **[D]**. To avoid making 114 separate mechanics, each aspect belongs to one of 14 spheres. A sphere provides a template: a commandment, a source of power and a miracle. **Miracle, magic and ritual are one thing** **[D]** (author, 29.12.2026); this document says miracle. The full distribution is in Appendix A.

The two miracles of a sphere in this table are examples of a minor and a great one.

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
- **One miracle for each aspect** **[P]**, and one or two common ones that every god has. A god has 4 aspects as a rule, so 5 or 6 miracles. Each does something of its own: two aspects of one sphere never have the same main effect, and in all 114 no effect is the main one more than three times. The table is `data/miracles.yaml`; it replaces the miracles in the two tables of this chapter, which stay as the first ideas.
- A country may ask every god of its pantheon for the miracles of its aspects, and each pays with its own power **[P]**.
- **A miracle does something that can be seen** **[P]**; a plain modifier is only its by-product or its price. Plain numbers belong to the religious modifiers (5.7) and to customs.
- A miracle is built only from effects available in the game. Its tier (5.3), price, target and effect are set in `data/miracles.yaml`.
- Healing remains rare: only Life has it, and it is a great miracle.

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

During a game, `R` changes because of what the followers do: wars worsen it, alliances improve it **[D]**. Allies of one pantheon count a quarter, 0.5 instead of 2 points **[P]**: most allies share a faith, and with the whole of it every pantheon was in perfect harmony after 40 years and none could split. Relations between faiths (`enemy`, `negative`, `neutral`, `positive`, `kindred`) are derived from the `R` of the pantheon heads using the thresholds −60, −20, 20, 60. The two sides of a schism are never better than `negative` to each other, whatever their gods thought at the start **[P]**.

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

### 4.6. Slavery

Whether a country keeps slaves depends on its faith and its people **[D]** (author, 27.12.2026).

- **Faith.** Some aspects have a view of slavery **[P]**: Life, Love, Justice, Second chances, Respect for the enemy and Names forbid it; Debt and Suspiciously good deals allow it over people of the same faith too; War and Revenge take captives; Trade lets slaves work in fields and mines. The head of the pantheon speaks first, and its word decides whether slaves are allowed. A faith whose gods have no view keeps the rules of the game. Data: `data/slavery.yaml`.
- **People.** About one people in eight has the habit of taking slaves **[D]** (author, 27.12.2026): at random, more often if it is warlike, never if its main faith forbids slavery. In year 1 nobody has won a war yet, so the way of life stands for it: peoples of warriors and hordes have it three times as often **[P]**. A people that splits off keeps the habit in about half of the cases **[P]**. It shows in the description of the people and helps with slave raids.
- The history before 1337 has slaves too **[D]** (author, 27.12.2026): the first ones in year 1, people of a neighbour of another faith; later from the wars of the game and from raids **[P]**: peoples with the habit, hordes and countries whose gods want captives take people of another faith from a neighbour, until slaves are 15% of their own people. Without the raids the number of slaves stood still while everybody else multiplied.

---

## 5. Power and favour

### 5.1. A god's pool of power

This part and 5.2, 5.3 hold for the game after 1337. The history before it runs with the older, simpler numbers in `data/simulation.yaml` (the patron takes half, favour +3 a year, one price of 10, 40 or 150).

Each god has one number: `power`. All four sources fill it **[D]**. The formula **[P]**, one country's contribution per year:

`contribution = 3 × believers (millions) × A × god's share × (1 + temples + commandments) + events`

| Part | Value |
|---|---|
| Believers | The entire population of this faith in the country, not only where it is the state faith |
| 3 | It was 10 until the runs of 100 years: then the gods got four times what was asked of them, and all pools were full after 20 years. With 6 nobody was refused after 50 years; with 3 the model refuses one request in eleven (`experiments/rewards/pools.py`) **[P]** |
| God's share | Depends on who is the head of the pantheon and whom the country chose as its patron **[D]** (author, 29.12.2026). Each god has one part, the head one more, the patron two more **[P]**. A sole god gets 100%; of two gods the patron gets 80% if it is the head and 60% if not; of three 67% and 50% |
| Temples and priests | From 0 to +0.3 |
| Commandments | From −0.3 to +0.3, depending on the country's laws and values |
| Aspect events | Credited immediately; per year no more than 50% of the god's normal income |

The pool is kept in a global variable map with the god as the key, because a god cannot hold variables. The pool's limit equals ten years of income; on the first day it holds eight **[P]**. **The fuller a pool, the less of a contribution stays in it [P]:** all of it in an empty one, half in a half-full one, nothing in a full one. So every god finds its own level, whether its believers ask often or seldom. Gods do not die in v1: an empty pool means no miracles and harsher demands.

The calculation runs in each country's yearly event (`yearly_country_pulse`): the country adds its own contribution. This spreads the load better than walking through the whole world at once.

### 5.2. Favour

What a god feels for a country, from −100 to 100. A country has a favour with **every god of its faith** **[D]** (author, 1.1.2027); 0 is a stranger. It chooses one of them as patron, excluding esoteric ones, and only the patron is asked for miracles and sends demands **[P]**. A change of the patron costs nothing: the new one begins with what it felt already, and the old one keeps its number **[P]**. The author also calls the patron the favourite or favoured god.

`favour a year = deeds (−2 to 4.5) × share of the god (5.1) × weight of the people`

- **The gods beside the patron** count only what they like and dislike, and have the smaller share of 5.1 **[P]**: about a third of what the patron gives. On the first day they have half of the patron's favour.

- **The share** **[D]**: a country with a single god gains favour faster and uses the power that the large countries of this god bring in (author, 29.12.2026).
- **The weight of the people:** small countries must not spam miracles **[D]** (author, 29.12.2026). It is the square root of the millions of people, from 0.1 at 10,000 people to 1 at a million **[P]**. In the model a country with up to 30,000 people gets a miracle about every 120 years, one with over a million every 16; about 35 a year in the whole world.
- **A new age:** nobody enters it with more than 50 favour with any god **[P]**, or the mighty miracle (5.3) is won on its first day.

- **Deeds** **[P]** (`data/behaviour.yaml`): 1 for every year, +0.75 for each thing the god likes and −0.5 for each it dislikes, +0.25 for a monastery or a holy site, and what stands in the god's book. Never under −2 or over 4.5, so a god that is angered every year comes to hate the country. No other source of favour goes past the share and the weight.
- **Likes and dislikes** come from the two heaviest spheres of the god, like the religious modifier (5.7): all three likes and two dislikes of the first, one of each of the second. They are conditions that hold or do not hold, checked once a year.
- **The book:** at most three entries for each country, for 10 or 20 years: a demand fulfilled, bargained, refused or pretended; a count that is full, such as five battles won; a holy site destroyed; a treaty with the undead.

It is kept in a variable map of the country with the god as the key. The religion window of the game shows every god of the faith with its aspects and its favour in a word (`words` in `data/temper.yaml`), not a number; the patron has a banner of its own. Every faith names its gods in its tooltip, and pointing at a name tells what that god, also a foreign one, feels for us (author, 1.1.2027). A round button on each card makes that god the patron, as the unmodded game does it for omens (author, 1.1.2027).

**Religious influence** is a resource of its own again, the one of the game: 0.1 a month for every faith with gods, 0.2 for the way of life of the Temple, and whatever the unmodded game gives, such as privileges of the clergy **[P]**. It pays for monasteries (5.8). The history before 1337 still uses it as favour.

### 5.3. Miracles, tiers and competition

A miracle is a strong effect that a god works with its power. **Magic and ritual are synonyms of miracle** **[D]** (author, 29.12.2026). Whoever finds the words "ritual", "spell" or "magic" in an older note may read "miracle".

Miracles come in tiers, by the power of the god and by the favour paid **[D]**; the numbers are **[P]**:

| Tier | Favour | God's power | What it does |
|---|---|---|---|
| Minor | 20 | 10 | Helps a place, a person or an army for some years |
| Medium | 40 | 40 | Changes a place, a town or a person, or a whole country for some years |
| Great | 100, all of it **[D]** | 150 | Changes something for ever, the course of a war or the fate of a region |
| Mighty | 100 | All it has **[P]** | Changes the map; once an age in the whole world |

- **A negative modifier may be a part of the price, but not every time** **[D]** (author, 29.12.2026). It is a means to make miracles differ: some cost only favour, some leave something behind, for example the god who calms a town leaves its people sleepy. Where there is one, it tells the same story as the effect **[P]**, and the player sees it before paying.
- Every miracle belongs to one tier. The common ones are minor and medium, so that every country has something it can afford **[P]**.
- **Mighty:** the first country with 100 favour gets it, the others wait for the next age **[D]**. It is built of three parts **[P]** (`data/mighty.yaml`): the sphere says what happens (14), the age how large it is (5 sizes), and the aspect what it costs or on what condition (15 twists). It is no bigger copy of a plain miracle of its sphere, and it needs no reach. More in `PLAN.md`, 6.5c.

1. The country submits a request and pays favour.
2. A player gets the answer at once (author, 1.1.2027). Once a month the god goes through the requests of the computer, starting with the country that has the most favour.
3. If there is enough power, the miracle happens and the pool shrinks.
4. Power is set aside when a country asks, and nobody can ask for more than the god has. So a request fails only by the mood of the god (5.3a).

This makes countries of the same faith rivals: a neighbour's miracle may leave you without an answer. The player sees a god's power in words ("mighty", "weakened"); the exact number is shown only in debug mode **[P]**.

### 5.3a. Will the god do it?

Asked for by the author on 1.1.2027 **[D]**: good relations with the country count, gods are whimsical by their aspects, and a god is readier to harm whom it dislikes. The numbers are **[P]** and stand in `data/temper.yaml`.

**One number for favour and feelings [D]** (author, 1.1.2027): what a god feels for a country is its favour there (PLAN 6.11), from −100 to 100 **[P]**. 0 is a stranger. Miracles are paid from what is above 0, so asking never makes a god hostile; only deeds and refused demands bring it below. Where the god is not in the pantheon, half of its relation to the head god there counts.

`chance = 100 − whim + favour of the asker + favour of the target`, from 5 to 100

| Part | Value |
|---|---|
| Whim | 0 to 30, from the aspects of the god. Order, justice, oaths and debt pull it down; chaos, luck, deceit and riddles pull it up. **A god with 0 always does what it was asked for**, whoever the target is |
| Favour, help for the own country | Makes up for the whim: nothing at 50 favour, all of it at 80. A good friend is never let down at home |
| Favour, everything else | Up to +10 at 80 favour |
| Harm to a country | +25 at a favour of −100, −60 at +100, evenly between |
| Help for another country | +15 at a favour of +100, −40 at −100 |

Examples with a whim of 20 and 60 favour: a harvest at home 87%; a curse on a country at −80 100%, on a stranger 83%, on a country at +80 35%.

**When the chance fails:** the god refuses and says why (35 of 100; 75% of the favour comes back), bargains for one more thing (30: three months of income, 10 prestige or 10 stability **[P]**; declined, all of it comes back), works another miracle of the same tier (20), or a stronger one for the same price (15). What it does instead never harms the asker, except for a mishap. A god that fails only because it likes the target refuses or bargains.

**A mishap [D]** (author, 1.1.2027: none to two in a campaign, by chance alone): a harmful miracle, weaker or stronger than what was asked for, hits a place of the asker. 3 of 100 requests **[P]**, which is about one in a campaign of 30 requests; never from a god with a whim of 0. All of the favour comes back, and the player reads what the god had in mind.

**A great miracle takes all of the favour, from 100 to 0 [D]** (author, 1.1.2027), instead of 80. Whoever has 100 chooses between a great miracle and the race for the mighty one.

**The player sees the chance and its parts before paying,** among the effects of the miracle, and the chance alone in the tooltip of the place under the cursor.

**Nobody asks in vain.** A miracle is closed while the patron has too little power for it or serves at a court, and the window says so. The power is set aside when a country asks. A country of the computer does not ask for a miracle abroad that the god would do in less than half of the cases **[P]**, so it seldom asks a god to harm its friends.

**Nobody asks a god for what it has no power for [D]** (author, 1.1.2027: bad gameplay). The miracle is closed and says that the god is too weak for it now. The power is set aside at the moment of asking **[P]**, so that no rival can take it before the answer. This replaces points 3 and 4 of 5.3; rivals still compete, because whoever asks first leaves less for the others.

### 5.4. Demands of the gods

Every 4–8 years the patron may order, ask or hint: start a war, build a temple, pass a law, expel another faith **[P]**. Possible answers: comply, bargain, refuse, pretend. A demand always follows from the god's aspects: each of the 114 has one, built from 17 kinds of tasks **[P]** (`data/behaviour.yaml`).

| Answer **[P]** | What follows |
|---|---|
| Comply | The task in its time: +0.5 favour a year for 10 years. Out of time counts as refused |
| Bargain | From 20 favour on. Half of the task: +0.25 for 10 years |
| Refuse | −0.5 for 10 years, and the god may act against the country (5.6) |
| Pretend | As if it had been fulfilled. For 5 years the god finds out with 10% a year, 20% with a strong foreign spy network in the country; then −1 for 20 years |

### 5.5. AI

The AI uses the same system. It saves for one tier at a time and asks when it can pay **[P]**; in a losing war or a famine it takes the best it can afford at once. It makes no more than one request a year. It weighs fulfilling a demand by the benefit and the ruler's character.

### 5.6. Miracles that nobody asked for

A god may use the same miracles by itself **[D]** (author, 29.12.2026): bad ones against countries it does not like, good ones for those it likes. It is the same system with the same effects; the country pays no favour, the god pays its power.

| | Whom **[P]** | What |
|---|---|---|
| **It likes** | Countries of its faith with much favour, that keep its commandments or fulfilled a demand | A miracle that helps, without its price |
| **It does not like** | Undead and necromancers **[D]**, vampires, countries that break its commandments or refused a demand, countries whose head god it hates (relation −60 or lower) | A miracle that harms |

- A god spends about a tenth of its income this way: 7 medium miracles a year in the whole world **[P]**.
- Only minor and medium ones, and the same country not again within ten years **[P]**.
- The player always reads who did it and why. A god does not send diseases, and while an epidemic rages in the capital it does nothing there unasked **[P]**. A country may ask for miracles all the same (author, 1.1.2027).
- Half of these acts help and half harm. A country of a player is chosen ten times as often as another **[P]**, so that the player sees them.
- The shield of the necromancers (7.3) weakens the bad ones. No miracle works in the Deaf Forest.

### 5.7. Religious modifiers

Permanent bonuses that cost nothing **[D]** (author, 29.12.2026). Each god has one religious modifier, and a country gets two of them:

- **The main one** comes from the head of the pantheon and holds for every country of the faith.
- **The secondary one** comes from the patron, whom the player can choose.
- **If the patron is the head, the modifier is doubled.** So a country with a single god always has the doubled one.

One modifier has two lines **[P]**: a small number and a slow pull towards one of the societal values of the game. The table for the 14 spheres is `data/religious_modifiers.yaml`; no two spheres share a number or a pull.

- **A god of several spheres:** the prices of its aspects (4.1) are added up for each sphere. The heaviest sphere gives the number, the second heaviest the pull. A god of one sphere gives both from it.
- **Size:** about half of what the unmodded game gives by a god, so the doubled one is the usual size. The pull is 0.05 a month on the scale from −100 to 100, doubled 0.1.
- The head and the patron may pull to opposite sides; then the two pulls cancel out.
- The numbers of the lifestyle (4.5) stay beside them.

### 5.8. Holy places and the reach of miracles [P]

The numbers are in `data/holy_places.yaml`. Minor, medium and great miracles have the same reach; a mighty one needs none, and neither does a miracle aimed at a country, a ruler or a war. In reach is:

1. own land and the land of own subjects;
2. every foreign province that touches own land: 16 places for the middle country of world 1, 229 at most;
3. the province of a temple, a shrine or a house of an order, and the area of a monastery.

- **Holy buildings only widen the reach.** 238 of the 1,732 countries of 1337 have one, so the others could not aim at anything abroad if it hung on the buildings alone.
- **The monastery** is a new building, built like any other. It may stand anywhere, several close together or spread. The one in the capital gives favour; abroad they carry the reach. Religious influence, 20 for each **[P]**, limits them (author, 1.1.2027). They work also for a country without land. The owner of the land has to agree when it is built and can expel it, at the cost of opinion.
- **A holy site** has the type of the heaviest sphere of its god and an importance from 1 to 5. It strengthens its place by the importance, gives its owner half of the religious modifier of that sphere, and raises the income of the god. At the sites of Paths, Order, War and Prosperity stands a thing of its own instead of a number: a town right, a court, a guard, a workshop. Sites come from the oldest towns, from the places with the most miracles, and from miracles in play; a mighty miracle leaves one of the highest importance.
- **Who loses a site to another pantheon** gets a reason for war; who destroys one is disliked by the god (5.6).

### 5.9. Customs [P]

For the first version **[D]** (author, 26.12.2026): habits that make countries of one race and one faith differ, such as a village that repeats every law aloud or a table where the most indebted sits at the head. The 89 customs with their numbers are in `data/customs.yaml`: 5 for each sphere, 6 for Paths, Order and Prosperity, 2 for each way of life, 4 for the vampires.

- **What one does:** it pulls one or two societal values by 0.05 a month, gives one main bonus, seldom a second small one, and usually has one bad number; 12 have none. Ten also have a taste (5.12), and one has a taste that changes each year. In 1337 no custom is held by more than half of the countries of a faith.
- **How many** **[D]** (author, 02.01.2027): one from the start and one more every 100 years, in 1437, 1537, 1637 and 1737; vampires two **[P]**. At most one from each sphere and one from the way of life.
- **The price is stability, not favour:** 10 for a custom in an empty slot, 40 more to drop one, and at least 50 years between two changes. Favour stays for miracles.
- **Later customs** (idea of the author, 02.01.2027; the 24 and their rules are **[P]**): new habits that open with an advance. Numbers: `data/later_customs.yaml`.
  - **Each has an advance of its own** in the tree **[D]** (author, 02.01.2027), a side branch behind a fitting advance of the game, such as the printing press. It is called "Custom: …", costs a quarter of a usual one **[P]** and gives nothing but the custom. No message tells of it **[D]**.
  - **What it asks for besides:** at most one thing: one aspect out of a list of 3 to 5 (11 customs), a race that leads the country or is a tenth of its people (3), or something the country lived through in the last 100 years (4): a schism of its faith, an epidemic in the capital, a war lost with a war exhaustion of 5, a town besieged. Six are open to everybody. The tree shows an advance only where faith and race fit; what has to be lived through stands there as a condition. It is asked when the advance is researched, not afterwards.
  - **Our Own Idea** is the group of the 13 that come from no aspect; a country has two of them at most. The other 11 stand in their spheres.
  - **In place of another custom:** a later custom costs 20 stability then, once in 50 years, also if its sphere is taken. Filling an empty slot does not start the 50 years.
  - **Not beside each other:** a later custom and another one with the same main bonus.
  - **Eight open a thing of their own:** a law, a privilege, a gun, and five rules.
  - **The computer** fills an empty slot at once. When all are full, it looks every 5 years whether a later custom suits it half as much again as one that it has.
- **Other customs:** 19 pairs exclude each other; countries also like or dislike each other for their customs, by 5 or 10 points of opinion.
- **Nine customs open a thing of their own** in place of the main bonus or beside it: an order of succession, a law, a privilege, a cabinet task, a levy, an ability of the army, a reason for war after a lost one, research from what travellers tell, and a remembered ruler. The first six were tried in the game; the last three are written and not yet seen there.
- **One more governor** (Door Kin; idea of the author, 02.01.2027) costs 20% of the crown's power **[D]**. It is the local governor of the game, not a building of our own **[D]**. He needs a city: in world 1 89 of 1,732 countries have one beside the capital, and 63 have the two that a second governor needs.
- **The remembered ruler** (chosen by the author, 02.01.2027): the last one who reigned 10 years or more helps with one ability, chosen by the country.
- **Tradition and spying are too weak** to be a main bonus or the price of a custom (author, 01.01.2027).
- **Limits:** the way of life, two gods and all customs together give at most +5% discipline, +10% morale and +15% food, taxes or production; the remembered ruler comes on top, up to +5% discipline and morale. No custom makes the people grow faster.

---

### 5.10. Events of the spheres [P]

Daily life among the believers, no deed of a god (5.6) and no demand (5.4). The 75 events with their options and effects are in `data/events.yaml`: 5 or 6 for each sphere.

- **Whose:** half of a country's events come from the spheres of its patron, half from the other gods of its pantheon.
- **How often:** 15% a year for a country of a player, 4% for the others: about 70 a year in the whole world. The same event not again within 60 years.
- **Choices:** two or three, with every effect and every chance shown before. At most one of them has no price, and in each event at least one changes a place, a person, an army or another country, not only numbers.
- **Heavy events** change land, a throne or a capital: at most one in 50 years for a country, and rarer for the computer, about 7 a year in the world.
- **Favour** comes from them only through the yearly count of deeds (5.2), so small countries cannot collect it.

### 5.11. Marks of the gods [P]

A mark is a trait that a person gets from a god: 14, one for each sphere, with exact effects in `data/marks.yaml`.

- **Role:** 4 marks work for generals, 4 for ministers, 3 for rulers and 3 for anyone. In another role a mark sleeps.
- **For life:** a mark is not inherited, and it goes with the person to another court.
- **Rare:** at most one for a person, and one living bearer of each mark for a country. The game never gives one by itself.
- **Where from:** one event of each sphere (5.10) and the great miracle of the number seven. A mark stands in place of an effect that was there. Mighty miracles give none: they change land and countries, not persons.

### 5.12. Tastes [P]

People buy more of some goods because of their race, of the gods of their faith or of a custom of their country (idea of the author, 27.12.2026). So who lives in a country changes what it trades for and which land is worth taking. Not every race and not every aspect has a taste. Numbers: `data/tastes.yaml`, for customs `data/customs.yaml`.

- **Race:** 20 of the 50 have one good that they buy 1.5 or 2 times as much of; five of them also buy less of another, ×0.6. It goes with the people, also under a foreign ruler.
- **Faith:** one good for all believers, ×1.25 for everyday goods and ×1.5 for dear ones, and one for the clergy, ×2. 40 aspects point to a good; the one with the most aspects of the gods of the faith wins, and if equal the one that fewer faiths of this world have.
- **Custom:** ten customs raise the demand of everybody in the country, +10% for a common good and +20% for a dear one, no two of them for the same good. It comes on top of the price of the custom. With What the God Craves Today it is another good each year, out of those on sale in the market of the capital.
- **Not a price** **[D]** (author, 02.01.2027): more demand can be good for the economy. It pays for a country that makes the good; where the good is bought it gets dearer, and the people are a little less content. The effect is small: a custom adds 1.2% at most to what households buy in world 1.
- **The limit:** tastes of races and faiths raise what the people of the whole world buy of a good by 15% at most; the export lowers them if they would do more. In world 1 none is lowered (incense +14.9%, tools +12.6%, pottery +7.7%, the rest below 7%).
- **The computer** takes no custom for a good that its market does not have, and gives it half the weight when the good costs more than one and a half times its base price.

## 6. Races

### 6.1. The v1 set

No race has a bonus or a penalty to the growth of people **[D]**.

Spawn shares **[P]**: the stranger the race, the fewer of them there are **[D]**.

Of 400 countries in year 1 **[P]**, fewer than the first 800 **[D]** (author, 27.12.2026). Countries of one race do not look for each other **[D]**: a race that lived in one region would be gone with one great cataclysm. The author added 37 races on 26.12.2026 **[D]**: nearly the whole draft except the most esoteric ones, the strange ones and those with magic in place of blood, which wait on the bench. A race that dies out in the history is no loss **[D]**. Women rule the witches **[D]**: only women inherit the throne, lead armies and sit in the cabinet **[P]**.

| Race | Share | Prefers | Special trait |
|---|---|---|---|
| Humans | 12.2% | Any temperate land | Versatile, tolerate other faiths more easily |
| Orcs | 7.9% | Steppes, hills | Strong army, high cost of stability |
| Goblins | 7.3% | Any land, including poor land | Low output of raw goods |
| Dwarves | 6% | Mountains | Mining, fortresses |
| Halflings | 6% | Plains | Food and trade, weak army |
| Elves | 5.5% | Forests | Every elf lives 40 years longer, strong traditions |
| Kobolds | 4.9% | Mountains, arid lands | Cheap defence, collective labour |
| Trolls | 3% | Swamps, cold | Devastated land recovers quickly, few in number |
| Giants and ogres | 2.4% | Mountains, tundra | Powerful units, enormous food consumption |
| Werebeasts | 2.4% | Forests, hills | Strong at raiding, distrusted by neighbours |
| Fairies | 1.9% | Forests, islands | Diplomacy and treaties, tiny population |
| Vampires | 1.3% | Overcast and wooded lands | Outcasts, live off populations of other races |
| Witches | 1.75% | Forests, swamps | Healers and herbs; ruled by women |
| Centaurs | 1.75% | Steppes | Fast army, weak fortresses |
| Minotaurs | 1.75% | Hills, islands | Cities like mazes: strong defence, slow trade |
| Satyrs | 1.75% | Foothills | Feasts and drink; they eat more |
| Harpies | 1.75% | Mountains | Raids and nests that are hard to reach |
| Nagas | 1.75% | Warm river valleys | Rich harvests by the rivers |
| Ponies | 1.1% | Meadows | Crafts; weak infantry |
| Ratkin | 1.1% | Harbours | Spies and healers; fall ill easily |
| Spiders | 1.1% | Jungle | Silk and quick building; newcomers are afraid |
| Catfolk | 1.1% | Savanna, warm woods | Skilled hunters; hard to unite |
| Gnolls | 1.1% | Dry hills | Raiders without heavy cavalry |
| Bearfolk | 1.1% | Cold forests | Great stores, few but heavy soldiers |
| Foxfolk | 1.1% | Edges of the woods | Trade and talk; poor discipline |
| Ravenfolk | 1.1% | Cold coasts | Books and secrets, small army |
| Molefolk | 1.1% | Soft hills, plateaus | Cheap mines, hopeless riders |
| Mothfolk | 1.1% | Warm forests | Weavers who move easily |
| Birdfolk | 1.1% | Hot plains | Honest to a fault: calm at home, poor traders |
| Hivefolk | 1.1% | Flowering meadows | Good harvests; one illness for all |
| Fishfolk | 1% | Warm coasts | Sailors and fishers |
| Crabfolk | 1% | Rocky coasts | Armour and slow marches |
| Frogfolk | 1% | Warm swamps | Poisons, medicines and rice |
| Lizardfolk | 1% | Hot lowlands and deltas | Tough hunters; quarrels at home |
| Otters | 1% | Rivers | River trade, small army |
| Selkies | 1% | Cold coasts | Sailors; few will fight on land |
| Bogfolk | 1% | Cold swamps | A land that swallows armies |
| Salamanders | 1% | Hot hills and mountains | Pottery and fire |
| Dryads | 0.75% | Old forests | Diplomats who will not sell timber |
| Mushroom folk | 0.75% | Damp forests | Long memory, slow march |
| Gardeners | 0.75% | Warm plains | Food and herbs, small army |
| Snagfolk | 0.75% | Wet forests | Need little food, walk slowly |
| Glass people | 0.75% | Sandy coasts | Honest envoys, brittle soldiers |
| Cloud people | 0.75% | Wet mountains | Rain for the fields, few soldiers |
| Antfolk | 0.6% | Savanna | Builders and soldiers, clumsy crafts |
| Slimes | 0.6% | Swamps | Join lands easily, keep ranks badly |
| Shellfolk | 0.6% | Warm shallow coasts | Pearls and patience |
| Crawlers | 0.6% | Rainforest | Dig well, build roads slowly |
| Knotfolk | 0.6% | Rivers and straits | Bridges and ropes; soft infantry |

The undead are not part of the general draw; see section 7.

**Long life [D]** (author, 28.12.2026): a character lives 40 years longer as an elf and 1,000 as one of the undead. It goes by the character's own people, so an elf at a human court has it and a human at an elven court does not. Whoever changes their people gains or loses it at once. In countries of vampires everybody lives 40 years longer for now (`TODO.md`).

### 6.2. Implementation

- Each race is a culture group with one language. Its peoples are cultures of that group, prepared before the game starts, because cultures cannot be made in a running game.
- The bonuses of a race are the `country_modifier` of its group (`data/races.yaml`). `location_modifier` works and carries the trade of a people, on its culture; `character_modifier` is not used and not tested **[?]**. What depends on the land comes from script, as a location modifier (`data/race_traits.yaml`).
- Appearance: the closest vanilla human models. This is a v1 limitation; an icon and a flag show the race in place of models **[P]**.

### 6.3. Vampires as outcasts

The gods declared them a heresy **[D]**.

- They have their own faith, the "Blood Covenant", without gods: no miracles and no favour **[D]**, and no contribution to anyone else's pools.
- All sacral countries have a permanent relations penalty towards them, and their neighbours a casus belli against them **[P]**.
- **An estate, not a race** (author, 27.12.2026): the nobles of a monarchy, the burghers of a republic and the clergy of a theocracy have another name, four privileges of their own **[P]** and live 40 years longer, as long as they belong to it. Numbers: `data/vampires.yaml`.
- Income and army strength depend on the number of subjects (the "blood tax") **[D]**. Everybody outside the estate pays **[P]**: a month 0.5, 1 or 1.6 gold from each 100,000 people by the level of the tax, and up to +25% levies.
- They are a living race, not undead. Relations with necromancers are neutral **[P]**.

### 6.4. What races, peoples and a past open [P]

Beside numbers there are things of one's own: a unit, a building, a law, an offer to a neighbour. The kinds, and which of them a computer takes by itself, are in `data/kinds_of_rewards.yaml`; what no computer takes, a script hands out. How to design a reward, with triggers, comparative advantage and balance: `REWARDS.md`.

- **Races:** one feature for each of the 50 (`data/race_features.yaml`), and each has something that keeps it from filling the world: a price, a pause or a limit. Only the dwarves get a reason for war **[D]**.
- **Peoples:** every people keeps +10% of one good, which is drawn **[D]**. A third of them get a gift besides (`data/people_gifts.yaml`), by their land, their way of life or their fate. Two peoples of one province never have the same.
- **Past of a country:** `data/past_gifts.yaml` has a test for each gift, such as five famines. A country gets the two rarest that it fits and reads why. What happened to the country it came from counts up to the day it left. In world 1 five of six countries have at least one; the others get the Empty Drawer.
- **Past of a place:** a town that changed hands ten times, a field with 20,000 dead, a port with four floods. The gift belongs to whoever owns the place.

### 6.5. Advances of the ages [P]

Without them a country has all that is its own on the first day. `data/advances.yaml` has 210 advances for the ages 2 to 6.

- **An advance makes grow what the country has already:** its feature, its gift, its past. No new source of rewards comes.
- **Calendar:** age 2 the past and the way of life, age 3 the race and a custom, age 4 the people and the head of the pantheon, age 5 the race and a custom again, age 6 the way of life. Deeds after 1337, such as a siege held out for a year, open up to two more.
- **Sums:** race, way of life, gods and past together give at most 25% food. Before the advances 56 countries of world 1 are above the 15% that religion alone may give, and none above 25%; in the history of 02.01.2027 it is 80, and three are above 25%. No advance adds a plain number to what has a ceiling.

---

## 7. Necromancers

### 7.1. Concept

Republics of antitheists waging war on the gods. Their image is that of revolutionaries: purges, plebiscites, offices assigned by lot, a sincere belief in liberating the world. They are played as a fully fledged side, not as caricature evil.

### 7.2. Rules

- **Not a separate race.** The "Necromancers" from group 5 of the draft are the "undead" race plus an ideology and their own faith **[D]**.
- **Faith:** the "Teaching of the Apostate", without gods. Its followers contribute nothing to any pool.
- **Population** is mixed: living citizens of various races and undead.
- **Undead** are a separate race **[D]**. They do not reproduce, eat or fall ill; characters neither **[D]**. A character of theirs lives 1,000 years longer **[D]** (6.1). Conversion erases the original race **[D]**; for characters it remains in texts.
- **Conversion:** an action that turns part of the living citizens into undead through `change_pop_culture`. The larger the share of undead, the lower the country's growth.
- **Upkeep:** bodies need maintenance, so undead require money or goods instead of food.
- **Constructs:** mindless undead exist only as units, not as population.

### 7.3. Movements and the shield [D]

Changed by the author on 26.12.2026; it replaces the single scale of purity. The society is described in `NECROMANCERS.md` (in Russian).

- **Every movement has a value of its own from 0 to 100, and all of them work at once.** The bonus of a movement grows with its value.
- **Nine movements:** Orthodox, Liquidators, Humanists, Radicals, Revisionists, Avant-gardists, Collectivists, Restorers and Deliverers. The Deliverers put the search for the afterlife first: they want to bring captured citizens home from it. The game never says whether there is one.
- **The shield** weakens what hostile gods send. A republic can hold 300 points of all movements together; everything above that weakens the shield. All movements at 100 mean no shield. The number is not final. **[P]** One point of shield for every three points above 300.
- **People belong to movements:** rulers, ministers and candidates. An election win raises the movement of the winner strongly.
- **A ruler has a term [D]** (author, 28.12.2026): five years **[P]**. Women may be elected too, age counts for nothing, and whoever ruled in the last ten years is chosen only when there is nobody else **[P]**. In a republic of witches the council of women still elects for life.
- There is no shared pool: each republic relies on itself.
- The politics get a window of their own.
- **Rise and fall [P]** (`data/movements.yaml`): a year the movement of the ruler gains 8, that of each minister 2, and each movement 4 while its own condition holds (the Liquidators at war, the Humanists with stability of 50). Every value loses 5% a year. An election gives the winner's movement 20.
- **Rites [P]:** one a year. A campaign gives a movement 15 for three months of income, a purge takes 30 for 8 stability. The computer purges when the shield is below 70.
- **The shield is a chance [P]:** at 80 four of five deeds of hostile gods do nothing. A stopped deed is spent like any other: that god does not try again, and the republic is left alone for ten years. `purity` shows it. A thin shield also brings bad harvests, and after one somebody may find the Extra Barn.

### 7.4. Place in the world

- The gods demand that their followers fight the necromancers, but sacral countries are more occupied with each other.
- 5 republics appear in the history, from year 60 on. At least 2 must survive to the start of the game, with a combined population of no more than 15% of the world **[P]**.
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

Numbers **[P]** (`mod_src/play/.../fu_schism.txt`): after the 25 years 2% a month while all conditions hold; three months to choose a side; 30% of the believers follow at once, then 5% a year; the power of both gods is added up and divided by the believers, those of the old faith count half for each. A side with less than a sixth of the other has lost after five years; after thirty years both stay. Then no schism for 40 years.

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

- About 400 one-location countries **[P]**, on all continents **[D]**. Each starts with twice the people of its race's number, to make up for the 800 there were before **[P]**.
- Race is chosen by the shares in 6.1, the place by the race's preferences, the faith by place and race.
- A minimum distance between points. At least 3 points per race.
- Neighbouring points of the same race more often share a faith, so that regions form.
- Four countries of five are monarchies. The rest have the other government that suits the lifestyle of their faith, a republic, a theocracy or a horde; some lifestyles take one more readily than others (`data/lifestyles.yaml`) **[P]**.
- Vampires always follow the Blood Covenant and rule over people of a neighbouring race. Necromancers do not exist at the start; the first ones appear during the run.

**Raw goods.** Every world has its own **[D]**. `tools/raw_goods.py` gives each location one good from the seed before the countries are placed, because miners and traders look for certain goods. Terrain, vegetation, climate and coast make a good more or less likely, but seldom forbid it: gold is more common in mountains, wool on grassy plains. The number of locations per good stays as in vanilla **[P]**. The weights are in `data/raw_goods.yaml`.

**Goods of our own.** `data/goods.yaml` describes them, `tools/goods.py` turns them into script. Prices and demand are first guesses **[P]**.

| Good | Where | What for |
|---|---|---|
| Mammoths | Cold land | Meat, and ivory from the Mammoth Hunting Grounds |
| Grief Silk | Warm woods and jungle | Cloth for nobles. A location where many died gives half as much again for 10 years |
| Gaitwood | Cold woods and wetlands | Treadle Pumps, which make mines larger, and repair sets |
| Citizen's Repair Set | Made in workshops of the necromancer republics and in ports | The undead need it as the living need food |

**Anomalies [D].** One or two cold locations of a world grow winter rice, twice as much as an ordinary rice field. A modifier in the location explains it, and a country starts nearby. In four or five places, in any land and at random, the ground itself breathes out glass **[D]** (author, 27.12.2026); half as much again as an ordinary deposit gives **[P]**.

### 9.2. Simulation rules

| Rule | Description |
|---|---|
| Period | Years 1 to 1337 **[D]**. The first and the last year are in one place, `calendar` in `data/simulation.yaml`; the bookmark, the rules and the checks follow it |
| Mixing | Countries and peoples mix about 10 times as much as at the normal pace **[D]**. One number, `mixing: 10`, drives it: settling, new countries, collapses, civil wars and disasters run in 10 months of a year, emptied land fills 10 times sooner, and people grow and crowd faster in step **[P]**. Research, wars, the gods, heresies and the lives of people keep their pace |
| Technology | Starts from zero. Research speed is tuned so that by 1337 countries know the same as vanilla countries do at the start **[D]**: 62 advances, measured in the unmodified game (`data/start_advances.yaml`). Advances that vanilla countries learn later are closed, and so are later ages |
| Institutions | Feudalism and legalism pass from neighbour to neighbour by script, because a third of those 62 advances needs them and the game spreads them too slowly **[P]**. When the world is exported, Meritocracy stays only in the subcontinent where it began, because in vanilla only East Asia has it **[D]** |
| Settlement | Script: a country with surplus population takes a neighbouring empty location. Vanilla colonisation is not designed for this **[P]** |
| New countries | Some settlers found a country of their own with the race, faith and government of the old one; a coastal country can do it across the sea **[P]** |
| Room for people | A place has the whole population capacity, as in the world of the player **[D]** (author, 2.1.2027; until then 40%). Near it people multiply more slowly, above it not at all; towns, cities and good land have more |
| Food | Hunger bounds the number of people instead **[D]**. In the history only, everybody eats twice as much as in the game until year 600 and 2.5 times as much from year 900 on; tribesmen, who eat nothing there, eat half as much as peasants **[P]**. That keeps the world of 1337 near the size of the vanilla one |
| Starting food | A new country and a newly settled place begin with full stores **[D]** (author, 2.1.2027), and its people eat only as much as in the game for 10 years, those of year 1 for 20 **[P]** |
| Large locations | In both worlds a location holds more people for each 100 pixels of its area on the map **[D]**, by its vegetation **[D]**: 1,600 on grassland, in woods and in jungle, 3,200 on farmland, 800 in forest and on sparse land, 320 in deserts, before the percentages of climate and the like. A usual place on grassland gets 12 thousand, the largest place of all 164; there is no limit **[D]**. The room that vegetation gives whatever the area is 70% of the game's: 70 thousand on farmland, 35 on grassland, in woods and in jungle, 17.5 in forest and on sparse land, 7 in deserts **[D]**. So places under about 940 pixels hold less than in the game and larger ones more; a stopgap against regions of many tiny places until the mod has a map of its own **[D]**. In the game area gives no room at all |
| Against giants | Only when the ten richest countries hold more than 30% of the tax base of the world **[D]**, chance may break them **[D]**: the larger the country, the higher the chance of civil war and collapse. A fallen country breaks up by areas. The author kept the 30% on 26.12.2026, knowing that this will probably never happen: they held 9% to 17% in the years 1 to 233, and 16.9% in vanilla. At other times countries break only for a reason: lost reach, disasters, wars, unrest |
| Idle raw goods | A location whose raw goods have a whole level without workers loses one level **[D]**: with a chance of 10% a year, on ownerless land every year **[P]**. Settlers on empty land without any level get one for free, in the history only **[D]** |
| Lost reach | A country that has no control over a part of its land loses it **[D]**. Three or more locations of one area with less than 5% control first become a people of their own if at least 30 thousand live there (2% a year), then leave as a separatist country (1% a year; 5% for ten years after a disaster in the country, and during a civil war) **[P]**. Land where another people lives only has to leave. If no name is free for a new people, the land leaves without one. This is the only way a new people is born **[D]** |
| Unrest far away | A location with less than 5% control has more unrest and separatism **[D]**, so the rebels of the game come sooner |
| Disasters and reach | A location that a disaster strikes loses 20 points of control at once, and for ten years it can have 30 points less **[P]**; capitals are spared. So a famine or a plague makes a country come apart at its edges **[D]** |
| Governments | When fewer than 18% or more than 22% of countries are non-monarchies, one country a year changes its government to one that suits its faith **[P]** |
| Growth | People multiply faster than in the game, and disasters take it back **[D]**: 0.3% a year without mixing, 2.55% with it **[P]** |
| Markets | While the world has fewer than 130 markets (vanilla has 128 in 1338), one a year appears by itself in the largest place that has no access to any and at least 10 thousand people **[P]**. It stands in for the AI, which founds hardly any |
| The young world | The same modifier that makes people multiply makes development cheaper for every country **[D]**: buildings (efficiency +50%), new markets, towns and cities (−75%), levels of raw goods (−50%) **[P]**. Spies find a cause for war half as fast again **[P]**. The world grows old: the discounts are whole until year 600 and fade to nothing by year 900 **[D]**; the growth of people stays |
| Reach and cores | Control comes only from the reach of the capital: integrated land and cores give none of their own, as they do in the game **[D]**. The capital reaches farther **[D]**: reach is lost half as fast on the way **[P]**. Settled land is not a core at first **[D]**; it counts as conquered, because the game makes a core of a colony within a year. Conquered and settled land becomes a core by itself in 5 to 10 years **[D]**, if its people are of the country; a minister shortens it to about 4 **[P]**. A country has no core on land that left it, so the AI does not fight for what it cannot hold **[P]**. All of it only in the history **[D]** (author, 27.12.2026) |
| Shrunken towns | A city with fewer than 15,000 people becomes a town, a town with fewer than 2,500 a village **[D]**, with a chance of 20% a year **[P]**. Without an owner it already happens below 30,000 and 5,000, tribesmen not counted **[D]**, one step every year. The game never takes a rank away by itself |
| Disasters | Pestilence, famine, eruptions, magical cataclysms. A location with fewer than a thousand people left loses its owner and stays empty for 50 years, divided by the mixing **[P]**. Some of the survivors flee to a neighbouring country and take their race and faith with them **[P]** |
| A crowded world | Pestilence, pandemics and famine come more often when the world is full: as usual up to 350 million people, evenly more above that, 3 times as often from 475 million on **[D]**. Eruptions and cataclysms do not, because they take countries and markets with them |
| Great cataclysms | Take the owners of about 85% of a whole subcontinent for 100–300 years, divided by the mixing, a few times in the history **[P]**. Of the people 70 to 90% die **[P]**, and 70% of the works of art there are lost **[D]** (author, 28.12.2026). The rest become tribesmen, and in each area the three largest peoples found societies at once, which own no land **[D]** (author, 27.12.2026), unless the world has 900 societies already **[P]**; settlers find them there later and take them in. A region that dies out by an upheaval works the same way. The numbers follow the balance: the world should come close to the vanilla targets (author, 26.12.2026). More likely while less than 30% of the land is empty **[P]** |
| Upheavals | About 280 in a history, half of them after year 937, because their traces wash away **[P]**. Fourteen kinds without a story **[D]**: a boom; a region that dies out; lean or fat years for a region; one of the ten richest countries falls apart, if they hold too much; a small country with a very strong army for 16 years; a strong army for one generation; a people that moves to another region; an emptied border between two countries; the small countries of an area become one; a huge country that rots at the edge, under the same condition as the collapse of a rich one **[D]**; war cheap on one continent and dear on another; a league of tiny countries; a country that collapses and disasters pass by for 200 years. |
| Bonuses | Short and strong, so that regions differ: half as much raw goods again, 30% better crafts or 40% cheaper buildings, for 20 years. They strike a random country, a region, one kind of land or all places of one raw good on a continent, about 12 at the same time **[P]**. Only in the history **[D]** (`data/windfalls.yaml`) |
| Great learning | So that some countries know much more than others **[D]** (author, 27.12.2026): two a year learn three times as fast for 40 years, about 80 at the same time **[P]**. Only countries with three or more locations. The limit of 62 advances holds for them too, so the difference is largest in the middle of the history |
| Good and bad years | Harvests, floods, long winters, storms, luck in crafts and trade: small modifiers for 1 to 5 years, about 25 a year in the world **[P]** (`data/years.yaml`). Only in the history, not in play **[D]**. A magical storm marks every place on its way |
| Quarrels of gods | A quarrel takes two gods whose followers went to war in that year, peace two whose followers are not fighting **[D]**. The god of the dead also blames the god of the other side: 4 points for a thousand dead of a great battle, more and more slowly up to 80. Half of a grudge is forgotten in 20 years, half of a quarrel without a war in 100 **[D]** |
| Home land | A race has about a fifth more room on the land that it likes and a fifth less on land that does not suit it; settlers choose home land twice as often and bad land half as often **[D]** |
| Schisms and heresies | Enable dormant faiths. They use no more than half of the reserve; the rest is left for the player |
| Gods | The pool and favour work in a simplified form; demands are resolved automatically |
| Necromancers | Five republics appear from year 60 on. If only 2 are left alive, they receive hidden protection: a war against them ends at once. If fewer than 2 are left all the same, the teaching comes out of hiding in another country **[P]** |

The numbers of these rules are in `data/simulation.yaml`. The build `fu_quick` uses larger ones, so that everything happens within 25 years and can be checked in minutes.

### 9.3. Log

Each event is written as one line through `debug_log`:

`FU|<date>|<type>|<who>|<whom>|<where>|<details>`

Types in v1: `SPAWN`, `EXPAND`, `WAR_START`, `WAR_END`, `COLLAPSE`, `CIVIL_WAR`, `SCHISM`, `HERESY`, `CONVERT`, `MIRACLE`, `DISASTER`, `GOD_REL`, `GRUDGE`, `RACE_EXTINCT`, `MARKET`, `STRUCK`, `CUSTOM`, `WEATHER`, `FORTUNE`, `UPHEAVAL`, `WINDFALL`, `PEOPLE`, `HOUSES`, `ARMY`, `END`, `CAPITAL`, `BATTLE`, `SIEGE`, `LEADER`, `RANK`, `TAKEN`, `SUBJECT`, `VIEW`, `PRIMARY`.

- Countries are written by tag, locations by their key, gods, faiths and races by their id in `data/` and `world.yaml`.
- `SPAWN` has four words in the details. First the reason: `start`, `daughter`, `overseas`, `collapse`, `control` (separatists: land out of reach of its country) or `other` (the game made the country; the yearly pulse finds it). Then the number of the country, its people and its faith.
- The game gives the tag of a dead country to a new one, so a country is known by its number. The script keeps it in the variable `fu_life`.
- `END` is the end of a country: who took it, its last capital, and in the details how (`military`, `diplomatic`, `civil_war`, `colonize`, `annexed`, or `landless` without an annexation), its number, its people and the largest number of locations it ever had. The most is counted once a year.
- `CAPITAL` is a new capital, with the old place, the number of the country and the reason in the details: `chosen` by our rule, `war` while the country is at war, or `other`.
- `BATTLE` is a great battle: the winner, the loser, the place, and in the details `land` or `sea`, the dead of the loser and the dead of the winner. `SIEGE` is a fortress that changed hands: `capital`, `fort`, or `freed` when its owner took it back. A line `LEADER` follows for each commander, with the same place and date: `won`, `lost` or `siege`, and the name in English, because the person may be dead in 1337.
- `RANK` is a place that got another rank, with its owner and in the details the new rank (`village`, `town`, `city`, `megalopolis`) and the direction in one word: `town_up`, `village_down`. `TAKEN` is one place that changed hands in a peace: the new owner, the old owner, the place and its people in thousands. The terms of a peace are all such lines of the two countries on its date.
- `SUBJECT` is a country that got an overlord: the subject, the overlord, and in the details the kind (`vassal`, `tributary`, ...). `free` means that it has none any more; the second country is then the old overlord. The yearly pulse finds what no hook tells, so the date may be up to a year late. A subject that is annexed has an `END` and no `free`.
- `GRUDGE` names the god of the dead and the god who is blamed, with the number of the dead in the details. `WINDFALL` has the kind and the target of a bonus in one word: `ore_region`, `craft_country`.
- `CONVERT` has the old faith there, `SCHISM` the faith that split, `DISASTER` its kind, `CIVIL_WAR` the word `size` when our rule against giants started it.
- `DISASTER` names the country that owned the place at that time, and every country that lost people to it gets a line `STRUCK` with one of its places and the kind. `MARKET` is a market that our rule founded. `CUSTOM` tells what a country has chosen: the shape of werebeasts, the blood tax of vampires, the craft that humans learned. `WEATHER` is a harvest, a flood, a long winter or a storm, `FORTUNE` good or bad luck in crafts or trade; both have a line for every country that is touched. `UPHEAVAL` is one of the upheavals of 9.2. `PEOPLE` is the birth of a people, with the people it came from and the place, or its end (`gone`), with the people that took in the last of it. One slot can hold several peoples one after another, so a people is its slot together with the date of its birth.
- `VIEW` gives a people, the people it now sees differently and the direction (`up` or `down`). `PRIMARY` gives the country, its new main people and, in the details, the old one.
- Once a year a line `FU_STATE` gives the number of countries, owned locations, people in thousands, awakened faiths and republics. A line `FU_WORKS` gives the places with an idle level of raw goods and the levels lost. They are not events.

**Risk of losing history.** The game cuts `error.log` into parts of about 1 MB and keeps only five old ones. `debug.log`, where our lines go, was not cut at 28.8 MB, and the whole of 1–1337 gave only 7.8 MB in the probe world. Its limit is unknown, so the copy stays as insurance:

- the `logcopy` script copies `debug.log` and all its rotated parts to `worlds/<seed>/log/` on a timer **[D]**;
- the interval is 1 minute. In M0 the copies had no gaps even when the game wrote more than 1 MB per second;
- `game.log` repeats every script error and is not cut either: the full probe run wrote 6.4 GB. Errors must be cleaned up before long runs, and the free disk space checked;
- the game stops by itself after the given number of months. Saves are made at given dates every 25 years, and an interrupted run continues from the last save.

### 9.4. Export

The last save provides location owners, population, countries, capitals, rulers and dynasties, development, buildings, diplomacy, enabled faiths, `R`, the gods' power and favour.

- **Chronicle.** Events are weighted by scale. The 100–200 most important go into the world's history, and 3–7 into each country's description, in both languages.
- **Where it is read.** The world's history is in the encyclopedia, in pages of 20 events; a country's is in its description before the start. The chronicler tells what mortals saw and does not know what the gods are **[P]**.
- **Names.** Locations, provinces and regions get names in the language of the dominant race. A location that was a country's first one keeps the name of that country. Earth names are not shown to the player **[P]**. Countries and faiths get their final names here, after the history (PLAN 5.7c, 5.7d).
- **What is absent at the start.** Active wars are ended with a truce of 5 years; the land stays with its owners **[P]**. Armies, loans and constructions are not carried over. Literacy is set by the game itself.
- **Countries without land.** Societies, leagues, banks, orders and hordes that live by their army come from the save like the others; their names are made at the export (section 9.4a). Societies are drawn anew from the people on empty land, one for each people of a region with at least two places and 1000 people, at most 450 **[P]** (vanilla 453): the history had 1280, half of them tiny.
- **What waits for M6.** The gods' power is kept in the exported data, but nothing in play uses it yet.

### 9.4a. Tribes and countries that do not live by land

They are part of the history **[D]** (author, 27.12.2026). The numbers are in `data/kinds.yaml`, the rules in `fu_kinds.txt` of `mod_src/sim` **[P]**.

- **Tribes.** One monarchy in seven of year 1 is a tribe, more often in harsh land. Part of the peasants of tribes, hordes and harsh land are tribesmen, about 20% of all people, as in vanilla. In tribes and hordes part of the children stay tribesmen. In any other country 4% of the tribesmen on core land become peasants every ten years **[P]** (a fifth until 2.1.2027, when tribesmen began to eat): without it those who joined a country after a cataclysm stayed tribesmen for centuries, 42% of all people in 1337. The export changes nobody's class on the land of a country and adds no people to reach a share of vanilla **[D]** (author, 2.1.2027): what the history has not made is not there. Only people on land without an owner all become tribesmen, and each house of a league or a bank takes up to 200 workers from the peasants around it. Tribes stay between 8% and 14% of all countries: above it the richest one settles down, below it a small poor monarchy becomes a tribe. In the history and in play the AI also makes a monarchy of its tribe by the action of the game, on the conditions and at the price of the game **[D]** (author, 27.12.2026); in vanilla only a player can. They do not count as non-monarchies in section 9.5.
- **Societies of Pops** hold the place of people on empty land **[D]** (author, 27.12.2026). In year 1 about 2500 places without an owner have people. Each people that lives side by side there is one society; land that a disaster empties gets one again. When a country settles the place, its people become the country's.
- **Leagues, banks and orders** live by their houses in the towns of others: at most 4 leagues, 3 banks and 4 orders. A league begins in the largest market place, a bank in a town, an order among its believers. Those of the AI open new houses when they have gold, first in their own region, then in the subcontinent, then on the continent. A bank keeps 300 gold for loans and has at most 30 offices **[P]**.
- **Armies.** The 30 largest hordes with at least 8 places live by their army, as in vanilla: such a country falls when its armies are beaten. The army of a conquered country of 8 or more places goes on without it in one case of four: it camps on the nearest empty land with some of its people. A host of the AI hires men for its gold and attacks a weaker neighbour to win a home.

### 9.5. World acceptance [P]

A world that fails the check is discarded or reworked.

| Measure | Requirement |
|---|---|
| Living races out of 49 | At least 25 **[P]**; it is no loss if some die out **[D]** |
| Largest country | No more than 12% of the world's population |
| Number of countries | 300–1800 **[D]**; the script founds no more above that, and vanilla starts with 1566 |
| Non-monarchies | 15–25% |
| Living active faiths | At least 10, none with more than 35% of the population |
| Necromancer republics | At least 2, no more than 15% of the population |
| World population | 50–130% of vanilla (197–512 million) **[D]**; it swings with the cataclysms |
| Technology | Median within 10% of the vanilla start |
| Empty land | 20–45% of ownable locations have no owner, so that there is something to colonise (35% in vanilla) |
| Markets | 50–150; vanilla has 80 at its start in 1337 and 128 a year later. Without a market land gives no taxes |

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
├─ data/            races, aspects, aspect_pairs, spheres, lifestyles, heresies, outcasts, names, raw_goods, goods, simulation, start_advances, kinds, slavery (YAML)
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
**Done when** a history up to 1337 passes the acceptance check in 9.5 and is exported with the tools of M4.

### M6. Gods in play
Everything about religion: pools, favour, religious modifiers, miracles, holy sites, demands, events of the spheres, AI, the schism and events between gods, necromancers, vampires, customs.
**Done when** the schism goes through all four phases and, over 100 years of observation, the AI asks for miracles, some requests are refused, and no pool stays at zero or at its maximum the whole time.

### M7. Features
What is not religion (author, 28.12.2026): works of art that remember the history, races with more character, bonuses from the past of a country, more unique places.
**Done when** the features that the author has chosen work in the game, and a history made with them passes the acceptance check in 9.5.

### M8. Release
Texts in two languages, selection of worlds.
**Done when** a game can be played to the end without a crash, and one world has been published (one for the first version **[D]**).

---

## 12. Risks

| Risk | Consequence | Response |
|---|---|---|
| A full history takes about 15 hours | One world per night | Runs in parts that go on from the last save (`tools/long_run.py`) |
| The AI cannot cope with an empty world | Extinction or stagnation | Scripted settlement and initial help |
| Assimilation is on; its speed was measured only over short runs (3.2), not over a whole history | A race or many peoples disappear | Check the race counts in each run; change the numbers in `data/peoples.yaml` |
| A shared people brings countries together | More alliances, slower conquest inside a people | Lower the opinion bonus for a shared culture |
| 114 aspects: a lot of text in two languages | M1 and M8 drag on | Sphere templates; texts can be added in parts, as the mechanics do not depend on them |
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
3. The races on the bench: the strange ones and those with magic in place of blood; traits of their own for the 37 races of 26.12.2026.
4. A mighty miracle of its own for each aspect, where only its sphere has one.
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
