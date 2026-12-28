"""Whole-card overrides, resolved before normal whole cards or any layered draw."""
from PIL import Image, ImageDraw, ImageEnhance


RULES = {'child': 'age_in_years < 16', 'elder': 'age_in_years >= 60',
         'ruler': 'age_in_years >= 16 is_ruler = yes'}


def overrides(special):
    """Return group -> (race, condition, child slots) and exclusions for the base art."""
    choices, exclusions = {}, {}
    for race, pictures in special.items():
        exclude = ''
        for kind, condition in RULES.items():
            if kind in pictures:
                choices[f'{race}_special_{kind}'] = (race, f' {condition}{exclude}', kind == 'child')
                exclude += f' NOT = {{ AND = {{ {condition} }} }}'
        exclusions[race] = exclude
    return choices, exclusions


def examples(base):
    """Use the existing whole pilot at three visibly different settings for the probe."""
    child = base.resize((390, 768), Image.Resampling.LANCZOS)
    small = Image.new('RGBA', base.size)
    small.paste(child, (61, 0))
    elder = ImageEnhance.Color(base).enhance(0.12)
    ruler = base.copy()
    draw = ImageDraw.Draw(ruler)
    draw.polygon([(174, 130), (159, 49), (216, 87), (256, 30), (296, 87), (353, 49), (338, 130)],
                 '#dca839', '#7f4e21', width=5)
    draw.ellipse((242, 83, 270, 116), '#ac3430', '#ffda79', width=4)
    return {'child': small, 'elder': elder, 'ruler': ruler}
