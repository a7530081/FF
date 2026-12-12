using Reimagined.Runs;
using System.Text.Json;

var catalog=QuestCatalog.Load(args[0]);
var rules=new QuestRules(catalog);
var observations=new List<object>();
foreach(var q in catalog.Quests.Values.OrderBy(q=>q.Id))
foreach(var s in q.Steps.Where(r=>r.Type=="talk" && r.TargetNpcs.Distinct().Count()>1))
{
    foreach(var npc in s.TargetNpcs.Distinct().OrderBy(x=>x))
    {
        var log=new ClientQuestLog();
        var p=log.Active[q.Id]=new QuestProgress {Seq=s.Seq};
        var r=rules.Talk(log,q,npc);
        if (!r.Ok || r.Entry==null) throw new Exception($"cannot credit {q.Id}/{s.Seq}/{npc}");
        bool advanced=p.Seq!=s.Seq;
        if (advanced && p.Seq!=q.NextSeq(s.Seq)) throw new Exception("unexpected jump");
        if (!advanced)
        {
            var old=p.VarBytes();
            var again=rules.Talk(log,q,npc);
            if (again.Ok || again.Reason!="already-credited" || !old.SequenceEqual(p.VarBytes())) throw new Exception("duplicate");
        }
        observations.Add(new {quest=q.Id,sequence=s.Seq,npc,next=p.Seq,advanced,qty=s.Qty,counter=s.TodoCounter});
    }
}
Console.WriteLine(JsonSerializer.Serialize(observations));
