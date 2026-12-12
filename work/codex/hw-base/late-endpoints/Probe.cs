using Reimagined.Runs;
using System.Text.Json;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int serial=0,n=0,checks=0,denied=0,paid=0,skipped=0,held=0,reselected=0;
void Check(bool ok,string label){if(!ok)throw new Exception(label);checks++;}
void No(QuestOutcome o,string label){
    Check(!o.Accepted && !o.Cleared && o.Reward==null && o.Reason==label,label+" got "+o.Reason);denied++;
}
Operation Op()=>new($"op{++n}","offline","10");
Environment.SetEnvironmentVariable("CODEX_REQUIRE_REWARD_ROWS",null);
foreach(bool guard in new[]{false,true})
foreach(var s in JsonSerializer.Deserialize<Input[]>(File.ReadAllText("input.json"))!){
    if(guard)Environment.SetEnvironmentVariable("CODEX_REQUIRE_REWARD_ROWS","1");
    int id=s.id;
    var q=book.Find(id)!;
    Check(q.IssuerNpc==s.issuer && q.ReceiverNpc==s.receiver && q.Previous.SequenceEqual(new[]{id-1}),"keys");
    var options=s.options.Select(x=>new QuestRewardItemDef(x[0],x[1])).ToArray();
    var fixedItems=s.@fixed.Select(x=>new QuestRewardItemDef(x[0],x[1])).ToArray();
    Check(q.Rewards.Items.SequenceEqual(fixedItems)&&q.Rewards.OptionalItems.SequenceEqual(options),"manifest "+id);
    for(int i=-2;i<options.Length*2;i++){
        string path=Path.GetFullPath($"fixture-{++serial}.json");
        RunService Open(){
            var r=new RunService(jobs,path);r.AttachItems(items,starter);r.AttachQuests(book);return r;
        }
        long baseline;
        using(var r=Open()){
            r.CreateCharacter(Op(),"GLA");
            r.BeforeContactChain(Op(),i==-2?id-2:id-1,i==-1?59:60);
            if(i<0){No(r.QuestAccept(Op(),id,s.issuer),i==-2?"prerequisite":"level");continue;}
            baseline=r.GetInventorySnapshot(Op()).Gil;
            No(r.QuestComplete(Op(),id,s.receiver,0),"not-active");
            var a=r.QuestAccept(Op(),id,s.issuer);
            Check(a.Accepted && a.Entry?.Seq==1,"accept "+id+" "+a.Reason);
            No(r.QuestAccept(Op(),id,s.issuer),"already-active");
            No(r.QuestComplete(Op(),id,s.receiver,0),"not-ready");
            r.TestOnlyReport(Op(),id);
            No(r.QuestComplete(Op(),id,s.issuer,0),"wrong-npc");
            No(r.QuestComplete(Op(),id,s.receiver,-1),"bad-reward-choice");
            No(r.QuestComplete(Op(),id,s.receiver,int.MaxValue),"bad-reward-choice");
            Check(r.GetInventorySnapshot(Op()).Gil==baseline,"premature payment");
        }
        var item=options[i/2];
        int choice=i%2==0?i/2:item.ItemId;
        bool missing=items.Find(item.ItemId)==null;
        if(missing && guard){
            using(var r=Open()){
                No(r.QuestComplete(Op(),id,s.receiver,choice),"missing-reward-row");
                Check(r.GetInventorySnapshot(Op()).Gil==baseline,"held payment");held++;
            }
            using(var r=Open()){
                No(r.QuestComplete(Op(),id,s.receiver,choice),"missing-reward-row");
                Check(r.GetInventorySnapshot(Op()).Gil==baseline,"held payment persisted");
                var alt=options.Single(x=>x.ItemId==5825);
                var retry=r.QuestComplete(Op(),id,s.receiver,alt.ItemId);
                Check(retry.Cleared && retry.Reward!.Items.SequenceEqual(new[]{alt}) && retry.Reward.Gil==s.gil,"reselect");reselected++;
                No(r.QuestComplete(Op(),id,s.receiver,choice),"not-active");
                Check(r.GetInventorySnapshot(Op()).Gil==baseline+s.gil,"reselected once");
            }
            continue;
        }
        using(var r=Open()){
            var done=r.QuestComplete(Op(),id,s.receiver,choice);
            Check(done.Accepted && done.Cleared && done.Reward?.Gil==s.gil,"payment "+id+" "+done.Reason);
            if(missing){Check(done.Reward!.Items.Count==0 && done.Reward.Notes.Any(x=>x.Contains(item.ItemId.ToString())),"silent skip");skipped++;}
            else {Check(done.Reward!.Items.SequenceEqual(fixedItems.Append(item)),"items "+id);paid++;}
        }
        using(var r=Open()){
            No(r.QuestComplete(Op(),id,s.receiver,choice),"not-active");
            No(r.QuestAccept(Op(),id,s.issuer),"already-completed");
            Check(r.GetInventorySnapshot(Op()).Gil==baseline+s.gil,"duplicate payment");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,skipped,held,reselected}));
record Input(int id,int issuer,int receiver,long gil,int[][] @fixed,int[][] options);
