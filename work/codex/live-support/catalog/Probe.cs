using Reimagined.Runs;
using System.Text.Json;
int checks=0,skipped=0;
void Check(bool ok,string name){if(!ok)throw new Exception(name);checks++;}
void Throws<T>(Action work) where T:Exception{
    try{work();}catch(T){checks++;return;}throw new Exception("no error "+typeof(T));
}
void Fail(int id,string reason)=>throw new Exception("unexpected skip "+id+" "+reason);
foreach(string file in new[]{"mixed.json","inverted.json"}){
    var rejected=new Dictionary<int,string>();
    var cat=QuestCatalog.LoadStationReview(file,(n,r)=>rejected.Add(n,r),true);
    skipped=rejected.Count;
    Check(rejected.Count==2 && rejected[65843]=="missing-counter-or-event-placement" && rejected[66039]=="missing-bnpc-name","log");
    Check(cat.Quests.Keys.Order().SequenceEqual([65938,66004,66079]),"subset");
    Check(cat.Find(65938)!.Step(1)!.Kills.Single().EventLevelRow==3927183,"valid K1");
    Check(cat.Find(66004)!.Step(1)!.Kills.Count==2 && cat.Find(66079)!.Step(2)!.QuestBattleId==35,"intact");
    Check(cat.Find(65843)==null && cat.Find(66039)==null,"closed");
}
Throws<InvalidDataException>(()=>QuestCatalog.Load("broken.json"));
Throws<InvalidOperationException>(()=>QuestCatalog.Load("null-name.json"));
Throws<InvalidDataException>(()=>QuestCatalog.LoadStationReview("broken.json",Fail));
Throws<InvalidOperationException>(()=>QuestCatalog.LoadStationReview("null-name.json",Fail));
Throws<ArgumentException>(()=>QuestCatalog.LoadStationReview("duplicate.json",Fail,true));
Throws<KeyNotFoundException>(()=>QuestCatalog.LoadStationReview("missing.json",Fail,true));
Throws<JsonException>(()=>QuestCatalog.LoadStationReview("bad.json",Fail,true));
Throws<ArgumentNullException>(()=>QuestCatalog.LoadStationReview("mixed.json",null!,true));
var normal=QuestCatalog.Load("live.json");
var off=QuestCatalog.LoadStationReview("live.json",Fail);
var on=QuestCatalog.LoadStationReview("live.json",Fail,true);
Check(normal.Quests.Keys.SequenceEqual(off.Quests.Keys) && normal.Quests.Keys.SequenceEqual(on.Quests.Keys),"playable");
Check(JsonSerializer.Serialize(normal.Aliases)==JsonSerializer.Serialize(on.Aliases),"aliases");
Check(QuestCatalog.FrontServedCapabilities.SetEquals(["cutscene","guild-join","hand-over","scene-zone-move"]),"baseline");
Console.WriteLine(JsonSerializer.Serialize(new {checks,skipped,listed=normal.Quests.Count}));
