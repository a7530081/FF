"""Offline pack checks. Writes catalogs and performs git apply in a new private tree only."""
import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PACKS = Path("work/codex/systems")
TMP = ROOT / "work/e27/suite/tmp"
RULES = {"housing": ("housing", "export"), "gold-saucer": ("saucer", "build"), "repair": ("repair", "export")}
HOSTS = {
    "housing": ("HousingHost", "OF_HOUSING", ["house-interior-open", "house-exit-open"]),
    "gold-saucer": ("GoldSaucerHost", "OF_SAUCER", ["triad-window-open", "mgp-sync", "TryApply("]),
    "repair": ("RepairMateriaHost", "OF_REPAIR", ["ConditionFull = 30000", "self-repair-open", "materia-open", "fee-open", "commit-open"]),
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def norm(p):
    return p.read_bytes().replace(b"\r\n", b"\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(name, source):
    spec = importlib.util.spec_from_file_location(name, source)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


def audit_hosts():
    root = ROOT / "src/Reimagined.OriginalFront"
    program = (root / "Program.cs").read_text("utf8")
    result = {}
    for package, (host, flag, tokens) in HOSTS.items():
        path = root / "E27" / (host + ".cs")
        text = path.read_text("utf8")
        require(host in program and '"' + flag + '"' in text and all(t in text for t in tokens), host)
        calls = {"housing": "housingHost.Handle(", "gold-saucer": "saucer.Handle(", "repair": "e27Repair.Handle("}
        require(calls[package] in program, f"{package}: check dispatch")
        code = [(n, line.split("//", 1)[0]) for n, line in enumerate(text.splitlines(), 1)]
        anchors = {t: next(n for n, line in code if t in line) for t in tokens}
        result[package] = {"host": path.relative_to(ROOT).as_posix(), "flag": flag, "anchors": anchors}
    return result


def produce_catalog(package, method, folder):
    original = ROOT / PACKS / package
    extractor = load("extract_" + package.replace("-", "_"), original / "extract.py")
    extractor.HERE = folder
    output = io.StringIO()
    with redirect_stdout(output):
        getattr(extractor, method)()
    sample = json.loads(output.getvalue())
    require(sample == json.loads((original / "sample.json").read_bytes()), package + " sample changed")
    catalog = json.loads((folder / "out/catalog.json").read_bytes())
    if package == "housing":
        require([len(catalog[k]) for k in ("HousingFurniture", "HousingYardObject", "landRows")] == [1609, 351, 5], "housing counts")
    elif package == "gold-saucer":
        require(len(catalog["cards"]) == 449, "card count")
    else:
        require(len(catalog["gear"]) == 27524 and len(catalog["stones"]) == 234 and
                len(catalog["priceRaw"]) == 101, "repair counts")
    return digest(json.dumps(catalog, ensure_ascii=False, sort_keys=True).encode())


def verify(exd, emit, installed=False):
    require(__debug__, "run without -O")
    require(exd.is_dir() and (exd / "Item.exh").is_file(), "set E27_TC_EXD to named_tables/exd")
    lock = json.loads((HERE / "inputs.json").read_bytes())
    for name, sha in lock.items():
        require(digest(norm(ROOT / name)) == sha, "review changed input: " + name)
    store = load("exdio", ROOT / "tools/store/exdio.py")
    # exdio binds its own EXD path as a default argument. Override both factories in this process.
    old_exh, old_page = store.Exh, store.load_page
    store.EXD = exd
    store.Exh = lambda sheet, root=exd: old_exh(sheet, root)
    store.load_page = lambda sheet, start, lang=8, root=exd: old_page(sheet, start, lang, root)
    TMP.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="pack-python-", dir=TMP))
    print(base.relative_to(ROOT).as_posix())
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(TEMP=str(base), TMP=str(base), TMPDIR=str(base), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=str(base), GIT_TERMINAL_PROMPT="0")

    def run(cwd, *cmd, reject=False):
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, encoding="utf8", errors="replace")
        if reject:
            require(p.returncode != 0 and "already exists" in p.stderr, "duplicate check: " + p.stderr)
        else:
            require(p.returncode == 0, p.stdout + p.stderr)
        return p.stdout.strip()

    trees = [base / name for name in ("single", "combined")]
    git = ("git", "-c", "core.autocrlf=false")
    for tree in trees:
        tree.mkdir()
        run(tree, *git, "init", "-q")
        require(Path(run(tree, *git, "rev-parse", "--show-toplevel")).resolve() == tree.resolve(), "wrong repo")
    result = {"hosts": audit_hosts(), "modules": {}}
    sections = []
    for package, (stem, method) in RULES.items():
        module = stem + ".py"
        original = ROOT / PACKS / package
        folder = PACKS / package / "rules"
        dest = (folder / module).as_posix()
        source = original / "rules.patch"
        args = (*git, "apply", "--directory=" + folder.as_posix())
        run(trees[0], *args, "--check", source)
        run(trees[0], *args, source)
        run(trees[0], *args, "--check", source, reject=True)
        section = norm(source).decode("utf8")
        require(section.startswith(f"diff --git a/{module} b/{module}\nnew file mode 100644\n--- /dev/null\n+++ b/{module}\n")
                and section.count("diff --git ") == 1, source.name)
        sections.append(section.replace("a/" + module, "a/" + dest, 1).replace("b/" + module, "b/" + dest, 2))
        require(not (trees[0] / module).exists(), "root pollution")
        catalog_hash = produce_catalog(package, method, trees[0] / folder.parent)
        private = trees[0] / folder
        shutil.copyfile(original / "check.py", private / "check.py")
        # Isolated mode ignores user site and PYTHONPATH. The only added import path is this module.
        runner = "import sys,runpy;sys.path.insert(0,'.');runpy.run_path('check.py',run_name='__main__')"
        passed = run(private, sys.executable, "-I", "-B", "-X", "utf8", "-c", runner)
        require(passed.count("PASS") == (2 if package == "gold-saucer" else 1), passed)
        print(package, passed)
        result["modules"][package] = {"path": dest, "catalogSha256": catalog_hash,
                                      "moduleSha256": digest(norm(trees[0] / dest)), "checks": passed.splitlines()}
    bundle = base / "modules.patch"
    bundle.write_bytes("".join(sections).encode())
    run(trees[1], *git, "apply", "--check", bundle)
    run(trees[1], *git, "apply", bundle)
    run(trees[1], *git, "apply", "--check", bundle, reject=True)
    require({p.relative_to(trees[1]).as_posix() for p in trees[1].rglob("*.py")} ==
            {m["path"] for m in result["modules"].values()}, "unexpected module paths")
    for m in result["modules"].values():
        require(digest(norm(trees[1] / m["path"])) == m["moduleSha256"], "module changed")
        if installed:
            require(digest(norm(ROOT / m["path"])) == m["moduleSha256"], "installed drift: " + m["path"])
    summary = base / "results.json"
    summary.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf8"))
    for p in [bundle, summary]:
        if emit:
            shutil.copyfile(p, HERE / p.name)
        else:
            require(norm(p) == norm(HERE / p.name), "review drift: " + p.name)
    print("PASS 3 independent patches, 3 catalog samples, 1 combined patch, 4 duplicate rejections, unchanged module bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit", action="store_true", help="refresh the isolated proposal only")
    parser.add_argument("--installed", action="store_true", help="also verify the three installed module hashes")
    args = parser.parse_args()
    require("E27_TC_EXD" in os.environ, "E27_TC_EXD is required")
    verify(Path(os.environ["E27_TC_EXD"]).resolve(), args.emit, args.installed)
