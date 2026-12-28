"""Start fu_play + fu_portraits with graphics in a user folder of its own, and photograph the window.

    python experiments/portraits/run_probe.py start [--mods fu_play fu_portraits]
    python experiments/portraits/run_probe.py shot FILE.png
    python experiments/portraits/run_probe.py stop       (only the process that "start" made)

It refuses to start while any eu5.exe is running.
"""
import argparse
import ctypes
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import game  # noqa: E402
from paths import RUN_DIR  # noqa: E402

USER = RUN_DIR / "userdir_portraits"
PID = USER / "pid.txt"


def start(mods, months, interactive=False, output=None):
    if game.pids():
        raise SystemExit("eu5.exe is already running")
    if output and (output.exists() or not output.parent.is_dir() or interactive):
        raise SystemExit('Use a new CSV path in an existing directory and timed observer mode')
    game.USERDIR = USER
    game.prepare_userdir(mods)
    s = json.loads((USER / "pdx_settings.json").read_text(encoding="utf-8"))
    s["Graphics"] = {"display_mode": "windowed", "windowed_width": 1600, "windowed_height": 900, "portrait_multi_sampling": "x4"}
    (USER / "pdx_settings.json").write_text(json.dumps(s, indent="\t"), encoding="utf-8")
    args = ["-debug_mode", "-nosounds", "-userdir", USER]
    if not interactive:
        args.extend(["-skip", "-handsoff", "-timed_handsoff", str(months)])
    started = time.monotonic()
    pid = game.launch(args)
    PID.write_text(str(pid))
    game.set_priority(pid)
    print("pid", pid)
    if output:
        from load_test import measure
        measure(game, pid, started, output)


def window(pid):
    u, found = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        r = wintypes.RECT()
        u.GetClientRect(h, ctypes.byref(r))
        if p.value == pid and u.IsWindowVisible(h):
            found.append((r.right * r.bottom, h, r.right, r.bottom))
        return True
    u.EnumWindows(each, 0)
    return max(found) if found else None


def shot(path):
    """PrintWindow with PW_RENDERFULLCONTENT also works when another window lies on top."""
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.SetProcessDPIAware()
    w = window(int(PID.read_text()))
    if not w or not w[0]:
        raise SystemExit("no window yet")
    _, h, cx, cy = w
    for f in (u.GetDC, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject):
        f.restype = ctypes.c_void_p
    dc = u.GetDC(wintypes.HWND(h))
    mem = g.CreateCompatibleDC(ctypes.c_void_p(dc))
    bmp = g.CreateCompatibleBitmap(ctypes.c_void_p(dc), cx, cy)
    g.SelectObject(ctypes.c_void_p(mem), ctypes.c_void_p(bmp))
    u.PrintWindow(wintypes.HWND(h), ctypes.c_void_p(mem), 3)
    head = (ctypes.c_uint32 * 10)(40, cx, (-cy) & 0xFFFFFFFF, 1 | 32 << 16, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(cx * cy * 4)
    g.GetDIBits(ctypes.c_void_p(mem), ctypes.c_void_p(bmp), 0, cy, buf, head, 0)
    g.DeleteObject(ctypes.c_void_p(bmp))
    g.DeleteDC(ctypes.c_void_p(mem))
    u.ReleaseDC(wintypes.HWND(h), ctypes.c_void_p(dc))
    Image.frombuffer("RGB", (cx, cy), buf, "raw", "BGRX", 0, 1).save(path)
    print(path, cx, cy)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["start", "shot", "stop"])
    p.add_argument("file", nargs="?")
    p.add_argument("--mods", nargs="*", default=["fu_play", "fu_portraits"])
    p.add_argument("--months", type=int, default=600)
    p.add_argument('--interactive', action='store_true', help='Start at the menu, without observer mode or a timer')
    p.add_argument('--measure', type=Path, help='Record time to map and five memory/FPS samples to a new CSV')
    a = p.parse_args()
    if a.what == "start":
        start(a.mods, a.months, a.interactive, a.measure)
    elif a.what == "shot":
        shot(a.file)
    else:
        game.stop(int(PID.read_text()))
