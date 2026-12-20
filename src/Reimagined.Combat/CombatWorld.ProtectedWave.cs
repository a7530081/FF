namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // A temporary damage floor for a single guarded boss on an eight-person field.
    // Health and resolution are witnessed on these exact combat instances. A missing,
    // removed or replacement body is not proof of death, even if its id is reused.
    private sealed class ProtectedWave(EnemyState boss, EnemyPhaseDefinition phase, EnemyAttackDefinition judgment)
    {
        public readonly EnemyState Boss = boss;
        public readonly EnemyPhaseDefinition Phase = phase;
        public readonly EnemyAttackDefinition Judgment = judgment;
        public readonly int Floor = Math.Max(1, (int)Math.Floor(boss.Definition.MaxHealth * phase.HealthFraction));
        public EnemyState[]? Guardians;
        public bool Resolved;
        public bool Failed;
        public bool Triggered => Boss.TriggeredPhases.Contains(Phase.Id);
        public bool Defeated => Guardians is {Length:3} group && group.All(g => g.Health == 0);
    }

    private ProtectedWave? protectedWave;

    public bool ArmProtectedWave(string leader, string phaseId, int judgmentAction)
    {
        if (protectedWave != null || actors.Count != 8 || enemies.Count != 1 ||
            !enemies.TryGetValue(leader, out var boss) || !boss.Definition.IsBoss ||
            boss.Health != boss.Definition.MaxHealth || boss.Definition.Phases is not [var phase] ||
            phase.Id != phaseId || phase.HealthFraction is <= 0 or >= 1 || phase.Spawns.Count != 0 ||
            phase.ReplaceAttacks is not [{Once:true,IsAuto:false,Shape:"circle"} judgment, ..] ||
            judgment.ActionId != judgmentAction || judgmentAction <= 0) return false;
        protectedWave = new(boss, phase, judgment);
        return true;
    }

    public bool GuardReleasePending => protectedWave is {Triggered:true, Guardians:null, Resolved:false};
    public bool BindProtectedWave(IReadOnlyList<string> ids)
    {
        if (protectedWave is not {Triggered:true, Guardians:null, Resolved:false} wave ||
            !ReferenceEquals(enemies.GetValueOrDefault(wave.Boss.Definition.Id), wave.Boss) ||
            enemies.Count != 4 || ids.Count != 3 || ids.Distinct(StringComparer.Ordinal).Count() != 3) return false;
        var group = new EnemyState[3];
        for (int i = 0; i < group.Length; i++)
        {
            if (!enemies.TryGetValue(ids[i],out var guardian) || guardian.Definition.IsBoss ||
                guardian.Health <= 0 || guardian.Health != guardian.Definition.MaxHealth) return false;
            group[i] = guardian;
        }
        wave.Guardians = group;
        return true;
    }

    public void EndProtectedWave() => protectedWave = null;
    public bool ProtectedWavePassed => protectedWave is {Resolved:true,Failed:false,Defeated:true};
    public bool ProtectedWaveFailed => protectedWave is {Resolved:true,Failed:true};

    private static int LimitProtectedDamage(ProtectedWave wave, EnemyState target, int amount)
    {
        if (!ReferenceEquals(wave.Boss,target) || wave.Resolved && !wave.Failed) return amount;
        // Permit damage again as soon as all three fall, but never skip the actual resolution.
        int floor = wave.Defeated && !wave.Failed ? 1 : wave.Floor;
        return Math.Min(amount,Math.Max(0,target.Health-floor));
    }

    private bool ResolveProtectedWave(EnemyState source, EnemyAttackDefinition attack)
    {
        if (protectedWave is not {Triggered:true,Resolved:false} wave ||
            !ReferenceEquals(wave.Boss,source) || !ReferenceEquals(wave.Judgment,attack)) return false;
        wave.Resolved = true;
        wave.Failed = !wave.Defeated;
        return wave.Failed;
    }

    private void AdvanceGuardJudgment()
    {
        if (protectedWave is {Resolved:false,Defeated:true} wave &&
            wave.Boss.SkillReadyAt.TryGetValue(wave.Judgment.Id,out long ready) && ready > Tick)
            wave.Boss.SkillReadyAt[wave.Judgment.Id] = Tick;
    }
}
