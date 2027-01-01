# Ideas to play with

Ideas that are not decided and not planned. Being here means "worth thinking about", not "will be made" (author, 1.1.2027). An idea that is chosen moves to `PLAN.md`; what waits for a decision of its own stands in `TODO.md`.

Who said what: **(author)** is the author's own idea; everything else is a proposal by Claude **[P]**.

## 1. Setting the gods against each other, or letting one go

**The thought (author, 1.1.2027).** Today the gods quarrel by chance. The same question can be put to the player from several sides, as a choice that changes the world. Such global choices make the game more interesting.

### Why a country would want it (author)

| Who | What it wants |
|---|---|
| **The devotee.** One god has good miracles, those of the others do not interest me | A faith of that god alone, to gather its power and favour fast |
| **The one who cannot stand him.** I do not like this god | Him and his miracles out of the pantheon |
| **The neighbour.** Neither my god nor my pantheon | Trouble for the neighbours |

### What the game has already

- **Events between gods** (6.7c), about six a decade. Each has three answers: reconcile the two for 10 favour, stand by your own god for 5 favour, which makes things worse, or do nothing. It is the same three answers whoever the gods are.
- **Quarrels over the dead** of the followers (5.7e), and alliances that bring gods nearer.
- **The schism** (SPEC 8). It starts at 2% a month while two gods of a pantheon are at −40 or lower. In the omens every country can mend or fan it, at the rupture it chooses a side or the old faith.
- **A side of a schism often is the faith of one god.** In a pantheon of two gods both sides have a single god, so the devotee's wish is the result of a schism.
- **What the devotee gains and loses.** A sole god gets all of what its believers give. Of two gods the patron gets 80% if it is the head and 60% if not. In exchange the miracles of the other gods are gone: by SPEC 4.2 a country may ask every god of its pantheon. In the build of 1.1.2027 only the patron grants miracles (`fu_grants_…` from `tools/castbook.py`), so for now nothing is lost, and a god one dislikes does not disturb either.

### What stands in the way

- **Few pantheons can still split.** A faith splits only once, and both sides must still be asleep. In world 1 the history has used up most of them: of the 23 faiths only six can split after 1337, `faith_04`, `05`, `06` (Orvima and Telion) and `15`, `16`, `17` (Balolim and Azhira). Three pantheons have a single god.
- **Where the split has already happened** the faith of the one god exists. There the devotee needs no schism but a way over: a conversion with a price.
- **In a pantheon of three** a side can have two gods, so "without this one" is not always ready. A faith cannot be made in a running game; the generator has to prepare it.
- **Favour is one number for the patron.** "Gather the favour of one god" needs favour for each god (`TODO.md`).

### The same question from different sides (author's questions, with possible answers)

**A. The head of our pantheon wants to leave.** Whom do we honour more, the head or the others?

- Go with him: a new faith, all its power for us, and the old neighbours become strangers.
- Stay: the next god becomes the head. The temples need a new front.
- Beg him to stay: much favour and something he names, such as a law or a holy site.
- Hold him by his word: he stays and remembers it. Nobody gets a great miracle from him for 30 years.

**B. Our beloved patron wants to leave.** The painful version: the favour we have saved goes with him.

- Go with him: the favour stays, a part of the people does not follow, and stability falls.
- Let him go with a feast: one last great miracle, free of charge, then another patron and no favour.
- Jealousy: lay the blame on another god of the pantheon. The patron stays, and the two become enemies. This is the door to a schism.

**C. One of the minor gods wants to leave.** Good riddance?

- Good riddance: his miracles are gone, and his share goes to the other gods.
- Pack his things: a small payment, and he stays friends with the pantheon. He may come as a guest.
- Who is asking? Find out who wanted it. It was the head. Now the choice is about the head.
- Keep him out of spite: he stays, his miracles get dearer, and the others find it funny.

**D. Two gods of the neighbours quarrel.** We have no part in it, and both sides know that we are listening.

- Whisper: the relation falls, a schism among the neighbours becomes likely. If it comes out, both pantheons remember us.
- Offer a house for talks: prestige and opinion, the relation rises.
- Invite one of them: he comes as a guest (see "A god leaves its pantheon" in `TODO.md`).
- Sell candles to both sides: money, and nothing else.

**E. The cult without land** (author: perhaps this is the event of an esoteric aspect of a country of buildings alone). An order has houses in the lands of many faiths, so it hears both sides and owns no field that could burn.

- It can carry a letter between two gods: deliver it, lose it, or read it aloud. So a country without an army decides the fate of a pantheon.
- It can take in a god who has left: a house is enough for a god.
- Esoteric gods can be neither head nor patron, so here one would be important for once. World 1 has none, and four orders; another world may have up to four such gods.

### Two ways to part

The answer of the player decides how the god leaves **[P]**; the author wants to keep both in mind (1.1.2027).

- **With a slammed door:** whoever blames, mocks or holds the god makes enemies. The relation falls to −40 and the schism of SPEC 8 does the rest: two sides, reasons for war, thirty years. This works today in the faiths that can still split.
- **With a packed lunch:** whoever lets the god go in peace has no war. A few people follow, the relation of the gods stays above 0, and the god may be called as a guest or asked back later. This needs faiths that the generator has prepared, or the guest from `TODO.md`, who needs none.

The same god can leave in both ways, so a country can wish for the departure and still be afraid of how the neighbours will answer.

### What would make it work

- **The choice that splits has to be the tempting one:** the largest gain, now, with the price in the same window. Otherwise nobody takes it.
- **No hidden result.** The player reads how near the two gods are to a break, in words: "they still greet each other", "one more word and that is it".
- **The others have a say.** The countries of the pantheon answer too, and the most faithful ones weigh most. One player does not split a faith of 100 countries with one click.
- **Rare.** One such question in 20 to 30 years for a country, or it becomes paperwork.
- **The computer** goes with its patron, and it whispers only against rivals.

### First small step

Version C, in the six faiths that can split. It needs no new faith: "good riddance" and "blame another" only move the relation of two gods, and the schism that exists does the rest. If it is fun, A and B follow.

### Open questions for the author

- When the countries of a pantheon answer differently, which of the two ways wins: the head's, that of the most believers, or that of the first who slams the door?
- Shall the generator of the next world keep more pantheons whole until 1337, or prepare spare faiths?
- May a player start the quarrel whenever he likes, as an action with a price, or only answer an event?

## 2. Edicts: a sentence of a god over a land

**Where it comes from.** The edicts of the game Tyranny; the author asked on 1.1.2027 what can be taken. It does not mean that all of them have to be made (author). We take the principle; the names and the texts are our own.

**The principle.** A miracle of ours happens once or ends by the calendar. A sentence hangs over a land **until somebody does what it names**. Everybody can read the condition, so the neighbours have a goal: to fulfil it, or to prevent it.

| Edict in Tyranny | What it does there | For us |
|---|---|---|
| Execution | All who are in the land die on a certain day unless the condition is fulfilled | **First.** Nothing of ours is like it. Softer: a part of the people, and only a place at war |
| Storms | A storm stands over the land until a ruling family has died out | **Yes.** Our storm follows an army for three months; this one holds a land |
| Stone | The earth shakes, and what lives turns slowly to stone | **Yes.** The people grow fewer, the quarry grows |
| Nightfall | Darkness without end: plants wither, people freeze | **Yes, for Darkness.** Its miracle now only gives a spy network |
| Fire | Heat dries up the land and the water | **Later.** Fire already has a miracle that burns the stores |
| Malediction | Bad luck follows the enemy | **No.** A minus without a face; Fate has better ones |

**Conditions that the game can check:**

- this ruler, or anyone of the family, is still on the throne;
- there is no temple of this god in the area;
- the land has not changed its owner;
- a named fortress has not been taken by a certain day;
- the two countries are still at war;
- a loan has not been paid back.

**Drafts:**

| Sentence | God | What happens | It ends when |
|---|---|---|---|
| By Thursday | War, Order, Death | On a named day 10% of the people of an area die | the fortress is taken before, or both sides make peace |
| Until the Last of the Name | Thunderstorms, Revenge | A storm stands over the area: food −25%, no fleet leaves | another family rules |
| The Patient Stone | Earth | Every year 1% of the people stay where they are, for good. Output of stone +10% for each year | the land has another owner |
| The Lamp Is Out | Darkness | No day in the area: food −40%, spies +50%, sieges take twice as long | a temple of this god stands there |
| Nobody Leaves the Table | Debt, Concord | Traders of two countries cannot go home: trade between them stands still | the debt is paid |

**Limits:** one sentence in the world at a time, and no longer than 20 years, or the computer leaves a land dead for ever. Capitals of small countries are spared. Whoever fulfils the condition for somebody else gets thanks for it.

**Fits with the first idea:** a god who was thrown out can leave a sentence behind, and its condition is to ask him back.

**Open questions for the author:** is it a great miracle, or a deed of an angry god that nobody asked for? Or both, with the condition chosen by whoever pays?

Sources: [Fextralife](https://tyranny.wiki.fextralife.com/Edicts), [Magic Game World](https://www.magicgameworld.com/?p=6615). They differ in the details.

## 3. Orders: countries of faith without land

**The thought (author, 1.1.2027).** What a bank or the Hansa is for money, an order is for faith: a country that has no land and lives by its houses in the lands of others.

### What the author wants

- An order **builds its houses**, employs a few people in them and spreads its faith a little.
- It **can be thrown out**, and a country can make others do the same: subjects by diplomacy, the rest by a peace treaty or for favours **[P]**.
- **A miracle of a god that is not yours**, asked for by the order, sounds interesting.
- Perhaps a tie with **mercenaries**.

### What is open (author's questions)

1. What is the aim of an order, and why is it fun to play one?
2. Is it a symbiont or a parasite of a usual country?
3. Why would a player want to weaken such a country, or to strengthen it?
4. What ties it to mercenaries, to banks and to trade companies?
5. What does it cost a country to throw it out, or to make others do so?

### What there is

- Four orders in world 1, with 11 to 25 houses each in the lands of 5 to 17 countries. About seven houses in ten stand with a ruler of the order's own faith, the rest with others, most of them of a faith that has parted from it or a strange one.
- A house (`fu_order_house`) employs clergy and sends its owner some manpower and money; the place gets a little resistance to disease. It needs good relations with the owner of the land. An order cannot be made a subject.
- It has a patron and favour, and can build monasteries abroad, which carry the reach of miracles (SPEC 5.8). Otherwise nearly all of the religion works only for countries with land: an order gets no demands, no events and no customs, feeds no god, and the computer asks for no miracles in its name.
- **What the game offers by its files, not tried:** a peace term that forbids foreign buildings (`block_foreign_building_treaty`) and one that closes a house of the Hansa (`disband_kontor`), both easy to copy; favours between countries; armies that can be rented out (`make_unit_available_for_hire`); a change of the faith of people (`change_pop_religion`); lists of all houses abroad.

### Proposals by Claude [P]

- **A house feeds the god.** The order collects power from the believers around its houses, although the land is not its own. The number of houses is its might.
- **A miracle to order.** A country pays the order, and the order asks its own god. That is the way to a miracle of a god that is not yours.
- **The host's patience.** The owner bears a house as long as it is of use, and can close it. So the order chooses whom to help.
- **What is said at confession.** The brothers hear everything in the towns of others: keep it, sell it, or read it aloud.
- **A shelter for a god** who has left its pantheon (idea 1).
- **The aim:** a house in every region of the world; or land of its own, but then the order becomes a usual country and loses its rights.

## 4. Touchy gods: places a god will not go

**The thought (author, 1.1.2027).** Some gods are touchy and avoid places with an epidemic, and perhaps places with other conditions. Until that day an epidemic in the capital blocked the requests of every country to every god. That rule is gone: it looked like chance, because nobody saw what the disease had to do with the miracle.

### Proposals by Claude [P]

- **Only some gods, by their aspects,** so that it is a trait of this god and not a rule of the world. Its page says so before anybody asks.
- **The place counts, not the capital.** The god does not work where the thing is. Elsewhere in the same country it does, so the player can choose another target.
- **The god says why,** in the list of targets, in its own words.
- **The other way round too:** what puts one god off draws another.

| Aspect | Will not go where | What it says |
|---|---|---|
| Hearth | there is an epidemic | "I have children at home" |
| Craft | no building is finished | "Call me when there is a roof" |
| Silence after the Battle | there is a siege | "I will come afterwards. It is in the name" |
| Order | control is below 25% | "Who is in charge here? Then I will wait" |
| Debt | the owner has no loan | "We have nothing to talk about" |
| Death | nowhere; an epidemic draws it | "Oh, you have started already" |

### Open questions for the author

- Does a touchy god refuse such a place, or only ask for more favour?
- May the player get round it, with a gift or a holy site in that place?

## 5. Tastes: races, faiths and customs want different goods

**The thought (author, 27.12.2026 and 2.1.2027).** People buy more of some goods because of their race, of the aspects of the gods in their pantheon, or of a custom that their country has chosen. Not every race and not every aspect has to have a taste. So who lives in a country and what they believe changes what it trades for, and which land is worth taking.

### What the game offers

- **Race and faith:** `goods_demand_modifier` in a culture group or a religion multiplies the demand of these people, also under a foreign ruler. `clergy_goods_demand_modifier` does so for the clergy of a religion alone.
- **Custom:** `global_<good>_pop_demand` adds a percentage for everybody in the country, whatever their race or faith. The mod uses it for the repair sets of the undead; not tried in a custom, but Catharism of the unmodded game does it.
- **A multiplier only raises a demand that exists.** Nobody buys iron, silk, wool, dyes or fiber crops for the household today, among others.

**Not known, to be tried first:** whether the multipliers of race and faith multiply or add up, and whether people get angrier over a missing good when they have a taste for it. If they do, the tastes for rare goods have to shrink.

### The rules [P]

- **A race** has one good: ×1.5 for a common one, ×2 for a dear one or one that few classes buy. Less of something is ×0.6, and only where it is the better joke.
- **A faith** has one good for all believers (×1.25 common, ×1.5 dear) and one for its clergy (×2), however many aspects it has. The good with the most aspects behind it wins; if equal, the one that fewer faiths of this world have. A faith without a fitting aspect has no taste. With the table below 89% of the faiths of 30 generated worlds get one (calculated).
- **A custom** adds 10% for a common good and 20% for a dear one, in place of its present cost where it has one. No two customs raise the same good. It is worth choosing for a country that makes the good itself, and dear for one that has to buy it. Its tooltip says which of the two we are.
- **The limit** keeps itself: race, faith and custom together reach ×2.1 for a common good, ×3.6 for a dear one and ×4.8 for the clergy, if they multiply.
- **The export** counts the extra demand with the people of that world and lowers a taste that would raise the demand of the whole world by more than 10 to 20%.
- **The computer** buys what its people lack already. It gives a custom half the weight when its good costs more than 150% of the base price, and none when the good is missing.

### Races: 20 of 50 [P]

| Race | More of | Less of | What for |
|---|---|---|---|
| Goblins | tools ×2 | | Two broken ones make three that mostly work |
| Dwarves | paper ×2 | | The debts of the ancestors, copied out for every grandchild |
| Orcs | livestock ×1.5 | | Wages walk home in herds |
| Trolls | cloth ×1.5 | medicaments | The arm grows back, the sleeve does not |
| Kobolds | jewelry ×2 | | Bait. Nobody bends down for a turnip |
| Centaurs | leather ×2 | horses | Road boots. Buying a horse feels like buying a cousin |
| Minotaurs | masonry ×1.5 | | One more turning when strangers have learned the way |
| Harpies | pottery ×1.5 | cloth | Plates for throwing. Cloth hangs at the neighbours', free |
| Selkies | furniture ×1.5 | fur | Wardrobes with locks |
| Catfolk | furniture ×1.5 | | A second chair, so that the visitor leaves the first |
| Spiders | leather ×2 | | Eight boots |
| Foxfolk | lumber ×1.5 | weaponry | Carved cannons |
| Ravenfolk | books ×2 | | The last page is sold separately |
| Mothfolk | beeswax ×1.5 | | A second light, to guide the others home |
| Birdfolk | fine cloth ×2 | | Long sleeves over the chapters one hides |
| Bogfolk | weaponry ×2 | | A sword is buried with every settlement |
| Mushroom folk | cloth ×1.5 | | Carpets, because the floor remembers |
| Gardeners | pottery ×1.5 | | The children are repotted every spring |
| Glass people | fur ×2 | | Padding against hail |
| Slimes | lacquerware ×2 | | The only bowl that does not soak up the guest |

Calculated with the races as common as at the start: +7% for tools in the whole world, +6% for paper, +5% for jewelry, +4% for livestock, below 3% for the rest.

### Aspects: 40 of 114 [P]

**All believers (28):**

| Good | Aspects |
|---|---|
| Food and drink | Life: fruit. Water and seas: fish. Justice and law: legumes. Causeless anxiety: millet. The last warm day of the year: beer. Intoxication: liquor |
| House and work | Light: beeswax. Fire: lumber. Wind: cloth. Queues: furniture. Useful emptiness and The number seven: pottery. Craft and smithing: tools. Diseases: medicaments |
| Dear goods | Hearth and hospitality and Petty revenge: salt. Trade: pepper. Fate: tea. Chaos: chili. Deceit: saffron. Awkward silence: tobacco. "Five more minutes": fur. Lost things: leather. War: weaponry. The distance between two people: fine cloth. Debt: silver. Suspiciously good deals: gems. Luck and chance: ivory |

**The clergy alone (12):** Knowledge and wisdom and Translation losses: books. Letters that never arrived, Places that exist only on maps and Blank pages: paper. Secrets and Doors nobody has opened: beeswax. Belief in other gods and The gods' doubts about their own existence: incense. Exceptions to the rules: wine. Second-hand embarrassment: liquor. The vacant aspect: furniture.

### Customs: 8 of the 86 and 3 new ones [P]

| Custom | More of | In place of |
|---|---|---|
| The Boat in the Attic | lumber +10% | less output of lumber |
| Mirror Street | masonry +10% | dearer buildings |
| Everybody Falls | cloth +10% | less production |
| Courtesy Thunder | pottery +10% | weaker counter-espionage |
| Hat for a Reason | fur +20% | a dearer court |
| What the God Craves Today | another good each year, +20%, out of those on sale in the capital's market | less production |
| Guest's Page | books +20% | nothing: its cost stays |
| The First Misuse | tools +20% | nothing: it has no cost today |
| **The King's Fish** (new) | fish +10% | The ruler buys the last unsold fish of every market |
| **The Soup Census** (new) | legumes +10% | Everybody drops a bean into the pot, and the clerk counts them before supper |
| **The Third Boot** (new) | leather +20% | Every traveller leaves one good boot at the inn |

For the three new ones the last column tells the habit; they have no gain and no cost yet. What the God Craves Today skips goods that another custom of the country raises.

### Left out

- **Coffee, cloves, amber and cocoa** as the taste of a race: world 1 has 14 to 41 places with them, and the race would be discontent for good. The cocoa that vampires serve to the taxpayer afterwards would make an event.
- **Coal, and wine for everybody:** too few places for a good that all classes buy.
- **Goods that nobody buys today** (fiber crops for the promises of the knotfolk, wool, copper): a second step.

### First small step

1. One hour in the game: a race ×2 and its faith ×2 on one good, the same for the clergy, then the good taken off the market.
2. The races alone: 100 years without a player, twice from the same start, with tastes and without. If the prices show nothing, stop there and do not raise the numbers.
3. Then the faiths, then the customs.
