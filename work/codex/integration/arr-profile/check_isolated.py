"""Compare the installed isolated profile resolver to the project. No services or player data."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
FRONT = Path("work/original-client-run")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def location(name):
    need(re.fullmatch(r"live-[0-9a-f]{8}", name), "expected local session name")
    folder = ROOT / "work/codex/cache" / name
    need(folder.resolve(strict=True) == folder, "redirected session")
    need((folder / "data").resolve(strict=True) == ROOT / "data", "wrong project data tree")
    return folder


def digest(root, rel):
    path = root / rel
    need(path.resolve(strict=True) == path, "unexpected profile redirect")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_helpers(session):
    pins = json.loads((session / "pin.json").read_bytes())
    for filename in ("content_profiles.py", "content_profile.ps1", "arr_profile.py", "local_services.py"):
        rel = FRONT / filename
        need(digest(ROOT, rel) == pins["local"][rel.as_posix()] == digest(session, rel), "profile drift " + filename)
    return pins


def catalog(folder):
    sys.path.insert(0, str(folder / FRONT))
    import content_profiles as menu
    need(menu._ROOT == folder and menu._DATA == ROOT / "data/original-client", "wrong resolver root")
    defaults = {**menu.arr_profile._COMMON, "OF_STARTER_APPEARANCE": "1",
                "OF_LOGIN_ATTUNE": "acs", "OF_ATTUNE_CAST": "acs"}
    need(menu.resolve(defaults) == {}, "default session changed")
    cases = {name: {menu.SELECTOR: name} for name in menu.PROFILES}
    cases.update({name: {menu.CONTENT: name} for name in menu.CHAPTER_PROFILES})
    need(len(cases) == len(menu.PROFILES) + len(menu.CHAPTER_PROFILES), "duplicate profile name")
    observed = {}
    for name, request in cases.items():
        result = menu.resolve({**defaults, **request})
        need(result.get("OF_QUEST_LOCK_INTERIM") == "0", name + " temporary skills")
        if name.endswith("-sastasha-check"):
            old = menu.resolve({**defaults, menu.SELECTOR: name.removesuffix("-check")})
            need(result == {**old, "OF_DUTY_SASTASHA_GATE": "1", "OF_DUTY_EOBJ_HANDLER": "coral",
                            "OF_DUTY_WIRE": "spawnid,acs-late,finder"}, name + " changed route")
        else:
            need(not ({"OF_DUTY_SASTASHA_GATE", "OF_DUTY_EOBJ_HANDLER"} & result.keys()), name + " leaked probe")
        observed[name] = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    return observed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("session")
    parser.add_argument("--worker", choices=("project", "isolated"))
    args = parser.parse_args()
    session = location(args.session)
    pin = verify_helpers(session)
    if args.worker:
        print(json.dumps(catalog(ROOT if args.worker == "project" else session)))
        return
    results = []
    for side in ("project", "isolated"):
        cmd = [sys.executable, "-I", "-S", "-B", "-X", "utf8", str(Path(__file__).resolve()),
               args.session, "--worker", side]
        results.append(json.loads(subprocess.check_output(cmd, cwd=ROOT, timeout=240)))
    a, b = results
    need(a == b, "profile differences: " + ", ".join(k for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)))
    need(pin == verify_helpers(session), "session changed during verification")
    print(f"PASS {len(a)} isolated profiles match project, default unchanged, no service started")


if __name__ == "__main__":
    main()
