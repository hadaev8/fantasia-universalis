# 2D portraits overhaul: known issues

Problems found but not solved, and things not yet checked. When one is solved, move the lesson to [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md)
and delete the entry. "Stage" is the stage of [PLAN.md](PLAN.md) where it should be settled. Portrait training updated 31.12.2026.

## To solve

| Issue | What was seen | Stage |
|---|---|---|
| **Training set** | Check the [full collection](GENERATOR.md#run-06-source-and-settings) for irrelevant images and subject bias. Confirm rights for each intended use | 2.1 |
| **Style consistency** | Step 1200 has not been visually assessed against the [style criteria](PLAN.md#p2-the-generator) | 2.3 |
| **Interrupted Base comparison** | Finish the [four missing step-800 previews](GENERATOR.md#inference-and-comparisons) and verify per-image recovery after interruption | 2.3 |
| **Training recovery** | Verify the standalone trainer resumes on a fresh T4, not just locally | 2.3 |
| **Z-Image masked editing** | Implement and validate a compatible editor with the [existing masks and importer](GENERATOR.md#masked-trial-and-import) | 2.4 |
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
| **Memory with distinct art on screen** | The [observer benchmark](DEVELOPMENT_NOTES.md#load-comparison-13-28122026) did not measure a busy court with unique art | Before P3 |
| Baseline startup crash | One `fu_play`-only launch failed with a pure virtual function call on 28.12.2026. Retry and stress run succeeded. Cause unknown | P1 |
| Vanilla headwear trigger | Interactive log: `01_headwear.txt:262` compares against a missing Christian religion group. No visible fault in the captured cards | 1.2 |
| How dark or light the skin genes of each race really are | Seen on a handful of characters. Both sample humans were brown. The ramps may need other middle points | 1.1 |
| A picture is kept for life | After a new start the characters had the same faces. Not checked: loading a save, adding pictures to a race later, a character who becomes ruler | 1.2 |
| Races that change | In SPEC an elf's family can become orc, and the living can become undead. The card should follow the culture; nobody has seen it | 1.2 |
| The placeholder build after the last changes | It builds, and its brackets balance. It has not been started in the game since | 1.1 |
| Does Steam start the game without the internet | Not tried | P1 |
| Shared coats | Only the pilot human and orc shared coats, and the human was painted to the orc’s measurements. Check the other races before relying on the production estimate | P3 |
