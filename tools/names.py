"""Make names from data/names.yaml and write them in Russian."""
import re

import content

MIDDLE_CHANCE = 0.4
VOWELS = "aeiouy"

# Longest first. A key may start with ^ (start of the word) or end with $ (end of the word).
CYRILLIC = {
    "field": "филд", "brook": "брук", "bridge": "бридж", "mead": "мид", "dale": "дейл", "ham$": "хэм", "hole": "хоул",
    "stead$": "стед", "uzhole$": "узхоул",
    "ael$": "аэль", "iel$": "иэль", "ia$": "ия", "aia": "ая", "^ya": "я", "^ye": "е", "^yo": "йо", "^yu": "ю", "^yi": "йи", "^e": "э",
    "kh": "х", "gh": "г", "sh": "ш", "ch": "ч", "zh": "ж", "th": "т", "dh": "д", "bh": "б", "rh": "р",
    "vh": "в", "ph": "ф", "tz": "ц", "ck": "к", "oo": "у", "ee": "и", "ae": "аэ",
    "ya": "я", "ye": "е", "yo": "ё", "yu": "ю", "yi": "йи", "ce": "це", "ci": "ци",
    "a": "а", "b": "б", "c": "к", "d": "д", "e": "е", "f": "ф", "g": "г", "h": "х", "i": "и", "j": "дж",
    "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "p": "п", "r": "р", "s": "с", "t": "т", "u": "у",
    "v": "в", "w": "в", "x": "кс", "z": "з",
}
KEYS = sorted(CYRILLIC, key=lambda k: -len(k.strip("^$")))


def cyrillic(name):
    """Write a generated Latin name in Russian letters."""
    word, out, i = name.lower(), "", 0
    while i < len(word):
        after_vowel = i > 0 and word[i - 1] in VOWELS
        before_vowel = i + 1 < len(word) and word[i + 1] in VOWELS
        if word[i] in "iy" and after_vowel and not before_vowel and word[i - 1] in "aeo":
            out, i = out + "й", i + 1
            continue
        if word[i] == "y" and not before_vowel:
            out, i = out + "и", i + 1
            continue
        if word[i] == "l" and i + 1 < len(word) and word[i + 1] not in VOWELS + "l" and word[i - 1:i] != "l":
            out, i = out + "ль", i + 1
            continue
        for key in KEYS:
            text = key.strip("^$")
            if word.startswith(text, i) and (key[0] != "^" or i == 0) and (key[-1] != "$" or i + len(text) == len(word)):
                out, i = out + CYRILLIC[key], i + len(text)
                break
        else:
            raise ValueError(f"no Russian letter for '{word[i:]}' in '{name}'")
    return out[0].upper() + out[1:]


def genitive(name):
    """Russian "of whom": Варун -> Варуна, Мелика -> Мелики. Only for names of the gods' pattern."""
    if name.endswith("я"):
        return name[:-1] + "и"
    if name.endswith("а"):
        return name[:-1] + ("и" if name[-2] in "гкхжшчщ" else "ы")
    if re.search(r"[бвгджзклмнпрстфхцчшщ]$", name):
        return name + "а"
    raise ValueError(f"cannot decline '{name}'")


def every(parts, kind):
    """All names that a generator can make."""
    return {s + m + e for s in parts["start"] for m in ["", *parts["middle"]] for e in parts[kind]}


def make(rng, parts, kind, taken=()):
    """A new name in both languages; `taken` holds the English names already used."""
    while True:
        middle = rng.pick(parts["middle"]) if rng.chance(MIDDLE_CHANCE) else ""
        name = rng.pick(parts["start"]) + middle + rng.pick(parts[kind])
        if name not in taken:
            return {"en": name, "ru": cyrillic(name)}


if __name__ == "__main__":                 # samples to read through
    from rng import Rng
    data = content.load("names")
    for key, parts in {"gods": data["gods"], **data["races"]}.items():
        for kind in list(parts)[2:]:
            made = [make(Rng(key, kind, i), parts, kind) for i in range(6)]
            print(f"{key:10}{kind:8}", ", ".join(f"{n['en']} {n['ru']}" for n in made))
