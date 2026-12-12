"""Applies the kit-SAM engine hooks (HOOKS.md H1-H8) and the data overlay to a COPY of the repo.
Usage: python -I -B -X utf8 apply_sam_hooks.py <repo copy root>   (never run against the real tree: the lane is patch-only)
Each hook is an exact one-line edit; it fails loudly when its anchor is missing or ambiguous."""
import os, shutil, sys, json
root = sys.argv[1]


def edit(rel, old, new):
    p = os.path.join(root, rel)
    t = open(p, encoding='utf8', newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    old, new = old.replace('\n', nl), new.replace('\n', nl)
    if t.count(old) != 1:
        raise SystemExit('anchor count %d in %s: %r' % (t.count(old), rel, old[:70]))
    open(p, 'w', encoding='utf8', newline='').write(t.replace(old, new))


edit('src/Reimagined.Runs/GameplayKeys.cs',
     '["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,\n',
     '["damageReduction"] = Kind.Behaviour, ["mitigationDurationMultiplier"] = Kind.Behaviour,\n'
     '        ["samGaugeByLevel"] = Kind.Parameter, ["samComboGaugeByLevel"] = Kind.Parameter, ["iaijutsuSen"] = Kind.Parameter, ["forbidsStatus"] = Kind.Parameter,   // E28 kit-SAM H1 (SamuraiGauges.cs)\n'
     '        ["levelStatuses"] = Kind.Parameter, ["meikyoApplyStatus"] = Kind.Parameter, ["senToKenki"] = Kind.Behaviour, ["startsGcd"] = Kind.Parameter,\n'
     '        ["samStatusPotency"] = Kind.Parameter, ["comboPositionalPotency"] = Kind.Parameter, ["castSecondsByLevel"] = Kind.Parameter, ["morph"] = Kind.Metadata, ["guaranteedCrit"] = Kind.Metadata,\n')
edit('src/Reimagined.Combat/Kit.cs',
     '        if (Gameplay.Flag(ability, "requiresCombat") && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0)) return "requires-combat";\n',
     '        if (Gameplay.Flag(ability, "requiresCombat") && !enemies.Values.Any(e => e.Attackable && e.Enmity.Count > 0)) return "requires-combat";\n'
     '        if (SamuraiRestriction(actor, ability) is { } samurai) return samurai;   // E28 kit-SAM H2\n')
edit('src/Reimagined.Combat/Kit.cs',
     '        if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } status) actor.Statuses.Remove(status.Id);\n',
     '        if (consumed.Length > 0 && ActiveStatus(actor, consumed) is { } status) actor.Statuses.Remove(status.Id);\n'
     '        SamuraiTransactions(actor, ability, combo);   // E28 kit-SAM H3\n')
edit('src/Reimagined.Combat/Casting.cs',
     '        potency += Gameplay.Number(ability, "potencyPerRank")',
     '        potency = SamuraiPotency(actor, ability, enemy, comboMet, potency);   // E28 kit-SAM H4\n        potency += Gameplay.Number(ability, "potencyPerRank")')
edit('src/Reimagined.Combat/Kit.cs',
     'actor.LastWeaponskill is { } last && Tick < actor.ComboUntil && ComboPredecessors(ability).Contains(last);',
     'actor.LastWeaponskill is { } last && Tick < actor.ComboUntil && ComboPredecessors(ability).Contains(last) || SamuraiMeikyo(actor, ability);   // E28 kit-SAM H5')
edit('src/Reimagined.Combat/Kit.cs',
     '            result *= Prop(s.Definition, "damageDealtMultiplier", 1);\n        }\n        return result;',
     '            result *= Prop(s.Definition, "damageDealtMultiplier", 1);\n        }\n        result *= SamuraiOutgoing(actor);   // E28 kit-SAM H6\n        return result;')
edit('src/Reimagined.Combat/Kit.cs',
     'return (long)Math.Round(SpeedScaled(actor, seconds) * TicksPerSecond);',
     'return (long)Math.Round(SamuraiSpeed(actor, SpeedScaled(actor, seconds)) * TicksPerSecond);   // E28 kit-SAM H7a')
edit('src/Reimagined.Combat/Casting.cs',
     '        seconds=SpeedScaled(actor,seconds);\n',
     '        seconds=SamuraiSpeed(actor,SpeedScaled(actor,SamuraiCastBase(actor,ability,seconds)));   // E28 kit-SAM H7b\n')
edit('src/Reimagined.Combat/Kit.cs',
     '        GenerateGauges(actor);\n        PlanWeave(actor);',
     '        GenerateGauges(actor);\n        SamuraiUpkeep(actor);   // E28 kit-SAM H8\n        PlanWeave(actor);')

# data overlay (the integrator does the same with git apply of the data files + one manifest line)
kits = os.path.join(root, 'data/jobs/e28-kits/SAM')
jobs = os.path.join(root, 'data/jobs')
for rel in ('curated/sam.json', 'curated/sam.kit.json', 'strategies/sam.json', 'spec-rotations/sam.json'):
    os.makedirs(os.path.dirname(os.path.join(jobs, rel)), exist_ok=True)
    shutil.copyfile(os.path.join(kits, rel), os.path.join(jobs, rel))
shutil.copyfile(os.path.join(kits, 'catalog.sam.json'), os.path.join(jobs, 'e28-sam-catalog.json'))
m = os.path.join(jobs, 'catalog-manifest.json')
d = json.load(open(m, encoding='utf8'))
d['files'].append('e28-sam-catalog.json')
open(m, 'w', encoding='utf8').write(json.dumps(d, ensure_ascii=False, indent=1))
print('hooks + overlay applied to', root)
