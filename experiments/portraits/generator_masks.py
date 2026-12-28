"""Full-resolution inpainting masks for the pilot pose. See MASKS.md."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline

from cut_art import NECK, SIZE, coat_regions, load


# Traced in source pixels. The inner contour runs down the temples, inside the ears,
# and just above the jaw shadow. The upper contour doubles as a short hairline.
HAIRLINE = [(366, 295), (376, 247), (399, 207), (432, 187), (471, 181), (511, 184),
            (553, 181), (594, 188), (624, 208), (645, 249), (653, 295)]
FACE = HAIRLINE + [(645, 354), (639, 415), (628, 469), (600, 496), (554, 526),
                   (512, 536), (469, 529), (427, 503), (393, 473), (381, 417), (374, 354)]
HAIR = HAIRLINE + [(680, 289), (688, 223), (667, 150), (622, 93), (566, 63), (509, 55),
                   (445, 64), (389, 96), (346, 151), (326, 224), (336, 287)]
# Underside of the chin on the reference used to paint both coats.
JAW = [(380, 477), (400, 497), (432, 518), (465, 539), (485, 547), (512, 549),
       (541, 547), (566, 538), (602, 511), (624, 495), (640, 477)]


def contour(points):
    """Smooth closed boundary through the landmarks, without feathering the mask."""
    points = np.array([*points, points[0]])
    t = np.r_[0, np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
    curve = CubicSpline(t, points, bc_type='periodic')
    xy = curve(np.arange(0, t[-1], 0.5)).round().astype(int)
    image = Image.new('L', SIZE)
    ImageDraw.Draw(image).polygon(xy.ravel().tolist(), fill=255)
    return np.asarray(image) > 0


def head_masks(alpha):
    face = contour(FACE) & (alpha > 0.5)
    # The bald pilot has no hair to segment. Allow new hair above the silhouette.
    return {'face': face, 'hair': contour(HAIR) & ~face}


def clothing_masks(dressed, bare):
    # Brown wool in shadow matches the bare picture along the right collar.
    # Use hue alone for this hard edge; the game cutter adds a rim and shadow.
    box, opening, cloth = coat_regions(*dressed, *bare, match_bare=False)
    x, y = zip(*JAW)
    box[min(y):NECK[0], x[0]:x[-1]] = True  # two small wedges above the coat search box
    below = np.arange(SIZE[1])[:, None] >= np.interp(np.arange(SIZE[0]), x, y)
    neck = box & opening & below & (dressed[1] > 0.5) & (bare[1] > 0.5)
    return {'neck': neck, 'coat': cloth}


def save_masks(out, stem, source, masks):
    rgb, alpha = source
    preview = rgb * alpha[..., None] + np.array([0.19, 0.21, 0.24], np.float32) * (1 - alpha[..., None])
    for (part, region), colour in zip(masks.items(), ([0.05, 0.85, 1], [1, 0.33, 0.38])):
        if not region.any():
            raise ValueError(f'{stem}: empty {part} mask')
        Image.fromarray(region.astype(np.uint8) * 255).save(out / f'{stem}-{part}.png')
        preview[region] = 0.58 * preview[region] + 0.42 * np.array(colour)
    Image.fromarray((preview * 255 + 0.5).astype(np.uint8)).save(out / 'overlays' / f'{stem}.png')


def export_masks(folder, destination, kits):
    for build, kit in kits.items():
        if (build, kit['sex']) != ('standard', 'm'):
            raise ValueError(f'No pilot landmarks for {build} {kit["sex"]}')
        out = destination / f'{build}_{kit["sex"]}'
        (out / 'overlays').mkdir(parents=True, exist_ok=True)
        bare = load(folder / f'{kit["bare"]}.png')
        for head in kit['heads'].values():
            for stem in head['faces']:
                source = bare if stem == kit['bare'] else load(folder / f'{stem}.png')
                save_masks(out, stem, source, head_masks(source[1]))
        for group in kit['coats'].values():
            for stem in group:
                dressed = load(folder / f'{stem}.png')
                save_masks(out, stem, dressed, clothing_masks(dressed, bare))
