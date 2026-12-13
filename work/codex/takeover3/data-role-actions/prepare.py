from pathlib import Path
import difflib, hashlib, re, subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
SOURCE=ROOT/'work/e27/lanes/data-role-actions/role-actions.patch'
BASE='f0ace6a7'
if not __debug__: raise RuntimeError('require assertions')
raw=SOURCE.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='e4f943059bdbe323e032c1d3bd8134cd660fd53a3fd458a70e8226c43b4c5876'
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def change(path,old,new):
    assert old!=new
    a='a/'+path
    b='b/'+path
    lines=difflib.unified_diff(old.splitlines(True),new.splitlines(True),a if old else '/dev/null',b,n=2 if path.endswith('/Catalog.cs') else 3)
    return 'diff --git '+a+' '+b+'\n'+('' if old else 'new file mode 100644\n')+''.join(lines)
newfiles={}
for section in raw.decode().split('diff --git ')[1:]:
    name=section.splitlines()[0].split(' b/')[1]
    assert 'new file mode 100644' in section
    content=section.split(' @@\n',1)[1].splitlines()
    assert all(line.startswith('+') for line in content)
    s=''.join(line[1:]+'\n' for line in content)
    if name.endswith('RoleActionCatalog.cs'):
        s=once(s,'Environment.GetEnvironmentVariable(SwitchVariable) != "0"','Environment.GetEnvironmentVariable(SwitchVariable) == "1"')
        s=once(s,'return Apply(catalog, extension);','''var grants = Apply(catalog, extension);
        catalog.RoleActionsLoaded = true;
        return grants;''')
        s=s.replace('OF_ROLE_ACTIONS=0 leaves the catalog unchanged.', 'Only OF_ROLE_ACTIONS=1 opts in.')
    if name.endswith('catalog-extension.json'):
        s=s.replace('OF_ROLE_ACTIONS=0 = off','OF_ROLE_ACTIONS=1 only')
    if name.endswith('check_role_actions.py'):
        s=re.sub(r'^DEFAULT_SHEETS = .*$', 'DEFAULT_SHEETS = None', s,flags=re.M)
        s=s.replace(' (or the default install path exists)','').replace('if args.sheets.exists():','if args.sheets is not None:')
    if name.endswith('Program.cs'):
        s=s.replace('Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, null);','Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "1");')
        k='var catalog = JobData.LoadManifest(jobsDir);'
        s=once(s,k,'''Check("opt_in_only_and_unchanged_serialized_catalog", () =>
{
    string? baseline = null;
    foreach (string? setting in new string?[] { null, "0", "true", "2", " 1" })
    {
        Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, setting);
        var off = JobData.LoadManifest(jobsDir);
        Require(!off.RoleActionsLoaded && !off.Abilities.Any(a => a.SourceActionIds.Contains(7542)), "7542 while disabled");
        var snapshot = JsonSerializer.Serialize(off);
        baseline ??= snapshot;
        Require(baseline == snapshot, "catalog changed without explicit opt-in");
    }
});
Environment.SetEnvironmentVariable(RoleActionCatalog.SwitchVariable, "1");
'''+k)
        s=once(s,'var s = new RunService(JobData.LoadManifest(jobsDir)', 'using var s = new RunService(JobData.LoadManifest(jobsDir)')
        s=once(s,'s.GrantCareerExperience(Op(), "PGL", need);','''if (level == 12)
            {
                var delta = RunService.CareerExperienceToNext(11);
                s.GrantCareerExperience(Op(), "PGL", need - delta);
                Require(s.GetQuestSnapshot(Op()).Level == 11, "expected Lv11 before transition");
                s.GrantCareerExperience(Op(), "PGL", delta);
                Require(s.GetQuestSnapshot(Op()).Level == 12, "expected Lv12 after transition");
            }
            else s.GrantCareerExperience(Op(), "PGL", need);''')
        k='var (r1, _) = world.ConfirmIntent("character", bb, null);'
        s=once(s,k,'''Require(catalog.RoleActionsLoaded, "extension missing");
        var firstWorld = new CombatWorld(catalog, Boss());
        firstWorld.AddActor("character", at12, new CombatPoint(0, 0));
        firstWorld.SetAutoCast("character", false);
        var firstUse = firstWorld.ConfirmIntent("character", bb, null);
        Require(firstUse.Item1.Accepted, "Lv12 confirm refused");
        '''+k)
    assert 'D:/Download' not in s and name not in newfiles
    newfiles[name]=s
assert len(newfiles)==7
patch=''.join(change(k,'',v) for k,v in newfiles.items())
(HERE/'opt-in.patch').write_bytes(patch.encode())

hooks={
'Runs/Catalog': [('public sealed class SkillCatalog\n{','    [System.Text.Json.Serialization.JsonIgnore]\n    public bool RoleActionsLoaded { get; internal set; }')],
'Runs/JobData':[('manifest.Files.Skip(1).Select(file => Path.Combine(jobsDirectory, file)).ToArray());','RoleActionCatalog.Extend(catalog, jobsDirectory);')],
'Combat/Casting':[('if (UseRole(actor, ability, targetId) is { } role) return role;','if (catalog.RoleActionsLoaded && UseRoleAction(actor, ability, targetId) is { } roleAction) return roleAction;')],
'Combat/CombatWorld':[('var dealt = Math.Min(enemy.Health, damage);','if (catalog.RoleActionsLoaded) RoleActionLifesteal(actor, ability, dealt, instance);')],
'Combat/Enemies':[('if (enemy.ReprisalUntil > Tick) incoming = (int)Math.Ceiling(incoming * ReprisalFactor);','if (catalog.RoleActionsLoaded) incoming = RoleActionOutgoing(enemy, attack.DamageKind, incoming, Tick);'),
                  ('var step=Math.Min(distance,enemy.Definition.PursuitSpeed/TicksPerSecond);','if (catalog.RoleActionsLoaded) step = RoleActionPursuitStep(enemy, step);')],
'Combat/Healing':[('if(enemy.ReprisalUntil>at) damage=(int)Math.Ceiling(damage*ReprisalFactor);','if (catalog.RoleActionsLoaded) damage = RoleActionOutgoing(enemy, attack.DamageKind, damage, at);')],
'Combat/Kit':[('private bool PositionalMet(ActorState actor, EnemyState enemy, string positional)\n    {','    if (catalog.RoleActionsLoaded && RoleActionIgnoresPositionals(actor)) return true;'),
              ('private void UpdateKit(ActorState actor)\n    {','    if (catalog.RoleActionsLoaded) RoleActionTick(actor);')],
'Combat/RoleRotation':[('RoleUse(actor, owned.FirstOrDefault(a => IsOffGlobal(a) && Gameplay.IsHeal(a)), actor.Id, "role.second-wind", true)) return;', 'if (catalog.RoleActionsLoaded && inCombat && PlanRoleActionWeave(actor, owned, enemy, config.Threshold("selfHealBelowFraction", 0.5))) return;')]
}
patch=''
for key,edits in hooks.items():
    p='src/Reimagined.'+key+'.cs'
    old=subprocess.check_output(['git','show',BASE+':'+p],cwd=ROOT).decode()
    new=old
    for anchor,stmt in edits:
        i=new.index(anchor)
        indent=new[new.rfind('\n',0,i)+1:i]
        assert not indent.strip(),indent
        if key=='Combat/RoleRotation':indent='        '
        new=once(new,anchor,anchor+'\n'+indent+stmt)
    patch+=change(p,old,new)
(HERE/'hooks.patch').write_bytes(patch.encode())
