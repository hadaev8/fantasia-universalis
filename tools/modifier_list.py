"""All modifiers that the game knows, with Russian names and the numbers of the unmodded game, and bonuses of other kinds, as one page to search in.

    python tools/modifier_list.py [--out .run/modifiers.html]

Our own selection for aspects of gods, customs and peoples is data/modifier_ideas.yaml; the page opens with it. Bonuses that are more
than a number (units, buildings, laws, one-time effects) are in data/bonus_ideas.yaml. Needs only the files of the game, no run.
"""
import argparse
import html
import json
import re
import statistics
from collections import defaultdict
from pathlib import Path

import yaml

from paths import GAME_DIR, ROOT, RUN_DIR

DEFINITIONS = "main_menu/common/modifier_type_definitions"
IDEAS = ROOT / "data" / "modifier_ideas.yaml"
BONUSES = ROOT / "data" / "bonus_ideas.yaml"
KINDS = {"a": "аспект", "t": "традиция", "c": "народ", "h": "история"}
EFFORT = {1: "просто", 2: "средне", 3: "своя система"}
SPHERES = {"growth": "Рост", "death": "Смерть", "elements": "Стихии", "paths": "Пути", "order": "Порядок", "change": "Раздор", "war": "Война",
           "concord": "Согласие", "prosperity": "Достаток", "knowledge": "Знание", "secrecy": "Тайны", "fate": "Судьба", "feelings": "Чувства", "faith": "Вера"}
SCOPES = {"country": "страна", "location": "место", "character": "герой", "unit": "войско", "internationalorganization": "союз", "religion": "вера",
          "province": "провинция", "rebel": "мятежники", "movement": "движение"}
FOLDERS = {"gods": "боги", "religious_aspects": "аспекты вер", "religions": "веры", "advances": "технологии", "laws": "законы", "traits": "черты героев",
           "government_reforms": "реформы", "estate_privileges": "привилегии", "static_modifiers": "события и прочее", "auto_modifiers": "сама игра",
           "building_types": "здания", "parliament_issues": "парламент", "bureaucracies": "ведомства", "societal_values": "ценности"}
# Folders whose modifiers are the nearest to what we want to give, in the order of how much they say about a usual size.
NEAR = ["gods", "religious_aspects", "religions", "advances", "laws", "government_reforms", "estate_privileges", "traits"]


def read(path):
    return re.sub(r"#[^\n]*", "", path.read_text(encoding="utf-8-sig", errors="replace"))


def definitions(text):
    """{modifier: {percent, already_percent, boolean, color, category}} from the text of a file with modifier types."""
    out = {}
    for m in re.finditer(r"^(\w+)\s*=\s*\{(.*?)^\}", text, re.M | re.S):
        words = dict(re.findall(r"(\w+)\s*=\s*\"?(\w+)", m[2]))
        out[m[1]] = {k: words.get(k) for k in ("percent", "already_percent", "boolean", "color", "category")}
    return out


def plain(text):
    """A text of the game without its commands: only the words that a player reads."""
    text = re.sub(r"\[Concept\('[^']*',\s*'([^']*)'\)[^\]]*\]", r"\1", text)
    text = re.sub(r"#(?:TOOLTIP|ONCLICK):\S+\s?|#[A-Za-z]+ |#!", "", text)
    return re.sub(r"\s+", " ", re.sub(r"@\w+!|\\n", " ", text)).strip()


def names(language):
    out = {}
    folder = GAME_DIR / "main_menu" / "localization" / language
    for f in [*folder.rglob("*.yml"), *(GAME_DIR / "dlc").glob(f"*/main_menu/localization/{language}/*.yml")]:
        for key, text in re.findall(r'^\s*((?:MODIFIER_TYPE_|game_concept_)\w+):\d*\s*"(.*)"', f.read_text(encoding="utf-8-sig"), re.M):
            out[key] = text
    for _ in range(3):                                    # a text may stand for another one: $game_concept_x$ or [x|e]
        out = {key: re.sub(r"\$(\w+)\$|\[(\w+)\|\w+\]", lambda m: out.get(m[1] or f"game_concept_{m[2]}", m[1] or m[2]), text) for key, text in out.items()}
    return {key.removeprefix("MODIFIER_TYPE_"): plain(text) for key, text in out.items() if key.startswith("MODIFIER_TYPE_")}


def constants():
    """{name: number} of the script values that are only a number."""
    out = {}
    for f in [*(GAME_DIR / "in_game/common/script_values").rglob("*.txt"), *(GAME_DIR / "main_menu/common/script_values").rglob("*.txt")]:
        out.update(re.findall(r"^(\w+)\s*=\s*(-?[\d.]+)\s*$", read(f), re.M))
    return out


def uses(known):
    """{modifier: {folder: [values]}} in the script of the unmodded game."""
    fixed = constants()
    out = defaultdict(lambda: defaultdict(list))
    files = [*(GAME_DIR / "in_game/common").rglob("*.txt"), *(GAME_DIR / "main_menu/common/static_modifiers").rglob("*.txt"),
             *(GAME_DIR / "dlc").glob("*/in_game/common/**/*.txt")]
    for f in files:
        parts = f.parts
        folder = parts[len(parts) - parts[::-1].index("common")]
        for key, value in re.findall(r"\b(\w+)\s*=\s*([-\w.]+)", read(f)):
            if key in known:
                out[key][folder].append(fixed.get(value, value))
    return out


def shown(value, kind):
    """A number the way the interface writes it."""
    if value is True or value == "yes":
        return "да"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "сдвиг" if str(value).startswith("societal_value") else str(value)
    if kind["percent"] == "yes":
        return f"{value * 100:+.4g}%"
    return f"{value:+.4g}" + ("%" if kind["already_percent"] == "yes" else "")


def usual(found):
    """(median, smallest, largest) of the numbers in the nearest folders that have at least three of them, or in all."""
    numbers = []
    for folder in [*NEAR, *found]:
        for value in found.get(folder, []):
            try:
                numbers.append(float(value))
            except ValueError:
                pass
        if len(numbers) >= 3 and folder in NEAR:
            break
    return (statistics.median(numbers), min(numbers), max(numbers)) if numbers else None


def ideas():
    return [(theme["theme"], *idea) for theme in yaml.safe_load(IDEAS.read_text(encoding="utf-8")) for idea in theme["ideas"]]


def titles(keys):
    """{key: Russian name} of things of the game."""
    out = {}
    for f in [*(GAME_DIR / "main_menu/localization/russian").rglob("*.yml"), *(GAME_DIR / "dlc").glob("*/main_menu/localization/russian/**/*.yml")]:
        for key, text in re.findall(r'^\s*(\w+):\d*\s*"(.*)"', f.read_text(encoding="utf-8-sig", errors="replace"), re.M):
            if key in keys and "$" not in text and "[" not in text:
                out[key] = plain(text)
    return out


def bonuses():
    """The ideas of bonuses that are more than a number, ready for the page."""
    themes = yaml.safe_load(BONUSES.read_text(encoding="utf-8"))
    found = titles({v.split("/")[1] for t in themes for i in t["ideas"] for v in i["vanilla"]})
    return [{"theme": t["theme"], "name": i["name"], "who": [KINDS[w] for w in i["who"]], "effort": EFFORT[i["effort"]], "game": i["game"], "ours": i["ours"],
             "vanilla": [{"key": v, "ru": found.get(v.split("/")[1], "")} for v in i["vanilla"]], "commands": i["commands"]} for t in themes for i in t["ideas"]]


def ours():
    """Every word of our own data and script, to mark the modifiers that the mod gives already."""
    files = [f for f in (ROOT / "data").glob("*.yaml") if f not in (IDEAS, BONUSES)] + [*(ROOT / "mod_src").rglob("*.txt")] + [*(ROOT / "tools").glob("*.py")]
    return set(re.findall(r"\w+", "\n".join(f.read_text(encoding="utf-8-sig", errors="replace") for f in files)))


def rows():
    known = {}
    for f in [*(GAME_DIR / DEFINITIONS).glob("*.txt"), *(GAME_DIR / "dlc").glob(f"*/{DEFINITIONS}/*.txt")]:
        known.update(definitions(read(f)))
    ru, en, found, mine = names("russian"), names("english"), uses(known), ours()
    chosen = {idea[1]: idea for idea in ideas()}
    out = []
    for key, kind in known.items():
        middle = usual(found[key]) if key in found else None
        theme, _, value, who, spheres, note = chosen.get(key, ("", key, None, "", [], ""))
        out.append({
            "key": key, "ru": ru.get(f"NAME_{key}", ""), "en": en.get(f"NAME_{key}", ""), "desc": ru.get(f"DESC_{key}", ""),
            "scope": SCOPES.get((kind["category"] or "").lower(), "любое"), "good": {"bad": "меньше", "neutral": "как посмотреть"}.get(kind["color"], "больше"),
            "usual": shown(middle[0], kind) if middle else "да" if key in found and kind["boolean"] == "yes" else "",
            "range": f"{shown(middle[1], kind)} … {shown(middle[2], kind)}" if middle and middle[1] != middle[2] else "",
            "n": sum(map(len, found[key].values())) if key in found else 0, "where": ", ".join(FOLDERS.get(w, w) for w in sorted(found[key], key=lambda w: -len(found[key][w]))[:4]) if key in found else "",
            "ours": key in mine, "theme": theme, "try": shown(value, kind) if value is not None else "",
            "who": [KINDS[w] for w in who], "spheres": [SPHERES[s] for s in spheres], "note": note})
    order = {idea[1]: n for n, idea in enumerate(ideas())}
    return sorted(out, key=lambda r: (order.get(r["key"], len(order)), -r["n"], r["key"]))


PAGE = """<!DOCTYPE html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Модификаторы</title>
<style>
:root{color-scheme:light dark;--line:#8884;--soft:#8881;--mark:#b5651d}
body{font:15px/1.45 system-ui,sans-serif;margin:0;padding:1rem 1.25rem}
h1{font-size:1.3rem;margin:0 0 .25rem}p{margin:.25rem 0 .75rem;max-width:75ch}
.bar{position:sticky;top:0;background:Canvas;padding:.6rem 0;display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;border-bottom:1px solid var(--line)}
input[type=search]{flex:1 1 16rem;max-width:26rem}input,select{font:inherit;padding:.3rem .5rem}
table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:.4rem .6rem .4rem 0;border-bottom:1px solid var(--line)}
th{font-weight:600}td.n{white-space:nowrap;font-variant-numeric:tabular-nums}code{font-size:.8rem;opacity:.75;overflow-wrap:anywhere}
tr.theme td{font-weight:600;background:var(--soft);padding:.45rem .6rem}.try{color:var(--mark);font-weight:600}.small{font-size:.85rem;opacity:.8}
.wrap{overflow-x:auto}ul{margin:0;padding-left:1.1rem}[hidden]{display:none!important}
nav{display:flex;gap:.5rem;margin:.75rem 0}nav button{font:inherit;padding:.4rem .9rem;cursor:pointer}nav button[aria-pressed=true]{font-weight:600;border-color:var(--mark)}
</style>
<h1>Бонусы Europa Universalis V</h1>
<nav><button id="t1" aria-pressed="true">Модификаторы</button><button id="t2" aria-pressed="false">Другие бонусы</button></nav>
<section id="s1">
<p>Сначала показан наш отбор: IDEAS_COUNT штук для аспектов богов, традиций и отдельных народов. Снимите галочку, чтобы искать среди всех ALL_COUNT. Числа отбора
это первая прикидка. «Обычно» значит, что так чаще всего пишет сама игра.</p>
<div class="bar"><input type="search" id="q" placeholder="Поиск: еда, осада, glass…" aria-label="Поиск"><label><input type="checkbox" id="only" checked> только отбор</label>
<select id="who" aria-label="Кому"><option value="">кому угодно</option><option>аспект</option><option>традиция</option><option>народ</option></select>
<select id="sphere" aria-label="Сфера"><option value="">любая сфера</option></select>
<select id="scope" aria-label="Действует на"><option value="">на что угодно</option></select><span id="count" class="small"></span></div>
<div class="wrap"><table><thead><tr><th>Модификатор<th>Попробовать<th>Обычно<th>Кому<th>Зачем</thead><tbody id="body"></tbody></table></div>
</section><section id="s2" hidden>
<p>Что ваниль даёт отдельным странам, народам и верам кроме чисел и что из этого можно сделать у нас. «История» значит, что бонус даёт прошлое страны до 1337 года.
В игре ничего из этого ещё не пробовали.</p>
<div class="bar"><select id="who2" aria-label="Кому"><option value="">кому угодно</option><option>аспект</option><option>традиция</option><option>народ</option><option>история</option></select>
<select id="effort" aria-label="Сколько работы"><option value="">сколько угодно работы</option><option>просто</option><option>средне</option><option>своя система</option></select>
<span id="count2" class="small"></span></div>
<div class="wrap"><table><thead><tr><th>Бонус<th>Как в ванили<th>Как у нас<th>Кому</thead><tbody id="body2"></tbody></table></div>
</section>
<script>
const R=DATA, B=BONUS, $=i=>document.getElementById(i), LIMIT=400;
const fill=(id,v)=>v.forEach(x=>$(id).add(new Option(x)));
fill('sphere',[...new Set(R.flatMap(r=>r.spheres))].sort());fill('scope',[...new Set(R.map(r=>r.scope))].sort());
const el=(t,c,s)=>{const e=document.createElement(t);if(c)e.className=c;if(s!==undefined)e.textContent=s;return e};
function draw(){
 const q=$('q').value.trim().toLowerCase(),w=$('who').value,s=$('sphere').value,o=$('scope').value;
 const f=R.filter(r=>(!$('only').checked||r.theme)&&(!w||r.who.includes(w))&&(!s||r.spheres.includes(s))&&(!o||r.scope===o)&&
  (!q||(r.key+' '+r.ru+' '+r.en+' '+r.note+' '+r.desc).toLowerCase().includes(q)));
 const b=$('body');b.replaceChildren();let theme=null;
 for(const r of f.slice(0,LIMIT)){
  if(r.theme!==theme){theme=r.theme;const t=el('tr','theme'),d=el('td','',theme||'Остальные');d.colSpan=5;t.append(d);b.append(t)}
  const t=el('tr'),a=el('td');a.append(el('div','',r.ru||r.en),el('code','',r.key));if(r.ours)a.append(el('div','small','уже есть в моде'));
  const u=el('td','n',r.usual||(r.n?'':'ванила не использует'));if(r.range)u.append(el('div','small',r.range));if(r.n)u.append(el('div','small',r.n+' раз'));
  const k=el('td','',r.who.join(', '));k.append(el('div','small',r.spheres.join(', ')));
  const n=el('td','',r.note||r.desc);n.append(el('div','small','действует на: '+r.scope+' · хорошо, когда '+r.good+(r.where?' · в игре: '+r.where:'')));
  t.append(a,el('td','n try',r.try),u,k,n);b.append(t)}
 $('count').textContent=f.length>LIMIT?`показаны ${LIMIT} из ${f.length}, уточните поиск`:`${f.length} шт.`}
for(const i of ['q','only','who','sphere','scope'])$(i).addEventListener('input',draw);
draw();
function draw2(){
 const w=$('who2').value,e=$('effort').value,f=B.filter(r=>(!w||r.who.includes(w))&&(!e||r.effort===e)),b=$('body2');b.replaceChildren();let theme=null;
 for(const r of f){
  if(r.theme!==theme){theme=r.theme;const t=el('tr','theme'),d=el('td','',theme);d.colSpan=4;t.append(d);b.append(t)}
  const t=el('tr'),a=el('td');a.append(el('div','try',r.name),el('div','small',r.effort));
  const g=el('td','',r.game);for(const v of r.vanilla)g.append(el('div','small',v.ru),el('code','',v.key));if(r.commands.length)g.append(el('div','small','команды:'),el('code','',r.commands.join(', ')));
  const o=el('td'),u=el('ul');for(const x of r.ours)u.append(el('li','',x));o.append(u);t.append(a,g,o,el('td','',r.who.join(', ')));b.append(t)}
 $('count2').textContent=f.length+' шт.'}
for(const i of ['who2','effort'])$(i).addEventListener('input',draw2);
const tab=n=>{for(const i of [1,2]){$('s'+i).hidden=i!==n;$('t'+i).setAttribute('aria-pressed',i===n)}};
$('t1').onclick=()=>tab(1);$('t2').onclick=()=>tab(2);if(location.hash==='#other')tab(2);
draw2();
</script></html>
"""


def page(table, other):
    data, more = (json.dumps(d, ensure_ascii=False).replace("<", "\\u003c") for d in (table, other))
    return PAGE.replace("IDEAS_COUNT", html.escape(str(sum(bool(r["theme"]) for r in table)))).replace("ALL_COUNT", str(len(table))).replace("BONUS", more, 1).replace("DATA", data, 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=RUN_DIR / "modifiers.html")
    out = p.parse_args().out
    table, other = rows(), bonuses()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(table, other), encoding="utf-8", newline="\n")
    print(f"{out}: {len(table)} modifiers, {sum(bool(r['theme']) for r in table)} chosen; {len(other)} bonuses of other kinds")


if __name__ == "__main__":
    main()
