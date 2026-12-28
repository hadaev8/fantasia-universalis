"""A deliberately conspicuous pilot beard crossing the collar, not production art."""
from random import Random

from PIL import Image, ImageDraw


def beard():
    rng = Random(42)
    image = Image.new('RGBA', (1024, 1536))
    draw = ImageDraw.Draw(image)
    draw.polygon([(377, 381), (422, 472), (512, 494), (602, 472), (647, 381),
                  (625, 650), (576, 772), (512, 825), (448, 772), (399, 650)], '#43261e')
    for i in range(500):
        x = rng.randint(-131, 131)
        y = 496 - int(99 * (abs(x) / 131) ** 4) + rng.randint(-6, 18)
        tip = 824 - abs(x) + rng.randint(-14, 14)
        shade = rng.choice(['#5e3221', '#854528', '#ab6030', '#ca8043', '#6c3624'])
        draw.line([(512 + x, y), (512 + int(x * .94), 593), (512 + int(x * .72), tip - 50),
                   (512 + x // 2, tip)], shade, width=4)
    draw.rounded_rectangle((464, 705, 560, 744), 12, '#b67725', '#4a2c1c', 5)
    draw.line((474, 715, 550, 715), '#ffdb77', 5)
    return image.resize((512, 768), Image.Resampling.LANCZOS)
