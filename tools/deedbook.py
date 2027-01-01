"""What the gods do by themselves (SPEC 5.6, PLAN 6.6a): the part that differs from world to world, and the windows. By hand: fu_unasked.txt.

files(world) returns {path in the mod: text}.
"""
import castbook
import content
import godplay
import religion
from blocks import block, chain, join, loc_file

HEAD = "# Written by tools/deedbook.py from the gods of the world, data/voices.yaml and data/miracles.yaml."
WHY = {
    "good_deeds": ("We keep its commandments well: our deeds are 3 or more this year", "Мы хорошо держим его заповеди: наши дела в этом году не меньше 3"),
    "fulfilled": ("We fulfilled its demand", "Мы исполнили его требование"),
    "counted": ("Its count of our good years is full", "Его счёт наших добрых лет полон"),
    "undead": ("We are dead and will not lie down", "Мы мертвы и не хотим лежать"),
    "vampires": ("We are vampires", "Мы вампиры"),
    "destroyed": ("We destroyed its holy site", "Мы разрушили его святое место"),
    "caught": ("We lied to it about its demand", "Мы солгали ему о требовании"),
    "refused": ("We refused its demand, or were late", "Мы отказали ему в требовании или опоздали"),
    "hated": ("It hates the head god of our faith: relation of −60 or less", "Он ненавидит главного бога нашей веры: отношение −60 или хуже"),
}
LIKED = ("good_deeds", "fulfilled", "counted")


def files(world):
    voices, known, data = content.load("voices")["voices"], religion.aspects(), castbook.table()
    sphere = {g["id"]: religion.two_spheres(g["aspects"], known)[0] for g in world["gods"]}
    words = {f"fu_why_{k}": {"en": en, "ru": ru} for k, (en, ru) in WHY.items()}
    events = [HEAD, "namespace = fu_deed"]
    for n, way in ((1, "help"), (2, "harm")):
        words |= {f"fu_voice_{s}_{way}": voices[s][way] for s in voices}
        done = [name for name in castbook.read() if data[castbook.base(name)]["unasked"] == way]
        events.append(block(
            f"fu_deed.{n}", "type = country_event", f"title = fu_deed_title_{way}", block("desc", block("first_valid", *(
                f"triggered_desc = {{ trigger = {{ has_variable = fu_voice var:fu_voice = flag:{s} }} desc = fu_voice_{s}_{way} }}" for s in voices))),
            f"outcome = {'positive' if way == 'help' else 'negative'}", "illustration_tags = { 10 = exterior }",
            block("option", "name = fu_told_well" if way == "help" else "name = fu_told_so", "custom_tooltip = fu_deed_who",
                  *(f"if = {{ limit = {{ has_variable = fu_why var:fu_why = flag:{w} }} custom_tooltip = fu_why_{w} }}" for w in WHY if (w in LIKED) == (way == "help")),
                  *(f"if = {{ limit = {{ has_variable = fu_did var:fu_did = flag:{castbook.key(k)} }} custom_tooltip = fu_m_{castbook.base(k)}_does }}" for k in done))))
    effects = [HEAD, "# this = country with a patron: the sphere that its patron counts by; another sphere begins at nothing", block(
        "fu_note_sphere", *chain([block("if", f"limit = {{ var:fu_patron = {godplay.key(i)} }}", f"set_variable = {{ name = fu_sphere value = flag:{s} }}") for i, s in sphere.items()]),
        "remove_variable = fu_counter")]
    triggers = [HEAD, "# this = country, scope:fu_god: its head god is an enemy", block("fu_head_is_hated", "religion = { has_variable = fu_head var:fu_head = { save_temporary_scope_as = fu_other } }", block(
        "OR", *(block("AND", f"scope:fu_god = {godplay.key(i)}", f"NOT = {{ scope:fu_other = {godplay.key(i)} }}", f'"global_variable_map(fu_opinion_{godplay.number(i)}|scope:fu_other)" <= -60') for i in sphere if i in world["relations"])))]
    return {"in_game/events/fu_deeds.txt": join(events), "in_game/common/scripted_effects/fu_unasked_world.txt": join(effects),
            "in_game/common/scripted_triggers/fu_unasked_world.txt": join(triggers), **loc_file("fu_deeds", words)}
