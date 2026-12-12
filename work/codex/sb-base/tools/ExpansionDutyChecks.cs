using System.Text.Json;
using Reimagined.Runs;
var root=args[0];var catalog=QuestCatalog.Load(args[1]);
int positive=0,negative=0,open=0;
foreach(var dir in Directory.GetDirectories(Path.Combine(root,"contracts"))) {
    foreach(var file in Directory.GetFiles(dir,"*.json")) {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(file));var r=doc.RootElement;
        int c=r.GetProperty("cfc").GetInt32(),z=r.GetProperty("territory").GetInt32(),qid=r.GetProperty("quest").GetInt32();
        var allowed=r.GetProperty("clearSequence").EnumerateArray().Select(s=>s.GetInt32()).ToHashSet();
        if(r.GetProperty("registered").GetBoolean())throw new Exception("registered");
        if(allowed.Count==0){open++;continue;}
        // Isolate this contract from unresolved sibling declarations for a shared quest.
        var only=Directory.CreateDirectory(Path.Combine(Directory.GetCurrentDirectory(), "replay", Guid.NewGuid().ToString("N")));
        try {
            File.Copy(file,Path.Combine(only.FullName,"binding.json"));
            var rules=new DutyQuestResults(only.FullName);
            var q=catalog.Find(qid) ?? throw new Exception("missing definition");
            if(!allowed.IsSubsetOf(q.Steps.Select(s=>s.Seq)))throw new Exception("missing result step");
            var d=new DutyDef(c,"fixture",z,r.GetProperty("partySize").GetInt32(),1,1,1,0,[new("final",1,"fixture")],[],null,null,0);
            foreach(var step in q.Steps){
                var log=new ClientQuestLog();var pg=new QuestProgress{Seq=step.Seq};log.Active.Add(qid,pg);
                var session=new DutySession(d,31,[],(132,1,2,3,4));session.Enter(0);
                if(rules.Apply(catalog,log,session,z).Count!=0)throw new Exception("premature");
                session.BossDown(1);
                if(rules.Apply(catalog,log,session,z+10000).Count!=0)throw new Exception("wrong territory");
                bool actual=rules.Apply(catalog,log,session,z).Count==1;
                if(actual!=allowed.Contains(step.Seq)||pg.Seq!=(actual?q.NextSeq(step.Seq):step.Seq))throw new Exception($"credit {qid}/{c}");
                if(actual)positive++;else negative++;
                if(!allowed.Contains(pg.Seq)&&rules.Apply(catalog,log,session,z).Count!=0)throw new Exception("duplicate");
                session.Leave();if(rules.Apply(catalog,log,session,z).Count!=0)throw new Exception("left");
            }
        } finally {only.Delete(true);}
    }
}
Console.WriteLine($"verified result contracts: {positive} positive / {negative} other stages; {open} OPEN declarations");
