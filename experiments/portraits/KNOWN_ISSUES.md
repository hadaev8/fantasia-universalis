# 2D portraits overhaul: known issues

Problems found but not solved, and things not yet checked. When one is solved, move the lesson to [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md)
and delete the entry. "Stage" is the stage of [PLAN.md](PLAN.md) where it should be settled. State of 28.12.2026.

## To solve

| Issue | What was seen | Stage |
|---|---|---|
| **Coats cover the beard tip** | Confirmed in EU5: both collars cut off the test beard. The common coat hides the clasp completely. Offline compositing has the correct order | 1.6 |
| **Children default to 3D models** | Special cards work on the slime demo. The regular pilot has no separate child or elder paintings | P3 |
| **Women have no art** | The pilot has men only. Orc and human women stay 3D; the slime's one picture serves both sexes | P3 |
| **Everybody is bald, and there are two faces** | With two faces many orcs of one court look the same | P3 |
| The slime has no face | The words "featureless" and "no human anatomy details" in the prompt did it. Leave them out | 3.3 |
| The neck opening is found only on green skin | The pilot exports clean edit masks but extracting a collar from scratch still needs olive skin | 2.4 |
| Skin masks are as large as the pictures | 0.5 MB each for something that needs no detail. Half the width and height would take a quarter | 1.3 |
| Nothing moves | Cards do not breathe or blink, and do not turn their heads. This comes with flat pictures | none |
| Tooltips of the map cover the right side of the gallery | They follow the real mouse. Keep the mouse away from the game's window | 1.1 |

## Not checked yet

| Question | Why it matters | Stage |
|---|---|---|
| **Memory with distinct art on screen** | 438 registered picture paths added 162 MiB median private memory in observer mode. A busy court with unique art may cost more | Before P3 |
| Baseline startup crash | One `fu_play`-only launch failed with a pure virtual function call on 28.12.2026. Retry and stress run succeeded. Cause unknown | P1 |
| **The real windows** | `dynastic.11` used two framed heads, not moving torsos. The end screen is also outstanding | 1.2 |
| Vanilla headwear trigger | Interactive log: `01_headwear.txt:262` compares against a missing Christian religion group. No visible fault in the captured cards | 1.2 |
| How dark or light the skin genes of each race really are | Seen on a handful of characters. Both sample humans were brown. The ramps may need other middle points | 1.1 |
| A picture is kept for life | After a new start the characters had the same faces. Not checked: loading a save, adding pictures to a race later, a character who becomes ruler | 1.2 |
| Races that change | In SPEC an elf's family can become orc, and the living can become undead. The card should follow the culture; nobody has seen it | 1.2 |
| The placeholder build after the last changes | It builds, and its brackets balance. It has not been started in the game since | 1.1 |
| Does Steam start the game without the internet | Not tried | P1 |

## The plan depends on guesses

- About 440 pictures, the three builds and the 16 whole-card races are a proposal made from the descriptions in `data/races.yaml`. No artist or author
  has gone through them.
- That coats fit all races of one build was seen for orc and human only, and that human had been painted to the orc's measure.
- No generator of our own has been tried. If stage 2.4 fails, the way of the pilot remains: a chat model, one base picture, edits, and `cut_art.py`.
