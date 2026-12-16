// Compiled only into the disposable probe. Simulate the missing field XP after 67149.
namespace Reimagined.Runs;
public sealed partial class RunService
{
    public long FieldExperienceAfter67149(Operation op) =>
        store.Mutate(op,new {kind="offline-training-67149",op.CharacterId},state=>
        {
            var c=Own(state,op);
            var log=LogOf(c);
            if(!log.Completed.Contains(67149) || log.Completed.Contains(67150) || log.Active.Count!=0)
                throw new InvalidOperationException("training checkpoint");
            var progress=c.Progress[catalog.ProgressionTrack(c.SelectedJobId)];
            if(progress.Level>=53)return 0L;
            if(progress.Level!=52)throw new InvalidOperationException("unexpected level");
            long amount=CareerExperienceToNext(progress.Level)-progress.Experience;
            if(amount<=0)throw new InvalidOperationException("unexpected experience");
            AddCareerExperience(c,c.SelectedJobId,amount);
            if(progress.Level!=53 || progress.Experience!=0)throw new InvalidOperationException("level transition");
            return amount;
        });
}
