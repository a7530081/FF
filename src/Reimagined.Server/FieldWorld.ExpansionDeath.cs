namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // A receipt is minted only for a successful one-shot claim on a real TakeDefeats result.
    // Ordinary kills keep the two-argument FieldDeath constructor and allocate no claim object.
    private sealed class ExpansionClaim(FieldWorlds source, Session visit, FieldDeath original)
    {
        private readonly WeakReference<FieldWorlds> host = new(source);
        private readonly WeakReference<Session> session = new(visit);
        private readonly string character = visit.Id;
        private readonly FieldKillView kill = original.Kill;
        private readonly FieldSpawn spawn = original.Spawn;
        private readonly int generation = original.Kill.Generation;
        private int used;

        internal bool TryTake(string id, FieldDeath death, out string receipt)
        {
            receipt = string.Empty;
            if (id != character || !ReferenceEquals(death.Kill,kill) || !ReferenceEquals(death.Spawn,spawn) ||
                kill.Generation != generation || !host.TryGetTarget(out var fields) || !session.TryGetTarget(out var live) ||
                !fields.sessions.TryGetValue(id,out var current) || !ReferenceEquals(live,current) ||
                !ExpansionCandidate(current,death) || Interlocked.CompareExchange(ref used,1,0) != 0)
                return false;
            receipt = Guid.NewGuid().ToString("N");
            return true;
        }
    }

    private static bool ExpansionCandidate(Session session, FieldDeath death)
    {
        var (kill,spawn) = death;
        if (kill.TerritoryId != session.Territory.Map.TerritoryId || kill.MonsterId != spawn.Id ||
            kill.BNpcNameId != spawn.BNpcNameId || kill.Level != spawn.Level || kill.Name != spawn.Name ||
            kill.Generation < 0 || kill.Tick <= 0) return false;
        bool supply = kill.TerritoryId == 397 && IsConfirmedSupplyDeath(death);
        bool patrol = kill.TerritoryId == 401 && spawn.BNpcBaseId is 4380 or 4381 or 4382 &&
            spawn.GroupId == "quest.67128" && spawn.Id.StartsWith("qq67128.2.",StringComparison.Ordinal);
        if (!supply && !patrol) return false;

        // Quest actors may already have been retired by the quest update that preceded the diff.
        // A replacement actor or a later ambient respawn must not inherit an earlier death.
        return session.ById.TryGetValue(spawn.Id,out var actor)
            ? ReferenceEquals(actor.Spawn,spawn) && actor.Generation == kill.Generation && actor.State == MonsterState.Dead
            : patrol;
    }

    private void MarkExpansionDeaths(Session visit, FieldDeath[] deaths)
    {
        for (int i=0; i<deaths.Length; i++)
        {
            var death = deaths[i];
            if (ExpansionCandidate(visit,death))
                deaths[i] = new FieldDeath(death,new ExpansionClaim(this,visit,death));
        }
    }

    // Copies of a genuine value share the one-use claim. Rebuilding a value from the two
    // references cannot recreate the private claim. No session registry or account-derived id.
    internal static bool TryTakeExpansionDeath(string characterId, FieldDeath death, out string receipt) =>
        death.TryClaim(characterId,out receipt);
}