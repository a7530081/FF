// Compiled only into the disposable probe. Simulate the missing field XP before a level gate.
namespace Reimagined.Runs;
public sealed partial class RunService
{
    public long FieldExperienceAfter67149(Operation op) => FieldPractice(op,67149,53);
    public long FieldPractice(Operation op,int prior,int level) =>
        store.Mutate(op,new {kind="offline-training",op.CharacterId,prior,level},state=>
        {
            var c=Own(state,op);
            var log=LogOf(c);
            if((prior,level) is not ((67149,53) or (67154,54) or (67168,55) or (67171,56) or (67532,57) or (67190,58)) || !log.Completed.Contains(prior) || log.Completed.Contains(prior==67532?67175:prior+1) || log.Active.Count!=0)
                throw new InvalidOperationException("training checkpoint");
            var progress=c.Progress[catalog.ProgressionTrack(c.SelectedJobId)];
            if(progress.Level>=level)return 0L;
            if(progress.Level!=level-1)throw new InvalidOperationException("unexpected level");
            long amount=CareerExperienceToNext(progress.Level)-progress.Experience;
            if(amount<=0)throw new InvalidOperationException("unexpected experience");
            AddCareerExperience(c,c.SelectedJobId,amount);
            if(progress.Level!=level || progress.Experience!=0)throw new InvalidOperationException("level transition");
            return amount;
        });
}
