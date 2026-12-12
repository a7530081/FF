namespace Reimagined.Runs;

// Creates only the job and prior-history conditions of a fresh synthetic veteran.
public sealed partial class RunService
{
    public void FixtureVeteran(Operation op,bool prior,int level=60) =>
        store.Mutate(op,new { kind="talk-fixture",op.CharacterId,prior,level },state=>{
            var career=Own(state,op);
            var log=LogOf(career);
            if(log.Active.Count!=0 || log.Completed.Count!=0 || career.RewardedQuestIds.Count!=0)
                throw new InvalidOperationException("synthetic character must be unused");
            career.UnlockedJobs.Add("PLD");
            career.SelectedJobId="PLD";
            career.Progress[catalog.ProgressionTrack("PLD")]=new JobProgress{Level=level};
            if(prior)log.Completed.Add(67205);
            return true;
        });
}
