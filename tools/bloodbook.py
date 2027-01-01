"""Vampires as the ruling estate of a country of the Blood Covenant (SPEC 6.3, PLAN 6.9): its name, its privileges and what the blood tax brings.

data/vampires.yaml holds names and numbers; the rules are in mod_src/common/.../fu_races.txt (the level of the tax, the long life of the estate)
and mod_src/play/.../fu_vampires.txt (what the tax brings, the reason for war of the sacral countries).
"""
import content
from blocks import block, join, loc_file, static_modifiers
from paths import GAME_DIR, ROOT

NAMES = "in_game/common/customizable_localization/estates.txt"
LEVELS = ["low", "middle", "high"]


def table():
    return content.load("vampires")


def privileges():
    """{key: (estate, modifiers, name, desc)}"""
    data = table()
    return {f"fu_{k}_{e}": (e, {m.replace("{estate}", e): v for m, v in p["modifiers"].items()}, p["name"], p["desc"])
            for e in data["estates"] for k, p in data["privileges"].items()}


def problems():
    known, out = ROOT / ".run/docs/modifiers.log", []
    tags = known.read_text(encoding="utf-8", errors="replace") if known.exists() else None
    for k, (_, mods, name, desc) in privileges().items():
        out += [f"{k}: not in both languages"] if set(name) != {"en", "ru"} or set(desc) != {"en", "ru"} else []
        out += [f"{k}: the game has no {m}" for m in mods if tags and f"Tag: {m}," not in tags]
    return out


def governments(estate):
    return block("OR", *(f"government_type = government_type:{g}" for g in table()["estates"][estate]["government"]))


def estate_names():
    """The file of the game with our names first: the game takes the first text whose condition holds."""
    text = (GAME_DIR / NAMES).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    for e in table()["estates"]:
        head = f"{e}_estate = {{\n\ttype = country\n"
        if text.count(head) != 1:
            raise ValueError(f"{NAMES}: {e}_estate does not begin as expected")
        text = text.replace(head, head + block("text", f"localization_key = fu_blood_{e}", block("trigger", "religion = religion:fu_faith_blood", governments(e))) + "\n")
    return text


def files():
    data, c = table(), "in_game/common"
    tax, texts = data["tax"], {f"fu_blood_{e}": v["name"] for e, v in data["estates"].items()}
    for k, (_, _, name, desc) in privileges().items():
        texts |= {k: name, f"{k}_desc": desc}
    static, more = static_modifiers({f"fu_blood_gold_{x}": ("country", tax["name"], tax["desc"], {"monthly_gold_income": tax["gold"][x]}) for x in LEVELS}
                                    | {"fu_blood_levies": ("country", tax["name"], tax["desc"], {"global_levy_size_modifier": tax["levies"]})})
    return {NAMES: estate_names(),
            f"{c}/estate_privileges/fu_vampires.txt": join(block(
                k, f"estate = {e}_estate", block("potential", "religion = religion:fu_faith_blood", governments(e)),
                block("country_modifier", *(f"{m} = {v}" for m, v in mods.items()))) for k, (e, mods, _, _) in privileges().items()),
            "main_menu/common/static_modifiers/fu_vampires.txt": static, **loc_file("fu_vampires", texts | more)}
