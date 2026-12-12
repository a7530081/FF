namespace Reimagined.Runs;

// Included only in the temporary test assembly; operates on a newly created fixture character.
public sealed partial class RunService
{
    public void FixtureSetInitialStage(Operation operation, int? stage) =>
        store.Mutate(operation, new { kind="fixture-init", stage, operation.CharacterId }, state =>
        {
            var career=Own(state,operation);
            var track=catalog.ProgressionTrack(career.SelectedJobId);
            career.Progress[track]=new JobProgress { Level=50 };
            var log=LogOf(career);
            if (log.Active.Count!=0 || log.Completed.Count!=0 || career.RewardedQuestIds.Count!=0)
                throw new InvalidOperationException("fixture requires an unused character");
            if (stage is int seq) log.Active[70058]=new QuestProgress { Seq=seq, Slot=0, AcceptJob=7 };
            return true;
        });

    public (long Experience,bool Paid) FixtureRewardState(Operation op) => store.Read(state =>
    {
        var c=Own(state,op);
        return (c.Progress[catalog.ProgressionTrack(c.SelectedJobId)].Experience,c.RewardedQuestIds.Contains(70058));
    });
}
