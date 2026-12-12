"""kit-PCT integrator script (idempotent). Installs the PCT kit into a repo tree and applies the engine hooks of work/e27/lanes/kit-PCT/HOOKS.md.

Usage: pct_install.py <repo-root> [--data] [--hooks] [--check]      (default: data + hooks)
  --data   copies data/jobs/e28-kits/PCT/* to the four fixed loader paths and adds the catalog file to data/jobs/catalog-manifest.json
  --hooks  inserts the 10 engine hook lines (Kit.cs x3, Casting.cs x5, RoleRotation.cs x1, GameplayKeys.cs x1). Every hook is INSERT-ONLY: the anchor line stays as it
           is, the new line goes before or after it, marked 'E28 kit-PCT hook'. Other kit lanes that insert next to the same anchors do not conflict.
  --check  reports whether every anchor is present exactly once (or the hook is already in), writes nothing
Exits non-zero when an anchor line is missing or not unique: nothing is written in that case."""
import json, shutil, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
flags = set(sys.argv[2:])
check_only = "--check" in flags
do_data = not check_only and ("--data" in flags or "--hooks" not in flags)
do_hooks = check_only or "--hooks" in flags or "--data" not in flags
MARK = "// E28 kit-PCT hook"

# (file, anchor line, where, inserted line)
HOOKS = [
    ("src/Reimagined.Combat/Kit.cs", "        if (GapCloserRestriction(actor, ability) is { } gap) return gap;", "after",
     "        if (PctRestriction(actor, ability) is { } pctRefusal) return pctRefusal;   " + MARK + " (PictomancerGauges.cs): canvases, hues, stacks, palette"),
    ("src/Reimagined.Combat/Kit.cs", '        foreach (var (id, amount) in GaugeMap(ability, "gaugeGain")) AddGauge(actor, id, amount);', "before",
     "        PctUse(actor, ability);   " + MARK + ": palette/stack spend, canvas set, level statuses, 繪靈幻景, party heal"),
    ("src/Reimagined.Combat/Kit.cs", '        foreach (var effect in TraitEffects(actor, ability, "gcdSeconds")) seconds = effect.Value;', "after",
     "        seconds = PctGcdSeconds(actor, ability, seconds);   " + MARK + ": 繪靈幻景 -25% recast"),
    ("src/Reimagined.Combat/Casting.cs", "        var naturallyInstant = NaturallyInstant(actor, ability);", "after",
     "        naturallyInstant |= PctInstant(actor, ability);   " + MARK + ": motifs out of combat, 彩虹點滴效果提高"),
    ("src/Reimagined.Combat/Casting.cs", "        seconds=SpeedScaled(actor,seconds);", "before",
     "        seconds=PctCastSeconds(actor,ability,seconds);   " + MARK + ": 繪靈幻景 -25% cast"),
    ("src/Reimagined.Combat/Casting.cs", '        Gameplay.Text(ability, "roleEffect") == "sleep" && Gameplay.Number(ability, "castSeconds") > 0;', "before",
     '        Gameplay.Flag(ability, "pctCastUtility") ||   ' + MARK + ": motifs take the cast path (|| binds looser than the && below)"),
    ("src/Reimagined.Combat/Casting.cs", "        if (CastRole(ability))", "before",
     "        if (PctResolveUtilityCast(actor, cast)) return;   " + MARK + ": a motif resolves to its canvas"),
    ("src/Reimagined.Combat/Casting.cs", "        if (UseRole(actor, ability, targetId) is { } role) return role;", "after",
     "        if (PctUtility(actor, ability, targetId) is { } pctMove) return pctMove;   " + MARK + ": 速塗"),
    ("src/Reimagined.Combat/RoleRotation.cs", "        PlanDamageLoop(actor, config, owned, enemy);", "before",
     "        if (PctOutlineMotif(actor, owned)) return;   " + MARK + ": outline fallback paints motifs (no-op for kits without pctCastUtility)"),
    ("src/Reimagined.Runs/GameplayKeys.cs", '        ["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,', "after",
     '        ["pctForbidsStatus"] = Kind.Parameter, ["pctRequiresStatuses"] = Kind.Parameter, ["pctRequiresGauge"] = Kind.Parameter, ["pctRequiresStacks"] = Kind.Parameter, '
     '["pctPaletteCost"] = Kind.Parameter, ["pctSpendsStack"] = Kind.Parameter, ["pctClearsStatuses"] = Kind.Parameter, ["pctSetsGauge"] = Kind.Parameter, '
     '["pctLevelStatuses"] = Kind.Parameter, ["pctHyperphantasia"] = Kind.Parameter, ["pctInstantOutOfCombat"] = Kind.Parameter, ["pctInstantWithStatus"] = Kind.Parameter, '
     '["pctPartyHeal"] = Kind.Parameter, ["pctCastUtility"] = Kind.Behaviour, ["pctDashMeters"] = Kind.Behaviour,   ' + MARK + " (PictomancerGauges.cs)"),
]

if do_hooks:
    plan, problems = {}, []
    for rel, anchor, where, line in HOOKS:
        if rel not in plan:
            text = (root / rel).read_text("utf-8")
            plan[rel] = (text.replace("\r\n", "\n"), "\r\n" in text)
        t, crlf = plan[rel]
        if line in t: continue                                     # already applied
        lines = t.split("\n")
        hits = [k for k, l in enumerate(lines) if l == anchor]
        if len(hits) != 1:
            problems.append("%s: anchor found %d times:\n  %s" % (rel, len(hits), anchor)); continue
        k = hits[0] + (1 if where == "after" else 0)
        lines.insert(k, line)
        plan[rel] = ("\n".join(lines), crlf)
    if problems: sys.exit("\n".join(problems))
    if check_only:
        print("check: all %d anchors present exactly once (or hook already applied)" % len(HOOKS)); sys.exit(0)
    changed = []
    for rel, (t, crlf) in plan.items():
        new = t.replace("\n", "\r\n") if crlf else t
        if (root / rel).read_text("utf-8") != new: (root / rel).write_text(new, "utf-8", newline=""); changed.append(rel)
    print("hooks applied:", ", ".join(changed) if changed else "none (already applied)")

if do_data:
    src = root / "data/jobs/e28-kits/PCT"
    jobs = root / "data/jobs"
    for name, dst in (("pct.curated.json", "curated/pct.json"), ("pct.kit.json", "curated/pct.kit.json"),
                      ("pct.strategy.json", "strategies/pct.json"), ("pct.spec-rotation.json", "spec-rotations/pct.json")):
        shutil.copyfile(src / name, jobs / dst)
    mp = jobs / "catalog-manifest.json"
    manifest = json.loads(mp.read_text("utf-8"))
    entry = "e28-kits/PCT/pct-catalog.json"
    if entry not in manifest["files"]:
        manifest["files"].append(entry)
        mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print("data installed")
