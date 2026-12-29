# 2D portraits overhaul: known issues

Problems found but not solved, and things not yet checked. When one is solved, move the lesson to [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md)
and delete the entry. "Stage" is the stage of [PLAN.md](PLAN.md) where it should be settled. State of 29.12.2026.

## To solve

| Issue | What was seen | Stage |
|---|---|---|
| **Z-Image candidate set** | The 16 supplied paintings are 2000 × 840, not 1024 on both axes. Weapons, repeated soldiers and male faces may dominate. Check the paired controls, training rights and publication rights separately | 2.1–2.3 |
| **Inconsistent style across subjects** | Run 05 completed, but only the triggered orc looked convincingly painted. Human and slime retained photographic or glass-like finishes. Test the same prompts without the adapter before changing training settings | 2.3 |
| **Z-Image masked editing** | `trial.py paint` is SD-only. Reuse the masks and importer, not the old pipeline or LoRA. Validate Z-Image edits only after the controlled style test | 2.4 |
| **Children default to 3D models** | Special cards work on the slime demo. The regular pilot has no separate child or elder paintings | P3 |
| **Hair mask is a proposed silhouette** | The trial paints the entire reserved patch, including space above the scalp. Reject background, skin or ear pixels inside it. Check that grey strands take the hair gene well | 2.4 |
| **Both sexes need separate kit support** | `kits` is keyed by build with one `sex`, and the builder assigns `layered[race]` anew for each head entry. Merge both sexes without losing the first one's coats or faces. Check male and female variants together. Orc and human women still use 3D | Before P3 |
| **Everybody is bald, and there are two faces** | With two faces many orcs of one court look the same | P3 |
| The slime has no face | The words "featureless" and "no human anatomy details" in the prompt did it. Leave them out | 3.3 |
| The neck opening is found only on green skin | The trial reuses masks traced on the old pilot, not the new paint. Other poses still need their own collar masks | Before P3 |
| Skin masks are as large as the pictures | 0.5 MB each for something that needs no detail. Half the width and height would take a quarter | 1.3 |
| Nothing moves | Cards do not breathe or blink, and do not turn their heads. This comes with flat pictures | none |
| Tooltips of the map cover the right side of the gallery | They follow the real mouse. Keep the mouse away from the game's window | 1.1 |

## Not checked yet

| Question | Why it matters | Stage |
|---|---|---|
| **Fine hair over collars** | The solid beard passed, but `face` drops alpha below 0.5 and makes the rest opaque. Test fine strands on the blended `hair` layer against both coats and the cutout at icon and torso sizes | 2.4 |
| **Memory with distinct art on screen** | 438 registered picture paths added 162 MiB median private memory in observer mode. A busy court with unique art may cost more | Before P3 |
| Baseline startup crash | One `fu_play`-only launch failed with a pure virtual function call on 28.12.2026. Retry and stress run succeeded. Cause unknown | P1 |
| Vanilla headwear trigger | Interactive log: `01_headwear.txt:262` compares against a missing Christian religion group. No visible fault in the captured cards | 1.2 |
| How dark or light the skin genes of each race really are | Seen on a handful of characters. Both sample humans were brown. The ramps may need other middle points | 1.1 |
| A picture is kept for life | After a new start the characters had the same faces. Not checked: loading a save, adding pictures to a race later, a character who becomes ruler | 1.2 |
| Races that change | In SPEC an elf's family can become orc, and the living can become undead. The card should follow the culture; nobody has seen it | 1.2 |
| The placeholder build after the last changes | It builds, and its brackets balance. It has not been started in the game since | 1.1 |
| Does Steam start the game without the internet | Not tried | P1 |

## The plan depends on guesses

- The author accepted the 50 painting briefs as a starting point, not a production order. About 440 pictures,
  three shared builds and 16 whole-card races remain estimates.
- That coats fit all races of one build was seen for orc and human only, and that human had been painted to the orc's measure.
- Z-Image Base ran on the T4 but did not pass the first style comparison. If stage 2.4 fails, the way of the pilot remains: a chat model, one base picture, edits, and `cut_art.py`.
