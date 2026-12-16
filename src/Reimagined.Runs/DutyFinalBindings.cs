namespace Reimagined.Runs;

public readonly record struct DutyPlacedEnemy(int Name,int Base,int Placement);

/// Offline proposal. Only the authoritative field host can attest an exact, unique loaded instance.
/// No registration by default. CFC 6, 8 and 57 have no executable binding.
public sealed class DutyFinalBindings
{
    private readonly DutySession source;
    private readonly DutyPlacedEnemy target;
    private bool used;
    private DutyFinalBindings(DutySession session,DutyPlacedEnemy actor)
    {
        source=session;
        target=actor;
    }

    public static DutyFinalBindings? TryBind(DutySession current,int territory,
        IEnumerable<DutyPlacedEnemy> loaded,bool hostConfirmed=false,bool enabled=false)
    {
        if(!enabled || !hostConfirmed || current.Phase!=DutyPhase.Entered ||
           current.Duty.Cfc!=11 || current.Duty.Territory!=1042 || territory!=1042)
            return null;
        var expected=new DutyPlacedEnemy(1680,1455,4001014);
        var finals=current.Duty.Bosses.Where(b=>b.Role=="final").ToArray();
        if(finals.Length!=1 || finals[0].BNpcNameId!=expected.Name ||
           finals[0].RequiredSpawn!=(expected.Placement,expected.Base)) return null;
        var at=loaded.Where(a=>a.Placement==expected.Placement).Take(2).ToArray();
        return at.Length==1 && at[0]==expected ? new(current,expected) : null;
    }

    public bool CreditDeath(DutySession current,DutySession origin,int territory,
        DutyPlacedEnemy actor,bool confirmedDeath=false)
    {
        lock(this)
        {
            if(!confirmedDeath || used || current!=source || origin!=source ||
               current.Phase!=DutyPhase.Entered || territory!=source.Duty.Territory || actor!=target)
                return false;
            used=true;
            return current.BossDown(actor.Name,actor.Placement,actor.Base) is null && current.Phase==DutyPhase.Cleared;
        }
    }
}
