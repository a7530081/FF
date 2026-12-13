"""Build an additions-only dependencies/test patch. No application to the checkout."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LANES = ROOT / "work/e27/lanes"
CHECK = "tests/Reimagined.E28KitHooks.Checks"
KIT_FILES = {
    "BLM": ["Runs/E28BlmKit.cs", "Combat/BlackMageGauges.cs"],
    "MNK": ["Runs/E28KitMnk.cs", "Combat/E28MonkGauges.cs"],
    "WAR": ["Runs/E28KitWar.cs", "Combat/WarriorGauges.cs"],
    "WHM": ["Runs/E28WhmKit.cs"],
}


def files(job):
    folder = LANES / f"kit-{job}"
    patches = list((folder / "FINAL").glob("*.patch")) or list(folder.glob("*.patch"))
    if len(patches) != 1:
        raise ValueError(job)
    diff = patches[0].read_text("utf8")
    for m in re.finditer(r"^\+\+\+ b/(.+?)\n@@ -0,0 \+1,(\d+) @@\n(.*?)(?=^diff --git |\Z)", diff, re.M | re.S):
        lines = m[3].splitlines()[:int(m[2])]
        if len(lines) != int(m[2]) or not all(line.startswith("+") for line in lines):
            raise ValueError(m[1])
        yield m[1], "".join(s[1:] + "\n" for s in lines)


def generate():
    additions = {}
    for job, suffixes in KIT_FILES.items():
        wanted = {"src/Reimagined." + name for name in suffixes}
        raw = {p: s for p, s in files(job) if p.startswith("src/")}
        if set(raw) != wanted:
            raise ValueError(f"{job}: review changed source list")
        additions.update(raw)
    whm = "src/Reimagined.Runs/E28WhmKit.cs"
    anchor = "        var errors = new List<string>();"
    text = additions[whm]
    if text.count(anchor) != 1 or "catalog.SetLevelValues(" not in text:
        raise ValueError("WHM: review changed Apply")
    additions[whm] = text.split(anchor)[0] + (HERE / "whm-stage.cs.inc").read_text("utf8")
    for name in ("Program.cs", "Reimagined.E28KitHooks.Checks.csproj"):
        additions[CHECK + "/" + name] = (HERE / (name + ".inc")).read_text("utf8")
    output = []
    for name, body in sorted(additions.items()):
        if not body.endswith("\n") or re.search(r"(?i)\b[a-z]:[\\/]", body):
            raise ValueError(name)
        lines = body.splitlines()
        output.extend((f"diff --git a/{name} b/{name}", "new file mode 100644", "--- /dev/null",
                       "+++ b/" + name, f"@@ -0,0 +1,{len(lines)} @@"))
        output.extend("+" + line for line in lines)
    (HERE / "kit-dependencies.patch").write_bytes(("\n".join(output) + "\n").encode("utf8"))
    return additions


if __name__ == "__main__":
    print("New files:", len(generate()), "Review only; apply before the hook patch.")
