namespace Reimagined.Runs;

// Synthetic copy only. The trusted character is obtained from the service operation.
public sealed partial class RunService
{
    public OptionalQuestEffect? InspectReplay(Operation op,int id,bool enabled=false) =>
        store.Mutate(op,new { kind="inspect-replay",op.CharacterId,id,enabled },state=>
            new ReplayResult(OptionalQuestEffects.FromCareer(Own(state,op),id,enabled))).Effect;

    public sealed record ReplayResult(OptionalQuestEffect? Effect);
}
