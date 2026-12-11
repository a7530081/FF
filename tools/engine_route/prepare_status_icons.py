"""Decode the TC status icons used on the player's combat HUD."""
import json
from pathlib import Path
import subprocess
import sys

from prepare_job_trials import BRIDGE, DOTNET, PROJECT

sys.path.insert(0, str(PROJECT / "tools/job_audit"))
from local_excel import read_sheet


def main():
    game = Path("D:/Download/FINAL FANTASY XIV TC")
    table = read_sheet(game / "素材提取/named_tables/exd", "Status", row_ids={13, 866, 2217})
    dest = PROJECT / "state/conversion-cache/ui/status"
    dest.mkdir(parents=True, exist_ok=True)
    entries = {}
    requests = []
    for row_id, row in table.rows.items():
        icon = row["Column2"]
        native = f"ui/icon/{icon // 1000 * 1000:06d}/{icon:06d}.tex"
        filename = f"{icon:06d}.png"
        requests.append({"nativePath": native, "filename": filename})
        entries[str(row_id)] = {"name": row["Column0"], "description": row["Column1"], "iconId": icon, "filename": filename}
    batch = dest / "requests.json"
    batch.write_text(json.dumps(requests), encoding="utf-8")
    subprocess.run([DOTNET, BRIDGE, game / "game/sqpack", batch, dest, "--texture-batch"], check=True)
    exports = json.loads((dest / "texture-export.json").read_text(encoding="utf-8-sig"))
    for asset in exports:
        if "error" in asset:
            raise ValueError(asset)
        for entry in entries.values():
            if entry["filename"] == Path(asset["path"]).name:
                entry.update(nativePath=asset["nativePath"], sourceSha256=asset["sourceSha256"], pngSha256=asset["outputSha256"])
    if any("nativePath" not in entry for entry in entries.values()):
        raise ValueError("A status icon was not decoded.")
    proof = {
        "source": {Path(entry["path"]).name: entry["sha256"] for entry in table.sources},
        "statuses": entries,
    }
    manifest = json.dumps(proof, ensure_ascii=False, indent=2) + "\n"
    (dest / "statuses.json").write_text(manifest, encoding="utf-8")
    (PROJECT / "evidence/client/status-icons.json").write_text(manifest, encoding="utf-8")


if __name__ == "__main__":
    main()

