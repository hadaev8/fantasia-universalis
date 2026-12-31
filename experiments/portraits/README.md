# 2D cards in place of the 3D characters

This separate EU5 experiment replaces a 3D character with a painted card inside the portrait renderer.
The shader hides the body. Portrait modifiers choose faces, clothes and hair by race, sex and role.
Some races use a single painting instead. No per-window UI changes are needed.

The placeholder gallery and six private pilot paintings worked in EU5 1.4.10. The screenshot shows placeholders.

![Gallery in the game](gallery.png)

## Quick start

From the repository root, with EU5 closed and `fu_play` installed:

```powershell
python experiments/portraits/build_probe.py
python experiments/portraits/run_probe.py start
# After the gallery appears:
python experiments/portraits/run_probe.py shot gallery-test.png
python experiments/portraits/run_probe.py stop
```

The default build uses placeholders. For private pilot art, see the [build and preview commands](DEVELOPMENT_NOTES.md#the-files).

## Documentation

- [Plan and acceptance criteria](PLAN.md) · [Open issues](KNOWN_ISSUES.md)
- [Art direction and pilot prompts](ART.md) · [Race briefs](PAINTER.md) · [Pose guides](POSES.md) · [Masks](MASKS.md)
- [Training, inference and trial import](GENERATOR.md) · [In-game checks](CHECKS.md)
- [Pilot results, experiments and implementation notes](DEVELOPMENT_NOTES.md)
