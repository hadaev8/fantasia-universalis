# How to design a reward

An instruction for whoever invents, changes or checks a reward: a person or a model. A reward is anything that a country, place, people or person gets and others do not: a number, a unit, a law, a visit from a cat.

**Labels:** **[D]** decided by the author, only the author may change it. **[P]** a proposal that stands until the author objects. What has no label is a fact from the files, the trials or the count of world 1 (2 January 2027).

The rules of the single systems are in [SPEC.md](SPEC.md). If this file and the specification differ, the specification is right.

## 1. The short version

1. **Start from a difference between countries**, not from a modifier that is still free.
2. **Say who gets it and when** in one line that a script can check. Count how many countries of world fit.
3. **Choose the kind** (part 3). Prefer a thing of its own to a plain number.
4. **Ask what the country now does better than its neighbour**, and what it gives up for that (part 5).
5. **Choose the size** from the tables in part 6 and look at the ceilings.
6. **Say what limits it:** a price, a pause, a limit or a place where it does not work.
7. **Say what the computer does with it.** If it does nothing by itself, a script has to hand it out.
8. **Write the exact effect**, then the text, then run the checkers (part 8).

A reward is finished when a stranger can build it from its line in the table without asking anything.

## 2. Where rewards come from

Each source has one job, so that the player can tell why the country has what it has. A new reward goes into one of these. A new source needs a strong reason **[P]**.

| Source | Its job | Usual size | Table in `data/` | State |
|---|---|---|---|---|
| **Gods** | A lasting character of the faith: a number and a slow pull of values | Half of what the unmodded game gives by a god, doubled with a single god | `religious_modifiers.yaml` | in the game |
| **Miracles** | A strong effect now, paid with favour | By tier: 20, 40 or 100 favour | `miracles.yaml`, `mighty.yaml` | in the game |
| **Holy sites** | Make one place worth having | By importance from 1 to 5, at most +40% in the place | `holy_places.yaml` | in the game |
| **Customs** | The choice of the player, one slot in 100 years | One main bonus, usually with a price | `customs.yaml`, `later_customs.yaml` | in the game; the later ones not yet seen there |
| **Events and marks** | Small surprises; a person with a gift | Two or three choices | `events.yaml`, `marks.yaml` | in the game |
| **Race** | One thing that no other race does, beside 1 to 4 numbers | A unit about 10% better, in its place and not everywhere | `races.yaml`, `race_features.yaml` | the numbers are in the game, the features are tables |
| **People** | What grows or is made where they live | +10% of one good for everybody **[D]**; a third have a gift besides | `people_gifts.yaml` | the good is in the game, the gifts are a table |
| **Past** | The country learned from what happened to it | The two rarest gifts that it fits | `past_gifts.yaml` | a table |
| **Ages** | What the country has already grows | 8 to 12 advances from 1342 to 1837 | `advances.yaml` | a table |

## 3. Kinds of rewards

### 3.1. Things of one's own

The list with the exact conditions is `data/kinds_of_rewards.yaml`. Nearly all kinds were tried in the game; a rule of its own was written but not yet seen there. At most a quarter of one table may have the same kind; the checker counts it.

"By itself" means that computer countries took it in the trials. Where it says "script", none did, and the reward has to hand itself out.

| Group | Kinds | The computer | Good for |
|---|---|---|---|
| **Army** | Unit, ship, ability of an army or fleet | by itself | Showing on the map who is who |
| | Levy | by itself, only in war | Large weak armies. A levy takes the strongest unit that it may use, so a few strong guns replace all infantry |
| **Land** | Recipe in a building open to all, road ahead of its time, town right | by itself | Trade, and making a good in another way |
| | Own building, own building abroad | script | Something to build, to conquer and to burn |
| | A place changes for ever | script | Memory on the map |
| **State** | Law, task of the cabinet, advance | by itself | A choice. A task is paid for with the minister's time |
| | Privilege, reform, order of succession | script | Estates and the crown |
| **Others** | Offer to another country, reason for war, kind of subject, league, hired company | script or event | Stories between two countries; the best of them let the other side answer |
| **Course of things** | People move, a war or an army goes another way, weather, a rule of its own | script or event | What no number can do |
| **Growth** | What it has gets better | by itself, through an advance | Later ages, without a new system |
| **Number** | A plain modifier | by itself | The last choice, or the small second half of a reward |

### 3.2. Plain numbers

Search for a modifier with `python tools/modifier_list.py`: the page `.run/modifiers.html` shows what each does and how much the unmodded game gives.

- **A number has to change a decision.** More fish changes where one settles. 2% more prestige changes nothing.
- **Too weak to be a main bonus: tradition and spying** (author, 01.01.2027).
- **A taste is neither a bonus nor a price** **[D]**. More demand for a good is an advantage for whoever makes it.

### 3.3. What a reward is never

- Growth of the population, for a race or a custom **[D]**.
- A reason for war for a race, except the dwarves **[D]**.
- Healing, except from the god of Life, and dearly. The gods send no diseases.
- Favour as a gift. It comes only from deeds; a reward may add 0.25 or 0.5 to the yearly deeds.
- New people out of thin air without a strong reason **[D]**. People may move, and then another place loses them.
- A new building where the game has one that does the job. The governor stays the one of the game **[D]**.
- A new pair of societal values without a strong reason **[D]**.
- Anything that breaks the canon in SPEC 2, such as proof that the gods were once people.

## 4. Triggers: who gets it, and when

A trigger has two halves: **who** may have it, and **what starts it**. Write both.

### 4.1. Who

| By | Condition | Changes when |
|---|---|---|
| Race | `culture ?= { has_culture_group = culture_group:fu_ogre_group }` | the main people changes |
| People | `culture ?= { has_variable = fu_gift_x }`, set on the culture at the start | the same |
| People of a place | `dominant_culture ?= { has_variable = fu_gift_x }` | others settle there |
| Faith or way of life | `religion = religion:fu_faith_07` | the country converts |
| Custom | `has_religious_aspect = religious_aspect:fu_cu_errata` | the custom is dropped |
| Past | `has_variable = fu_past_x` on the country or the place, set by the export | never; of a place, the owner |
| Learned | `has_advance = x` | never |
| Land | `topography`, `climate`, `vegetation`, `raw_material`, `is_coastal`, `location_rank` | the land changes its owner |

### 4.2. What starts it

| Start | Use it for | Watch |
|---|---|---|
| **First day** | Race, people, past | The player has to read why: what happened, how often, when last |
| **Advance** | Anything that should come later. The ages begin in 1342, 1437, 1537, 1637 and 1737 | It needs `requires`, a parent without `allow_children = no`, and `ai_weight = { add = 100 }`. The game's readme says that it does not appear later if its `potential` comes true late |
| **Deed or misfortune** | A siege survived, a bankruptcy, 50 years of peace | Use a moment that the game reports: `on_siege_lost`, `on_bankruptcy`, `on_becoming_free`, `on_great_battle_won`, `on_new_ruler`, `on_capital_moved`. The list is `.run/docs/on_actions.log` |
| **Date** | Once a year, once an age | `yearly_country_pulse`, `on_new_age`. Spread heavy work over the months |
| **Button** | What the player aims at a place or a country | The computer does not click. It needs a rule and a pace of its own |
| **Another country** | Offers, treaties, war | The other side gets an event with an answer |

To remember a deed: `set_variable = { name = fu_lived_siege value = yes years = 100 }`.

### 4.3. A good trigger

- **It is rare enough to mean something.** A gift that everybody has is no gift. Aim at 3% to 20% of the countries **[P]**. In world 1 five famines fit 832 of 1,401 countries, so the draw gives each country only its two rarest gifts, and 47 get that one.
- **It is common enough to be seen.** Count with `python tools/rewards.py`. Seven races ruled no country in an earlier history, and one gift for peoples fits nobody.
- **Nobody can farm it.** If losing a war pays, people will lose wars. Use a threshold that hurts, a pause, or "once in a game". Example: a lost war counts only with a war exhaustion of 5 or more.
- **It can be seen coming.** The condition stands in the tooltip in plain words or with game's own system to display triggers.
- **It fits what it gives.** Famines teach ploughing, not cannon.
- **The bad day pays, but less than it cost.** A reward for a misfortune is a comfort and no plan.
- **It says what happens afterwards.** Does the country keep the reward when the reason is gone? What was learned stays; what belongs to a place goes with the place.

## 5. Comparative advantage

### 5.1. What it means here

A country has a comparative advantage in what it does **with the least loss elsewhere**, compared with other countries. It need not be the best at it.

> Two countries make grain and tools. The first is better at both: a hundred workers make 30 grain or 20 tools, in the second 20 grain or 5 tools. For one tool the first gives up 1.5 grain, the second 4. So the first should make tools, and the second grain, although it is worse at grain too. Then trade pays for both.

For rewards this means three things:

- **What counts is the difference, not the height.** If all neighbours get +10% food, nobody has gained an advantage.
- **The reward should push a country further towards what suits it,** so that it becomes worth trading with, marrying or robbing.
- **Every country needs something that it gives up least for,** the poor ones too. That is the best answer to a race that is weak at everything.

### 5.2. How to find it

    python experiments/rewards/advantage.py            the whole world
    python experiments/rewards/advantage.py A4E E7R    single countries

For a good it divides the good's share of the country's labourers by its share in the whole world. 1 is the same as everywhere.

| Index | Meaning **[P]** |
|---|---|
| under 0.5 | Not its business |
| 0.5 to 2 | Like the others: no ground for a reward |
| 2 to 5 | A strength |
| over 5 | Known for it, if it employs at least 5% of the labourers. Below that it is one lucky mine |

For towns, development, literacy, estates and buildings it compares a country only with others of its size. What it finds in world 1:

- In 855 of 1,401 countries one raw good employs half of the labourers or more. Most countries are one-sided already, and **a small country's advantage is usually its one place**.
- Of the 242 countries with more than 300,000 people, 211 have a good at 3 times its usual share that employs a tenth of their labourers. So a real strength can be found nearly everywhere.
- 56 different goods are somebody's best. Fish leads with 103 countries: look past the first line, or everybody gets fish.

The count shows where people work, not what it earns. The price decides the rest: see `goods_supply_in_market` and `relative_raw_material_price` in `.run/docs/triggers.log`.

### 5.3. From an advantage to a reward

| What the country has | What fits | What does not | Example in the tables |
|---|---|---|---|
| Much of one raw good | A recipe or building that turns it into something dearer | +10% of it, if its market is already full | Coins of Glass: jewelry from glass |
| Land that others avoid | A building only for this land | A number for all its land | Night Well: only in dry climate |
| A good place on the map | A toll, a market, an offer to whoever passes | More taxes at home | A Troll at the Bridge |
| Skilled people, few of them | Levels for one workshop, a town right for one town | Larger levies | Masters' Lane |
| Relatives abroad | A building in foreign towns | A better army at home | A Cousin's Counter |
| Weak neighbours, much cavalry | A unit that is strong in its own land and weak elsewhere | A bonus for all battles | The Herd of the centaurs |
| A hard past | What it learned from that | A random number | They Plough Everything |
| Nothing at all | Something that is cheap to begin with | Pity in the form of +1 stability | An Empty Drawer |

### 5.4. Strengthen or repair?

Decide it openly for each reward:

- **Strengthen** is the usual choice. The country gets more different, and trade gets a point.
- **Repair** a weakness only in another way, not with the opposite number. A people without salt boils it from the sea and pays with lumber: it is no longer helpless, but the salt mine is still better. A plain "+20% salt" would only make two countries the same.
- **Never repair everything.** A race that is weak in the field stays weak in the field. Its chance lies elsewhere.

### 5.5. Five questions

1. What does this country now do that its neighbour would rather buy from it?
2. What does it give up: workers, a slot, land, a good, peace?
3. Does a neighbour have a reason to trade for it, to copy it or to take it by force?
4. Can it be lost? An advantage tied to a place, a people or a building is a prize. One tied to the country is not.
5. If the two neighbours had swapped rewards, would anything change? If not, the reward is only a number.

## 6. Balance

### 6.1. Small and large countries

| People | Countries | Share of all people | Middle country |
|---|---|---|---|
| up to 30,000 | 662 | 1.3% | 7,000 |
| 30,000 to 100,000 | 291 | 3.5% | 55,000 |
| 100,000 to 300,000 | 206 | 7.5% | 164,000 |
| 300,000 to a million | 135 | 16.1% | 533,000 |
| over a million | 107 | 71.6% | 2,135,000 |

Half of the countries own 3 places or fewer. So the form of a number decides who profits:

- **Per cent** grow with the country. +10% food feeds about 700 more people in the middle small country and 213,000 in the middle large one.
- **Fixed amounts** (one regiment, 50 gold, one general) are a feast for the small one and a crumb for the large one. 662 tiny countries with a free regiment each are also an army that nobody planned.
- **Months of income, a share of the people, a limit per town** suit both. Use them for prices and for gifts **[P]**.
- **Small countries must not spam miracles** **[D]**. Whatever repeats and costs favour has to respect the weight of the people.

### 6.2. Sizes

| Where | Small | Medium | Large |
|---|---|---|---|
| Discipline, morale | +2.5% | +5% | — |
| Production in the whole country | +1.25% | +2.5% | — |
| Food, literacy limit | +2.5% | +5% | — |
| Taxes of one estate, levies, trade, building costs | +5% | +10% | — |
| One single good | +5% or +10% | +10% or +20% | — |
| Power of the crown | 5% | 10% | 20% |

This is the scale of the customs; the whole list is under `sizes` in `data/customs.yaml`. A number for a race may be twice as high, because a race has no choice. All sizes are first guesses **[P]**.

### 6.3. Ceilings

What the way of life, two gods and all customs may give together:

| Discipline | Research | Morale | Food | Production, taxes | Literacy limit | Migration |
|---|---|---|---|---|---|---|
| 5% | 5% | 10% | 15% | 15% | 15 points | 15% |

- With race and past besides, food is meant to end at 25%. In today's world 1 three countries are above it, at 30% at most. So **no new reward gives plain food for a whole country** until that is settled **[P]**.
- No advance adds a plain number to anything in this table.
- One place gets at most +40% from a holy site. Keep to that for other rewards of places too **[P]**.
- Two sources should not push the same good of the same country. They add up, and the country ends with one button to press.

### 6.4. What a reward may cost

A price is a means to make rewards differ, **not a duty** **[D]**. Some cost nothing. If there is one, it tells the same story as the effect, and the player sees it beforehand.

- **A slot:** who takes this cannot take that. The cleanest price of all.
- **A pause:** once in 5, 20 or 40 years. Best for things that change the map.
- **Something of the same story:** calm people who are sleepy, a rich town that attracts thieves.
- **A risk:** it can be stolen, burnt or called in. Best for the strongest ones.
- **Gold:** in months of income, fixed amount if it makes sense.
- **Bad prices:** a number that the country does not use anyway, tradition, spying, and stability for everything.

### 6.5. Snowballs, wars and noise

- **Whoever wins should not win faster.** Conquest gives land already. Pay for peace, distance, patience and defeat as well.
- **Races take land without a war** in three cases only: the slimes, the tail of the lizardfolk and the will of the halflings. Do not add a fourth **[P]**.
- **Heavy events** reach a country at most once in 50 years.
- **Multiply by 1,401.** Once in 10 years for everybody is 140 times a year in the world. What the player is told about should happen a few times a year.
- **The other side can answer.** It pays, refuses, closes the building or marches on. Without an answer it is only a punishment.
- **No message for everything.** An advance in the tree or a line in a list is often enough; the later customs have no message **[D]**.

### 6.6. The computer

Nearly all countries are played by the computer. A reward that it cannot use is a present for the player alone.

- It takes our advances, laws, units and tasks by itself. It took no privilege, reform, special building or order of succession in the trials.
- Write a rule with numbers: "builds one every 20 years, in the place with the longest peace". Not "when useful".
- It must not harm itself: no tax loss with a loan, no taste for a good that its market lacks.
- Say how often it should happen, and look at that in the trial: under 5% the computer does not find it, over 40% it is no longer special **[P]**.

## 7. How to write one

Each table has its own fields, explained at its top. Most of them have these:

```yaml
night_well:
  name: {en: "Night Well", ru: "Ночной колодец"}
  kind: building                       # from kinds_of_rewards.yaml
  where: {climate: [arid, cold_arid, hot_semi_arid, cold_semi_arid], least: 0.6}
  does: "The building Night Well, 1 for a place, only in dry climate: local_population_capacity_modifier +25%, local_monthly_food_modifier +10%"
  brake: "what limits it, if the effect does not say it already"
  ai: "The script builds one each 10 years, in the place with the most people for its room"
```

- **`does` is an instruction, not a story.** Modifier, size, duration, place. No "stronger", "sometimes" or "a little". The checker rejects vague words and lines that are too long.
- **The story goes into the text for the player,** in both languages: short, dry, with one odd detail. Rude-sounding generated names may stay.
- **Mark it [P]** until the author has chosen it. A table that was kept as a set has not been chosen line by line.

**From a weak idea to a good one.** Idea: "Coast people get +10% ships."

| Question | Answer |
|---|---|
| Who? | A people of which at least half live on the coast: 84 of 465 fit, and the draw gives it to 8 |
| Advantage? | None, all neighbours on the coast get it too. But they have the sea, and the market lacks salt |
| Kind? | A building that makes salt from sea and wood |
| Given up? | 500 labourers and 0.2 lumber a month; the mine stays better |
| Can it be lost? | Yes, it stands on the coast |
| The computer? | The script builds one level each 10 years while the market lacks salt |

The result is the Sea Kettle in `data/people_gifts.yaml`.

## 8. Checks

| Command | What it finds |
|---|---|
| `python tools/rewards.py` | Races, peoples and past: unknown kinds, vague effects, and how many countries fit and get each gift |
| `python tools/advances.py` | Advances, and the sums over all sources |
| `python tools/religion.py` | Gods, sites, events, marks and customs: ceilings, doubles, missing sizes |
| `python experiments/rewards/advantage.py` | What countries are better at than others |
| `python tools/modifier_list.py` | Which modifiers exist and how large they usually are |

**Before it counts as done:**

- [ ] The trigger fits 3% to 20% of the countries, or the reason for another number is written down.
- [ ] The five questions of 5.5 have an answer.
- [ ] No ceiling is broken, and no other reward has the same main bonus for the same reason.
- [ ] The computer uses it or gets it from a script.
- [ ] It says what happens when the owner, the faith or the people changes.
- [ ] Names and texts in English and Russian.
- [ ] The checkers and tests pass.
- [ ] Seen in the game. Until then it says so in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

How things behave in script is in [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md); what was tried is in [experiments/unlocks](experiments/unlocks/README.md) and [experiments/rewards](experiments/rewards/README.md).
