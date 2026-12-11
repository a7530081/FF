"""Recover the summon and dismount sounds assigned to the playable TC mounts."""
import json
from pathlib import Path
import sys

from decode_enemy_audio import PROJECT
from render_mount_sound import render

sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet


def main():
    install = Path("D:/Download/FINAL FANTASY XIV TC")
    cache = PROJECT / "state/conversion-cache"
    dest = cache / "audio/mount-effects"
    dest.mkdir(parents=True, exist_ok=True)
    rides = json.loads((PROJECT / "config/travel/mounts.json").read_text("utf-8"))["mounts"]
    rows = read_sheet(install / "素材提取/named_tables/exd", "Mount", PROJECT / "tools/engine_route/travel_schemas")
    bindings, sources = {}, {}
    evidence = PROJECT / "evidence/client/field"
    evidence.mkdir(parents=True, exist_ok=True)
    for ride in rides:
        for event, column in [("call", "WhistlePath"), ("bye", "DismountSCDPath")]:
            number = ride["id"]
            native = "sound/battle/etc/" + rows.rows[number][column] + ".scd"
            key = f"{number}-{event}"
            output = dest / (key + ".wav")
            proof = render(install, output, native)
            proof.update(mountId=number, sourceField=column)
            bindings[key] = {"id": number, "event": event, "sourceField": column, "nativePath": native,
                             "sourceSha256": proof["sourceSha256"], "file": output.name, "sha256": proof["render"]["sha256"]}
            sources[key] = {**bindings[key], **proof}
            if key == "318-call":
                (evidence / "sidecar-call.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2)+"\n", "utf-8")
    text=json.dumps(bindings,ensure_ascii=False,indent=2)+"\n"
    (dest/"bindings.json").write_text(text,"utf-8")
    (evidence / "mount-sound-sources.json").write_text(json.dumps(sources,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(f"Rebuilt {len(bindings)} original mount sounds")


if __name__ == "__main__":
    main()
