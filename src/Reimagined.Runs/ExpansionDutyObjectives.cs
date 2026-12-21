namespace Reimagined.Runs;

// Only a server controller can supply these observations. No network action
// translates a player-supplied objective, area, death or result into one.
public sealed record ExpansionDutyEvent(int Instance,int Zone,int Content,int Objective,
    int Name=0,int Base=0,long Placement=0);

public sealed record ExpansionDutyRegistration(string Token,int Instance,bool Returned=false);

public sealed partial class DutySession
{
    // Verified ContentTodo order, not the order in the candidate's midBosses.
    // No actor placement is inferred here. A registered field plan must supply it.
    private sealed record Encounter(int First,(int Name,int Base)[] Bosses);
    private static readonly Dictionary<int,Encounter> Encounters=new()
    {
        [844]=new(32800,[(11241,14457),(11239,14444),(11238,14017)]),
        [896]=new(35221,[(11992,15614),(10308,14705),(11995,15074)]),
        [824]=new(38100,[(12699,16729),(12703,16733),(12705,16735)])
    };

    private sealed record Enrolment(ExpansionDutySteps Route,string Token,string Owner,string Character,
        DutySlot[] Slots,long[] Placements);
    private Enrolment? expansion;
    public int ExpansionObjectives { get; private set; }
    public static bool HasExpansionObjectives(int cfc)=>Encounters.ContainsKey(cfc);
    internal bool ExpansionRosterCurrent => expansion is {} e && HasFullParty() &&
        e.Slots.SequenceEqual(Party.OrderBy(s=>s.Slot));

    internal bool CanEnrol(ExpansionDutySteps route)
    {
        if (!ExpansionDutySteps.Enabled || !Encounters.TryGetValue(route.Cfc,out var order) ||
            Phase!=DutyPhase.Registered || expansion!=null || Instance<=0 || ExpansionObjectives!=0 ||
            Duty.Cfc!=route.Cfc || Duty.Territory!=route.Zone || Duty.InstanceContentRow!=route.Content ||
            Duty.UnlockQuest!=route.Quest || Duty.TotalPlayers!=route.Party || !HasFullParty() ||
            Launch.Territory!=route.EntryZone || Duty.Bosses.Count!=3 || BossesDown.Count!=0 ||
            order.Bosses[2]!=(route.FinalName,route.FinalBase)) return false;
        var placements=new HashSet<long>();
        for(int i=0;i<3;i++)
        {
            var b=Duty.Bosses[i];
            if(b.Role!=(i==2?"final":"mid") || b.RequiredSpawn is not {} spawn ||
                spawn.Instance<=0 || !placements.Add(spawn.Instance) ||
                order.Bosses[i]!=(b.BNpcNameId,spawn.Base)) return false;
        }
        return true;
    }

    internal void Enrol(ExpansionDutySteps route,Operation op,string token) =>
        expansion=new(route,token,op.OwnerId,op.CharacterId,Party.OrderBy(s=>s.Slot).ToArray(),
            Duty.Bosses.Select(b=>b.RequiredSpawn!.Value.Instance).ToArray());

    internal bool Enrolled(Operation op,ExpansionDutySteps route,ExpansionDutyRegistration? proof) =>
        expansion is {} e && e.Route==route && e.Owner==op.OwnerId && e.Character==op.CharacterId &&
        proof is {Returned:false} && proof.Token==e.Token && proof.Instance==Instance && ExpansionRosterCurrent;

    // An area and its following boss are different objectives. A generic
    // BossDown call or an unbound actor with the same name never clears a room.
    public bool ObserveExpansion(ExpansionDutyEvent fact)
    {
        if (!ExpansionDutySteps.Enabled || expansion is not {} e || !ExpansionRosterCurrent ||
            Phase!=DutyPhase.Entered || Instance!=fact.Instance || e.Route.Zone!=fact.Zone ||
            fact.Content!=e.Route.Content || ExpansionObjectives is <0 or >=6 ||
            !Encounters.TryGetValue(e.Route.Cfc,out var order) || fact.Objective!=order.First+ExpansionObjectives)
            return false;
        int i=ExpansionObjectives/2;
        if(ExpansionObjectives%2==0)
        {
            if(fact.Placement!=0 || fact.Name!=0 || fact.Base!=0) return false;
        }
        else
        {
            if(order.Bosses[i]!=(fact.Name,fact.Base) || fact.Placement!=e.Placements[i] ||
                Duty.Bosses.Count!=3 || Duty.Bosses[i] is not {RequiredSpawn:{} spawn} b ||
                b.BNpcNameId!=fact.Name || b.Role!=(i==2?"final":"mid") ||
                spawn!=(fact.Placement,fact.Base) || !BossesDown.Add(fact.Name)) return false;
        }
        ExpansionObjectives++;
        return true;
    }

    // The final body's death by itself is not a result. Require a separate
    // director confirmation from the registered session after all six events.
    private bool ConfirmExpansion(int instance,int zone,int content)
    {
        if (!ExpansionDutySteps.Enabled || expansion is not {} e || !ExpansionRosterCurrent ||
            Phase!=DutyPhase.Entered || ExpansionObjectives!=6 || Instance!=instance ||
            e.Route.Zone!=zone || e.Route.Content!=content ||
            !BossesDown.SetEquals(Encounters[e.Route.Cfc].Bosses.Select(b=>b.Name))) return false;
        Phase=DutyPhase.Cleared;
        return true;
    }
}
