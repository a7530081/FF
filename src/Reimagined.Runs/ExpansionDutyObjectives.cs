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
    // Zero denotes an actor-only death, never a wildcard or a client objective.
    // Trials have one death. 171 has three clears, 692 has a non-contiguous final.
    private sealed record Encounter(int[] Events,(int Name,int Base)[] Bosses)
    {
        public bool Death(int index)=>Events.Length==Bosses.Length || index%2==1;
        public int Actor(int index)=>Events.Length==Bosses.Length ? index : index/2;
    }
    private static readonly Dictionary<int,Encounter> Encounters=new()
    {
        [171]=new([12400,12401,12402],[(4943,5627),(4952,5468),(4954,15639)]),
        [182]=new([13000,13001,13002,13003,13004,0],[(5265,6043),(5269,6047),(5272,6050)]),
        [219]=new([14000,14001,14002,14003,14004,0],[(5560,6456),(5562,6458),(5564,6461)]),
        [789]=new([30200,30201,30202,30203,30204,30205],[(10717,13288),(10718,13289),(10719,13291)]),
        [657]=new([0],[(8361,10221)]),
        [676]=new([22100,22101,22102,22103,22104,22105],[(8299,10122),(8300,10123),(8301,10124)]),
        [692]=new([23400,23401,23402,23403,23404,23418],[(9041,11290),(9044,11268),(9046,11283)]),
        [714]=new([24100,24101,24102,24103,24104,24105],[(9260,11481),(9263,11518),(9264,11519)]),
        [746]=new([25900,25901,25902,25903,25904,25905],[(9735,12300),(9738,12415),(9741,12299)]),
        [777]=new([25100,25101,25102,25103,25104,25105],[(10075,12649),(10076,12716),(10077,12650)]),
        [787]=new([30300,30301,30302,30303,30304,30305],[(10396,13091),(10398,13349),(10399,13450)]),
        [832]=new([0],[(12854,16661)]),
        [844]=new([32800,32801,32802,32803,32804,32805],[(11241,14457),(11239,14444),(11238,14017)]),
        [896]=new([35221,35222,35223,35224,35225,35226],[(11992,15614),(10308,14705),(11995,15074)]),
        [824]=new([38100,38101,38102,38103,38104,38105],[(12699,16729),(12703,16733),(12705,16735)]),
    };

    internal bool ExpansionComplete => expansion is {} e &&
        Encounters.TryGetValue(e.Route.Cfc,out var order) && ExpansionObjectives==order.Events.Length &&
        BossesDown.SetEquals(order.Bosses.Select(b=>b.Name));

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
            Launch.Territory!=route.EntryZone || Duty.Bosses.Count!=order.Bosses.Length || BossesDown.Count!=0 ||
            (route.FinalName!=0 && order.Bosses[^1]!=(route.FinalName,route.FinalBase))) return false;
        var placements=new HashSet<long>();
        for(int i=0;i<order.Bosses.Length;i++)
        {
            var b=Duty.Bosses[i];
            if(b.Role!=(i==order.Bosses.Length-1?"final":"mid") || b.RequiredSpawn is not {} spawn ||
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
            fact.Content!=e.Route.Content ||
            !Encounters.TryGetValue(e.Route.Cfc,out var order) || ExpansionObjectives>=order.Events.Length ||
            fact.Objective!=order.Events[ExpansionObjectives])
            return false;
        int i=order.Actor(ExpansionObjectives);
        if(!order.Death(ExpansionObjectives))
        {
            if(fact.Placement!=0 || fact.Name!=0 || fact.Base!=0) return false;
        }
        else
        {
            if(order.Bosses[i]!=(fact.Name,fact.Base) || fact.Placement!=e.Placements[i] ||
                Duty.Bosses.Count!=order.Bosses.Length || Duty.Bosses[i] is not {RequiredSpawn:{} spawn} b ||
                b.BNpcNameId!=fact.Name || b.Role!=(i==order.Bosses.Length-1?"final":"mid") ||
                spawn!=(fact.Placement,fact.Base) || !BossesDown.Add(fact.Name)) return false;
        }
        ExpansionObjectives++;
        return true;
    }

    // The final body's death by itself is not a result. Require a separate
    // director confirmation from the registered session after all required events.
    private bool ConfirmExpansion(int instance,int zone,int content)
    {
        if (!ExpansionDutySteps.Enabled || expansion is not {} e || !ExpansionRosterCurrent ||
            Phase!=DutyPhase.Entered || !ExpansionComplete || Instance!=instance ||
            e.Route.Zone!=zone || e.Route.Content!=content) return false;
        Phase=DutyPhase.Cleared;
        return true;
    }
}
