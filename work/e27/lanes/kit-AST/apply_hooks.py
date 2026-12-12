"""Applies the kit-AST HOOKS.md lines to a scratch tree (never the main tree)."""
import sys, json
root = sys.argv[1]
def edit(rel, anchor, line, before=False):
    p = root + "/" + rel
    s = open(p, encoding="utf-8").read()
    assert s.count(anchor) == 1, (rel, anchor, s.count(anchor))
    i = s.index(anchor)
    if before:
        ls = s.rfind("\n", 0, i) + 1
        indent = s[ls:i]
        s = s[:ls] + indent + line + "\n" + s[ls:]
    else:
        le = s.index("\n", i)
        ls = s.rfind("\n", 0, i) + 1
        indent = s[ls:len(s[ls:]) - len(s[ls:].lstrip()) + ls]
        s = s[:le + 1] + indent + line + "\n" + s[le + 1:]
    open(p, "w", encoding="utf-8", newline="").write(s)
p = root + "/data/jobs/catalog-manifest.json"
m = json.load(open(p, encoding="utf-8"))
if "e28-kits/AST/astrologian.json" not in m["files"]: m["files"].append("e28-kits/AST/astrologian.json")
open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
J = "src/Reimagined.Runs/JobData.cs"
edit(J, 'var kitPath = Path.Combine(jobsDirectory, "curated", abbr + ".kit.json");',
     'curatedPath = E28KitFiles.Pick(jobsDirectory, abbr, abbr + ".json", curatedPath); kitPath = E28KitFiles.Pick(jobsDirectory, abbr, abbr + ".kit.json", kitPath);   // E28 kit-AST hook (E28KitFiles.cs)')
edit(J, 'var strategyPath = Path.Combine(jobsDirectory, "strategies", abbr + ".json");',
     'strategyPath = E28KitFiles.Pick(jobsDirectory, abbr, "strategy.json", strategyPath);   // E28 kit-AST hook (E28KitFiles.cs)')
edit(J, 'var specPath = Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json");',
     'specPath = E28KitFiles.Pick(jobsDirectory, abbr, abbr + ".spec.json", specPath);   // E28 kit-AST hook (E28KitFiles.cs)')
K = "src/Reimagined.Combat/Kit.cs"
edit(K, 'if (Gameplay.Flag(ability, "requiresCombat") && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0)) return "requires-combat";',
     'if (AstGaugeRestriction(actor, ability) is { } e28) return e28;   // E28 kit-AST hook (AstrologianGauges.cs)')
edit(K, 'if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } status) actor.Statuses.Remove(status.Id);',
     'AstGaugeRules(actor, ability);   // E28 kit-AST hook (AstrologianGauges.cs)')
C = "src/Reimagined.Combat/Casting.cs"
edit(C, 'if(actor.LeyLinesUntil>Tick && actor.Position.Distance(actor.LeyLinesPosition)<=3) seconds*=0.85;', 'seconds=Math.Max(0,seconds-AstCastReduction(actor,ability));   // E28 kit-AST hook (AstrologianGauges.cs)', before=True)
print("hooks applied")
