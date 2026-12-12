using System.Text.Json;
using Reimagined.Runs;
using Conversation=Reimagined.Runs.FiveSages.Conversation;

var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/test.json"));
var quest=book.Find(66711)!;
var rules=new QuestRules(book);
var actors=JsonSerializer.Deserialize<Conversation[]>(File.ReadAllBytes("contacts.json"),options)!;
using var doors=JsonDocument.Parse(File.ReadAllBytes("doors.json"));
bool HasArrival(int id,int leg)
{
    var record=doors.RootElement[id][leg];
    return record.GetProperty("actor").GetString()==$"test-{id}" && record.GetProperty("sameZone").GetBoolean()
        && record.GetProperty("order").GetInt32()==(leg==0?2:4)
        && record.GetProperty("arrival").GetInt32()==(leg==0?4148347:4148350)
        && record.GetProperty("quest").GetInt32()==(leg==0?70058:66583)
        && !record.GetProperty("questProgress").GetBoolean();
}
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0, traces=0;
void Check(bool yes,string msg)
{
    if (!yes) throw new Exception(msg);
    checks++;
}
IEnumerable<int[]> Orders(int[] remaining)
{
    if (remaining.Length==0) yield return [];
    foreach(int v in remaining)
        foreach(var tail in Orders(remaining.Where(x=>x!=v).ToArray()))
            yield return new[]{v}.Concat(tail).ToArray();
}
var vars=new[]{"UI8AL","UI8BH","UI8BL","UI8CH","UI8CL"};
var baseline=new ClientQuestLog();
rules.Accept(baseline,quest,7);
var one=rules.Talk(baseline,quest,actors[0].Npc);
Check(one.Ok && one.Entry?.Seq==255,"expected one-talk baseline defect");
foreach(var order in Orders([0,1,2,3,4]))
{
    var log=new ClientQuestLog();
    var p=rules.Accept(log,quest,7).Progress;
    var seen=new HashSet<int>();
    foreach(var i in order)
    {
        var c=actors[i];
        var prior=JsonSerializer.Serialize(p);
        Check(FiveSages.Apply(quest,p,c)=="off","default");
        foreach(var bad in new[]{c with {Npc=1006693}, c with {Instance=1}, c with {Quest=66583},
                                  c with {Scene=7}, c with {Territory=140}, c with {HostConfirmed=false}, c with {InMainArea=false}})
            Check(FiveSages.Apply(quest,p,bad,true)!=null,"invalid talk");
        Check(JsonSerializer.Serialize(p)==prior,"denial mutated progress");
        Check(FiveSages.Apply(quest,p,c,true)==null,"unique accepted");
        seen.Add(i);
        Check(p.Seq==(seen.Count==5?255:1),"early promotion");
        string after=JsonSerializer.Serialize(p);
        Check(FiveSages.Apply(quest,p,c,true)!=null && JsonSerializer.Serialize(p)==after,"duplicate");
        if(seen.Count==5)
        {
            Check(p.Credited==null && p.Counters.Count==0,"cleanup");
            Check(rules.CompleteBlock(log,quest,1007722)==null,"final target");
        }
        else
        {
            Check(rules.CompleteBlock(log,quest,1007722)=="not-ready","early report");
            for(int j=0;j<5;j++)
                Check(p.Counters.GetValueOrDefault(vars[j])==(seen.Contains(j)?1:0),"variable");
        }
    }
    traces++;
}
Check(traces==120,"orders");
foreach(var bad in new[]{new QuestProgress {Seq=1,Credited=[123]},new QuestProgress {Seq=1,Counters={{"UI8AL",1}}}})
    Check(FiveSages.Apply(quest,bad,actors[0],true)=="unknown-prior","foreign data");
int serial=0;
Operation Op(int id) => new($"op-{++serial}","owner",$"test-{id}");
RunService Open()
{
    var svc=new RunService(jobs,Path.GetFullPath("fixture.json"));
    svc.AttachItems(items,starter);
    svc.AttachQuests(book);
    return svc;
}
void Deny(QuestOutcome x,string why) => Check(!x.Accepted && x.Reason==why && x.Reward==null,why+" vs "+x.Reason);
var paths=new List<object>();
var prev=new List<InventorySnapshot>();
using (var svc=Open())
{
    for(int i=0;i<4;i++)
    {
        svc.CreateCharacter(Op(i),"THM");
        // Only this checkpoint of the preceding quest is injected.
        svc.FixtureSetInitialStage(Op(i),255);
        prev.Add(svc.GetInventorySnapshot(Op(i)));
        Deny(svc.QuestAccept(Op(i),66711,1006693),"prerequisite");
        Deny(svc.QuestAccept(Op(i),66583,1006693),"prerequisite");
        Deny(svc.QuestComplete(Op(i),70058,1006693,0),"wrong-npc");
        Check(HasArrival(i,0),"inner room evidence");
        var done=svc.QuestComplete(Op(i),70058,1006692,0);
        Check(done.Accepted && done.Reward?.Gil==15000,"first hand-in");
        foreach(int k in i%2==0?new[]{66583,66711}:new[]{66711,66583})
        {
            Deny(svc.QuestAccept(Op(i),k,1006692),"wrong-npc");
            Check(svc.QuestAccept(Op(i),k,1006693).Entry?.Seq==(k==66583?255:1),"normal acceptance");
        }
        Deny(svc.FiveSagesTalk(Op(i),actors[0]),"off");
        Deny(svc.FiveSagesTalk(Op(i),actors[0] with {InMainArea=false},true),"unconfirmed");
        Deny(svc.FiveSagesTalk(Op(i),actors[4] with {Quest=66583},true),"wrong-step");
        Check(HasArrival(i,1),"main area evidence");
        if(i%2==0) Check(svc.QuestComplete(Op(i),66583,1007478,0).Accepted,"other quest first");
        var first=Op(i);
        var talk=svc.FiveSagesTalk(first,actors[4],true);
        Check(talk.Entry?.Seq==1 && talk.Entry.Counters["UI8CL"]==1 && talk.Entry.Counters.Count==1,"distinct Urianger credit");
        Check(svc.FiveSagesTalk(first,actors[4],true).Entry?.Seq==1,"same op");
        Deny(svc.FiveSagesTalk(Op(i),actors[4],true),"already-credited");
        if(i%2==1) Check(svc.QuestComplete(Op(i),66583,1007478,0).Accepted,"other quest second");
        Deny(svc.QuestComplete(Op(i),66583,1007478,0),"not-active");
        Check(svc.FiveSagesTalk(Op(i),actors[1],true).Entry?.Seq==1,"second credit");
        Deny(svc.QuestComplete(Op(i),66711,1007722,0),"not-ready");
    }
}
using(var svc=Open())
{
    for(int i=0;i<4;i++)
    {
        var resumed=svc.GetQuestSnapshot(Op(i));
        var entry=resumed.Active.Single();
        Check(entry.Quest==66711 && entry.Seq==1 && entry.Counters.Count==2 && entry.Counters["UI8CL"]==1 && entry.Counters["UI8BH"]==1,"resume");
        Deny(svc.FiveSagesTalk(Op(i),actors[4],true),"already-credited");
        foreach(int pos in new[]{0,3,2})
        {
            Check(svc.FiveSagesTalk(Op(i),actors[pos],true).Entry?.Seq==(pos==2?255:1),"remaining talks");
            if(pos!=2) Deny(svc.QuestComplete(Op(i),66711,1007722,i),"not-ready");
        }
        Deny(svc.QuestComplete(Op(i),66711,1007478,i),"wrong-npc");
        Deny(svc.QuestComplete(Op(i),66711,1007722,99),"bad-reward-choice");
        var token=Op(i);
        var paid=svc.QuestComplete(token,66711,1007722,i);
        var reward=quest.Rewards.OptionalItems[i];
        Check(paid.Accepted && paid.Reward?.Gil==939 && paid.Reward.Items.Single()==reward,"choice");
        Check(svc.QuestComplete(token,66711,1007722,i).Reward?.Gil==939,"replay");
        Deny(svc.QuestComplete(Op(i),66711,1007722,i),"not-active");
        var snap=svc.GetQuestSnapshot(Op(i));
        Check(!snap.Active.Any() && snap.Completed.ToHashSet().SetEquals([70058,66583,66711]),"completion");
        var after=svc.GetInventorySnapshot(Op(i));
        int Net(int item) => after.Slots.Where(x=>x.ItemId==item).Sum(x=>x.Quantity)-prev[i].Slots.Where(x=>x.ItemId==item).Sum(x=>x.Quantity);
        Check(after.Gil-prev[i].Gil==15939 && Net(6008)==1 && Net(6221)==1,"total rewards");
        foreach(var item in quest.Rewards.OptionalItems) Check(Net(item.ItemId)==(item==reward?item.Count:0),"balance");
        paths.Add(new{choice=i,reward,after=snap.Completed,netGil=after.Gil-prev[i].Gil});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,traces,baselineAfterFirst=one.Entry!.Seq,paths},options));
