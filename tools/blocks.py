"""How script is written: blocks, colours, texts and static modifiers. Knows nothing of the world, so every module can use it."""
import colorsys


def rgb(color):
    return "rgb {{ {} {} {} }}".format(*color)


def shade(i, n, light=0):
    """Colour i of n, far from its neighbours in the list."""
    hue = i * 0.618034 % 1
    r, g, b = colorsys.hsv_to_rgb(hue, 0.45 + 0.4 * (i * 7 % n) / n, 0.45 + 0.45 * ((i * 3 + light) % n) / n)
    return [round(255 * x) for x in (r, g, b)]


def block(name, *lines):
    """A script block; lines may hold blocks of their own."""
    body = "".join("\t" + x + "\n" for line in lines for x in line.split("\n") if x.strip())
    return f"{name} = {{\n{body}}}"


def modifiers(name, values):
    return block(name, *(f"{k} = {'yes' if v is True else v}" for k, v in values.items())) if values else ""


def chain(blocks):
    """if, else_if, else_if... from blocks that all begin with if."""
    return [b if i == 0 else f"else_{b}" for i, b in enumerate(blocks)]


def join(blocks):
    return "\n".join(blocks) + "\n"


def loc_file(name, texts):
    """{path: text} for both languages from {key: {en, ru}}."""
    out = {}
    for lang, folder in [("en", "english"), ("ru", "russian")]:
        rows = "".join(' {}: "{}"\n'.format(k, v[lang].replace('"', "'")) for k, v in texts.items())
        out[f"main_menu/localization/{folder}/{name}_l_{folder}.yml"] = f"l_{folder}:\n{rows}"
    return out


def static_modifier(key, category, effects):
    return block(key, f"game_data = {{ category = {category} }}", *(f"{k} = {({True: 'yes', False: 'no'}[v]) if isinstance(v, bool) else v}" for k, v in effects.items()))


def static_modifiers(entries):
    """(script, texts) from {key: (category, name, desc, effects)}."""
    texts = {}
    for key, (_, name, desc, _) in entries.items():
        texts |= {f"STATIC_MODIFIER_NAME_{key}": name, f"STATIC_MODIFIER_DESC_{key}": desc}
    return join(static_modifier(key, category, effects) for key, (category, _, _, effects) in entries.items()), texts
