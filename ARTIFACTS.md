# Magical artifacts: the plan

02.01.2027. A plan asked for by the author; the contents are proposals **[P]**, the author has chosen none of the things yet. Nothing is built. `SPEC.md` (1.2, 13) still puts artifacts after v1: see question 1 at the end.

## 1. What an artifact is

**An unfinished matter between two countries,** in the shape of a thing. Not a bonus that somebody found.

Each one needs four things, or it is not made:

1. a use that a player can tell a friend in one sentence;
2. a price or a danger;
3. another country that wants it or is afraid of it;
4. a way to get rid of it.

**Rules for all**

- **Few:** about 24 in a world in the end, 4 in the first version. Each exists once. A destroyed one never comes back.
- **From real events:** before 1337 the holder of a record of this world's history gets it, such as the largest country that died young. The export finds it once. In play about three new ones a century at most, by an event with a chance.
- **No favour as a reward** (SPEC 5.2). A god can only write it into its book of deeds.
- **No small numbers on one place.** In a country of fifty places nobody finds +5%.
- **Everything is known.** The exact effect stands in the description, except for the one joke of the Chest, which a warning announces.
- **No limit** on how many work at once in the first version: with four things nobody can collect too much.

## 2. What the game gives

| Need | How | Known from |
|---|---|---|
| The thing itself | A work of art of our own kind, `allow = { always = no }`, so that no artist makes one. Reached by its key: `work_of_art:fu_goose` | tried, `experiments/artifacts/` |
| Put into the world of 1337 | The export writes all works into the setup already; a `key` gives a work our name and text | files; the key is not tried |
| Move it and give it away | `move_art_and_owner` of the game | both halves tried |
| Carry it in a procession | `start_periphora_towards`, any kind, any faith | tried |
| An effect on a country or a place | By script, never by `location_modifier`: only one work counts in a place, and an ordinary statue could be the one | tried |
| It cannot be sold in the game's own art trade | `set_art_worth = -1` makes it priceless, and the trade lists no priceless work | files |
| It changes hands in a war | 40% taken, 10% destroyed when a place is conquered. `on_work_of_art_looted` names the thing and the new place; the game's own crown jewels use it | files |
| Change what a mine gives | `change_raw_material`; the mod uses it in an event (`fu_later.txt`), the game in the Little Ice Age | files |

**Our own things that must leave artifacts alone:** the miracle A Work of Art Comes Home, the price Something for the Shelf of a mighty miracle (`fu_mighty.txt`), and the planned advances that hand out the best works (The Other Drawer, The Picture Was Crooked Too). One trigger, `fu_is_artifact`, for all of them.

## 3. The first four

They are chosen so that each tries another behaviour: a thing everybody would like, one that everybody wants to be rid of, one that moves by itself, and one that a player makes. All numbers are first guesses.

### The Agreeable Goose / Согласный гусь

*It nods at everything you say. Rulers find it wise. It was offered a seat on the council and agreed.*

*Кивает на всё, что ни скажи. Правители считают его мудрым. Предложили место в совете, он согласился.*

| | |
|---|---|
| **Use** | The best gift in the world. Whoever gets it cannot refuse, and thinks 25 better of the giver for 20 years |
| **Limit** | Not to a country that has had it in the last 50 years, nor to an enemy in a war |
| **Price** | You have only one, and then it is their card to play |
| **Who had it** | The thing remembers its last five owners and the rulers who gave it away; the event of the gift reads them out |
| **Computer** | Gives it to a neighbour at least twice as strong whose opinion is below 0. Otherwise it keeps it |
| **Origin** | The oldest statue of the lowest quality |
| **End** | Only by conquest. Whoever takes it in a war loses 10 opinion with all neighbours |

### The Generous Chest / Щедрый сундук

*It is full of gold and asks for nothing. People who have owned it speak very warmly of the person they gave it to.*

*Полон золота и ничего не просит. Бывшие хозяева очень тепло отзываются о тех, кому его подарили.*

| | |
|---|---|
| **Use** | Each owner may open it once: gold worth one year of taxes |
| **Price** | One and a half times as much is owed by **the next owner**, however it came to them, in equal parts over 15 years |
| **If nobody takes it** | After 20 years with the same owner the debt is the opener's own, twice the gold |
| **Limit** | A subject counts as its overlord. A country with less than half of your income cannot be given the chest |
| **The joke** | There is small print inside the lid, which can be read when the chest is empty. The offer says that there is small print. After the first victim everybody knows what it says |
| **Computer** | Opens it with a loan or in a losing war, then offers it to the rival with at least half of its income whose opinion is best. Takes an offer with a loan, or from a giver it likes (opinion over 50) |
| **Origin** | The largest country that ended within 50 years of its birth; the chest stands in its last capital |
| **In a war** | Who storms your capital becomes the next owner. An opened chest is a quiet kind of fortress |
| **End** | None. It does not burn |

One year of taxes, paid by a country of the same size, is 10% of its taxes for 15 years; by one of half the size 20%. Three years would be ruin. For the whole world the sum is negative, so nobody can pump gold out of it with a friend.

### The Homesick Statue / Статуя, которая идёт домой

*It goes home one field at a time and has been at it for centuries. Nobody has seen it take a step. Everybody has had to move a fence.*

*Идёт домой, по полю в год. Как шагает, не видел никто. Зато забор переставлял каждый.*

| | |
|---|---|
| **What it does** | Walks by land to the place where it was made and belongs to whoever owns the ground under it. The whole road takes about 200 years, however long it is |
| **Use** | All of it at the end: in its home town development grows 30% faster and the highest control is +10%, for ever |
| **What one can do** | Its owner can **wall it in:** 3 months of income, and it stays for 20 years, once for each country. The owner of the home town thinks 25 worse of them. Or **carry it on:** 2 months of income, and it is two steps further at once |
| **Price** | When the wall gives way, everybody laughs: prestige −10 |
| **Who cares** | The owner of the home town, and everybody on the road, which the description names: the next place, the way left, the home |
| **Computer** | Lets it walk if the home is its own or belongs to a friend. Walls it in if the home belongs to a rival |
| **Origin** | The statue with the longest way home by land, over places that have an owner |
| **If the way is cut** | No owner on the next place: it walks on, and nobody owns it there. Conquered on the way: the new owner has it. If the home town changes hands, the gift stays with the town |

World 1 has a good one: it stands at Lapseki and was made at Kassandreia, a few days away over the water. By land it is 75 places through 15 countries, all the way round the Black Sea. It does not like water. That is one place in about three years.

### The Ore Tick / Рудный клещ

*The little legs hang loose when it is empty. When it is full, six teams of oxen are just about sufficient.*

*Пустого носят в переднике. Сытого везут на шести парах волов, и мосту об этом говорят заранее.*

| | |
|---|---|
| **Use** | It sucks the ore out of one mountain and carries it to another |
| **Fill** | 5 years in an own place with iron, copper, tin, lead or silver. The place gives stone from then on, the metal is in the tick |
| **Empty** | 3 years in an own place that gives stone. It gives the metal from then on |
| **Limit** | No gold, no rich deposits and no unique places. Three trips, then it is an ornament: its quality falls by 15 each time it fills or empties |
| **Price** | While it is full, everybody knows what is inside and where it stands. If it is lost in a war, so is the mountain |
| **Who wants it** | Every country on the way that lacks this metal |
| **Computer** | Fills it at a border with a stronger rival, and empties it in the safest place with the most development |
| **Origin** | Only in play, once in a world: after a miracle of craft or prosperity in a place with ore an event offers it, for 6 months of income |
| **End** | Worn out after three trips, or destroyed in a war |

The ore of the world stays the same, only its place changes. In world 1 97 countries own both a place with such a metal and one with stone, so most players can use it only after a conquest. That is fine for a thing that a few countries fight over.

## 4. Steps

Each step is a commit of its own, and the game is asked first wherever "files" stands in the table of section 2.

- [ ] **A1 🎮 What we do not know yet.** One trial of a few months, in `experiments/artifacts/`:
  1. What happens to a work in the other half of the conquests, where it is neither taken nor destroyed, and when its owner is annexed? Who owns it then?
  2. Does a `key` in the setup give a work our name and text, and can the text show things that change, such as the last owners?
  3. Does a priceless work stay out of the art trade of the computers?
  4. What happens to a mine with workers and buildings when its ore changes to stone and back?
  5. Can a work stand where nobody owns the land?
  - Result: an answer for each in `experiments/artifacts/README.md`. If the key fails, the texts go into our own window, and the plan grows.
- [ ] **A2 🎮 The frame.** `data/artifacts.yaml`, `tools/artifactbook.py`, the kinds, `fu_is_artifact` and the guards, one yearly script over the list of artifacts (never over 1,700 countries), a log line for every change of hands for the chronicle and the checks, and the export that finds the record holders.
  - Result: three named things stand in the world of 1337 where the history says; a world without a fitting event simply lacks one.
  - Verify: `python tools/validate.py artifacts --start`
- [ ] **A3 🎮 The Goose.** The gift, the list of owners, the computer.
  - Result: in a trial it is given, is not given back within 50 years, and is taken in a war.
  - Verify: `python tools/validate.py artifacts --only goose`
- [ ] **A4 🎮 The Chest.** Opening, the offer, the debt that changes hands, the 20 years.
  - Result: in a trial the next owner pays one and a half times the gold, by gift and by conquest; a subject cannot be used for it.
  - Verify: `python tools/validate.py artifacts --only chest`
- [ ] **A5 🎮 200 years without a player. Here we stop or go on.**
  - Result: the Goose and the Chest have changed hands at least three times each, at least once by the will of a computer. If not, the computer does not play this, and more artifacts will not help: mend the computer or end the plan here.
  - Verify: `python tools/validate.py artifacts --years 200`
- [ ] **A6 🎮 The Statue.** The road from the export, the yearly step, the wall, the gift at home.
  - Result: in a trial with a short clock it arrives; a wall holds it; it crosses a border and changes its owner.
  - Verify: `python tools/validate.py artifacts --only statue`
- [ ] **A7 🎮 The Tick.** The event, filling, the procession, emptying.
  - Result: in a trial silver moves from one place to another, and the world has as much of it as before.
  - Verify: `python tools/validate.py artifacts --only tick`
- [ ] **A8 Pictures.** Until then the pictures of the game for statues and regalia.

**Why in this order.** The Goose and the Chest need the least script and show soonest whether the computer plays along. The first ideas put the long run at the very end, after everything was built; here it comes before the two expensive ones.

## 5. Afterwards

If A5 goes well, in this order. First two things they share: a peace term that hands an artifact over, and its twin **You Take It**, by which the loser makes the winner accept a burden.

| Artifact | In one sentence | World 1 has |
|---|---|---|
| **The Throne With Too Many Wheels** / Трон на лишних колёсах | It cannot be moved. Put your capital there, and you are the heir of the largest dead country: one claim on its old land every 10 years, and everybody else who holds a part of it thinks 50 worse of you | a country of 517 places that lived from year 1 to 1055, its last capital at Konya |
| **The Cradle of a Country** / Колыбель державы | Rock it in a place where a people without a country is the largest, and a new country with the old name gets that place. The cradle breaks | 33 dead countries whose people still live and rule nowhere |
| **The Slipper of State** / Державная туфля | When the king dies, the capital moves to wherever the slipper is | 2,602 countries that moved their capital twice in 20 years |
| **The Blank Page With a Seal** / Чистый лист с печатью | Win completely, take nothing, and write one line later: this province, or leave that alliance | made in play |
| **The Other Key** / Второй ключ | Opens one city once, without a siege | the city taken most often |
| **The Little Red Lodger** / Рыжий постоялец | A living coal: good for the workshops for 10 years, then it eats them unless it moves to another country | to be found |

**In reserve:** The Ink That Keeps Its Word, The Banner of Defeats, The Milk Tooth of Hail, The Unpaid Payroll, The Fan of Second-Hand Shame, Winter in a Jar. A basket of pears in place of an apology, one certain miracle after a mishap of a god (SPEC 5.3a), is cheap now that mishaps exist, and would also try out a miracle on credit for the orders (`IDEAS.md`, 3).

**Left out, so that nobody proposes it again:** forgeries (a fooled player loads the last save, a fooled computer does not show it), loans and custody of artifacts, a reason for war from the third artifact on, things that quietly prevent something bad, and a catalogue of 96.

## 6. For the author to decide

1. **When.** `SPEC.md` puts artifacts after v1. Proposal: the first four into M7 as 7.8, because they use the same keys and names of works as 7.1 (Art that remembers), and the rest after v1.
2. **Which.** Whether these four are the right ones, and whether something from section 5 should come earlier.
3. **Fourteen Shirts** / Четырнадцать рубах: a very old laundry list that priests want destroyed and will not say why. It hints at the secret of the gods. SPEC allows hints, but this one is the author's to give.
