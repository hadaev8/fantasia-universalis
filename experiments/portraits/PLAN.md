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
The [game checklist](CHECKS.md) groups repeatable checks by launch. Offline previews do not pass game checks.

- [x] **1.1 🎮 New colours of light orcs.** Checked 28.12.2026 in EU5 1.4.10 with the pilot gallery.
  - Normal genes gave three darker orcs. A second run with the ramp sampled at 0.62 showed both faces olive-green, not pink.
- [x] **1.2 🎮 The real windows.** Character view, People list and two framed event heads passed on 28.12.2026.
  - 29.12.2026: both expedition torsos stayed aligned; the end popup showed the painted ruler down to the nameplate.
    No premature cutoff or exposed 3D parts seen. A map tooltip obscured the right edge of the end portrait.
- [x] **1.3 🎮 Load test.** 28.12.2026: 438 picture paths and 272 masks against `fu_play` alone, no gallery.
  - Median private memory +162 MiB, working set +90 MiB, 52 → 53 FPS, 251.21 → 245.75 seconds to map.
    Keep 512 × 768 for the pilot and 438 as a provisional budget. [One observer pair](DEVELOPMENT_NOTES.md) does not
    establish the cost of displaying hundreds of different portraits. Recheck before a large order.
- [x] **1.4 A table in place of code.** `data/portraits.yaml` lists builds, races, layers, faces and roles. The builder reads it;
  races are no longer named in `build_probe.py` and `cut_art.py`.
  - Checked 28.12.2026: `python -m pytest experiments/portraits` with `PORTRAIT_ART` set. Every race is in exactly one group,
    every picture exists and brackets balance. Both builds and the pilot sheet were byte-identical to the previous scripts.
- [x] **1.5 What a race without art shows.** Verified 28.12.2026: withdrawing human and slime art restored 3D figures for both,
  while orcs retained their cards. No card errors found in the captured gallery log.
- [x] **1.6 A layer in front of the coat.** The depth-writing cutout passed the 28.12.2026 EU5 retest.
  - The full clasp and pointed beard tip show over both the common and noble collars, unlike the blended version.
- [x] **1.7 Masks as files.** `cut_art.py --masks` exports [face, neck, coat and hair masks](MASKS.md).
  - Checked all five overlays on the standard male pilot. The bald heads have a reserved short-hair area.
- [x] **1.8 Extra.** Verified 28.12.2026: the slime child, elder, ruler and ordinary adult each displayed the expected card.
- [x] **1.9 Pose guides.** [Six guides](POSES.md) generated and inspected. Standard male matches `pose_guide.png`.
- [x] **1.10 Descriptions of all 50 races for the painter.** Two sentences each: skin, head, what makes the race unmistakable
  in a picture 70 pixels wide. Source: `data/races.yaml`. The author accepted [all 50 briefs](PAINTER.md) on 29.12.2026
  as a starting point. Revise them as needed during development.

## P2. The generator

- [x] **2.0 Pick of image generator.** Z-Image Base + 4-bit LoRA for a 15 GB GPU. [Recipe and limits](GENERATOR.md). Selection only; measure peak memory in 2.3.
- [ ] **2.1 Style set.** Review the [full Run 06 collection](GENERATOR.md#run-06-source-and-settings) for consistent style, subject balance and rights. The 16 crops were a pilot.
- [ ] **2.3 🌐 Tune with style.** Compare [LoRA on and off](GENERATOR.md#inference-and-comparisons) with identical prompts and seeds, both with and without `fupaint`.
  - Pass only if the adapter gives the orc, human and slime a consistent finish matching the source paintings, without copying a sitter. The slime needs a readable face. A trigger-only change does not count.
  - **Not yet passed.** See [comparison results](DEVELOPMENT_NOTES.md#step-800--isolating-the-adapter-from-the-prompt-23) and [outstanding checks](KNOWN_ISSUES.md).
- [ ] **2.4 🌐 🎮 Small trial — on hold until 2.3 passes.** 3 faces, 2 coats and 2 hairstyles on the pilot orc.
  - Include a [long swept-back style](ART.md#hair-in-finished-portraits). The current [crown mask](MASKS.md) is too short; mask the longer locks separately and check them against both collars.
  - Check all 12 [masked combinations](GENERATOR.md#masked-trial-and-import) without cutter repairs, then inspect them in game. 👤 Require author approval before P3. If the trial fails, reconsider the [pilot method](ART.md#pilot-six-pictures).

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
