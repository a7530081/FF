#nullable enable
using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PhysicalDuty;
using E=Reimagined.Runs.DutyObjective;
using T=Reimagined.Runs.DutyTurnIn;
using R=Reimagined.Runs.RunService;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,denied=0,checks=0;
var stages=new List<int>();
Operation Op()=>new($"reunion-{++n}","offline","10");
void Check(bool pass,string why){if(!pass)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome a){Check(!a.Accepted && a.Reward==null,"unsafe "+n);denied++;}
int permutations=0;
R.RouteKey k=new("offline","10",70000,701);
int[] levels=[8961345,8961346,8961347,8961348,8961350,8961351,8961353,8961354];
R.ReunionVisit Visit(int i,int mask){
    int count=System.Numerics.BitOperations.PopCount((uint)mask);
    return new(k,1041181+i,351,levels[i],18+i,20+i*2,count,mask,count+1,mask|(1<<i),true,true,true,false,true);
}
void Explore(int mask){
    if(mask==255){permutations++;return;}
    for(int i=0;i<8;i++){
        int result=R.ReunionMask(k,Visit(i,mask),mask);
        if((mask&(1<<i))!=0)Check(result==-1,"duplicate");
        else {Check(result==(mask|(1<<i)),"mask");Explore(result);}
    }
}
Explore(0);
Check(permutations==40320,"orders");
{
    using var s=new R(jobs,Path.GetFullPath("unproven.json"));
    s.AttachItems(items,starter);s.AttachQuests(book);
    s.AttachRouteLedger((o,a,q)=>new(k,6,null,null,null));
    s.CreateCharacter(Op(),"GLA");
    s.AtLastDuty(Op(),70000,5);
    No(s.ReunionReturned(Op(),k,new(k,351,8961365,17,5020000,19,[2726,2727,2728,2799,2803,2729],false,true,true,true,false,0),true));
    Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==5,"solo victory cannot be inferred");
}
foreach(bool prior in new[]{false,true}){
    int stage=6;
    R Open(){
        var s=new R(jobs,Path.GetFullPath($"reunion-{prior}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);
        s.AttachRouteLedger((o,a,q)=>new(k,stage,null,null,null));
        return s;
    }
    var arrival=new R.ReunionArrival(k,351,8961365,17,5020000,19,[2726,2727,2728,2799,2803,2729],false,true,true,true,prior,prior?1:0);
    var report=new R.SceneVisit(k,new(1041189,8962245,351,27),new(37,[],[],[]),0,true,true,true,false);
    long gil;
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");
        No(s.ReunionReturned(Op(),k,arrival,true));
        s.AtLastDuty(Op(),70000,6);
        gil=s.GetInventorySnapshot(Op()).Gil;
        No(s.ReunionReturned(Op(),k,arrival));
        foreach(var bad in new[]{arrival with {Range=8962247},arrival with {Zone=1013},arrival with {Dispatched=null},
            arrival with {Variant=prior?0:1},arrival with {Movies=[2802]},arrival with {Finished=false},arrival with {Advanced=null}})
            No(s.ReunionReturned(Op(),k,bad,true));
        var ack=s.ReunionReturned(Op(),k,arrival,true);
        Check(ack.Entry?.Seq==7,"return "+ack.Reason);
    }
    stage=7;
    int mask=0;
    foreach(var i in prior?Enumerable.Range(0,8):Enumerable.Range(0,8).Reverse()){
        var v=Visit(i,mask);
        var op=Op();
        using(var s=Open()){
            No(s.ReunionTalk(Op(),k,v));
            foreach(var bad in new[]{v with {Scene=v.Scene+1},v with {Active=false},v with {Cancelled=true},v with {AfterMask=mask},
                v with {Slot=v.Slot+10},v with {Npc=1041189},v with {BeforeCount=null},v with {Key=k with {Attempt=702}},
                v with {Level=8962245},v with {Awarded=false},v with {Finished=null},v with {AfterCount=0}})
                No(s.ReunionTalk(Op(),k,bad,true));
            stage=255;No(s.ReunionReport(Op(),k,report,true,true,true));stage=7;
            var ack=s.ReunionTalk(op,k,v,true);
            mask|=1<<i;
            Check(ack.Entry?.Seq==(mask==255?255:7),"step "+i+" "+ack.Reason);
        }
        using(var s=Open()){
            Check(s.ReunionTalk(op,k,v,true).Accepted,"retry");
            No(s.ReunionTalk(Op(),k,v,true));
            Check(s.GetInventorySnapshot(Op()).Gil==gil,"early pay");
        }
    }
    stage=255;
    var pay=Op();
    using(var s=Open()){
        No(s.ReunionReport(Op(),k,report,true,true));
        No(s.ReunionReport(Op(),k,report,false,true,true));
        No(s.ReunionReport(Op(),k,report,true,null,true));
        No(s.ReunionReport(Op(),k,report with {Target=report.Target with {Slot=26}},true,true,true));
        var ack=s.ReunionReport(pay,k,report,true,true,true);
        Check(ack.Cleared && ack.Reward?.Gil==5000,"reward "+ack.Reason);
    }
    using(var s=Open()){
        Check(s.ReunionReport(pay,k,report,true,true,true).Accepted,"pay retry");
        No(s.ReunionReport(Op(),k,report,true,true,true));
        var inv=s.GetInventorySnapshot(Op());
        Check(inv.Gil==gil+5000,"gil");
        foreach(int id in new[]{36002,35989,36370,36371})
            Check(inv.Slots.Where(x=>x.ItemId==id).Sum(x=>x.Quantity)==1 && !inv.Slots.Any(x=>x.ItemId==id && x.Hq),"item");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,permutations}));
