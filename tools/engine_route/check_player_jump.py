"""Drive ordinary Space input on a Godot client backed by a disposable local authority."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4

import check_field_play as local


def compare_frames(evidence):
    from PIL import Image, ImageDraw, ImageFont
    sheet = Image.new("RGB",(1000,918),"#152029")
    pen = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/msjh.ttc",17)
    centers = json.loads((evidence/"jump-check.json").read_text("utf-8"))["captureCenters"]
    for row,(page,title) in enumerate((("town","烏爾達哈"),("field","西薩納蘭"),("dungeon","風切採石場"))):
        anchor = centers[page+"-ground"]
        for col,(phase,label) in enumerate((("ground","起跳前"),("air","空中"))):
            with Image.open(evidence/f"{page}-{phase}.png") as shot:
                # Keep both views in the same fixed crop so the terrain records the displacement.
                width,height = 662,370
                x0 = round(max(0,min(shot.width-width,anchor[0]-width*.5)))
                y0 = round(max(0,min(shot.height-height,anchor[1]-height*.57)))
                crop = shot.crop((x0,y0,x0+width,y0+height)).resize((496,278),Image.Resampling.LANCZOS)
                x,y = col*500,row*306
                sheet.paste(crop,(x,y+25))
                pen.text((x+6,y+2),title+"　"+label,font=font,fill="#f4f2e0")
    sheet.save(evidence/"jump-comparison.jpg",quality=91)


def run(server, render, two_riders=False):
    if server:
        local.DLL = server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    with TemporaryDirectory(dir=local.PROJECT/"state/test-work", prefix="player-jump-") as temporary:
        directory = Path(temporary)
        with local.serve(url, directory):
            accounts = []
            for name in ("星野","落羽"):
                session = local.req(url, "/api/session", {})
                profile = local.req(url, "/api/characters", {"jobId":"THM", "name":name, "requestId":uuid4().hex}, session["token"])
                accounts.append({"character":profile["career"]["characterId"],"token":session["token"]})
        # Only unlock the tested mount, flight and the existing level-eight duty in this disposable career.
        career_file = directory/"careers.json"
        envelope = json.loads(career_file.read_text("utf-8-sig"))
        assert hashlib.sha256(envelope["payload"].encode()).hexdigest().upper() == envelope["sha256"]
        payload = json.loads(envelope["payload"])
        for slot,account in enumerate(accounts):
            career = payload["careers"][account["character"]]
            career["mainScenario"]["completedQuestIds"] = [66049] + ([70058] if slot==0 else [])
            career["progress"]["THM"]["level"] = 8
        envelope["payload"] = json.dumps(payload, ensure_ascii=False, separators=(",",":"))
        envelope["sha256"] = hashlib.sha256(envelope["payload"].encode()).hexdigest().upper()
        career_file.write_text(json.dumps(envelope), "utf-8")
        fixture = directory/"client.json"
        fixture.write_text(json.dumps({"url":url,**accounts[0],"locked":accounts[1]}),"utf-8")
        evidence = local.PROJECT/"evidence/client/movement"
        evidence.mkdir(parents=True,exist_ok=True)
        display = ["--position","-1780,-960","--max-fps","60"] if render else ["--headless"]
        godot = next((local.ENGINE/"godot").glob("*console.exe"))
        script = Path(__file__).with_name("check_seated_jump.gd") if two_riders else Path(__file__).with_suffix(".gd")
        log = local.PROJECT/"state/test-work"/("seated-jump.log" if two_riders else "player-jump.log")
        # The dedicated engine profile shares its shader cache between GPU runs. Only the
        # two short-lived career IDs can create movement settings in this profile.
        user_data = local.WORK/"jump-test-user"
        user_data.mkdir(exist_ok=True)
        try:
            with local.serve(url, directory):
                result = subprocess.run([godot,*display,"--audio-driver","Dummy","--path",local.PROJECT/"src/Reimagined.Client",
                    "--log-file",log,"--script",script.resolve(),"--",fixture],
                    env={**os.environ,"APPDATA":str(user_data)},creationflags=subprocess.CREATE_NO_WINDOW,
                    capture_output=True,timeout=240)
        finally:
            for account in accounts:
                hashed = hashlib.sha256(account["character"].encode()).hexdigest()
                (user_data/"Godot/app_userdata/FFXIV Reimagined"/f"movement-{hashed}.cfg").unlink(missing_ok=True)
        output = (result.stdout+result.stderr).decode("utf-8",errors="replace")
        if result.returncode or "SCRIPT ERROR" in output:
            raise RuntimeError(output[-2400:])
        if render and not two_riders:
            compare_frames(evidence)
        print(output.strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--two-riders",action="store_true",help="Verify one normal jump with an independent GL-IS passenger.")
    args = parser.parse_args()
    run(args.server,args.render,args.two_riders)
