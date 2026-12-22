namespace Reimagined.Runs;

// 5010000 and 5020000 are different listener events. A CFC on this route
// describes what to play, never a required historical clear or proof of victory.
// Reproduce the numeric rows with expansion-duty/step_pairs.py --cs.
public sealed record ExpansionDutySteps(int Quest,int Seq,int Cfc,int Content,int Zone,int Party,
    int EntryZone,int EntryLevel,int Object,int Handler,int Option,int Guide,int GuideCount,
    int ClearLevel,int ClearSlot,int ReturnLevel,int ReturnZone,int ReturnSlot,int NeedsSeqZero,
    int Receiver,int ReportLevel,int ReportScene,int FinalName,int FinalBase)
{
    private static readonly ExpansionDutySteps[] Pairs =
    [
        new(67780, 5, 171, 44, 1112, 4, 400, 6275905, 2006982, 853292, 0, 1900653, 1, 6276256, 12, 6385477, 400, 16, 1, 1017011, 6276424, 21, 0, 0),
        new(67878, 3, 182, 46, 1113, 4, 155, 6445302, 2007427, 853314, 0, 1900660, 1, 6445578, 7, 6445303, 155, 11, 1, 1017724, 6432931, 16, 0, 0),
        new(67890, 6, 219, 48, 1114, 4, 152, 6487393, 2007503, 853348, 0, 1900675, 1, 6740372, 21, 10181408, 152, 24, 1, 1018026, 6471034, 29, 5564, 6461),
        new(68680, 2, 585, 63, 1173, 4, 614, 7603507, 2009596, 853848, 0, 1900730, 1, 7604054, 11, 7592969, 759, 19, 1, 1026268, 7592887, 21, 0, 0),
        new(68836, 4, 676, 72, 837, 4, 813, 7929698, 2009808, 853991, 0, 1900745, 1, 7934299, 6, 7929697, 813, 11, 0, 1029846, 7929693, 13, 8301, 10124),
        new(68856, 2, 657, 20062, 845, 8, 816, 7935424, 2009841, 854019, 0, 1900751, 2, 7935427, 2, 7935425, 816, 4, 0, 1029583, 7924194, 8, 0, 0),
        new(69210, 2, 692, 73, 884, 4, 813, 8132066, 2010808, 854172, 0, 1900759, 1, 8132178, 9, 8136666, 813, 14, 1, 1032451, 8227883, 16, 0, 0),
        new(69305, 2, 714, 74, 898, 4, 814, 8260764, 2010952, 854212, 0, 1900760, 1, 8260776, 7, 9976027, 918, 14, 1, 1032549, 8270118, 20, 9264, 11519),
        new(69547, 4, 746, 76, 933, 4, 399, 8538323, 2011334, 854301, 0, 1900781, 1, 8538334, 18, 8538315, 399, 25, 1, 1035381, 8538304, 29, 9741, 12299),
        new(69598, 3, 777, 77, 938, 4, 130, 8680737, 2011521, 854316, 0, 1900784, 1, 8698720, 16, 8687723, 130, 24, 1, 1036376, 8680516, 26, 10077, 12650),
        new(69945, 4, 789, 83, 970, 4, 957, 8951468, 2012228, 854519, 0, 1900789, 1, 8951530, 25, 8951507, 963, 40, 0, 1038992, 8951510, 43, 10719, 13291),
        new(69973, 2, 787, 82, 974, 4, 961, 8962246, 2012172, 854435, 0, 1900787, 1, 8962260, 13, 8962250, 961, 25, 1, 1040159, 8962249, 27, 10399, 13450),
        new(70065, 1, 844, 87, 1050, 4, 957, 9160008, 2012839, 854591, 0, 1900808, 1, 9159692, 4, 9170629, 1056, 10, 1, 1039590, 9159686, 13, 11238, 14017),
        new(70210, 3, 896, 89, 1097, 4, 958, 9553503, 2013225, 854656, 0, 1900820, 1, 9564106, 15, 9564110, 1119, 23, 1, 1044270, 9563513, 27, 11995, 15074),
        new(70427, 1, 824, 92, 1193, 4, 1187, 10284570, 2013642, 854744, 0, 1900849, 1, 10332460, 4, 10284580, 1187, 13, 1, 1046864, 10279547, 16, 12705, 16735),
        new(70430, 4, 832, 20093, 1195, 8, 1187, 10285011, 2013643, 854745, 0, 1900854, 1, 10513036, 7, 10285013, 1187, 17, 1, 1046909, 10285004, 20, 0, 0),
    ];

    public static IReadOnlyList<ExpansionDutySteps> Reviewed { get; } = Array.AsReadOnly(Pairs);
    public static ExpansionDutySteps? ForQuest(int id) => Pairs.FirstOrDefault(p=>p.Quest==id);
    internal static bool Enabled => MsqBatchCatalog.Enabled &&
        Environment.GetEnvironmentVariable("OF_EXPANSION_DUTIES")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1";

    internal bool Matches(ExpansionDutyKey k) =>
        k.Quest==Quest && k.Sequence==Seq && k.Cfc==Cfc && k.Instance==Content &&
        k.Territory==Zone && k.Players==Party;

    // Do not infer an item handoff, a missing finish predicate or an
    // alternative menu option from a nearby actor or from the previous quest.
    public bool ReportKnown => Quest is not (69210 or 69973);
    // ReportKnown tracks the native listener predicate. Two verified reward scenes
    // require the server return receipt even though the native trigger is unresolved.
    public bool ServerReport => ReportKnown || (Quest,Receiver,ReportLevel,ReportScene) is
        (69210,1032451,8227883,16) or (69973,1040159,8962249,27);
    public bool CandidateAvailable => Quest!=68680;
    public bool MatchesEntry(int territory,int level,int obj,int handler,int option,int guide) =>
        CandidateAvailable && territory==EntryZone && level==EntryLevel && obj==Object &&
        handler==Handler && option==Option && guide==Guide;

    internal static QuestDef Bind(QuestDef quest,MsqBatchStage[] stages)
    {
        if (!Enabled || !quest.BatchRoute || ForQuest(quest.Id) is not {} p ||
            !p.CandidateAvailable || !p.ServerReport) return quest;
        if (!ExpansionDutyIndex.Keys.Any(p.Matches) || quest.InstanceCfcIds.Count!=0 ||
            p.Seq<1 || stages.Length!=p.Seq+3 ||
            stages.Take(p.Seq).Any(s=>s.Op=="blocked") ||
            stages[p.Seq-1].Sites is not [{Territory:var entry}] || entry!=p.EntryZone ||
            stages[p.Seq] is not {Op:"blocked",Block:"instance-entry",Sites.Count:0} ||
            stages[p.Seq+1] is not {Op:"blocked",Block:"instance-entry",Sites.Count:0} ||
            stages[^1] is not {Seq:255,Op:"complete",Sites:[{Kind:"npc",Actor:var receiver,Instance:var level,
                Territory:var zone,Scenes:[var scene]}]} || receiver!=p.Receiver || level!=p.ReportLevel ||
            zone!=p.ReturnZone || scene!=p.ReportScene) return quest;
        // The wire stages stay blocked. Only the server may consume a director
        // result and the later arrival. Ordinary quest actions cannot do either.
        return quest with
        {
            InstanceCfcIds=[p.Cfc],
            Steps=quest.Steps.Select(s=>s.Seq==p.Seq ? s with {Type="instance-entry",DutyClearCfcId=p.Cfc}
                : s.Seq==p.Seq+1 ? s with {Type="instance-entry",DutyClearCfcId=null} : s).ToArray()
        };
    }

    public bool IsBound(QuestDef? quest) =>
        quest is {BatchRoute:true} && quest.Id==Quest && quest.InstanceCfcIds.SequenceEqual([Cfc]) &&
        quest.Step(Seq) is {Type:"instance-entry",DutyClearCfcId:var id} && id==Cfc &&
        quest.NextSeq(Seq)==Seq+1 && quest.Step(Seq+1) is {Type:"instance-entry",DutyClearCfcId:null} &&
        quest.NextSeq(Seq+1)==255 && quest.Step(255) is {Type:"report",TargetNpcs:[var target]} &&
        target==Receiver && quest.ReceiverTerritory==ReturnZone;
}
