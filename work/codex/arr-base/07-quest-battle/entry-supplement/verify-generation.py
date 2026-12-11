"""Regenerate the E25d catalog before and after only the seven 07c scene-map replacements."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARR = HERE.parents[1]


def differences(before, after, path=()):
    if before == after:
        return
    if isinstance(before, dict) and isinstance(after, dict) and set(before) == set(after):
        for k in before:
            yield from differences(before[k], after[k], path + (k,))
    elif isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        for i, (a, b) in enumerate(zip(before, after)):
            yield from differences(a, b, path + (i,))
    else:
        yield path, before, after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("prior_checkout", type=Path)
    args = parser.parse_args()
    tree, prior = args.checkout.resolve(strict=True), args.prior_checkout.resolve(strict=True)
    if not tree.is_relative_to(HERE) or not prior.is_relative_to(ARR / "10-kill-binding/legacy-name-sync"):
        parser.error("Expected a private 07c and a private 10c checkout")
    builder = tree / "work/e25d/tools/build_playable_e25d.py"
    out = tree / "07c-generation"
    out.mkdir(exist_ok=False)
    for label, source in (("before", prior), ("after", tree)):
        dest = out / label
        env = {k:v for k,v in os.environ.items() if not k.startswith("E25C_")}
        env.update(E25C_SCENES=str(source / "data/original-client/quests/scenes"), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(builder), str(dest)], cwd=tree, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if result.returncode:
            raise ValueError(result.stdout.decode("utf-8", errors="replace"))
    same = []
    for name in ("playable", "playable-blocked", "data-ready", "playable-rules-ready", "playable-before-after"):
        if (out / "before" / f"{name}.json").read_bytes() != (out / "after" / f"{name}.json").read_bytes():
            raise ValueError(f"Unexpected {name} delta")
        same.append(name)
    rel = "data/original-client/quests/definitions-e25c.json"
    installed = json.loads(subprocess.check_output(["git","-C",str(tree),"show",":"+rel]))
    rebuilt = [json.loads((out / l / "definitions.json").read_bytes()) for l in ("before","after")]
    rows = []
    for path, old, new in differences(*rebuilt):
        if path[0] != "quests" or path[-1] != "startsQuestBattle" or not isinstance(old, dict) or new is not None:
            raise ValueError(f"Unexpected generator delta at {path}")
        target = installed
        for k in path[:-1]:
            target = target[k]
        if target[path[-1]] != old:
            raise ValueError("Unexpected prior installed prompt ID")
        target[path[-1]] = new
        rows.append(installed["quests"][path[1]]["questId"])
    if rows != [65592,65612,65975,66103] or installed != json.loads((tree / rel).read_bytes()):
        raise ValueError("Installed delta differs from generated delta")
    report = {"unchanged_outputs_byte_identical":same, "definition_count":len(installed["quests"]),
              "changed_quest_ids":rows, "each_change":"one previous startsQuestBattle object becomes null",
              "applied_delta_matches_installed":True}
    (tree/"07c-generation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("4 generated definition changes match installed deltas; 5 other complete output files byte-identical")


if __name__ == "__main__":
    main()
