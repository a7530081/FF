# kit-DRG: applies (or checks) the nine one-line hooks of HOOKS.md to a tree. Each hook is anchored on one unique existing line.
# Usage: python apply_hooks.py <tree root> [--check]     --check: report which hooks are present, change nothing.
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
CHECK = '--check' in sys.argv
TAG = '// E28 kit-DRG hook'
HOOKS = [
    # (file, anchor line (stripped, unique), mode, new line)   mode: after = insert a line after the anchor; replace = replace it
    ('src/Reimagined.Runs/JobData.cs', 'manifest.Files.Skip(1).Select(file => Path.Combine(jobsDirectory, file)).ToArray());', 'after',
     '        E28Kits.ExtendCatalog(catalog, jobsDirectory);   ' + TAG + ' (E28Kits.cs): e28-kits/<JOB>/catalog.json'),
    ('src/Reimagined.Runs/JobData.cs', 'var curatedPath = Path.Combine(jobsDirectory, "curated", abbr + ".json");', 'replace',
     '            var curatedPath = E28Kits.Resolve(jobsDirectory, job.Id, "curated", Path.Combine(jobsDirectory, "curated", abbr + ".json"));   ' + TAG),
    ('src/Reimagined.Runs/JobData.cs', 'var kitPath = Path.Combine(jobsDirectory, "curated", abbr + ".kit.json");', 'replace',
     '            var kitPath = E28Kits.Resolve(jobsDirectory, job.Id, "kit", Path.Combine(jobsDirectory, "curated", abbr + ".kit.json"));   ' + TAG),
    ('src/Reimagined.Runs/JobData.cs', 'var specPath = Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json");', 'replace',
     '            var specPath = E28Kits.Resolve(jobsDirectory, job.Id, "spec", Path.Combine(jobsDirectory, "spec-rotations", abbr + ".json"));   ' + TAG),
    ('src/Reimagined.Combat/Kit.cs', 'if (enemyScope is { } scope && scope != (PropText(definition, "target", "self") == "target")) continue;', 'after',
     '            if (!StatusAllowed(actor, definition)) continue;   ' + TAG + ' (DragoonKitRules.cs): status fromLevel/toLevel/quest gates'),
    ('src/Reimagined.Combat/Kit.cs', 'GenerateGauges(actor);', 'after',
     '        EndLinkedStatuses(actor);   ' + TAG + ' (DragoonKitRules.cs): endsWith'),
    ('src/Reimagined.Combat/Kit.cs', 'if (GapCloserRestriction(actor, ability) is { } gap) return gap;', 'after',
     '        if (ComboRestriction(actor, ability) is { } comboGate) return comboGate;   ' + TAG + ' (DragoonKitRules.cs): requiresCombo'),
    ('src/Reimagined.Combat/Casting.cs', 'potency += Gameplay.Number(ability, "potencyPerRank") * (actor.Abilities.GetValueOrDefault(ability.Id, 1) - 1);', 'before',
     '        potency = ComboPositionalPotency(actor, ability, enemy, comboMet, potency);   ' + TAG + ' (DragoonKitRules.cs): comboPositionalPotency'),
    ('src/Reimagined.Runs/GameplayKeys.cs', '["healArea"] = Kind.Parameter, ["positional"] = Kind.Parameter, ["positionalPotency"] = Kind.Parameter,', 'after',
     '        ["comboPositionalPotency"] = Kind.Parameter, ["requiresCombo"] = Kind.Parameter,   ' + TAG + ' (DragoonKitRules.cs)'),
]
bad = 0
files = {}
for rel, anchor, mode, line in HOOKS:
    p = ROOT / rel
    if rel not in files:
        raw = p.read_bytes().decode('utf-8')
        files[rel] = (raw.split('\r\n') if '\r\n' in raw else raw.split('\n'), '\r\n' if '\r\n' in raw else '\n')
    lines, eol = files[rel]
    if any(l.strip() == line.strip() for l in lines):
        print('present ', rel, '|', line.strip()[:90])
        continue
    hits = [i for i, l in enumerate(lines) if l.strip() == anchor]
    if len(hits) != 1:
        print('ANCHOR  ', rel, len(hits), 'matches for', anchor)
        bad += 1
        continue
    if CHECK:
        print('missing ', rel, '|', line.strip()[:90])
        bad += 1
        continue
    i = hits[0]
    if mode == 'after':
        lines.insert(i + 1, line)
    elif mode == 'before':
        lines.insert(i, line)
    else:
        lines[i] = line
    print('applied ', rel, '|', line.strip()[:90])
if not CHECK:
    for rel, (lines, eol) in files.items():
        (ROOT / rel).write_bytes(eol.join(lines).encode('utf-8'))
sys.exit(1 if bad else 0)
