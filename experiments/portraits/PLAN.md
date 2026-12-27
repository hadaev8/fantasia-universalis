# 2D portraits overhaul: work plan

Flat painted cards in place of the 3D characters, for all 50 races. Written 27.12.2026, after the pilot batch was seen in the game.
**A draft: the author has approved the technique (cards inside the portrait renderer) and proposed a generator with masks and
a trained style. The rest, above all the numbers and the groups of races, is a proposal.**

This is a side project. The plan of the mod itself is [PLAN.md](../../PLAN.md) in the main folder.

**How to use it**

- Before a stage, read [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md) and [KNOWN_ISSUES.md](KNOWN_ISSUES.md). After it, add what was learned.
- Tick a stage only after its check has passed. One commit per stage.
- 🎮 needs the game: only one copy can run, so look first whether another session is using it.
- 🌐 needs the internet. Everything else can be done without it. Claude itself needs the internet too: while the connection is off,
  only the author can go on, with the commands given here.
- 👤 needs a decision or an action of the author.
- Commands run from the project's main folder. "To build" marks a script that does not exist yet.
- `ART` below stands for the folder with the pilot pictures. It is outside git: they are not in the public repository.

## P0. Does it work at all

- [x] **0.1 🎮 Cards inside the portrait renderer.** The 3D figure disappears, layers lie in order, colours are right.
- [x] **0.2 Pilot batch of six pictures.** An edited picture keeps its place within 1 pixel at the head.
- [x] **0.3 🎮 Real pictures in the game.** Two orc faces, two coats shared by orcs and humans, a slime as one card.

## P1. The technique, finished with the pictures we have

No new art and no internet needed. Do this first: it can still change what the art has to look like.

- [ ] **1.1 🎮 New colours of light orcs.** They were pinkish in the game; the corrected ramp was only seen on a sheet.
  - Check: `python experiments/portraits/build_probe.py --art ART`, then `run_probe.py start` and `run_probe.py shot FILE.png`.
    Light orcs are green.
- [ ] **1.2 🎮 The real windows.** Character window, events with several figures, court lists, end of the game.
  - Check: a photo of each. No card ends above the lower edge of its frame, no 3D parts show, nothing moves oddly.
- [ ] **1.3 🎮 Load test.** The pilot pictures copied under other names until there are as many as planned (about 450).
  - Check: loading time, memory and frames per second against `fu_play` alone. **This decides the size of the textures and how many
    pictures we may make, so it comes before any large order of art.**
- [ ] **1.4 A table in place of code.** `data/portraits.yaml` (to build) lists builds, races, layers, faces and roles. The builder reads it;
  races are no longer named in `build_probe.py` and `cut_art.py`.
  - Check: tests (to build) that every race of `data/races.yaml` is in exactly one group, every picture named exists, and brackets balance.
    The pilot build comes out the same as before.
- [ ] **1.5 What a race without art shows.** Proposal: it keeps the 3D model until its pictures are ready, so the set can grow race by race.
  - Check: a race taken out of the table shows as 3D without errors in the log.
- [ ] **1.6 A layer in front of the coat.** Beards, muzzles, beaks and long hair hang over the collar; heads now lie under the coats.
  - Check: a drawn test beard lies over both coats in the game.
- [ ] **1.7 Masks as files.** `cut_art.py` writes the face, neck opening, coat and hair masks as PNG, for the generator.
  - Check: laid over the pilot pictures, each covers its part and nothing else.
- [ ] **1.8 👤 Decisions about people:**
  - children: 3D as now (human children for every race), or one card per race;
  - old age: none, or grey hair and an older face from a certain age;
  - roles: ruler and everybody else as now, or also clergy, burghers, soldiers.
- [ ] **1.9 Pose guides.** One for each build and sex, made by script like `pose_guide.png`.
- [ ] **1.10 Descriptions of all 50 races for the painter.** Two sentences each: skin, head, what makes the race unmistakable
  in a picture 70 pixels wide. Source: `data/races.yaml`. 👤 The author reads them.

## P2. The generator

- [ ] **2.1 👤 Where the style comes from.** Public-domain oil portraits (proposal), pictures made for us, or Paradox's own art.
  The last one only after asking Paradox: their agreement neither allows nor forbids training. See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).
- [ ] **2.2 🌐 Style set.** 15 to 40 pictures with one look, 1024 pixels or more, with a list of sources and licences, each described in words.
  Kept outside the repository.
- [ ] **2.3 🌐 👤 A rented graphics card with 24 GB.** The author rents and pays; the author's computer is too small.
- [ ] **2.4 🌐 Model without training.** FLUX.2 klein 4B repaints a face inside the mask on the pilot orc.
  - Check: after pasting the old pixels back, nothing outside the mask has changed. If 4B paints badly, compare Qwen-Image-Edit-2511
    and Z-Image (reported as Apache 2.0 too; not checked at the source).
- [ ] **2.5 🌐 Train the style.** About an hour on such a card. Settings: [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md).
  - Check: orc, human and slime look like one hand's work, and a picture without the trigger word does not.
- [ ] **2.6 🌐 🎮 Small trial.** 3 faces, 2 coats and 2 hairstyles on the pilot orc.
  - Check: the layers fit without the repairs that `cut_art.py` makes now. 👤 The author likes them. **Otherwise stop here and choose again.**

## P3. The art

Groups of races (proposal). Races of one build share coats, hair and masks; only their heads are their own.

| Build | Races | Needs |
|---|---|---|
| Standard (15) | human, orc, elf, vampire, witch, undead, selkie, satyr, catfolk, foxfolk, harpy, fairy, salamander, naga, centaur | heads; shared coats and hair |
| Broad (8) | dwarf, troll, ogre, werebeast, minotaur, gnoll, bearfolk, lizardfolk | heads; shared coats and hair |
| Slight (11) | goblin, halfling, kobold, ratkin, otter, molefolk, frogfolk, fishfolk, ravenfolk, birdfolk, mothfolk | heads; shared coats and hair |
| Whole card (16) | pony, spider, hivefolk, crabfolk, bogfolk, dryad, mushroom, gardener, snagfolk, glassfolk, cloudfolk, antfolk, slime, shellfolk, crawler, knotfolk | finished pictures, no layers |

Rough count (proposal):

| What | Reckoning | Pictures |
|---|---|---|
| Heads | 34 races × 2 sexes × 4 faces | 272 |
| Coats | 3 builds × 2 sexes × 5 roles × 2 | 60 |
| Hair and beards | 3 builds × about 14 | 42 |
| Whole cards | 16 races × 4 | 64 |
| **Together** | | **about 440** |

At 0.5 MB each that is about 220 MB, and up to 140 MB more for the skin masks if they are not made smaller.

- [ ] **3.1 🌐 First wave.** Human, orc, goblin, dwarf, halfling, elf, kobold, troll: by their shares in `data/races.yaml` about 53% of all people.
  All three builds occur, so all shared coats and hair are made here.
- [ ] **3.2 🌐 Second wave.** The other 26 races with layers: heads only.
- [ ] **3.3 🌐 Third wave.** The 16 whole-card races.
- Check for each wave: a sheet of all combinations (`cut_art.py`), then the gallery in the game 🎮, then 👤 the author's word.
- [ ] **3.4 A list of all pictures** with model, prompt and date, so that any of them can be made again.

## P4. Into the mod

- [ ] **4.1 👤 The author's word that 2D replaces 3D.** Then SPEC 6.2 (it names the closest vanilla models) and the main plan change.
- [ ] **4.2 From `experiments/` into `tools/`**, built with `fu_play` and switched off by one option.
- [ ] **4.3 🎮 A full game with graphics** of several decades: no new errors, no loss of speed beyond what 1.3 allowed.
- [ ] **4.4 👤 Where the pictures are kept.** The repository is public; hundreds of large files do not belong into git in any case.
- [ ] **4.5 Rights once more before publishing:** model licence, sources of the style, pilot pictures replaced or cleared.
- [ ] **4.6 After every update of the game:** the check of 1.2 again. Our shader copies parts of the game's own.

## Order while the internet is off

The author can run by hand, if Steam starts the game offline (not tried): 1.1, 1.2 and the photos for them. Decisions 1.8, 2.1 and
the groups above need no computer. The scripts of 1.3 to 1.7 wait for the next session with Claude.
