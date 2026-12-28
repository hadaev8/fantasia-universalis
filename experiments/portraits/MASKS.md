# Inpainting masks for the pilot (1.7)

From the project root, with `ART` the folder containing the six pilot PNGs:

```powershell
python experiments/portraits/cut_art.py ART --masks .private/portrait-masks
```

The optional combination sheet still works: put `SHEET.png` between `ART` and `--masks`.
Keep the output private: the overlays reproduce the pilot paintings.

`standard_m/` contains ten 1024 × 1536 grayscale PNGs. The filename starts with the
source stem, e.g. `orc_m_common-coat.png`. **White (255) selects the region; black
(0) keeps the original.** Use one mask at a time and paste the original pixels back
outside it after generation. These are hard edit boundaries, not the soft skin
tint masks or the alpha channels used in the game.

| Source | Cyan in `overlays/` | Coral in `overlays/` |
|---|---|---|
| Both bare orc faces and the bare human | `-face`: forehead, eyes, nose, mouth, tusks and chin, inside the outline | `-hair`: short hair from the temples around the crown; includes empty space above the scalp |
| Common and noble coats | `-neck`: visible neck between the jaw and the inside of this collar | `-coat`: fabric, fur and fittings, down to the bottom edge |

The neck is a **keep** region when changing a coat. Feed only `-coat` to the
inpainter for that operation. The whole-card slime has no separate regions.

## Checked on the pilot, 28.12.2026

- Inspected all five overlays. Face and hair masks match across the three bare
  paintings. The ears, neck and outer jaw stay fixed. The pilot is bald: the hair
  mask reserves room for a new style, not a cutout of existing hair.
- The two neck openings end at different heights. The first pass mistook part of
  the commoner's right collar for skin where it matched the bare painting in
  shadow. The export now uses olive hue alone there, before the game cutter's
  edge repair and shadow. The existing combination sheet stayed byte-identical.
- Only the standard male pose is traced. New poses need their own landmarks in
  `generator_masks.py`; the automatic collar cut still needs the olive reference.
  Long hair, beards and other shapes crossing the collar need separate masks.

Run `python -m pytest -q experiments/portraits/test_masks.py` for the synthetic
checks. Set `$env:PORTRAIT_ART = 'ART'` first to include the private pilot test.
