# P1 game checks

Use PowerShell at the repository root. Steam must be signed in and `fu_play` built. Close EU5 before **every** build.
The commands replace only the experimental `fu_portraits` build. Use a disposable campaign. Evidence belongs outside git.

```powershell
$p = 'experiments/portraits'
$art = '.private/portrait-pilot/art'
$out = '.private/p1-' + (Get-Date -Format yyyyMMdd-HHmmss)
New-Item -ItemType Directory $out
```

## 1.3 — two observer runs

Run **one line at a time**. For each `--measure`, press Enter when the map first appears, then type the top-left FPS
at the five prompts. Keep the map, speed, window size and other applications unchanged. Wait for the process to exit
after each `stop`. Use new CSV names for repeat runs. Compare the two CSVs as in [the notes](DEVELOPMENT_NOTES.md).

```powershell
python $p/run_probe.py start --mods fu_play --measure $out/base.csv
python $p/run_probe.py stop
python $p/build_probe.py --art $art --stress
python $p/run_probe.py start --measure $out/stress.csv
python $p/run_probe.py stop
python $p/load_test.py $out/base.csv $out/stress.csv
```

The report shows stress minus baseline. Memory and FPS are medians except the labelled maximum and minimum, which
are extrema of five observations, not continuous measurements. A negative FPS change means the stress run was slower.

## 1.5 and 1.6 — one gallery (retest the cutout shader)

```powershell
python $p/build_probe.py --art $art --without-art human slime --test-beard
python $p/run_probe.py start
```

Wait until all subjects appear. Look for copper beards and gold clasps over **both** collars and complete 3D figures
in the human and slime columns. The pointed tip **below** the clasp must show over the coat, not stop at the neck.
Check that both coats are intact outside the beard, including the small icons. Keep the pointer outside the window.

```powershell
python $p/run_probe.py shot $out/beard-cutout.png
Copy-Item .run/userdir_portraits/logs/error.log $out/beard-cutout.log
python $p/run_probe.py stop
```

## 1.8 — special cards

```powershell
python $p/build_probe.py --art $art --special-demo
python $p/run_probe.py start
```

Check narrow child, silver elder, crowned ruler and ordinary slime, in order. An empty slot is not a pass.

```powershell
python $p/run_probe.py shot $out/special.png
Copy-Item .run/userdir_portraits/logs/error.log $out/special.log
python $p/run_probe.py stop
```

## 1.2 — play with no overlay

### Repeat the expedition and end screen checks (one disposable game)

With EU5 closed, use the variables from the top of this page. This build shadows the `fu_play` bookmark in
`fu_portraits` and sets a seven-day campaign limit. **Start a new game**, not a save. Do not use this build for play.

```powershell
python $p/build_probe.py --art $art --window-check
python $p/run_probe.py start --interactive
```

Pick a country with a painted adult male ruler, another painted adult man and at least two locations (try Raleravia).
Unpause at low speed for one day. The survey should start automatically. Only if nothing appears by day three,
pause and try `event fu_window.1` in the console. Do not fire `.2` directly, as it needs the expedition.
Look for **The Survey Party** with figures on the sides,
not two framed heads. Watch for movement and take two shots several seconds apart while the event is visible.

```powershell
python $p/run_probe.py shot $out/survey-first.png
python $p/run_probe.py shot $out/survey-second.png
```

Move the pointer clear of the map to avoid debug tooltips. Choose **Set out.** Unpause if needed. The end popup
appeared on 9 April 1337 in EU5 1.4.10. If no end screen appears by 10 April, stop rather than waiting.
Capture the first end popup with the ruler on the left before dismissing it, or the unexpected view if either check fails.

```powershell
python $p/run_probe.py shot $out/end.png
Copy-Item .run/userdir_portraits/logs/error.log $out/windows.log
Select-String -Path .run/userdir_portraits/logs/*.log -SimpleMatch 'FU_SURVEY|' | Set-Content $out/survey-trace.txt
```

Exit normally, then restore the standard build with `python $p/build_probe.py --art $art`.

### Ordinary campaign (no shortened dates)

```powershell
python $p/build_probe.py --art $art --no-gallery
python $p/run_probe.py start --interactive
```

Play a pilot country. Capture each view **while it is open**, not as a batch. Include a card in each frame.
Check the waist reaches the bottom, no stray 3D parts appear and the event figures stay fixed to their frames as they move.

```powershell
python $p/run_probe.py shot $out/character.png
python $p/run_probe.py shot $out/court.png
python $p/run_probe.py shot $out/event-first.png
python $p/run_probe.py shot $out/event-second.png
python $p/run_probe.py shot $out/end.png
```

Exit normally. After EU5 closes, restore the regular pilot with `python $p/build_probe.py --art $art`.
Report the result directory and any missing subjects. Review the [painter briefs](PAINTER.md) independently of these runs.
