using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // A receipt is minted only for a successful one-shot claim on a real TakeDefeats result.
    // Only selected original actors and currently watched field targets need claims.
    internal Func<int,int,int,int,bool>? WatchesWild { get; init; }
    private sealed class ExpansionClaim(FieldWorlds source, Session visit, FieldDeath original, int subdueItem)
    {
        private readonly WeakReference<FieldWorlds> host = new(source);
        private readonly WeakReference<Session> session = new(visit);
        private readonly string character = visit.Id;
        private readonly FieldKillView kill = original.Kill;
        private readonly FieldSpawn spawn = original.Spawn;
        private readonly int generation = original.Kill.Generation;
        private int used; // 0 issued, -1 confirmed and awaiting item, 1 redeemed
        internal bool Held => Volatile.Read(ref used) == -1;
        internal FieldDeath Death => new(new FieldDeath(kill,spawn),this);

        private bool Current(string id, FieldDeath death) =>
            id == character && ReferenceEquals(death.Kill,kill) && ReferenceEquals(death.Spawn,spawn) &&
            kill.Generation == generation && host.TryGetTarget(out var fields) && session.TryGetTarget(out var live) &&
            fields.sessions.TryGetValue(id,out var current) && ReferenceEquals(live,current) &&
            ExpansionCandidate(current,death);

        // Equality also compares the private claim in the record struct.
        internal bool Hold(string id, FieldDeath death, int item) =>
            item > 0 && item == subdueItem && Death == death && Current(id,death) &&
            Interlocked.CompareExchange(ref used,-1,0) == 0;

        internal bool TryTake(string id, FieldDeath death, out string receipt) =>
            TryTakeExpansionDeath(id,death,0,out receipt);

        internal bool TryTakeExpansionDeath(string id, FieldDeath death, int item, out string receipt)
        {
            receipt = string.Empty;
            int expected = item == 0 ? 0 : -1;
            if (item != subdueItem || !Current(id,death) ||
                Interlocked.CompareExchange(ref used,1,expected) != expected) return false;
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

        // A trigger binds the exact host-created actor for the life of its quest step.
        // Check both on issue and on consumption. Never accept a retired placement.
        if (session.QuestTriggers is { } triggers && triggers.Placed.TryGetValue(spawn, out var active))
            return active.Original && session.Battle is null && session.Territory.Map.Kind == "field" &&
                session.ById.TryGetValue(spawn.Id, out var placed) && ReferenceEquals(active.Actor, placed) &&
                ReferenceEquals(placed.Spawn, spawn) && placed.QuestKey is { } key &&
                session.QuestMonsters.TryGetValue(key, out var current) && ReferenceEquals(current, placed) &&
                placed.Generation == kill.Generation && placed.State == MonsterState.Dead && placed.Health == 0;

        if (spawn.IsExpansionObservation)
            return session.Battle==null && session.Territory.Map.Kind=="field" &&
                session.ById.TryGetValue(spawn.Id,out var wild) && ReferenceEquals(wild.Spawn,spawn) &&
                wild.QuestKey==null && wild.Generation==kill.Generation &&
                wild.State==MonsterState.Dead && wild.Health==0;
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
            if (death.Spawn.IsExpansionObservation && WatchesWild?.Invoke(death.Kill.TerritoryId,
                death.Spawn.BNpcBaseId,death.Spawn.BNpcNameId,death.Spawn.Level)!=true) continue;
            if (ExpansionCandidate(visit,death))
            {
                TriggeredQuestActor? target = null;
                if (visit.QuestTriggers is {} pool && pool.Placed.TryGetValue(death.Spawn, out var placed) &&
                    placed.Spawn.SubdueItem > 0)
                {
                    if (placed.SubdueClaim != null) continue;
                    target = placed;
                }
                var claim = new ExpansionClaim(this,visit,death,target?.Spawn.SubdueItem ?? 0);
                if (target != null) target.SubdueClaim = claim;
                deaths[i] = new FieldDeath(death,claim);
            }
        }
    }

    internal static QuestOutcome? TakeWildDefeat(RunService runs, Operation op, FieldDeath death)
    {
        var (kill,spawn)=death;
        if (!spawn.IsExpansionObservation || !TryTakeExpansionDeath(op.CharacterId,death,out var receipt))
        {
            Console.WriteLine($"WILD_REJECT {spawn.Id}: unavailable or spent death");
            return null;
        }
        if(FieldCollection.Find(kill.TerritoryId,spawn.BNpcBaseId,kill.BNpcNameId,kill.Level,0)!=null)
            return runs.CollectFieldItem(op,kill.TerritoryId,spawn.BNpcBaseId,kill.BNpcNameId,kill.Level,
                spawn.InstanceId,kill.Generation,0,receipt);
        var active=runs.ActiveWild(op,kill.TerritoryId,spawn.BNpcBaseId,kill.BNpcNameId,kill.Level);
        if (active==null) return null;
        return runs.WildDefeat(op,active.Id,active.Seq,kill.TerritoryId,spawn.InstanceId,
            spawn.BNpcBaseId,kill.BNpcNameId,kill.Level,kill.Generation,receipt);
    }

    internal static QuestOutcome? TakeBatchDefeat(RunService runs, Operation op, FieldDeath death, int id, int seq, int row)
    {
        var (kill,spawn)=death;
        if (spawn.InstanceId!=row || spawn.GroupId!=$"quest.{id}" ||
            !spawn.Id.StartsWith($"qq{id}.{seq}.{row}.",StringComparison.Ordinal) ||
            !TryTakeExpansionDeath(op.CharacterId,death,out var receipt)) return null;
        return runs.BatchDefeat(op,id,seq,kill.TerritoryId,row,spawn.BNpcBaseId,kill.BNpcNameId,kill.Level,receipt);
    }

    // Copies of a genuine value share the one-use claim. Rebuilding a value from the two
    // references cannot recreate the private claim. No session registry or account-derived id.
    internal static bool TryTakeExpansionDeath(string characterId, FieldDeath death, out string receipt) =>
        death.TryClaim(characterId,out receipt);
}