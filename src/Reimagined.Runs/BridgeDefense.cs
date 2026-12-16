namespace Reimagined.Runs;

// Internal, server-authored simulation inputs only. RunId must be fresh on every attempt.
// Objective is the expected current objective, not the next one. Elapsed time is from entry.
public sealed record BridgeEvent(string RunId, int Objective, string Kind, int ElapsedSeconds,
    bool AlliesAlive = true, int EnemyBase = 0);

/// <summary>
/// Offline 70127 simulation. The order and phase boundaries are a replay hypothesis based on
/// InstanceContentTextData 34801-34806 and 34808-34810, not measured director transitions.
/// 34827-34828 describe the loss of two barriers. Engaging the dragon does not imply repelling
/// it, and ending the evasion window does not require a successful dodge. Wave completion is
/// a server observation. No enemy counts, HP, placements or barrier damage are inferred.
/// </summary>
public sealed record BridgeDefense(string RunId, int Objective, int ElapsedSeconds, bool Won, bool Failed)
{
    public const int QuestId = 70127;
    public const int InstanceContent = 5063;
    public const int Cfc = 885;
    public const int Territory = 1068;
    public const int TimeLimitSeconds = 60 * 60;
    // Appearance candidate only (model 3311, radius 30). No Level placement in 1068.
    // BNpcName 3330 is supported by objective 34810, but its base binding is unverified.
    public const int CandidateDragonBase = 14943;

    public static BridgeDefense Start(string runId)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(runId);
        return new(runId, 34801, 0, false, false);
    }

    public BridgeDefense? Step(BridgeEvent e)
    {
        if (e is null || Won || Failed || string.IsNullOrWhiteSpace(RunId) || e.RunId != RunId ||
            e.Objective != Objective || Objective is < 34801 or 34807 or > 34810 ||
            ElapsedSeconds < 0 || e.ElapsedSeconds < ElapsedSeconds)
            return null;

        // Defeat takes precedence even if an apparent final kill arrives on the same tick.
        var current = this with { ElapsedSeconds = e.ElapsedSeconds };
        if (!e.AlliesAlive || e.ElapsedSeconds >= TimeLimitSeconds || e.Kind == "defeat")
            return current with { Failed = true };

        // A repeated wave or dragon event from an earlier phase cannot satisfy a later one.
        // No single actor death (including base 9020) may count as an entire wave.
        return (Objective, e.Kind, e.EnemyBase) switch
        {
            (34801 or 34803 or 34805, "wave-cleared", 0) => current with { Objective = Objective + 1 },
            (34802 or 34804, "dragon-engaged", 0) => current with { Objective = Objective + 1 },
            (34806, "barrier-held", 0) => current with { Objective = 34808 },
            (34808, "evasion-ended", 0) => current with { Objective = 34809 },
            (34809, "regrouped", 0) => current with { Objective = 34810 },
            (34810, "dragon-defeated", CandidateDragonBase) => current with { Won = true },
            _ => null
        };
    }
}
