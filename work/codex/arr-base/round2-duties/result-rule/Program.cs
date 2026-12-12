using System.Text.Json;
using Reimagined.Runs;

var root=Path.GetFullPath(args[0]);
var directory=Path.Combine(root,"data/original-client/duties/result-contracts");
var contracts=new DutyQuestResults(directory);
var raw=QuestCatalog.Load(Path.Combine(root,"fixture-native.json"));
foreach(var file in Directory.GetFiles(directory,"*.json"))
{
    using var document=JsonDocument.Parse(File.ReadAllBytes(file));
    var row=document.RootElement;
    int cfc=row.GetProperty("cfc").GetInt32(), territory=row.GetProperty("territory").GetInt32();
    var quest=raw.Find(row.GetProperty("quest").GetInt32())!;
    var expected=row.GetProperty("clearSequence").EnumerateArray().Select(s=>s.GetInt32()).ToHashSet();
    // Synthetic boss used only to put the real DutySession into Cleared. It is never a real-world binding.
    var def=new DutyDef(cfc,"fixture",territory,row.GetProperty("partySize").GetInt32(),1,1,10,0,
        [new DutyBoss("final",1,"fixture")],[],null,null,0);
    foreach(var step in quest.Steps) {
        var log=new ClientQuestLog();
        var progress=new QuestProgress{Seq=step.Seq};
        log.Active.Add(quest.Id,progress);
        var session=new DutySession(def,1,[],(1,2,3,4,5));
        session.Enter(0);
        if(contracts.Apply(raw,log,session,territory).Count!=0) throw new Exception("premature");
        if(session.BossDown(1)!=null || session.Phase!=DutyPhase.Cleared) throw new Exception("fixture");
        if(contracts.Apply(raw,log,session,territory+9999).Count!=0) throw new Exception("wrong territory");
        bool moved=contracts.Apply(raw,log,session,territory).Count==1;
        if(moved!=expected.Contains(step.Seq) || progress.Seq!=(moved?quest.NextSeq(step.Seq):step.Seq)) throw new Exception($"{cfc}/{step.Seq}");
        if(contracts.Apply(raw,log,session,territory).Count!=0) throw new Exception("duplicate");
        session.Leave();
        if(contracts.Apply(raw,log,session,territory).Count!=0) throw new Exception("left");
    }
    Console.WriteLine($"{cfc} Q{quest.Id} raw stages {quest.Steps.Count} PASS");
}
