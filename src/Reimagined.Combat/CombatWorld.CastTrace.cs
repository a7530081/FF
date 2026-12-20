namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // Separate from events, snapshots and diagnostics sent to a client.
    // No callback, file, actor ID or caller-supplied text crosses this boundary.
    public readonly record struct CastInterruption(
        long Sequence, long Tick, string InstanceId, int ActionId, string Caster, int? TargetSlot,
        long StartedAt, long ResolvesAt, string Reason, string Cause, int InterruptingActionId);

    private CastTrace? castTrace;

    /// <summary>Opt-in for a single offline field check. No automatic host activation.</summary>
    public bool EnableCastTraceForCheck()
    {
        if (Environment.GetEnvironmentVariable("OF_OFFLINE_CAST_TRACE")!="1") return false;
        castTrace ??= new();
        return true;
    }

    public void DisableCastTraceForCheck() => castTrace=null;

    /// <summary>Like EventsSince but with an independent cursor and no network events.</summary>
    public void CastTraceSince(long after,List<CastInterruption> into)
    {
        into.Clear();
        castTrace?.Read(after,into);
    }

    private sealed class CastTrace
    {
        private const int Capacity=128;
        private readonly CastInterruption[] entries=new CastInterruption[Capacity];
        private long count;

        public void Read(long after,List<CastInterruption> into)
        {
            for (long i=Math.Max(Math.Max(0,after),count-Capacity);i<count;i++)
                into.Add(entries[(int)(i%Capacity)]);
        }

        // Only field placement keys m<territory>.<instance>. Never store actor
        // names, character IDs, encounter strings, or the raw removal reason.
        private static bool Placement(string id)
        {
            int dot=id.IndexOf('.');
            if (dot<2 || dot>11 || dot==id.Length-1 || id.Length>31 || id[0]!='m') return false;
            for (int i=1;i<id.Length;i++)
                if (i!=dot && !char.IsAsciiDigit(id[i])) return false;
            return true;
        }

        public void Capture(CombatWorld world,EnemyState enemy,string reason,string cause,int interruptingAction=0)
        {
            if (world.encounterId!=OpenFieldEncounterId || enemy.Telegraph is not {} warning ||
                enemy.PendingAttack is not {} action || !Placement(warning.EnemyId) ||
                warning.EnemyId!=enemy.Definition.Id || warning.AttackId!=action.Id) return;
            int? target=enemy.AttackTargetId is {} id && world.actors.TryGetValue(id,out var actor)
                ? actor.PartySlot : null;
            entries[(int)(count%Capacity)]=new(count+1,world.Tick,warning.InstanceId,action.ActionId,
                warning.EnemyId,target,warning.StartedAt,warning.ResolvesAt,reason,cause,interruptingAction);
            count++;
        }
    }
}
