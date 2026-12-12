"""Applies the kit-WAR one-line hooks (HOOKS.md) to a SCRATCH copy of src: python apply_hooks.py <scratch root>. Never run against the repo."""
import sys
from pathlib import Path
R = Path(sys.argv[1])
def ins(rel, anchor, new, after=True):
    p = R / rel; t = p.read_text(encoding='utf8'); nl = '\r\n' if '\r\n' in t else '\n'
    assert t.count(anchor) == 1, (rel, anchor, t.count(anchor))
    t = t.replace(anchor, anchor + nl + new if after else new + nl + anchor)
    p.write_text(t, encoding='utf8', newline='')
ins('src/Reimagined.Combat/Kit.cs', '        if (GapCloserRestriction(actor, ability) is { } gap) return gap;',
    '        if (WarKitRestriction(actor, ability) is { } waived) return waived.Length == 0 ? null : waived;   // E28 kit-WAR hook')
p = R / 'src/Reimagined.Combat/Kit.cs'; t = p.read_text(encoding='utf8')
nl = '\r\n' if '\r\n' in t else '\n'
a = 'private void GaugeTransactions(ActorState actor, AbilityDefinition ability, bool combo)' + nl + '    {'
assert t.count(a) == 1
t = t.replace(a, a + nl + '        if (WarKitTransactions(actor, ability, combo)) return;   // E28 kit-WAR hook')
p.write_text(t, encoding='utf8', newline='')
ins('src/Reimagined.Combat/Casting.cs', '        var statusBuff = OutgoingMultiplier(actor, ability);', '        statusBuff *= WarKitOutgoing(actor, ability);   // E28 kit-WAR hook')
p = R / 'src/Reimagined.Runs/JobData.cs'; t = p.read_text(encoding='utf8'); nl = '\r\n' if '\r\n' in t else '\n'
a = '        Apply(catalog, jobsDirectory);' + nl + '        return catalog;'
assert t.count(a) == 1
t = t.replace(a, '        E28KitWar.Prepare(catalog, jobsDirectory);   // E28 kit-WAR hook' + nl + a)
k = '            var kitPath = Path.Combine(jobsDirectory, "curated", abbr + ".kit.json");'
assert t.count(k) == 1
t = t.replace(k, k + nl + '            curatedPath = E28KitWar.Override(jobsDirectory, abbr, "curated", curatedPath); kitPath = E28KitWar.Override(jobsDirectory, abbr, "kit", kitPath);   // E28 kit-WAR hook')
s = '            var specPath = Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json");'
assert t.count(s) == 1
t = t.replace(s, s + nl + '            specPath = E28KitWar.Override(jobsDirectory, abbr, "spec", specPath);   // E28 kit-WAR hook')
p.write_text(t, encoding='utf8', newline='')
print('hooks applied')
