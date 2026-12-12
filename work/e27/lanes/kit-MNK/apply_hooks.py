"""E27 lane kit-MNK: apply the six one-line hooks of HOOKS.md to a tree (default: refuse unless the anchors match exactly once).

Usage: python -I -B -X utf8 apply_hooks.py <repo root> [--check]
Needs rotation-PGL FINAL 02 already applied (hook 4 anchors on its Casting.cs line). Writes nothing with --check.
"""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
CHECK = "--check" in sys.argv
T = "// E27 kit-MNK hook"
HOOKS = [
    ("src/Reimagined.Runs/JobData.cs",
     "        Apply(catalog, jobsDirectory);\n",
     "        Apply(catalog, jobsDirectory);\n        E28KitMnk.Apply(catalog, jobsDirectory);   " + T + " (E28KitMnk.cs): OF_E28_KITS job overlays from data/jobs/e28-kits\n"),
    ("src/Reimagined.Combat/Kit.cs",
     "        if (GapCloserRestriction(actor, ability) is { } gap) return gap;\n",
     "        if (E28MonkRestriction(actor, ability) is { } e28Monk) return e28Monk;   " + T + " (E28MonkGauges.cs)\n        if (GapCloserRestriction(actor, ability) is { } gap) return gap;\n"),
    ("src/Reimagined.Combat/Kit.cs",
     "        if (required.Length > 0 && ActiveStatus(actor, required) is null) return \"requires-\" + required;\n",
     "        if (required.Length > 0 && ActiveStatus(actor, required) is null && !E28MonkFormFree(actor, ability)) return \"requires-\" + required;   " + T + ": 震腳 / 無相身形 form bypass\n"),
    ("src/Reimagined.Combat/Casting.cs",
     "        potency += GaugePotencyBonus(actor, ability);   // E27 rotation-PGL hook (PugilistGauges.cs): 功力 bonus, spends one point\n",
     "        potency += GaugePotencyBonus(actor, ability);   // E27 rotation-PGL hook (PugilistGauges.cs): 功力 bonus, spends one point\n        potency = E28MonkPotency(actor, ability, enemy, potency);   " + T + " (E28MonkGauges.cs)\n"),
    ("src/Reimagined.Combat/ActorStatusEffects.cs",
     "        ApplyGapCloser(actor, ability, enemy);\n",
     "        E28MonkAfterAttack(actor, ability);   " + T + " (E28MonkGauges.cs)\n        ApplyGapCloser(actor, ability, enemy);\n"),
    ("src/Reimagined.Combat/Kit.cs",
     "        var instance = actor.Id + \":utility:\" + ++actor.CastCounter;\n",
     "        var instance = actor.Id + \":utility:\" + ++actor.CastCounter;\n        E28MonkAfterUtility(actor, ability);   " + T + " (E28MonkGauges.cs)\n"),
]
bad = 0
texts = {}
for rel, old, new in HOOKS:
    p = ROOT / rel
    s = texts.get(rel) or p.read_bytes().decode("utf-8")
    crlf = "\r\n" in s
    o, n = (old.replace("\n", "\r\n"), new.replace("\n", "\r\n")) if crlf else (old, new)
    if n in s:
        print("already", rel, old.strip()[:60]); texts[rel] = s; continue
    if s.count(o) != 1:
        print("ANCHOR", s.count(o), rel, old.strip()[:80]); bad += 1; continue
    texts[rel] = s.replace(o, n)
    print("hook", rel, old.strip()[:60])
if bad:
    sys.exit(1)
if not CHECK:
    for rel, s in texts.items():
        (ROOT / rel).write_bytes(s.encode("utf-8"))
