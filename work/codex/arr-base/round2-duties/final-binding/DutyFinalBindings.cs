namespace Reimagined.Runs;

/// <summary>Resolved by the authoritative field host from its own object, never a client payload or Name alone.</summary>
public readonly record struct DutyPlacedEnemy(int Name, int Base, int Placement);

public static class DutyFinalBindings
{
    private static (int Territory, DutyPlacedEnemy Boss)? For(int cfc) => cfc switch
    {
        6 => (1040, new(422, 14504, 3632938)),
        8 => (1041, new(1279, 14533, 3977791)),
        11 => (1042, new(1680, 1455, 4001014)),
        57 => (1046, new(1801, 246, 4039257)),
        _ => null
    };

    /// <summary>The field must really have registered the matching territory and loaded exactly one final placement.</summary>
    public static bool CanRegister(DutyDef duty, int loadedTerritory, IEnumerable<DutyPlacedEnemy> loaded)
    {
        var entry = For(duty.Cfc);
        if (entry is not { } match || duty.Territory != match.Territory || loadedTerritory != match.Territory)
            return false;
        var finals = duty.Bosses.Where(b => b.Role == "final").ToList();
        return finals.Count == 1 && finals[0].BNpcNameId == match.Boss.Name
            && loaded.Count(s => s.Placement == match.Boss.Placement) == 1 && loaded.Contains(match.Boss);
    }

    /// <summary>Call on the field's confirmed death only. The source session is attached by the host at spawn.</summary>
    public static bool CreditDeath(DutySession current, DutySession source, int territory, DutyPlacedEnemy defeated)
    {
        if (!ReferenceEquals(current, source) || current.Phase != DutyPhase.Entered
            || current.Duty.Territory != territory || For(current.Duty.Cfc) is not { } match
            || territory != match.Territory || defeated != match.Boss)
            return false;
        return current.BossDown(defeated.Name) is null && current.Phase == DutyPhase.Cleared;
    }
}
