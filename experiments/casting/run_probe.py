"""Start the plain game with fu_cast in a user folder of its own.

    python experiments/casting/run_probe.py start [--language russian]
    python experiments/casting/run_probe.py log        what the spell wrote, and errors about our files
    python experiments/casting/run_probe.py stop       only the process that "start" made

It refuses to start while any eu5.exe is running.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import game  # noqa: E402
from paths import RUN_DIR  # noqa: E402

USER = RUN_DIR / "userdir_cast"
PID = USER / "pid.txt"


def start(language):
    if game.pids():
        raise SystemExit("eu5.exe is already running")
    game.USERDIR = USER
    game.prepare_userdir(["fu_cast"])
    path = USER / "pdx_settings.json"
    s = json.loads(path.read_text(encoding="utf-8"))
    s["System"]["language"] = f"l_{language}"
    s["Graphics"] = {"display_mode": "windowed", "windowed_width": 1600, "windowed_height": 900}
    path.write_text(json.dumps(s, indent="\t"), encoding="utf-8")
    pid = game.launch(["-debug_mode", "-nosounds", "-skip", "-userdir", USER])
    PID.write_text(str(pid))
    print("pid", pid)


def log():
    for path in sorted((USER / "logs").glob("*.log")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "FU_CAST" in line or "fu_cast" in line or "fu_tea_rain" in line:
                print(path.name, line[:300])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["start", "log", "stop"])
    p.add_argument("--language", default="russian")
    a = p.parse_args()
    if a.what == "start":
        start(a.language)
    elif a.what == "log":
        log()
    else:
        game.stop(int(PID.read_text()))
