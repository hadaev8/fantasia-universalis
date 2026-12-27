# 2D portraits overhaul: known issues

Problems found but not solved, and things not yet checked. When one is solved, move the lesson to [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md)
and delete the entry. "Stage" is the stage of [PLAN.md](PLAN.md) where it should be settled. State of 27.12.2026.

## To solve

| Issue | What was seen | Stage |
|---|---|---|
| **Heads lie under the coats** | Beards, muzzles, beaks and long hair cannot hang over a collar. The pilot had only bald, beardless heads, so nobody noticed | 1.6 |
| **Children are human 3D models** | Every race. Adolescents already get the card of a grown-up | 1.8 |
| **Women have no art** | The pilot has men only. Orc and human women stay 3D; the slime's one picture serves both sexes | P3 |
| **Everybody is bald, and there are two faces** | With two faces many orcs of one court look the same | P3 |
| The slime has no face | The words "featureless" and "no human anatomy details" in the prompt did it. Leave them out | 3.3 |
| Races are named in the code | `HEADS`, `COATS`, `WHOLE`, `SKINS` in `cut_art.py` and `PILOT` in `build_probe.py`. Good for three races, not for 50 | 1.4 |
| The neck opening is found only on green skin | `coat()` needs coats painted on the orc. With masks from the start the rule falls away | 1.7, 2.6 |
| Eyes and tusks are at fixed places | Right for this pose only. A muzzle or large eyes need places of their own | 1.4 |
| Skin masks are as large as the pictures | 0.5 MB each for something that needs no detail. Half the width and height would take a quarter | 1.3 |
| Nothing moves | Cards do not breathe or blink, and do not turn their heads. This comes with flat pictures | none |
| No sure sign that the gallery is visible | Characters are logged while the loading screen is still up, and waiting for the backdrop's colour did not end in the last run. Take a photo and look | 1.1 |
| Tooltips of the map cover the right side of the gallery | They follow the real mouse. Keep the mouse away from the game's window | 1.1 |

## Not checked yet

| Question | Why it matters | Stage |
|---|---|---|
| **Speed and memory with hundreds of pictures** | Only 7 real pictures were ever loaded at once, with 3 masks and 2 ramps. The game with graphics already needs 12 to 13.4 GB of 16 | 1.3 |
| **The real windows** | Only our gallery was photographed. It uses the same cameras as the game, but events show several moving figures | 1.2 |
| New colours for light orcs | Corrected after the last run; seen on a sheet only | 1.1 |
| How dark or light the skin genes of each race really are | Seen on a handful of characters. Both sample humans were brown. The ramps may need other middle points | 1.1 |
| A picture is kept for life | After a new start the characters had the same faces. Not checked: loading a save, adding pictures to a race later, a character who becomes ruler | 1.2 |
| Races that change | In SPEC an elf's family can become orc, and the living can become undead. The card should follow the culture; nobody has seen it | 1.2 |
| The placeholder build after the last changes | It builds, and its brackets balance. It has not been started in the game since | 1.1 |
| Does Steam start the game without the internet | Not tried | P1 |

## Rights, before anything is published

| Question | State |
|---|---|
| **May Paradox's art be used to train a style?** | Their user agreement does not mention it (read 27.12.2026). That is no permission. Ask their support, or do without |
| Terms of the tool that made the pilot pictures | Made with an image tool of OpenAI; its terms were not read. Keep the pictures out of the repository and the mod until then |
| Licences of the larger models | klein 9B and FLUX 3 Image Klein: texts not read. klein 4B is free of this problem |
| Licences of the style set | Every picture needs a source and a licence in a list. A photo of an old painting can have rights of its own |
| Some players and modders object to generated art | The author's decision, not a technical one |

## The plan depends on guesses

- About 440 pictures, the three builds and the 16 whole-card races are a proposal made from the descriptions in `data/races.yaml`. No artist or author
  has gone through them.
- That coats fit all races of one build was seen for orc and human only, and that human had been painted to the orc's measure.
- No generator of our own has been tried. If stage 2.6 fails, the way of the pilot remains: a chat model, one base picture, edits, and `cut_art.py`.
