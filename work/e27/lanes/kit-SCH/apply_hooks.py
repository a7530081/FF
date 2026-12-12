"""Applies the four one-line hooks of HOOKS.md to a COPY of the tree (never the main tree). Exit 1 when an anchor is missing.
Run: python -I -B -X utf8 apply_hooks.py <copy root>"""
import sys
from pathlib import Path
root = Path(sys.argv[1])
HOOKS = [
    ("src/Reimagined.Runs/JobData.cs", "        Apply(catalog, jobsDirectory);\n        return catalog;\n",
     "        Apply(catalog, jobsDirectory);\n        ScholarKitOverlay.ApplyIfEnabled(catalog, jobsDirectory);   // E28 kit-SCH hook H0 (OF_E28_KIT_SCH=1)\n        return catalog;\n"),
    ("src/Reimagined.Combat/JobResources.cs", "        if (maximum <= 0 || amount == 0) return;\n",
     "        if (maximum <= 0 || amount == 0) return;\n        if (E28GaugeGainBlocked(actor, id, amount)) return;   // E28 kit-SCH hook H1 (ScholarGauges.cs)\n"),
    ("src/Reimagined.Combat/Kit.cs", "        ExtendStatuses(actor, ability);\n        if (MaxCharges(actor, ability) > 1",
     "        ExtendStatuses(actor, ability);\n        E28AfterUtility(actor, ability, instance);   // E28 kit-SCH hook H2 (ScholarGauges.cs)\n        if (MaxCharges(actor, ability) > 1"),
    ("src/Reimagined.Combat/SpecRotation.cs",
     "        Gameplay.IsAttack(ability) || Gameplay.Number(ability, \"dotPotency\") > 0 || Gameplay.Number(ability, \"potency\") > 0 ? enemy.Definition.Id : actor.Id;",
     "        Gameplay.IsAttack(ability) || Gameplay.Number(ability, \"dotPotency\") > 0 || Gameplay.Number(ability, \"potency\") > 0 || E28StatusTargetsEnemy(actor, ability) ? enemy.Definition.Id : actor.Id;   // E28 kit-SCH hook H3"),
]
bad = 0
for rel, old, new in HOOKS:
    p = root / rel
    text = p.read_bytes().decode("utf-8")
    crlf = "\r\n" in text
    t = text.replace("\r\n", "\n")
    if t.count(old) != 1:
        print("ANCHOR MISSING", rel); bad += 1; continue
    t = t.replace(old, new)
    p.write_bytes((t.replace("\n", "\r\n") if crlf else t).encode("utf-8"))
    print("hooked", rel)
sys.exit(1 if bad else 0)
