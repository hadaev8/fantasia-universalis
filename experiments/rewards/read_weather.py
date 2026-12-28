"""What the trial of build_weather.py says: python experiments/rewards/read_weather.py [name of the run]"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

run = Path(__file__).resolve().parents[2] / ".run/results" / (sys.argv[1] if len(sys.argv) > 1 else "weather")
rows = re.findall(r"FU_RW\|([^|\n]*)\|\d+ (\w+), (\d+)\|([^\n]*)", (run / "debug.log").read_text(encoding="utf-8", errors="replace"))
winter, reached = defaultdict(Counter), defaultdict(list)
last = None
for trial, month, year, text in rows:
    if trial.startswith("winter_"):
        winter[trial][text] += 1
        winter[trial][f"{year} {month}: winter"] += text != "none"
    elif trial in ("front", "cyclone", "tornado"):
        reached[trial].append(text)
    elif (trial, month, year, text) != last:
        print(trial, "|", month, year, "|", text)
    last = (trial, month, year, text)
for kind, places in reached.items():
    print(f"{kind}: {len(set(places))} places, {len(places)} reports")
for name, n in winter.items():
    months = {k.split(":")[0][:8]: v for k, v in n.items() if ":" in k and v}
    print(f"{name:28}", {k: n[k] for k in ("none", "mild", "normal", "severe")}, "places with winter:", months)
errors = Counter()
for log in run.glob("error*.log"):
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    for before, line in zip(lines, lines[1:]):
        if "fu_weather.txt" in line:
            errors[before.strip()[-150:] + " @ " + line.strip()[-45:]] += 1
print("errors:", errors.most_common(6) or "none")
