"""What the trials wrote: python experiments/rewards/read_probe.py [NAME]"""
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

RESULT = Path(__file__).resolve().parents[2] / ".run/results" / (sys.argv[1] if len(sys.argv) > 1 else "rewards")
said = OrderedDict()
for line in (RESULT / "debug.log").read_text(encoding="utf-8", errors="replace").splitlines():
    if "FU_RW|" in line:
        trial, rest = line.split("FU_RW|", 1)[1].split("|", 1)
        said.setdefault(trial, []).append(rest)
for trial, lines in said.items():
    print(f"{trial}: {len(lines)}")
    for one in lines if len(lines) <= 14 else lines[:6] + ["..."] + lines[-6:]:
        print("   ", one)
errors = Counter()
for line in (RESULT / "game.log").read_text(encoding="utf-8", errors="replace").splitlines():
    if "fu_rewards" in line or "fu_rw" in line:
        errors[re.sub(r"^\[[^\]]*\]", "", line)[:260]] += 1
print("\nlines about our files in game.log:")
for text, n in errors.most_common(40):
    print(n, text)
