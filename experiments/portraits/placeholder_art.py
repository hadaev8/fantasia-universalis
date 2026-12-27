"""Draw simple placeholder portraits, so that the technique can be tested without real art.

Canvas rule (the same for real art): 512 x 768, transparent background, waist up, facing the viewer,
centre of the face 21% from the top, head about 27% of the height. The cameras of the game then frame it well.
"""
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 512, 768
S = 2                       # drawn larger, then reduced
CX, FACE = W * S // 2, int(H * S * 0.21)
HEAD = int(H * S * 0.27)    # height of a head

LOOKS = {
    # race: skin, hair colours, width of head, width of shoulders, ears
    "orc": ((104, 138, 82), [(30, 28, 26), (70, 50, 35)], 0.86, 1.15, "wide"),
    "elf": ((236, 208, 184), [(226, 200, 130), (190, 196, 206), (120, 70, 40)], 0.70, 0.85, "long"),
    "dwarf": ((214, 160, 128), [(170, 70, 30), (120, 100, 90), (60, 40, 30)], 0.92, 1.10, "round"),
    "kobold": ((168, 96, 70), [(60, 40, 40), (120, 60, 40)], 0.80, 0.80, "long"),
    "goblin": ((150, 164, 70), [(40, 40, 30)], 0.84, 0.75, "long"),
}
CLOTH = [(120, 36, 40), (36, 62, 110), (52, 88, 60), (96, 72, 40), (80, 50, 96)]


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def portrait(race, female, variant):
    rng = random.Random(f"{race}{female}{variant}")
    skin, hairs, wide, broad, ears = LOOKS[race]
    skin = shade(skin, rng.uniform(0.9, 1.08))
    hair, cloth = hairs[variant % len(hairs)], CLOTH[(variant * 2 + female) % len(CLOTH)]
    im = Image.new("RGBA", (W * S, H * S))
    d = ImageDraw.Draw(im)
    hw, hh = int(HEAD * wide / 2 * (0.94 if female else 1)), HEAD // 2
    line = shade(skin, 0.45)

    def ell(x, y, rx, ry, fill, outline=None, width=0):
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=fill, outline=outline, width=width)

    if female or race == "elf":                                   # long hair behind
        d.rounded_rectangle([CX - hw - 26, FACE - hh, CX + hw + 26, FACE + hh * 2.1], 120, fill=shade(hair, 0.75))
    sw = int(W * S * 0.40 * broad * (0.86 if female else 1))      # body
    top = FACE + int(hh * 1.35)
    d.polygon([(CX - sw, H * S), (CX - sw, top + 190), (CX - sw + 110, top + 40), (CX - 90, top - 20),
               (CX + 90, top - 20), (CX + sw - 110, top + 40), (CX + sw, top + 190), (CX + sw, H * S)],
              fill=cloth, outline=shade(cloth, 0.4), width=8)
    d.polygon([(CX - 120, top - 10), (CX, top + 260), (CX + 120, top - 10)], fill=shade(cloth, 1.45))
    d.line([(CX, top + 250), (CX, H * S)], fill=shade(cloth, 0.5), width=10)
    d.rectangle([CX - 72, FACE + hh // 2, CX + 72, top + 40], fill=shade(skin, 0.78))
    for s in (-1, 1):                                             # ears
        if ears == "long":
            d.polygon([(CX + s * hw * 0.9, FACE - 30), (CX + s * (hw + 150), FACE - 120), (CX + s * hw * 0.9, FACE + 60)],
                      fill=shade(skin, 0.9), outline=line, width=6)
        elif ears == "wide":
            d.polygon([(CX + s * hw * 0.9, FACE - 40), (CX + s * (hw + 80), FACE - 60), (CX + s * hw * 0.9, FACE + 60)],
                      fill=shade(skin, 0.9), outline=line, width=6)
        else:
            ell(CX + s * hw, FACE + 10, 32, 52, shade(skin, 0.9), line, 6)
    ell(CX, FACE, hw, hh, skin, line, 8)                          # head
    d.chord([CX - hw - 6, FACE - hh - 14, CX + hw + 6, FACE + hh * 0.5], 180, 360, fill=hair)
    for s in (-1, 1):
        x, y = CX + s * int(hw * 0.42), FACE + 26
        ell(x, y, 34, 20, (244, 240, 230), line, 5)
        ell(x, y, 15, 17, {"orc": (180, 60, 30), "goblin": (210, 180, 40)}.get(race, (50, 90, 130)))
        ell(x, y, 7, 8, (10, 10, 10))
        d.line([(x - 42, y - 38 + s * 8), (x + 42, y - 38 - s * 8)], fill=shade(hair, 0.8), width=8 if female else 15)
    d.polygon([(CX, FACE + 30), (CX - 24, FACE + 96), (CX + 24, FACE + 96)], fill=shade(skin, 0.82))
    d.line([(CX - 48, FACE + 138), (CX + 48, FACE + 138)], fill=(150, 50, 50) if female else line, width=14 if female else 9)
    if race == "orc":
        for s in (-1, 1):
            d.polygon([(CX + s * 26, FACE + 140), (CX + s * 54, FACE + 140), (CX + s * 44, FACE + 92)], fill=(238, 230, 200))
    if race == "dwarf" and not female:
        d.polygon([(CX - hw + 14, FACE + 60), (CX - 60, FACE + 112), (CX + 60, FACE + 112), (CX + hw - 14, FACE + 60),
                   (CX + hw * 0.75, FACE + hh + 90), (CX, FACE + hh + 230), (CX - hw * 0.75, FACE + hh + 90)],
                  fill=hair, outline=shade(hair, 0.6), width=8)
    a = im.getchannel("A")                                        # soft shadow from the right side
    dark = Image.new("L", im.size)
    ImageDraw.Draw(dark).rectangle([CX + hw * 0.35, 0, W * S, H * S], fill=95)
    dark = dark.filter(ImageFilter.GaussianBlur(70))
    im = Image.composite(Image.new("RGBA", im.size, (20, 16, 30, 255)), im, dark)
    im.putalpha(a)
    return im.resize((W, H), Image.LANCZOS)


GREYS = [0, 32, 64, 96, 128, 160, 192, 224, 255]
COLOURS = [(200, 40, 40), (40, 160, 60), (40, 70, 190), (220, 180, 50), (214, 160, 128), (104, 138, 82)]


def calibration():
    """Known colours, a face outline and the letter L on the left, to measure what the renderer does to the art."""
    im = Image.new("RGBA", (W, H), (128, 128, 128, 255))
    d = ImageDraw.Draw(im)
    for i, g in enumerate(GREYS):
        d.rectangle([28 + i * 51, 250, 28 + i * 51 + 46, 330], fill=(g, g, g, 255))
    for i, c in enumerate(COLOURS):
        d.rectangle([28 + i * 77, 345, 28 + i * 77 + 70, 425], fill=(*c, 255))
    d.ellipse([W // 2 - 80, int(H * .21) - 104, W // 2 + 80, int(H * .21) + 104], outline=(255, 255, 255, 255), width=5)
    d.rectangle([60, 60, 76, 180], fill=(255, 0, 0, 255))
    d.rectangle([60, 164, 130, 180], fill=(255, 0, 0, 255))       # a red L, left of the face
    d.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 0, 255), width=4)
    d.rectangle([150, 480, 362, 600], fill=(0, 0, 0, 0))          # a hole: nothing may show through it
    return im


def layers(female):
    """An orc in parts, for composite cards: {layer: [pictures]}. Skin and hair are grey; the game colours them."""
    base = Image.new("RGBA", (W * S, H * S))
    hw, hh = int(HEAD * 0.43 * (0.94 if female else 1)), HEAD // 2
    sw, top = int(W * S * (0.40 if female else 0.46)), FACE + int(hh * 1.35)
    body = [(CX - sw, H * S), (CX - sw, top + 190), (CX - sw + 110, top + 40), (CX - 90, top - 20),
            (CX + 90, top - 20), (CX + sw - 110, top + 40), (CX + sw, top + 190), (CX + sw, H * S)]
    grey, edge = (215, 215, 215), (90, 90, 90)

    def new():
        im = Image.new("RGBA", base.size)
        return im, ImageDraw.Draw(im)

    skin, d = new()
    d.polygon(body, fill=grey, outline=edge, width=8)
    d.rectangle([CX - 72, FACE + hh // 2, CX + 72, top + 40], fill=(170, 170, 170))
    for s in (-1, 1):
        d.polygon([(CX + s * hw * 0.9, FACE - 40), (CX + s * (hw + 80), FACE - 60), (CX + s * hw * 0.9, FACE + 60)],
                  fill=(195, 195, 195), outline=edge, width=6)
    d.ellipse([CX - hw, FACE - hh, CX + hw, FACE + hh], fill=grey, outline=edge, width=8)

    faces = []
    for brow, eye, tusk, scar in ((14, 20, 50, False), (-6, 26, 26, False), (26, 13, 70, True)):
        im, d = new()
        for s in (-1, 1):
            x, y = CX + s * int(hw * 0.42), FACE + 26
            d.ellipse([x - 34, y - eye, x + 34, y + eye], fill=(244, 240, 230), outline=(40, 40, 30), width=5)
            d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(180, 60, 30))
            d.line([(x - 44, y - 40 + s * brow), (x + 44, y - 40 - s * brow)], fill=(30, 26, 22), width=9 if female else 16)
            d.polygon([(CX + s * 26, FACE + 142), (CX + s * 54, FACE + 142), (CX + s * 44, FACE + 142 - tusk)], fill=(238, 230, 200))
        d.polygon([(CX, FACE + 30), (CX - 28, FACE + 96), (CX + 28, FACE + 96)], fill=(0, 0, 0, 60))
        d.line([(CX - 56, FACE + 144), (CX + 56, FACE + 144)], fill=(150, 50, 50) if female else (50, 40, 30), width=11)
        if scar:
            d.line([(CX + 40, FACE - 90), (CX + 120, FACE + 120)], fill=(120, 30, 30, 200), width=12)
        faces.append(im)

    hairs = []
    for kind in range(3):
        im, d = new()
        if kind == 0:
            d.chord([CX - hw - 6, FACE - hh - 14, CX + hw + 6, FACE + hh * 0.5], 180, 360, fill=(200, 200, 200))
        elif kind == 1:
            d.polygon([(CX - 50, FACE - hh * 0.6), (CX - 34, FACE - hh - 110), (CX + 34, FACE - hh - 110), (CX + 50, FACE - hh * 0.6)], fill=(200, 200, 200))
        else:
            d.pieslice([CX - hw - 30, FACE - hh - 30, CX + hw + 30, FACE + hh * 1.7], 180, 360, fill=(200, 200, 200))
            d.ellipse([CX - hw + 26, FACE - hh + 70, CX + hw - 26, FACE + hh * 1.7], fill=(0, 0, 0, 0))
        hairs.append(im)

    def coat(cloth, collar, chain):
        im, d = new()
        d.polygon(body, fill=cloth, outline=shade(cloth, 0.4), width=8)
        d.polygon([(CX - 120, top - 24), (CX, top + 230), (CX + 120, top - 24)], fill=(0, 0, 0, 0))
        d.line([(CX - 125, top - 20), (CX, top + 235), (CX + 125, top - 20)], fill=collar, width=34)
        if chain:
            d.arc([CX - 170, top - 60, CX + 170, top + 330], 10, 170, fill=(230, 190, 70), width=22)
            d.ellipse([CX - 40, top + 300, CX + 40, top + 380], fill=(230, 190, 70), outline=(120, 90, 20), width=6)
        return im

    out = {
        "skin": [skin], "face": faces, "hair": hairs,
        "common": [coat((112, 84, 52), (74, 54, 34), False), coat((92, 98, 84), (60, 64, 54), False)],
        "noble": [coat((128, 26, 44), (238, 232, 220), True), coat((34, 48, 104), (238, 232, 220), True)],
    }
    return {k: [im.resize((W, H), Image.LANCZOS) for im in v] for k, v in out.items()}


def skin_ramp():
    """Colours of the skin of the race, from the darkest to the lightest value of the skin gene."""
    stops = [(52, 74, 46), (88, 124, 66), (132, 156, 88), (168, 160, 112)]
    im = Image.new("RGBA", (256, 16))
    for x in range(256):
        t = x / 255 * (len(stops) - 1)
        i = min(int(t), len(stops) - 2)
        c = tuple(round(a + (b - a) * (t - i)) for a, b in zip(stops[i], stops[i + 1]))
        im.paste((*c, 255), (x, 0, x + 1, 16))
    return im
