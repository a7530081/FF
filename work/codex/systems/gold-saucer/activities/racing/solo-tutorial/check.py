"""Replay CFC 481 with local TC text, verified native steps and negative controls."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
if "--fixture" not in sys.argv:
    scratch = here / "local"
    scratch.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=scratch) as temp:
        subprocess.run(["git", "init", "-q"], cwd=temp, check=True)
        for patch in (here.parent / "rules.patch", here / "rules.patch"):
            subprocess.run(["git", "apply", str(patch)], cwd=temp, check=True)
        env = dict(os.environ, PYTHONPATH=temp + os.pathsep + str(here.parents[1]), PYTHONDONTWRITEBYTECODE="1")
        subprocess.run([sys.executable, "-B", "-X", "utf8", __file__, "--fixture"], cwd=temp, env=env, check=True)
    sys.exit()

from native import Exh, read
from race_lesson import Observation, RaceLesson
rows = read("ChocoboRaceTutorial", list(range(10)))
text = read("GoldSaucerTextData", [0])
yell = read("NpcYell", [next(i for i, col in enumerate(Exh("NpcYell").cols) if col[0] == 0)])
assert read("ContentFinderCondition", [0])[481] == ["cr_tutorial"]
assert read("ChocoboRace", [0, 1])[1] == [1, 1]
assert [rows[i][9] for i in range(3, 11)] == list(range(114,122))
assert rows[2][8] == 110 and rows[11][8] == 112
assert all(all(yell[y][0] for y in row[:8] if y) for row in rows.values())
for stage, term in zip(range(3, 11), ["加速", "體力耗盡", "警告", "另一端", "通過一次", "跳躍", "接觸到寶箱", "使用"]):
    assert term in "".join(yell[i][0] for i in rows[stage][:4] if i)
for args, error in [((481, False), PermissionError), ((497, True), ValueError)]:
    try: RaceLesson(args[0], rows, enabled=args[1])
    except error: pass
    else: raise AssertionError(args)
lesson = RaceLesson(481, rows, enabled=True)
events = [
    (False, Observation("jump")), (True, Observation("accelerate")),
    (False, Observation("accelerate", stamina=1)), (True, Observation("accelerate", stamina=0)),
    (False, Observation("decelerate")), (False, Observation("acceleration-warning")), (True, Observation("decelerate")),
    (False, Observation("reach-edge", edge="left")), (False, Observation("reach-edge", edge="left")),
    (True, Observation("reach-edge", edge="right")), (True, Observation("cross-pad")), (True, Observation("jump")),
    (False, Observation("collect-coffer")), (True, Observation("collect-coffer", item=1)),
    (False, Observation("use-item", item=2)), (True, Observation("use-item", item=1)), (False, Observation("use-item", item=1))]
trace = []
for expected, evt in events:
    advanced = lesson.observe(evt)
    assert advanced == expected
    trace.append([evt.action, advanced, lesson.stage])
result = lesson.snapshot()
assert result["complete"] and result["message"] == 112 and lesson.held is None
print(json.dumps({"cfc":481, "entry":text[110][0], "events":trace, "result":result, "exit":text[112][0]}, ensure_ascii=False, indent=2))
