using System.Linq;

namespace Reimagined.Runs;

public sealed partial class RunService
{
    public void PriorForReplay(Operation op, int[] prior) =>
        store.Mutate(op,new { kind="prior",op.CharacterId,prior }, state=>{
            var career=Own(state,op);
            var log=LogOf(career);
            if(log.Active.Any() || log.Completed.Any() || career.RewardedQuestIds.Any())
                throw new InvalidOperationException("requires a fresh isolated fixture");
            career.UnlockedJobs.Add("PLD");
            career.SelectedJobId="PLD";
            career.Progress[catalog.ProgressionTrack("PLD")]=new JobProgress{Level=60};
            log.Completed.UnionWith(prior);
            return true;
        });
}
