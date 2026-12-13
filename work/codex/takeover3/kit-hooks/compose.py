"""Compose a review-only, default-off source diff. Never applies or runs lane patches."""
import argparse
from difflib import unified_diff
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LANES = ROOT / "work/e27/lanes"
JOBS = ROOT / "data/jobs"
APPROVED = {"BLM": 2, "WHM": 2, "MNK": 6, "WAR": 6, "SCH": 4}
RUN = "src/Reimagined.Runs/JobData.cs"
COMBAT = "src/Reimagined.Combat/"
KIT = COMBAT + "Kit.cs"
CAST = COMBAT + "Casting.cs"
FRONT = "src/Reimagined.OriginalFront/Program.cs"
SERVER = "src/Reimagined.Server/Program.cs"
SOURCES = (RUN, KIT, CAST, COMBAT + "ActorStatusEffects.cs", COMBAT + "SpecRotation.cs",
           COMBAT + "JobResources.cs", FRONT, SERVER)
FLAGS = {"WAR": "OF_E28_KIT_WAR", "SCH": "OF_E28_KIT_SCH", "MNK": "OF_E28_KITS",
         "WHM": "OF_E28_WHM_KIT", "BLM": "OF_E28_BLM_KIT"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def survey():
    manifest = json.loads((JOBS / "catalog-manifest.json").read_bytes())
    base = {a["id"] for path in manifest["files"]
            for a in json.loads((JOBS / path).read_bytes()).get("abilities", [])}
    summary = {}
    for folder in sorted(LANES.glob("kit-*")):
        job = folder.name[4:]
        hooks = (folder / "HOOKS.md").read_text("utf8")
        patches = list((folder / "FINAL").glob("*.patch")) or list(folder.glob("*.patch"))
        check(len(patches) == 1, folder.name)
        diff = patches[0].read_text("utf8")
        files = re.findall(r"^\+\+\+ b/(.+)$", diff, re.M)
        collisions, catalogs = [], {}
        for match in re.finditer(r"^\+\+\+ b/(data/jobs/.*?\.json)\n@@ -0,0 \+1,(\d+) @@\n(.*?)(?=^diff --git |\Z)",
                                 diff, re.M | re.S):
            lines = match[3].splitlines()[:int(match[2])]
            check(len(lines) == int(match[2]) and all(line.startswith("+") for line in lines), match[1])
            data = json.loads("\n".join(x[1:] for x in lines))
            if isinstance(data, dict) and isinstance(data.get("abilities"), list):
                ids = {a["id"] for a in data["abilities"] if isinstance(a, dict) and "id" in a}
                if ids:
                    catalogs[match[1]] = len(ids)
                    collisions.extend(ids & base)
        summary[job] = dict(patch=patches[0].relative_to(ROOT).as_posix(),
                            sources=sorted(f for f in files if f.startswith("src/")),
                            catalogs=catalogs, overlaps=sorted(set(collisions)),
                            flags=sorted(set(re.findall(r"\b(?:RULES|OF)_[A-Z0-9_]+", hooks))))
        if job in APPROVED:
            check(FLAGS[job] in hooks, job + " switch changed")
    check(len(summary) == 21, "expected 21 kit lanes")
    return summary


def ensure_opt_in(selected, installed):
    # WAR/SCH share the same extra-data key. Both the loader guard and actor filter matter.
    loaders = {
        "WAR": ("E28KitWar.cs", ['GetEnvironmentVariable(Switch) == "1"', "if (!Enabled) return current;", "if (!Enabled) return;"]),
        "SCH": ("ScholarKitOverlay.cs", ['GetEnvironmentVariable(Switch) == "1"', "Enabled && Apply(catalog, jobsDirectory)"]),
        "MNK": ("E28KitMnk.cs", ['GetEnvironmentVariable(Switch) ?? ""', "IEnumerable<string> jobIds"]),
    }
    for job in sorted(set(selected) & loaders.keys()):
        filename, tokens = loaders[job]
        source = ROOT / "src/Reimagined.Runs" / filename
        if source.is_file():
            body = source.read_text("utf8")
        else:
            check(not installed, "missing " + filename)
            folder = LANES / ("kit-" + job)
            patch = (list((folder / "FINAL").glob("*.patch")) or list(folder.glob("*.patch")))[0]
            body = patch.read_text("utf8").split("+++ b/src/Reimagined.Runs/" + filename + "\n", 1)[1].split("\ndiff --git ", 1)[0]
        check(all(token in body for token in [FLAGS[job], *tokens]), "switch changed in " + filename)
        kit = json.loads((JOBS / "curated" / (job.lower() + ".kit.json")).read_bytes())
        check(("e28Monk" if job == "MNK" else "e28Rules") not in kit, "new default rules in " + job)
    if installed:
        for job in selected:
            check((JOBS / "e28-kits" / job).is_dir(), "missing kit data: " + job)


def compose(original, selected):
    check(selected and set(selected) <= APPROVED.keys(), "unreviewed kit")
    check(len(set(selected)) == len(selected), "duplicate kit")
    new = dict(original)

    def edit(file, anchor, code, mode="after"):
        lines = new[file].splitlines(keepends=True)
        hits = [n for n, line in enumerate(lines) if line.strip().startswith(anchor)]
        check(len(hits) == 1, f"{file}: expected one match for {anchor}, saw {len(hits)}")
        idx = hits[0]
        match = lines[idx]
        if mode == "replace":
            check(match.strip() == anchor, file + " changed expression")
        if mode == "after":
            idx += 1
        indent = match[:len(match) - len(match.lstrip())]
        lines[idx:idx + (mode == "replace")] = [indent + code + "\n"]
        new[file] = "".join(lines)

    for job in selected:
        for needle in {"WAR": ("E28KitWar.", "WarKitRestriction("),
                       "MNK": ("E28KitMnk.", "E28MonkAfterUtility("),
                       "SCH": ("ScholarKitOverlay.", "E28AfterUtility("),
                       "BLM": ("E28BlmKit.Apply(",), "WHM": ("E28WhmKit.Apply(",)}[job]:
            check(not any(needle in text for text in original.values()), "already wired: " + needle)
    if "WAR" in selected:
        edit(RUN, "Apply(catalog, jobsDirectory);",
             "E28KitWar.Prepare(catalog, jobsDirectory);   // E28 kit-WAR hook", "before")
        edit(RUN, 'var kitPath = Path.Combine(jobsDirectory, "curated", abbr + ".kit.json");',
             'curatedPath = E28KitWar.Override(jobsDirectory, abbr, "curated", curatedPath); '
             'kitPath = E28KitWar.Override(jobsDirectory, abbr, "kit", kitPath);   // E28 kit-WAR hook')
        edit(RUN, 'if (Environment.GetEnvironmentVariable("OF_MRD_CLASS_SPEC") == "1"',
             'specPath = E28KitWar.Override(jobsDirectory, abbr, "spec", specPath);   // E28 kit-WAR hook')
        edit(KIT, "if (GapCloserRestriction(actor, ability) is { } gap) return gap;",
             'if (actor.JobId == "WAR" && WarKitRestriction(actor, ability) is { } waived) '
             'return waived.Length == 0 ? null : waived;   // E28 kit-WAR hook')
        edit(KIT, 'foreach (var (id, amount) in GaugeMap(ability, "gaugeCost")) actor.SetGauge(',
             'if (actor.JobId == "WAR" && WarKitTransactions(actor, ability, combo)) return;   // E28 kit-WAR hook', "before")
        edit(CAST, "var statusBuff = OutgoingMultiplier(actor, ability);",
             'if (actor.JobId == "WAR") statusBuff *= WarKitOutgoing(actor, ability);   // E28 kit-WAR hook')
    if "SCH" in selected:
        edit(RUN, "Apply(catalog, jobsDirectory);",
             'ScholarKitOverlay.ApplyIfEnabled(catalog, jobsDirectory);   // E28 kit-SCH hook H0')
        edit(COMBAT + "JobResources.cs", "if (maximum <= 0 || amount == 0) return;",
             'if (actor.JobId == "SCH" && E28GaugeGainBlocked(actor, id, amount)) return;   // E28 kit-SCH hook H1')
        edit(KIT, "ExtendStatuses(actor, ability);",
             'if (actor.JobId == "SCH") E28AfterUtility(actor, ability, instance);   // E28 kit-SCH hook H2')
        spec = ('Gameplay.IsAttack(ability) || Gameplay.Number(ability, "dotPotency") > 0 || '
                'Gameplay.Number(ability, "potency") > 0 ? enemy.Definition.Id : actor.Id;')
        edit(COMBAT + "SpecRotation.cs", spec,
             spec.replace(" ? enemy", ' || (actor.JobId == "SCH" && E28StatusTargetsEnemy(actor, ability)) ? enemy')
             + "   // E28 kit-SCH hook H3", "replace")
    if "MNK" in selected:
        # The generic overload iterates every token in OF_E28_KITS. Restrict this call to MNK only.
        edit(RUN, "Apply(catalog, jobsDirectory);",
             'if (E28KitMnk.Enabled().Contains("MNK")) E28KitMnk.Apply(catalog, jobsDirectory, '
             'new[] { "MNK" });   // E27 kit-MNK hook')
        edit(KIT, "if (GapCloserRestriction(actor, ability) is { } gap) return gap;",
             'if (E28MonkRestriction(actor, ability) is { } e28Monk) return e28Monk;   // E27 kit-MNK hook', "before")
        old = 'if (required.Length > 0 && ActiveStatus(actor, required) is null) return "requires-" + required;'
        edit(KIT, old, old.replace("is null)", "is null && !E28MonkFormFree(actor, ability))") +
             "   // E27 kit-MNK hook", "replace")
        edit(CAST, "potency += GaugePotencyBonus(actor, ability);",
             "potency = E28MonkPotency(actor, ability, enemy, potency);   // E27 kit-MNK hook")
        edit(COMBAT + "ActorStatusEffects.cs", "ApplyGapCloser(actor, ability, enemy);",
             "E28MonkAfterAttack(actor, ability);   // E27 kit-MNK hook", "before")
        edit(KIT, 'var instance = cast?.Id ?? actor.Id + ":utility:" + ++actor.CastCounter;',
             "E28MonkAfterUtility(actor, ability);   // E27 kit-MNK hook")

    for job, cls in [("WHM", "E28WhmKit"), ("BLM", "E28BlmKit")]:
        if job in selected:
            for file, anchor, arg in [
                (FRONT, 'if (Environment.GetEnvironmentVariable("OF_CNJ_SPEC_OVERLAY") == "1") CnjSpecOverlay.Apply(',
                 'Path.Combine(project, "data/jobs")'),
                (SERVER, "var catalog = JobData.LoadManifest(jobsDirectory);", "jobsDirectory")]:
                edit(file, anchor, f'if (Environment.GetEnvironmentVariable("{FLAGS[job]}") == "1") '
                     f'{cls}.Apply(catalog, {arg});   // E28 kit-{job} hook')
    for job in selected:
        check(sum(s.count(f"kit-{job} hook") for s in new.values()) == APPROVED[job], job)
    if "WAR" in selected:
        check(new[RUN].index("OF_MRD_CLASS_SPEC") < new[RUN].index("specPath = E28KitWar.") <
              new[RUN].index("if (File.Exists(specPath))"), "WAR precedence")
    return new


def render(original, new):
    out = []
    for name in sorted(original):
        if original[name] != new[name]:
            out.append(f"diff --git a/{name} b/{name}\n")
            out.extend(unified_diff(original[name].splitlines(True), new[name].splitlines(True), "a/" + name, "b/" + name))
    return "".join(out)


def check_composition(original):
    from itertools import combinations
    for size in range(1, 6):
        for selected in combinations(sorted(APPROVED), size):
            c = compose(original, selected)
            check(c == compose(original, selected[::-1]), "order-sensitive hooks")
            check(render(original, c), "empty proposal")
    for invalid, group in [(original, ["AST"]), (original, ["WAR", "WAR"]),
                           (compose(original, ["MNK"]), ["MNK"]),
                           (dict(original, **{KIT: original[KIT] + original[KIT]}), ["WAR"]),
                           (dict(original, **{CAST: ""}), ["MNK"])]:
        try:
            compose(invalid, group)
        except ValueError:
            continue
        raise ValueError("missed negative")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs", nargs="+", choices=sorted(APPROVED), default=["WHM", "BLM", "WAR", "MNK"])
    cli.add_argument("--selftest", action="store_true")
    cli.add_argument("--installed", action="store_true", help="require the selected kit sources in the main tree")
    args = cli.parse_args()
    survey_data = survey()
    original = {p: (ROOT / p).read_text("utf8") for p in SOURCES}
    ensure_opt_in(args.jobs, args.installed)
    payload = compose(original, args.jobs)
    if args.selftest:
        check_composition(original)
        print("PASS 31 combinations, reversed order, five negative checks")
    if "SCH" in args.jobs:
        sch = survey_data["SCH"]
        check(any(p.endswith("/SCH/abilities.json") for p in sch["catalogs"]) and not sch["overlaps"],
              "review SCH additions vs ACN first")
        print("SCH explicit review only: rerun against current ACN before integration")
    missing = [p for job in args.jobs for p in survey_data[job]["sources"] if not (ROOT / p).is_file()]
    if args.installed:
        check(not missing, "install kit code first: " + str(missing))
    print("Missing kit sources:", missing)
    output = HERE / ("+".join(sorted(args.jobs)) + ".patch")
    output.write_bytes(render(original, payload).encode("utf8").replace(b"\n \n", b"\n\n"))
    (HERE / "inventory.json").write_bytes((json.dumps(survey_data, indent=2, sort_keys=True) + "\n").encode("utf8"))
    print(output.relative_to(ROOT).as_posix(), "review only, source tree untouched")


if __name__ == "__main__":
    main()
