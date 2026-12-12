using Reimagined.Runs;
using System.Text.Json;

var catalog=QuestCatalog.Load(args[0]);
using var audit=JsonDocument.Parse(File.ReadAllBytes(args[1]));
using var doc=JsonDocument.Parse(File.ReadAllBytes(args[0]));
var rows=doc.RootElement.GetProperty("quests").EnumerateArray().ToDictionary(r=>r.GetProperty("questId").GetInt32());
var engine=new QuestRules(catalog);
int held=0, rejections=0, recognized=0, inherited=0;
void Require(bool ok){if(!ok)throw new InvalidDataException("ARR 518 regression");}
Require(catalog.Quests.Keys.ToHashSet().SetEquals(rows.Keys) && rows.Count==518);
foreach (var (id,raw) in rows)
{
    var q=catalog.Find(id)!;
    Require(q.Steps.Count==raw.GetProperty("steps").GetArrayLength() && !raw.GetProperty("enabled").GetBoolean());
}
foreach(var r in audit.RootElement.GetProperty("stages").EnumerateArray())
{
    var id=r.GetProperty("quest").GetInt32();var seq=r.GetProperty("seq").GetInt32();var q=catalog.Find(id)!;
    var step=q.Step(seq)!;var log=new ClientQuestLog();var progress=new QuestProgress { Slot=0,Seq=seq };log.Active[id]=progress;
    Require(step.Type=="unresolved" && step.Kills.Count==0 && !QuestRules.IsK1Step(step) && engine.EventEnemyGroup(log,q).Count==0);
    var original=rows[id].GetProperty("steps").EnumerateArray().Single(s=>s.GetProperty("seq").GetInt32()==seq)
        .GetProperty("unresolvedKillEvidence");
    var expected=r.GetProperty("nativeMembers").EnumerateArray().ToArray();
    var actual=original.GetProperty("nativeMembers").EnumerateArray().ToArray();
    Require(actual.Length==expected.Length);
    for(int n=0;n<actual.Length;n++)
    {
        var m=actual[n];int level=m.GetProperty("argument").GetInt32();
        if(m.TryGetProperty("name",out var named))
        {
            int name=named.GetInt32();Require(name>0 && !string.IsNullOrEmpty(m.GetProperty("tcName").GetString()));
            Require(expected[n].GetProperty("name").GetInt32()==name);
            Require(!engine.EventEnemyKilled(log,q,level,name).Ok && engine.Kill(log,name).Count==0);
            recognized++;
        }
        foreach(int wrong in new[]{0,-1,999999})
        {
            Require(!engine.EventEnemyKilled(log,q,level,wrong).Ok && engine.Kill(log,wrong).Count==0);
            rejections++;
        }
    }
    Require(progress.Seq==seq && (progress.Credited?.Count??0)==0 && progress.Counters.Count==0 && engine.CompleteBlock(log,q,-1)=="not-ready");
    held++;
}
foreach(var row in audit.RootElement.GetProperty("inherited10c").EnumerateArray())
{
    var q=catalog.Find(row.GetProperty("quest").GetInt32())!;
    int seq=row.GetProperty("seq").GetInt32(),level=row.GetProperty("level").GetInt32(),name=row.GetProperty("name").GetInt32();
    var log=new ClientQuestLog();var progress=new QuestProgress { Seq=seq,Slot=0 };log.Active[q.Id]=progress;
    Require(q.Step(seq)!.Kills.Any(k=>k.EventLevelRow==level && k.BNpcNameId==name));
    Require(!engine.EventEnemyKilled(log,q,level,-1).Ok && !engine.EventEnemyKilled(log,q,-1,name).Ok);
    Require(engine.EventEnemyKilled(log,q,level,name).Ok);
    inherited++;
}
Require(held==32 && inherited==14);
Console.WriteLine($"PASS {rows.Count} definitions loaded together, {held} unresolved stages, {rejections} wrong defeats rejected, {recognized} preserved observed names with no completion, {inherited} exact 10c identities credited only on matched level and name");