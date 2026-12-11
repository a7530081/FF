"""Decode each distinct native portrait once, indexed by clan, sex, and customization ID."""
import json
import subprocess
from prepare_mounts import BRIDGE, DOTNET, PROJECT, SQPACK, write_json


def main():
    source = PROJECT / "evidence/client/creation/tc-creation-identities.json"
    menus = json.loads(source.read_text("utf-8"))["menus"]
    dest = PROJECT / "state/conversion-cache/creation/portraits"
    dest.mkdir(parents=True, exist_ok=True)
    icons, index = set(), {}
    for menu in menus:
        options = {}
        for field, group in (("faceId", "faces"), ("hairId", "hairs")):
            options[field] = {str(entry["id"]): entry["iconId"] for entry in menu[group]}
            icons.update(options[field].values())
        index[f"{menu['tribeId']}-{menu['gender']}"] = options
    requests = [{"nativePath": f"ui/icon/{icon // 1000 * 1000:06}/{icon:06}_hr1.tex",
                 "filename": f"{icon}.png"} for icon in sorted(icons)]
    write_json(dest / "requests.json", requests)
    subprocess.run([DOTNET, BRIDGE, SQPACK, dest / "requests.json", dest, "--texture-batch"], check=True)
    exports = json.loads((dest / "texture-export.json").read_text("utf-8"))
    if len(exports) != len(icons) or len(index) != len(menus):
        raise ValueError("Missing or duplicated identity portraits")
    write_json(dest / "index.json", index)
    write_json(PROJECT / "evidence/client/creation/appearance-portraits.json", {
        "source": source.relative_to(PROJECT).as_posix(), "options": index,
        "textures": [{k: v for k, v in record.items() if k != "path"} for record in exports]})


if __name__ == "__main__":
    main()
