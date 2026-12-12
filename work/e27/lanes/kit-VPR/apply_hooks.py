"""Applies the five one-line engine hooks of HOOKS.md to a source tree (idempotent). Usage: python -I -B -X utf8 apply_hooks.py <root>
The integrator may do the same by hand; each edit is an insertion next to the quoted anchor, nothing is removed."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
EDITS = [
    ('src/Reimagined.Runs/GameplayKeys.cs',
     '        ["extendsStatus"] = Kind.Behaviour, ["requiresCombat"] = Kind.Parameter,\n',
     '        ["vprRequiresCombo"] = Kind.Parameter, ["vprBoostStatus"] = Kind.Parameter, ["vprBoostBonus"] = Kind.Parameter, ["vprAlsoConsumes"] = Kind.Parameter, ["vprCostWaiver"] = Kind.Parameter,   // E28 kit-VPR (ViperRules.cs)\n', 'after'),
    ('src/Reimagined.Combat/Casting.cs',
     '        potency += Gameplay.Number(ability, "potencyPerRank")',
     '        potency = VprPotency(actor, ability, potency);   // E28 kit-VPR\n', 'before'),
    ('src/Reimagined.Combat/Kit.cs',
     '        if (GapCloserRestriction(actor, ability) is { } gap) return gap;\n',
     '        if (VprRestriction(actor, ability) is { } vprRefusal) return vprRefusal;   // E28 kit-VPR\n', 'before'),
    ('src/Reimagined.Combat/Kit.cs',
     '        foreach (var (id, amount) in GaugeMap(ability, "gaugeCost")) actor.SetGauge(id, Math.Max(0, actor.Gauge(id) - amount));\n',
     '        VprSpend(actor, ability);   // E28 kit-VPR\n', 'before'),
    ('src/Reimagined.Combat/Kit.cs',
     '        foreach (var effect in TraitEffects(actor, ability, "gcdSeconds")) seconds = effect.Value;\n',
     '        seconds *= VprGcdMultiplier(actor);   // E28 kit-VPR\n', 'after'),
]
for rel, anchor, line, where in EDITS:
    p = root / rel
    raw = p.read_bytes().decode('utf-8')
    crlf = '\r\n' in raw
    text = raw.replace('\r\n', '\n')
    marker = line.strip()
    if marker in text:
        print('already', rel); continue
    assert text.count(anchor) == 1, (rel, anchor, text.count(anchor))
    text = text.replace(anchor, (anchor + line) if where == 'after' else (line + anchor))
    p.write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))
    print('edited', rel)
