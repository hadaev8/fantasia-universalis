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

**Chosen by the author on 2.1.2027 and written:** `PLAN.md`, 6.9b; rules in `SPEC.md`, 5.12. What was left out and may come later **[P]**:

- **Coffee, cloves, amber and cocoa** as the taste of a race: world 1 has 14 to 41 places with them, and the race would be discontent for good. The cocoa that vampires serve to the taxpayer afterwards would make an event.
- **Coal, and wine for everybody:** too few places for a good that all classes buy.
- **Goods that nobody buys today** (fiber crops for the promises of the knotfolk, wool, copper): a multiplier only raises a demand that exists, so each needs a demand of its own first.

## 6. Customs that open later

**Built on 02.01.2027,** not yet seen in the game: 24 customs that open with an advance, one more slot every 100 years. Rules: SPEC 5.9. Numbers: `data/later_customs.yaml`. What to look at: PLAN 6.9c. Two things are left.

### If everything is filled on the first day

The computer fills an empty slot at once. If nearly all slots are taken in the year in which they open, it has to learn to wait for its current research.

### Later, if at all: an old custom changes where it stands

- **A Voice Per Page** and the Printing Press: every house prints its own edition.
- **Cradle Strings** and Mills: all strings are tied to the mill wheel, and the river rocks forty cradles.
- **The Boat in the Attic** and Overseas Exploration: the attic sails.

## 7. Stealing artifacts by espionage

**The thought (author, 02.01.2027).** A country can steal a magical artifact from another one through espionage.

An artifact here is a work of art with effects of its own. That such a thing can be made, moved and given to another owner was tried in the game (`experiments/artifacts/README.md`); no artifact is built, and which ones there will be is not decided.

### What the author wants (02.01.2027)

- **Artifacts only.** Ordinary paintings and statues cannot be stolen.
- **Leaving one behind:** by the same way a country can slip an artifact to another one, for example a harmful one.
- **The victim learns who the thief was.**
- **The victim gets a casus belli.**

### What the game offers, by its files (theft itself not tried)

- **The place for it exists:** the group of covert actions, with Steal Maps, Steal Technology and the assassination. An action there can ask for a spy network in the other country and use it up (`spy_network`, `add_spy_network`).
- **The choice exists:** to buy a work of art, one picks a country and then a work from its list. The same list can show artifacts only.
- **The move exists:** `move_art` and `set_art_owner` hand the thing over, and its bonuses go along.
- **The quarrel exists:** who steals maps gets antagonism from the victim.

### Proposals by Claude [P]

- **The network is the price, and the theft then always works.** A chance to fail only makes the player load the game again. The stronger the artifact, the larger the network.
- **The thief takes the curse too.** An artifact has a price, and that price moves with it.
- **Leaving an artifact costs a network too,** the same as stealing one.
- **Who finds a harmful artifact in the palace** also learns who left it and gets a casus belli, but to punish and not to fetch something back. Otherwise leaving one is the cheaper crime.
- **The victim of a theft** gets antagonism against the thief as well, as with stolen maps.
- **Peace after a theft:** nobody can steal the same artifact for 20 years. Otherwise two neighbours do nothing else.
- **What cannot be carried away** cannot be stolen, such as an artifact bound to its place.
- **The computer** steals from rivals and enemies, and only what is of use to it.

### First small step

The action with one test artifact: does it show in the list of covert actions, does the thing arrive with its bonuses, does the victim get its casus belli, and does the computer use the action in 50 years without a player?
