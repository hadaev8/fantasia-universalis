"""Cut finished pictures of whole characters into layers for composite cards.

    python experiments/portraits/cut_art.py FOLDER SHEET.png     a sheet of all combinations, to look at without the game

The folder holds the pilot batch of ART.md. A picture of a dressed character is an edit of the same character in an
undershirt, so the coat is what differs between the two. Heads of other races stand in the same pose and wear the same coat.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

SIZE = 1024, 1536               # of the pictures; the textures are half as large
EYES = [(448, 309), (579, 309)]  # the pose is the same in all pictures
MOUTH = [(395, 462, 435, 482), (395, 462, 550, 602)]     # top, bottom, left, right: where tusks may be
TUSKS = {"orc"}
NECK = 490, 790, 350, 675       # where a coat may leave the neck open

HEADS = {"orc": ["orc_m_base", "orc_m_face2"], "human": ["human_m_base"]}
COATS = {"common": ["orc_m_common"], "noble": ["orc_m_noble"]}
BARE = "orc_m_base"
WHOLE = {"slime": "slime_m_whole"}

# How the skin gene (0 dark, 1 light) changes the painted skin: factors for red, green, blue
SKINS = {
    "orc": [(0.0, (0.45, 0.50, 0.60)), (0.38, (0.66, 0.74, 0.85)), (0.50, (1.0, 1.0, 1.0)), (0.62, (1.16, 1.24, 1.12)), (1.0, (1.30, 1.40, 1.25))],
    "human": [(0.0, (0.30, 0.22, 0.18)), (0.45, (0.66, 0.57, 0.50)), (0.72, (1.0, 1.0, 1.0)), (1.0, (1.14, 1.18, 1.22))],
}


def step(x, low, high):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def largest(mask):
    parts, n = nd.label(mask)
    return parts == 1 + np.argmax(nd.sum_labels(mask, parts, range(1, n + 1)))


def load(path):
    """Colours and alpha as 0..1. Image models leave a haze of nearly empty pixels and stray dots: both go."""
    im = Image.open(path).convert("RGBA")
    assert im.size == SIZE, f"{path}: {im.size}"
    a = np.asarray(im, dtype=np.float32) / 255
    alpha = np.clip((a[..., 3] - 0.10) / 0.85, 0, 1)
    alpha *= nd.binary_dilation(largest(alpha > 0.5), iterations=3)
    return a[..., :3], alpha


def picture(rgb, alpha):
    pixels = np.dstack([rgb, alpha])
    im = Image.fromarray((np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8))
    return im.convert("RGBa").resize((SIZE[0] // 2, SIZE[1] // 2), Image.LANCZOS).convert("RGBA")


def coat(rgb, alpha, bare_rgb, bare_alpha):
    """All of the dressed picture except the head and the neck opening. The opening is where the orc's skin shows.
    The rim of the coat there is moved in a little, or it would carry green along."""
    top, bottom, left, right = NECK
    box = np.zeros(alpha.shape, bool)
    box[top:bottom, left:right] = True
    # Olive skin against brown, red and gold cloth. Measured in light and shadow: skin 0.2 and more, cloth 0.11 and less.
    def smooth(v):                                                  # without the junk colours of the empty pixels
        solid = (bare_alpha > 0.9).astype(np.float32)
        return nd.gaussian_filter(v * solid, 1.5) / np.maximum(nd.gaussian_filter(solid, 1.5), 1e-3)
    same = smooth(np.abs(rgb - bare_rgb).mean(axis=2)) < 0.04
    olive = (2 * rgb[..., 1] - rgb[..., 0] - rgb[..., 2]) / np.maximum(rgb.max(axis=2), 0.08)
    skin = box & (bare_alpha > 0.5) & ((smooth(olive) > 0.16) | same)
    skin = nd.binary_closing(np.pad(nd.binary_opening(skin, iterations=2), 9), iterations=5)[9:-9, 9:-9]
    head = np.arange(SIZE[1])[:, None] < top
    opening = nd.binary_fill_holes(largest(skin | head)) & (box | head)
    opening = nd.gaussian_filter(opening.astype(np.float32), 2.5) > 0.5     # a smooth rim
    solid = ~opening & ~head & (alpha > 0.5)
    solid = largest(np.where(box, nd.binary_opening(solid, iterations=4), solid))     # no thin slips along the neck
    # Rim: colours from 3 pixels inside the coat, carried 2 pixels over the neck, so that no gap and no green is left
    near = nd.binary_dilation(opening & box, iterations=4)
    _, (iy, ix) = nd.distance_transform_edt(~(solid & ~near), return_indices=True)
    rgb = np.where((near & box)[..., None], rgb[iy, ix], rgb)
    cover = nd.gaussian_filter((nd.binary_dilation(solid, iterations=2) & box).astype(np.float32), 0.8)
    own = np.where(box & (opening | near), np.where(bare_alpha > 0.02, cover, alpha), alpha * nd.binary_dilation(solid, iterations=6))
    own[:top] = 0
    # A soft shadow of the collar on whatever neck is below
    shadow = 0.55 * nd.gaussian_filter(solid.astype(np.float32), 9) * step(bare_alpha, 0.5, 1.0) * (opening & box)
    both = own + shadow * (1 - own)
    return rgb * (own / np.maximum(both, 1e-6))[..., None], both


def skin_mask(rgb, alpha, tusks):
    """1 where the skin gene colours the picture. Eyes and tusks keep their colours."""
    y, x = np.mgrid[:SIZE[1], :SIZE[0]]
    mask = np.ones(alpha.shape, np.float32)
    for cx, cy in EYES:
        mask *= step(np.hypot((x - cx) / 34, (y - cy) / 15), 0.75, 1.1)
    for top, bottom, left, right in MOUTH if tusks else []:
        part = rgb[top:bottom, left:right]
        light = part.max(axis=2)
        pieces, n = nd.label(nd.binary_opening((light > 0.50) & (part.min(axis=2) > 0.50 * light), iterations=2))
        middle = np.array([(bottom - top) / 2, (right - left) / 2])
        centres = nd.center_of_mass(pieces > 0, pieces, range(1, n + 1))
        tusk = pieces == 1 + int(np.argmin([np.hypot(*(np.array(c) - middle)) for c in centres]))
        mask[top:bottom, left:right] *= 1 - np.clip(nd.gaussian_filter(nd.binary_dilation(tusk, iterations=2).astype(np.float32), 1.2), 0, 1)
    return Image.fromarray((mask * 255).astype(np.uint8)).resize((SIZE[0] // 2, SIZE[1] // 2), Image.BOX)


def cut(folder):
    """{"heads": {race: [(picture, skin mask)]}, "coats": {kind: [picture]}, "whole": {race: picture}}"""
    bare = load(folder / f"{BARE}.png")
    dressed = {n: load(folder / f"{n}.png") for names in COATS.values() for n in names}
    coats = {kind: [picture(*coat(*dressed[n], *bare)) for n in names] for kind, names in COATS.items()}
    # Below the collars a body may show only where every coat covers it
    covered = np.min([alpha for _, alpha in dressed.values()], axis=0) > 0.5
    wide = [(covered[y].sum() > (bare[1][y] > 0.5).sum() + 20) for y in range(480, 700)]
    collar = 480 + wide.index(True)
    covered = nd.binary_erosion(covered, iterations=3, border_value=1)
    covered[:collar] = True
    heads = {}
    for race, names in HEADS.items():
        heads[race] = []
        for n in names:
            rgb, alpha = load(folder / f"{n}.png")
            heads[race].append((picture(rgb, alpha * covered), skin_mask(rgb, alpha, race in TUSKS)))
    return {"heads": heads, "coats": coats, "whole": {r: picture(*load(folder / f"{n}.png")) for r, n in WHOLE.items()}}


def ramp(race):
    """The factors as a texture, halved so that a factor may reach 2."""
    x, stops = np.linspace(0, 1, 256), SKINS[race]
    row = np.stack([np.interp(x, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)] + [np.full(256, 2.0)], axis=1)
    return Image.fromarray(np.repeat((row[None] / 2 * 255 + 0.5).astype(np.uint8), 16, axis=0))


def tinted(im, mask, race, light):
    """What the shader does, for the sheet."""
    a, m = np.asarray(im, dtype=np.float32), np.asarray(mask, dtype=np.float32)[..., None] / 255
    factor = np.asarray(ramp(race), dtype=np.float32)[0, round(light * 255), :3] / 255 * 2
    return Image.fromarray(np.dstack([np.clip(a[..., :3] * (1 - m + factor * m), 0, 255), a[..., 3]]).astype(np.uint8))


if __name__ == "__main__":
    parts = cut(Path(sys.argv[1]))
    rows = [(race, head, kind, c, light) for race, heads in parts["heads"].items() for head in heads
            for kind, coats in parts["coats"].items() for c in coats
            for light in ((0.38, 0.5, 0.62) if race == "orc" else (0.3, 0.5, 0.72))]
    w, h = 300, 450
    sheet = Image.new("RGB", (6 * w, 3 * h), (90, 110, 140))
    for i, (race, (im, mask), _, c, light) in enumerate(rows):
        card = Image.alpha_composite(tinted(im, mask, race, light), c).resize((w, h), Image.LANCZOS)
        sheet.paste(card, (i % 6 * w, i // 6 * h), card)
    sheet.save(sys.argv[2])
