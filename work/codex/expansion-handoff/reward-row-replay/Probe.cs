using Reimagined.Runs;
using System.Text.Json;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var original=ItemCatalog.Load("data/original-client/items/items.json");
var items=ItemCatalog.Load("supplemented.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int checks=0,saved=0,full=0,duplicate=0,second=0,n=0;
void Check(bool ok,string message){if(!ok)throw new Exception(message);checks++;}
Operation Op()=>new($"op{++n}","test","10");
Environment.SetEnvironmentVariable("CODEX_REQUIRE_REWARD_ROWS","1");
Check(items.Rows.Count==original.Rows.Count+21,"count");
foreach(var c in JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("cases.json"))!){
    var q=book.Find(c.id)!;
    Check(q.Rewards.OptionalItems[c.pick]==new QuestRewardItemDef(c.item,1) && q.Rewards.Items.Count==0,"reward");
    Check(original.Find(c.item)==null && items.Find(c.item) is {Stack:1,CanHq:false},"catalog");
    for(int mode=0;mode<4;mode++){
        string file=Path.GetFullPath($"test-{c.item}-{mode}.json");
        RunService Open(){
            var r=new RunService(jobs,file);r.AttachItems(items,starter);r.AttachQuests(book);return r;
        }
        long baseline;
        string after;
        bool repeat=mode==2 && !items.Find(c.item)!.Unique;
        bool ok=mode<2 || repeat;
        using(var r=Open()){
            r.CreateCharacter(Op(),"GLA");r.AtReport(Op(),c.id,c.item,mode);
            baseline=r.GetInventorySnapshot(Op()).Gil;
            string before=r.CaptureTest(Op(),c.id,false);
            var result=r.QuestComplete(Op(),c.id,q.ReceiverNpc,mode==0?c.pick:c.item);
            after=r.CaptureTest(Op(),c.id,ok);
            if(ok){
                Check(result.Cleared && result.Accepted && result.Reward?.Gil==c.gil,"payout "+c.id);
                var reward=result.Reward!;
                Check(reward.Items.SequenceEqual(new[]{new QuestRewardItemDef(c.item,1)}) && !reward.Notes.Any(x=>x.Contains("skipped")),"grant");
                var slot=reward.Changed.Single(s=>s.ItemId==c.item);
                Check(slot.Quantity==1 && !slot.Hq && slot.Condition==30000,"slot");
                var reopen=r.GetInventorySnapshot(Op()).Slots.Single(s=>s.ItemId==c.item && s.Container==slot.Container && s.Slot==slot.Slot);
                Check(reopen.Container==slot.Container && reopen.Slot==slot.Slot,"location");
                if(repeat)second++;else saved++;
            }else{
                Check(!result.Accepted && result.Reward==null && result.Reason==(mode==2?"reward-unique-already-owned":"reward-bag-full"),"denial "+result.Reason);
                Check(before==after,"rollback");
                if(mode==2)duplicate++;else full++;
            }
        }
        using(var r=Open()){
            Check(r.CaptureTest(Op(),c.id,ok)==after,"reopen");
            var inv=r.GetInventorySnapshot(Op());
            Check(inv.Gil==baseline+(ok?c.gil:0),"gil");
            if(ok){
                Check(inv.Slots.Count(s=>s.ItemId==c.item && s is {Quantity:1,Hq:false,Condition:30000})==(repeat?2:1),"persist");
                var rejected=r.QuestComplete(Op(),c.id,q.ReceiverNpc,c.pick);
                Check(!rejected.Accepted && rejected.Reason=="not-active" && r.CaptureTest(Op(),c.id,true)==after,"repeat");
            }
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,saved,full,duplicate,second}));
record Case(int id,int item,int pick,long gil);
