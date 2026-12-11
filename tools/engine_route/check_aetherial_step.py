"""Test Action 155 from the actual combat HUD on a disposable level-50 Black Mage."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import uuid

import check_field_play as service


def edit_fixture(directory, change):
    save = directory / "careers.json"
    envelope = json.loads(save.read_text(encoding="utf-8"))
    state = json.loads(envelope["payload"])
    change(state)
    payload = json.dumps(state, ensure_ascii=False, separators=(",", ":"))
    envelope.update(payload=payload, sha256=hashlib.sha256(payload.encode()).hexdigest().upper())
    save.write_text(json.dumps(envelope), encoding="utf-8")


def fire_stills():
    from PIL import Image, ImageDraw, ImageFont
    folder=service.PROJECT/"evidence/client/fire"
    frames=json.loads((folder/"play.json").read_text("utf-8"))["frames"]
    canvas=Image.new("RGB",(1320,295),"#242833")
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("C:/Windows/Fonts/msjh.ttc",18)
    for i,(phase,label) in enumerate((("charge","詠唱"),("release","飛行"),("impact","命中"))):
        with Image.open(folder/(phase+".png")) as image:
            caster,target=frames[phase]["caster"],frames[phase]["target"]
            left=max(0,min(caster[0],target[0])-75)
            right=min(image.width,max(caster[0],target[0])+90)
            top=max(0,min(caster[1],target[1])-110)
            bottom=min(image.height,max(caster[1],target[1])+35)
            crop=image.crop((int(left),int(top),int(right),int(bottom)))
            crop.thumbnail((436,252),Image.Resampling.LANCZOS)
            canvas.paste(crop,(i*440+(440-crop.width)//2,40+(252-crop.height)//2))
            draw.text((i*440+17,8),label,font=font,fill="white")
    canvas.save(folder/"sequence.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    ley = parser.add_mutually_exclusive_group()
    ley.add_argument("--ley-release", action="store_true", help="Exercise an already drafted level-62 Ley Lines.")
    ley.add_argument("--ley-field", action="store_true", help="Verify the persistent field and Retrace at level 96.")
    ley.add_argument("--fire", action="store_true", help="Verify a level-8 Thaumaturge's original Fire presentation.")
    parser.add_argument("--server", type=Path)
    args = parser.parse_args()
    if args.server:
        service.DLL = args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    work = service.PROJECT / "state/test-work"
    with tempfile.TemporaryDirectory(dir=work, prefix="aetherial-step-") as tmp:
        directory = Path(tmp)
        with service.serve(url, tmp):
            token = service.req(url, "/api/session", {})["token"]
            career = service.req(url, "/api/characters", {
                "requestId": uuid.uuid4().hex, "jobId": "THM", "name": "星夜",
            }, token)["career"]
        # Seed only the permanent progression preconditions in this isolated save.
        def promote(state):
            actor = state["careers"][career["characterId"]]
            if args.fire:
                actor["progress"]["THM"]["level"]=8
                actor["autoBattle"]=False
                return
            actor["selectedJobId"] = "BLM"
            actor["unlockedJobs"].append("BLM")
            actor["qualifiedJobs"].append("BLM")
            actor["unlockFlags"].append("jobquest.66609")
            actor["progress"]["THM"]["level"] = 96 if args.ley_field else 62 if args.ley_release else 50
            actor["autoBattle"] = False
        edit_fixture(directory, promote)
        script = Path(__file__).with_suffix(".gd")
        if args.ley_release or args.ley_field or args.fire:
            entry_args = {"buildId": "blm.astral_artillery"}
            if args.ley_field:
                entry_args["routeId"] = "windcut.quarry"
            if args.fire: entry_args={"buildId":"thm.foundation","routeId":"windcut.quarry"}
            with service.serve(url, tmp):
                entered = service.req(url, "/api/command", {"requestId": uuid.uuid4().hex, "characterId": career["characterId"],
                    "kind": "enter", "args": entry_args}, token)
                run = entered["state"]["character"]["run"]
            acquired = {"blm.ley_lines": 1}
            if args.fire: acquired={"thm.fire":1}
            if args.ley_field:
                acquired.update({"blm.retrace": 1,"blm.between_lines": 1})
            edit_fixture(directory, lambda state: state["runs"][run["id"]]["abilities"].update(acquired))
            script = script.with_name("check_ley_field.gd" if args.ley_field else "check_ley_release.gd")
            if args.fire: script=script.with_name("check_fire_visuals.gd")
        fixture = directory / "command.json"
        fixture.write_text(json.dumps({"url": url, "id": career["characterId"], "token": token}), encoding="utf-8")
        with service.serve(url, tmp):
            display = ["--position", "-1750,-960", "--resolution", "1440x900"] if args.render else ["--headless"]
            command = [next((service.ENGINE / "godot").glob("*console.exe")), *display, "--audio-driver", "Dummy",
                       "--path", service.PROJECT / "src/Reimagined.Client", "--script",
                       script.resolve(), "--", fixture]
            log = subprocess.run(command, env={**os.environ, "APPDATA": str(service.WORK / "client-user")},
                                 capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=110)
            text = (log.stdout + log.stderr).decode("utf-8", errors="replace")
            if log.returncode or "SCRIPT ERROR" in text:
                raise RuntimeError(text[-2200:])
            if args.fire and args.render: fire_stills()


if __name__ == "__main__":
    main()

