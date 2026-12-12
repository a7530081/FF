using System.Text.Json;
using Reimagined.Runs;

var root=Path.GetFullPath(args[0]);
var source=Path.Combine(root,$"data/original-client/proposals/{args[1]}-duties");
var dir=Path.Combine(source,"result-contracts");
var rules=new DutyQuestResults(dir);
var actual=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"));
var quests=QuestCatalog.Load(Path.Combine(root,"selected.json"));
int positives=0,negatives=0;
int count=Directory.GetFiles(dir,"*.json").Length;
foreach(var f in Directory.GetFiles(dir,"*.json")) {
    using var rule=JsonDocument.Parse(File.ReadAllBytes(f));
    var r=rule.RootElement;
    int cfc=r.GetProperty("cfc").GetInt32(),zone=r.GetProperty("territory").GetInt32(),qid=r.GetProperty("quest").GetInt32();
    var q=quests.Find(qid) ?? throw new InvalidDataException();
    var seq=r.GetProperty("clearSequence")[0].GetInt32();
    using var data=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(source,$"duties/cfc-{cfc}.json")));
    var d=data.RootElement.GetProperty("duty");
    if(d.GetProperty("territoryType").GetInt32()!=zone || r.GetProperty("registered").GetBoolean() || actual.Duties.ContainsKey(cfc))throw new InvalidDataException();
    // A synthetic fixture drives the result phase; it supplies no boss identity or real-world victory evidence.
    var def=new DutyDef(cfc,d.GetProperty("tcName").GetString()!,zone,r.GetProperty("partySize").GetInt32(),1,1,10,0,[new DutyBoss("final",1,"fixture")],[],null,null,0);
    foreach(var step in q.Steps) {
        var log=new ClientQuestLog();
        var progress=new QuestProgress{Seq=step.Seq};
        log.Active.Add(qid,progress);
        var session=new DutySession(def,1,[],(132,10,20,30,1));
        session.Enter(0);
        if(rules.Apply(quests,log,session,zone).Count!=0)throw new Exception("premature");
        session.BossDown(1);
        if(rules.Apply(quests,log,session,zone+10000).Count!=0)throw new Exception("wrong zone");
        bool expected=step.Seq==seq;
        bool credited=rules.Apply(quests,log,session,zone).Count==1;
        if(credited!=expected || progress.Seq!=(expected?q.NextSeq(seq):step.Seq))throw new Exception($"wrong stage {cfc}/{step.Seq}");
        if(expected)positives++;else negatives++;
        if(rules.Apply(quests,log,session,zone).Count!=0)throw new Exception("duplicate");
        session.Leave();
        if(rules.Apply(quests,log,session,zone).Count!=0 || session.Launch!=(132,10d,20d,30d,1d))throw new Exception("leave");
    }
    Console.WriteLine($"{cfc} Q{qid} {seq}->{q.NextSeq(seq)}");
}
if(positives!=count || negatives<=count)throw new Exception("coverage");
Console.WriteLine($"{positives}/{count} positive, {negatives} other stages refused");
