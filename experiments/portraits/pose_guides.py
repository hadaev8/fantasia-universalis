"""Make the six layered portrait guides. See POSES.md for the measurements."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw


# Half-widths from the centre line: neck, shoulder corner, upper arm.
# The standard male reproduces pose_guide.png; other proportions are proposals.
PROFILES = {
    'standard_m': (88, 290, 410),
    'standard_f': (76, 258, 376),
    'broad_m': (104, 334, 462),
    'broad_f': (92, 302, 428),
    'slight_m': (70, 236, 338),
    'slight_f': (62, 212, 308),
}


def guide(profile):
    """Keep the pilot's head, alignment marks and vertical framing fixed."""
    neck, shoulder, arm = PROFILES[profile]
    image = Image.new('L', (1024, 1536), 236)
    draw = ImageDraw.Draw(image)
    left = [(512 - arm, 1535), (512 - arm, 831), (512 - shoulder, 661), (512 - neck - 7, 591)]
    draw.polygon(left + [(1024 - x, y) for x, y in reversed(left)], fill=176)
    draw.rectangle((512 - neck, 410, 512 + neck, 631), fill=160)
    draw.ellipse((355, 115, 669, 529), fill=140)
    draw.line((512, 115, 512, 1535), fill=205, width=3)
    draw.line((355, 338, 669, 338), fill=205, width=3)
    return image.convert('RGB')


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for profile in PROFILES:
        guide(profile).save(folder / f'{profile}.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Output directory for the six PNGs')
    generate(parser.parse_args().folder)
