"""Prepare a private scratch copy from a narrow set of local sources. No network or build."""
from pathlib import Path
import sys
import tempfile
import shutil
import re

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dependencies import ROOT, KIT_FILES, files, generate
import compose


def stage():
    result = generate()
    scratch = Path(tempfile.mkdtemp(prefix="e28-kit-four-", dir=ROOT / "work/e27/suite/tmp"))
    current = {p: (ROOT / p).read_text("utf8") for p in compose.SOURCES}
    already = {job: sum(s.count(f"kit-{job} hook") for s in current.values()) for job in KIT_FILES}
    if not any(already.values()):
        modified = compose.compose(current, list(KIT_FILES))
    elif all(count == compose.APPROVED[job] for job, count in already.items()):
        modified = current
        for name in result:
            if not (ROOT / name).is_file():
                raise ValueError("incomplete installation: " + name)
            result[name] = (ROOT / name).read_text("utf8")
    else:
        raise ValueError("partial kit hook set: " + str(already))
    for part in ("Runs", "Combat", "Geometry"):
        src = ROOT / "src" / ("Reimagined." + part)
        target = scratch / src.relative_to(ROOT)
        target.mkdir(parents=True)
        for path in [*src.glob("*.cs"), src / (src.name + ".csproj")]:
            name = path.relative_to(ROOT).as_posix()
            if name in result:
                continue
            if name in modified:
                (target / path.name).write_bytes(modified[name].encode("utf8"))
            else:
                shutil.copyfile(path, target / path.name)
    for name, text in result.items():
        target = scratch / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(text.encode("utf8"))
    jobs = ROOT / "data/jobs"
    out = scratch / "data/jobs"
    for pat in ("*.json", "curated/*.json", "generated/*/actions.json", "strategies/*.json", "spec-rotations/*.json"):
        for p in jobs.glob(pat):
            dest = out / p.relative_to(jobs)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
    for job in KIT_FILES:
        for name, text in files(job):
            if re.fullmatch(rf"data/jobs/e28-kits/{job}/(?:[a-z-]+/)?[A-Za-z0-9_.-]+\.json", name):
                dest = scratch / name
                dest.parent.mkdir(exist_ok=True, parents=True)
                if (ROOT / name).is_file():
                    shutil.copyfile(ROOT / name, dest)
                else:
                    dest.write_bytes(text.encode("utf8"))
    (scratch / "NuGet.Config").write_text("<configuration><packageSources><clear /></packageSources></configuration>", "utf8")
    print(scratch.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    stage()
