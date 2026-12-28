# Pose guides for layered portraits (1.9)

From the project root, with Python and Pillow:

    python experiments/portraits/pose_guides.py .private/p19-guides
    python -m pytest -q experiments/portraits/test_pose_guides.py

The first command writes six 1024 × 1536 RGB PNGs, replacing files of the same name. Pick the build from
[the portrait table](../../data/portraits.yaml) and use the same guide for the base, face and clothes of that sex.
For example, `standard_m.png` is the guide for the pilot orc and human. `whole` groups finished pictures,
not a fourth shared body. Use the framing rules in [ART.md](ART.md) for those races, not a common silhouette.

All six guides keep the pilot's 415-pixel head (rows 115–529), vertical axis at x = 512 and horizontal mark at
y = 338. The mark is **not** an eye placement rule. Only the neck, shoulder and arm widths change. The widest
guide leaves 50 pixels on the left and 49 on the right before clothing. Keep the arms inside the frame and
extend the painting to the bottom edge. Do not paint the guide lines into the finished picture.

`PROFILES` in [pose_guides.py](pose_guides.py) lists distances in pixels from the centre to the neck edge,
shoulder corner (row 661) and outer arm (row 831 onwards). The five new profiles are proposals. Check their
coat fit on painted examples before making a batch; do not assume that a pilot mask fits a different neck.

Checked 28.12.2026: inspected all six outputs. The standard male matches [the pilot guide](pose_guide.png)
pixel for pixel. Tests check the build list, PNGs, head and guide lines, margins, bottom crop and relative widths.
