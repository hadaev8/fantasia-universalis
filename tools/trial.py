"""The build "fu_trial": a layer above fu_play that makes things happen at once which a short run would not see.

    python tools/segment.py gods --mods fu_play fu_trial --months 33 --saves "1338|1340"

It only calls the effects of the mod itself, for countries of world 1, and nobody plays with it. steps(...) returns {month after the start: lines}.
"""
import export
import playworld
from blocks import block

START = 4                                    # the game begins in April 1337


def countries(data, faiths, most=6, gods=1, favour=0):
    """Tags of countries that have at least so many gods and so much favour, the largest first."""
    land = {}
    for v in data["locations"].values():
        if "owner" in v:
            land[v["owner"]] = land.get(v["owner"], 0) + 1
    fit = [t for t, c in data["countries"].items() if c.get("patron") and len(faiths[c["faith"]]["gods"]) >= gods
           and c["currencies"].get("religious_influence", 0) >= favour]
    return sorted(fit, key=lambda t: (-land.get(t, 0), t))[:most]


def patrons(data, world):
    """Six countries take the next god of their pantheon."""
    faiths, out = {f["id"]: f for f in world["faiths"]}, []
    esoteric = {g["id"] for g in world["gods"] if g["esoteric"]}
    for tag in countries(data, faiths, 6, gods=2, favour=20):
        c = data["countries"][tag]
        new = next(g for g in faiths[c["faith"]]["gods"] if g != c["patron"] and g not in esoteric)
        out.append(f"c:{tag} = {{ fu_change_patron = {{ god = god:fu_{new} }} }}")
    return out


def steps(data, world):
    return {2: patrons(data, world)}


def generate():
    data = export.load(1)
    made = steps(data, playworld.world_now(data))
    return {"in_game/common/on_action/fu_trial.txt": "\n".join([
        block("weather_monthly_pulse", "on_actions = { fu_trial_month }"),
        block("fu_trial_month", block(
            "effect", "if = { limit = { NOT = { has_global_variable = fu_trial } } set_global_variable = { name = fu_trial value = 0 } }",
            "change_global_variable = { name = fu_trial add = 1 }",
            *(block("if", f"limit = {{ global_var:fu_trial = {month} }}", *lines) for month, lines in sorted(made.items()))))]) + "\n"}
