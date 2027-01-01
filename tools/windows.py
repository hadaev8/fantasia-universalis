"""The game's own windows and words, changed for our world: data/windows.yaml. Each changed file is a copy of the game's file."""
import re

import content
from paths import GAME_DIR

LANGUAGES = {"en": "english", "ru": "russian"}


def gui():
    out = {}
    for rel, changes in content.load("windows")["gui"].items():
        text = (GAME_DIR / rel).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        for old, new in changes:
            if text.count(old) != 1:
                raise ValueError(f"{rel} has changed: {old!r} stands there {text.count(old)} times")
            text = text.replace(old, new)
        out[rel] = text
    return out


def words(done):
    """Files of texts with our words. `done`: files of this build, which may hold a changed copy already (tools/endings.py)."""
    texts, out = content.load("windows")["texts"], {}
    for lang, folder in LANGUAGES.items():
        left = dict(texts)
        for path in sorted((GAME_DIR / "main_menu/localization" / folder).glob(f"*_l_{folder}.yml")):
            rel = path.relative_to(GAME_DIR).as_posix()
            text = done.get(rel) or path.read_text(encoding="utf-8-sig")
            here = [k for k in left if re.search(rf"^[ \t]*{k}:", text, re.M)]
            for k in here:
                line = f' {k}: "{left.pop(k)[lang]}"'
                text = re.sub(rf"^[ \t]*{k}:.*$", lambda m: line, text, flags=re.M)
            if here:
                out[rel] = text
        if left:
            raise ValueError(f"{folder}: the game has no texts {sorted(left)}")
    return out


def files(done):
    return {**gui(), **words(done)}
