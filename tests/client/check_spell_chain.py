"""Cast THM/BLM spells from the normal hotbar in a real quarry encounter and record the whole chain.

A disposable save and its own authority on a free loopback port are used, so the shared game port is not
touched. The client is the ordinary Main.tscn; the check only clicks hotbar buttons and observes.
Evidence goes to evidence/client/spell-chain/<label>/.
"""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import uuid

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT/"tools/engine_route"))
import check_field_play as service
from check_aetherial_step import edit_fixture

CORE = [("thm.blizzard", 142), ("thm.thunder", 144), ("thm.fire", 141)]


def sheets(folder):
    """Contact sheet per captured cast: every stored frame with its time and ticks."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("C:/Windows/Fonts/msjh.ttc", 15)
    for index_file in sorted(folder.glob("*/frames.json")):
        rows = json.loads(index_file.read_text("utf-8"))
        if not rows: continue
        picked = rows[::max(1, len(rows)//24)][:24]
        tiles = []
        for row in picked:
            with Image.open(index_file.parent/row["file"]) as image:
                tile = image.convert("RGB")
                tile.thumbnail((480, 300))
                tiles.append((tile.copy(), row))
        width, height = tiles[0][0].size
        columns = 6
        canvas = Image.new("RGB", (columns*width, ((len(tiles)+columns-1)//columns)*(height+22)), "#1c1f27")
        draw = ImageDraw.Draw(canvas)
        for i, (tile, row) in enumerate(tiles):
            x, y = (i % columns)*width, (i//columns)*(height+22)
            canvas.paste(tile, (x, y+22))
            draw.text((x+4, y+2), "%+.0f ms  tick %.1f / %d  %s" % (row["sinceReleaseMs"], row["renderTick"], row["snapshotTick"], row["stage"]), font=font, fill="white")
        canvas.save(index_file.parent.with_suffix(".sheet.jpg"), quality=88)


def server_build():
    import datetime, hashlib
    dll = PROJECT/"src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll"
    if not dll.exists(): return "missing"
    return "%s sha256 %s" % (datetime.datetime.fromtimestamp(dll.stat().st_mtime).isoformat(timespec="seconds"), hashlib.sha256(dll.read_bytes()).hexdigest()[:16])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--label", default="core")
    parser.add_argument("--level", type=int, default=20)
    parser.add_argument("--job", default="THM", help="selected job (a promotion such as BLM/BRD/WHM/WAR/PLD is granted in the fixture)")
    parser.add_argument("--base", default=None, help="job the character is created with (default: the job's own base class from job-promotions.json, else the job)")
    parser.add_argument("--build", default="thm.foundation")
    parser.add_argument("--spells", help="ability:actionRow pairs, comma separated (default: Blizzard, Thunder, Fire)")
    parser.add_argument("--target", default="quarry-forewatch")
    parser.add_argument("--zoom", type=float, default=1.0, help="camera distance multiplier on the caster (0.3 puts the caster at about a third of the frame)")
    parser.add_argument("--approach", type=float, default=0.0, help="walk the caster to within this many metres of the target with the authority's move command (melee rows)")
    parser.add_argument("--after-kill", action="store_true", help="leave the party on auto until no enemy is alive, then cast (out-of-combat rows)")
    parser.add_argument("--pre-wait", type=float, default=0.0, help="seconds to let the party fight before the first spell (gauge that fills in combat, e.g. PLD oath)")
    parser.add_argument("--no-target-check", action="store_true", help="self-targeted rows: do not fail when the selected target has died")
    parser.add_argument("--passes", default="default,orbit", help="camera passes with frame capture")
    parser.add_argument("--perf-casts", type=int, default=2, help="extra uncaptured casts per spell for frame cost")
    parser.add_argument("--generic-all", action="store_true")
    parser.add_argument("--enter-level", type=int, default=None, help="character level at entry (default: --level). A level below --level is raised after entry, but the in-run loadout is fixed at entry, so leave it unset")
    parser.add_argument("--no-cancel", action="store_true", help="skip the interrupted-cast case")
    parser.add_argument("--timeout", type=int, default=240)
    options = parser.parse_args()
    # A leading "~" marks a prelude cast that only sets up a prerequisite for the next action.
    raw_spells = options.spells.split(",") if options.spells else []
    spell_targets = [pair.split("@")[1] if "@" in pair else None for pair in raw_spells]
    spells = [(pair.split("@")[0].split(":")[0], int(pair.split("@")[0].split(":")[1])) for pair in raw_spells] if options.spells else CORE
    preludes = {index for index, (ability, _) in enumerate(spells) if ability.startswith("~")}
    spells = [(ability.lstrip("~"), row) for ability, row in spells]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    evidence = PROJECT/"evidence/client/spell-chain"/options.label
    evidence.mkdir(parents=True, exist_ok=True)
    promotions = {row["id"]: row for row in json.loads((PROJECT/"data/jobs/job-promotions.json").read_text("utf-8"))["jobs"]}
    promotions.setdefault("BLM", {"id": "BLM", "baseJobId": "THM", "requiredUnlocks": ["jobquest.66609"]})   # not in job-promotions.json
    promotions.setdefault("PLD", {"id": "PLD", "baseJobId": "GLA", "requiredUnlocks": ["jobquest.65789"]})   # not in job-promotions.json
    base = options.base or (promotions[options.job]["baseJobId"] if options.job in promotions else options.job)
    import re

    def gate_quests():
        found = set()
        for path in (PROJECT/"data/jobs").glob("*.json"):
            found.update(int(n) for n in re.findall(r'"requiredQuestId"\s*:\s*(\d+)', path.read_text("utf-8")))
        found.discard(0)
        return found
    with tempfile.TemporaryDirectory(dir=PROJECT/"state/test-work", prefix="spell-chain-") as tmp:
        directory = Path(tmp)
        with service.serve(url, tmp):
            token = service.req(url, "/api/session", {})["token"]
            career = service.req(url, "/api/characters", {"requestId": uuid.uuid4().hex, "jobId": base, "name": "星詠"}, token)["career"]
        hero = career["characterId"]

        def promote(state, level):
            actor = state["careers"][hero]
            actor["progress"][base]["level"] = level
            actor["autoBattle"] = bool(options.after_kill)
            # Ability gate quests: the authority checks them at entry and on every loadout sync.
            for quest in sorted(gate_quests()):
                if f"jobquest.{quest}" not in actor["unlockFlags"]: actor["unlockFlags"].append(f"jobquest.{quest}")
            if options.job != base:
                import copy
                row = promotions[options.job]
                actor["selectedJobId"] = options.job
                for key in ("unlockedJobs", "qualifiedJobs"):
                    if options.job not in actor[key]: actor[key].append(options.job)
                actor["unlockFlags"].extend(flag for flag in row.get("requiredUnlocks", []) if flag not in actor["unlockFlags"])
                # Grants follow each job's own level.
                actor["progress"].setdefault(options.job, copy.deepcopy(actor["progress"][base]))
                actor["progress"][options.job]["level"] = level
        edit_fixture(directory, lambda state: promote(state, options.enter_level or options.level))
        with service.serve(url, tmp):
            entered = service.req(url, "/api/command", {"requestId": uuid.uuid4().hex, "characterId": hero,
                "kind": "enter", "args": {"buildId": options.build, "routeId": "windcut.quarry"}}, token)
            assert entered.get("accepted"), entered
            run = entered["state"]["character"]["run"]["id"]
        def after_entry(state):
            promote(state, options.level)
            state["runs"][run]["abilities"].update({ability: 1 for ability, _ in spells})
            # The authority adds three AI companions that would kill the target before the client is up: they stand still here.
            for career in ([] if options.after_kill else state["careers"].values()):
                if str(career.get("characterId", "")).startswith("companion-"):
                    career["autoBattle"] = False
                    for row in career["progress"].values(): row["level"] = 1
            for other in ([] if options.after_kill else state["runs"].values()):
                if str(other.get("characterId", "")).startswith("companion-"): other["abilities"] = {}
        edit_fixture(directory, after_entry)
        fixture = directory/"spell-chain.json"
        fixture.write_text(json.dumps({"url": url, "id": hero, "token": token, "target": options.target,
            "spells": [{"ability": ability, "action": row, "prelude": index in preludes, **({"target": spell_targets[index]} if spell_targets and spell_targets[index] else {})} for index, (ability, row) in enumerate(spells)], "zoom": options.zoom, "preWait": options.pre_wait, "noTargetCheck": options.no_target_check, "approach": options.approach, "afterKill": options.after_kill,
            "passes": [p for p in options.passes.split(",") if p], "perfCasts": options.perf_casts, "cancel": not options.no_cancel, "serverBuild": server_build(),
            "evidence": str(evidence).replace("\\", "/"), "label": options.label}), "utf-8")
        with service.serve(url, tmp):
            display = ["--position", "-1750,-960", "--resolution", "1440x900"] if options.render else ["--headless"]
            extra = (["--generic-actions"] if options.generic_all else [])
            command = [next((service.ENGINE/"godot").glob("*console.exe")), *display, *(["--log-file", os.environ["SPELL_GODOT_LOG"]] if os.environ.get("SPELL_GODOT_LOG") else []), "--audio-driver", "Dummy",
                "--path", PROJECT/"src/Reimagined.Client", "--script", Path(__file__).with_name("SpellChainCheck.gd"),
                "--", fixture, *extra]
            log = subprocess.run(command, env={**os.environ, "APPDATA": str(service.WORK/"client-user")},
                capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=options.timeout)
            text = (log.stdout+log.stderr).decode("utf-8", errors="replace")
            (evidence/"client.log").write_text(text, "utf-8")
            if options.render: sheets(evidence)
            print(text[-1800:])
            if log.returncode or "SCRIPT ERROR" in text:
                raise SystemExit(log.returncode or 1)


if __name__ == "__main__":
    main()
