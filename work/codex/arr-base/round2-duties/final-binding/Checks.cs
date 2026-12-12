using Reimagined.Runs;
using System.Text.Json;
var root = args.Single();
var duties = DutyCatalog.Load(Path.Combine(root, "data/original-client/duties"));
var quests = QuestCatalog.Load(Path.Combine(root, "selected-native.json"));
var result = new DutyQuestResults(Path.Combine(root, "data/original-client/duties/result-contracts"));
void Check(bool value) { if(!value) throw new InvalidDataException(); }
foreach(var (cfc, zone, qid, seq, right, wrong) in new[] {
    (6,1040,66337,2,new DutyPlacedEnemy(422,14504,3632938),new DutyPlacedEnemy(422,255,99999)),
    (8,1041,66368,3,new DutyPlacedEnemy(1279,14533,3977791),new DutyPlacedEnemy(1279,429,3977798)),
    (11,1042,66488,3,new DutyPlacedEnemy(1680,1455,4001014),new DutyPlacedEnemy(1680,434,4270034)),
    (57,1046,66393,2,new DutyPlacedEnemy(1801,246,4039257),new DutyPlacedEnemy(1801,434,4145900))
}) {
    var d = duties.Duties[cfc];
    var q = quests.Find(qid)!;
    DutySession Create() => new(d, 1, DutyParty.Plan(d.TotalPlayers,"tank")!, (132,1,2,3,4));
    var session = Create();
    var other = Create();
    Check(!DutyFinalBindings.CanRegister(d,zone,[]));
    Check(!DutyFinalBindings.CanRegister(d,zone,[wrong]));
    Check(!DutyFinalBindings.CanRegister(d,zone,[right,right]));
    Check(!DutyFinalBindings.CanRegister(d,zone,[right,wrong with { Placement=right.Placement }]));
    Check(!DutyFinalBindings.CanRegister(d,zone+1,[right]));
    Check(DutyFinalBindings.CanRegister(d,zone,[wrong,right]));
    Check(!DutyFinalBindings.CreditDeath(session,session,zone,right));
    Check(session.Enter(0) is null);
    var log=new ClientQuestLog();
    var progress=new QuestProgress{Seq=seq};
    log.Active.Add(qid,progress);
    foreach(var falseId in new[]{wrong,right with { Base=435 },right with { Base=9020 },right with { Placement=0 },right with { Name=0 }})
        Check(!DutyFinalBindings.CreditDeath(session,session,zone,falseId));
    Check(!DutyFinalBindings.CreditDeath(session,session,zone+1,right));
    Check(!DutyFinalBindings.CreditDeath(session,other,zone,right));
    Check(result.Apply(quests,log,session,zone).Count==0);
    Check(DutyFinalBindings.CreditDeath(session,session,zone,right));
    Check(!DutyFinalBindings.CreditDeath(session,session,zone,right));
    Check(result.Apply(quests,log,session,zone).Count==1 && progress.Seq==q.NextSeq(seq));
    Check(result.Apply(quests,log,session,zone).Count==0);
    Check(session.Leave() is null && session.Launch==(132,1d,2d,3d,4d));
    Console.WriteLine($"{cfc} {right} Q{qid} {seq}->{progress.Seq} exactly once");
}
var haukke=duties.Duties[6];
Check(!DutyFinalBindings.CanRegister(haukke,1040,[new(422,255,3632938),new(422,14504,3632938)]));
Console.WriteLine("6 conflicting historical/current bases, admission refused");
