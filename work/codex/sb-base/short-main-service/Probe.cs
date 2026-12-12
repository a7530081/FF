#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"accord67984-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var plans=JsonSerializer.Deserialize<R.AccordPlan[]>(File.ReadAllText("accord.json"))!.ToDictionary(p=>p.Id);
var pairs=new List<int>();
int missing=0,run=0;
void Replay(int[] prior,int level,bool reject,params (int id,int pick)[] path){
    int serial=++run;
    R.RouteLedger? host=null;
    R.AccordTrace? evidence=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"accord-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachAccordTrace((k,s)=>evidence);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeAccord(Op(),prior,level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var (id,pick) in path){
        var p=plans[id];
        var k=new R.RouteKey("offline","10",id,serial);
        var start=new R.SceneVisit(k,p.Give,p.Start,p.Zero?0:null,true,true,true,false);
        var end=new R.SceneVisit(k,p.Receive,p.End,p.Zero?0:null,true,true,true,false);
        host=new(k,0,null,null,null);
        var offer=new R.AccordTrace(k,0,true,true,false,[0,1],[],p.Zero?0:null,p.Zero?false:null,null);
        using(var svc=Open()){
            evidence=offer;
            if(reject){
                var refused=svc.AccordTake(Op(),k,start,true);
                No(refused);
                Check(refused.Reason=="prerequisite","missing prior "+refused.Reason);
                missing++;return;
            }
            No(svc.AccordTake(Op(),k,start));
            foreach(var v in new[]{start with {Cancelled=true},start with {Target=p.Receive},start with {SeqZero=3},
                start with {Cast=p.Start with {Created=[1]}},start with {Cast=p.Start with {Bound=[p.Receive]}}})
                No(svc.AccordTake(Op(),k,v,true));
            foreach(var bad in new[]{offer with {AL=1},offer with {Flag=true},offer with {Allowed=null},offer with {Success=false}}){
                evidence=bad;No(svc.AccordTake(Op(),k,start,true));
            }
            evidence=offer;
            var op=Op();
            var ok=svc.AccordTake(op,k,start,true);
            Check(ok.Entry?.Seq==255 && !ok.Cleared,"offer "+id+" "+ok.Reason);
            Check(svc.AccordTake(op,k,start,true).Accepted,"retry");
            No(svc.AccordTake(Op(),k,start,true));
        }
        var good=new R.AccordTrace(k,255,true,true,false,p.MovieScene==-1?[p.End.Scene]:[p.MovieScene,p.End.Scene],p.Films,null,null,pick);
        var claim=Op();
        using(var svc=Open()){
            evidence=good;
            No(svc.AccordPay(Op(),k,end,pick,true,true,true));
            host=new(k,255,null,null,null);
            No(svc.AccordPay(Op(),k,end,pick,true,true));
            No(svc.AccordPay(Op(),k,end,pick,false,true,true));
            No(svc.AccordPay(Op(),k,end,pick,true,null,true));
            foreach(var bad in new[]{good with {Allowed=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Movies=[1]},good with {Key=k with {Attempt=0}},good with {Choice=77}}){
                evidence=bad;No(svc.AccordPay(Op(),k,end,pick,true,true,true));
            }
            evidence=good with {Choice=p.Choices.Length};
            No(svc.AccordPay(Op(),k,end,p.Choices.Length,true,true,true));
            evidence=good;
            foreach(var bad in new[]{end with {Target=p.Give},end with {Target=p.Receive with {Slot=99}},
                end with {Cancelled=true},end with {Cast=p.End with {Created=[1]}},end with {Cast=p.End with {Bound=[p.Give]}}})
                No(svc.AccordPay(Op(),k,bad,pick,true,true,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"before");
            var ack=svc.AccordPay(claim,k,end,pick,true,true,true);
            Check(ack.Cleared && ack.Reward?.Gil==p.Gil,"pay "+id+" "+ack.Reason);
            balance+=p.Gil;paid++;
        }
        using(var svc=Open()){
            Check(svc.AccordPay(claim,k,end,pick,true,true,true).Accepted,"retry claim");
            No(svc.AccordPay(Op(),k,end,pick,true,true,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance,"net");
            for(int j=0;j<p.Choices.Length;j++){
                var x=p.Choices[j];
                var slots=inv.Slots.Where(s=>s.ItemId==x.Id);
                Check(slots.Sum(s=>s.Quantity)==(pick==j?x.Count:0) && slots.All(s=>s.Hq==x.Hq),"quantity or quality");
            }
        }
    }
}
Replay([67983],60,false,(67984,-1));
Replay([67990],60,true,(67997,0));
Replay([67996],60,true,(67997,0));
for(int i=0;i<5;i++)for(int j=0;j<4;j++){
    Replay([67989,67996],60,false,(67990,i),(67997,j));
    pairs.Add(i*10+j);
}
for(int i=0;i<4;i++)Replay([68043],65,false,(68044,i));
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,missing,pairs}));
