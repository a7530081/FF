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
Operation Op()=>new($"shortfinal-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
int run=0;
void Test(int id,int pick,string? race=null,bool? male=null,int actor=0,int? answer=null){
    int serial=++run;
    var k=new R.RouteKey("offline","10",id,serial);
    R.RouteLedger? host=new(k,0,null,null,null);
    R.JourneyReading? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"shortfinal-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachJourneyReading((x,s)=>trace);
        return svc;
    }
    bool home=id==69298,trip=id==70062;
    R.SceneActor give=home?new(1032494,8259150,621,null):trip?new(1041232,9011026,351,null):new(1046664,10318120,1188,null);
    R.SceneActor receive=home?new(1032121,8147080,844,0):trip?new(1039570,9158083,156,0):new(1046667,10318148,1188,0);
    int[] movies=trip?[2810,2811,2812]:[];
    var v=new R.SceneVisit(k,give,new(trip?2:1,[],[],movies),null,true,true,true,false);
    var offer=new R.JourneyReading(k,0,true,true,true,false,[0,v.Cast.Scene],movies,null,null,null,null);
    long before;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        trace=offer;
        No(svc.TakeShort(Op(),k,v,true));
        svc.BeforeContactChain(Op(),trip?70000:id-1,home?80:trip?90:92);
        before=svc.GetInventorySnapshot(Op()).Gil;
        No(svc.TakeShort(Op(),k,v));
        foreach(var bad in new[]{v with {SeqZero=0},v with {Target=receive},v with {Cancelled=true},
            v with {Cast=v.Cast with {Scene=0}},v with {Cast=v.Cast with {Movies=[2810]}}})
            No(svc.TakeShort(Op(),k,bad,true));
        trace=null;No(svc.TakeShort(Op(),k,v,true));
        trace=offer with {Eligible=null};No(svc.TakeShort(Op(),k,v,true));
        trace=offer;
        var take=Op();
        var ok=svc.TakeShort(take,k,v,true);
        Check(ok.Entry?.Seq==255 && !ok.Cleared,"accept "+id+" "+ok.Reason);
        Check(svc.TakeShort(take,k,v,true).Accepted,"retry");
        No(svc.TakeShort(Op(),k,v,true));
    }
    R.SceneActor[] friends=home||trip?[]:Enumerable.Range(1,4).Select(i=>new R.SceneActor(1046667+i,10318148+i,1188,i)).ToArray();
    var e=new R.SceneVisit(k,receive,new(trip?4:3,friends,trip?[actor]:[],home?[2233]:[]),null,true,true,true,false);
    var good=new R.JourneyReading(k,255,true,true,true,false,home?[3]:trip?[4]:[2,3],
        home?[2233]:trip?[]:[3297,3298],race,male,answer,pick);
    var claim=Op();
    using(var svc=Open()){
        trace=good;
        No(svc.ReportShort(Op(),k,e,answer,pick,true,true,true));
        host=new(k,255,null,null,null);
        No(svc.ReportShort(Op(),k,e,answer,pick,true,true));
        No(svc.ReportShort(Op(),k,e,answer,pick,false,true,true));
        No(svc.ReportShort(Op(),k,e,answer,pick,true,null,true));
        foreach(var bad in new[]{good with {Scenes=[]},good with {Movies=[3298,3297]},good with {Race="unknown"},
            good with {Key=k with {Attempt=500}},good with {Cancelled=true},good with {Answer=0},good with {Choice=99}}){
            trace=bad;No(svc.ReportShort(Op(),k,e,answer,pick,true,true,true));
        }
        trace=good with {Choice=home?4:0};
        No(svc.ReportShort(Op(),k,e,answer,trace.Choice.Value,true,true,true));
        trace=good with {Answer=0};
        No(svc.ReportShort(Op(),k,e,0,pick,true,true,true));
        trace=good;
        foreach(var bad in new[]{e with {Target=give},e with {Target=receive with {Slot=1}},e with {Cancelled=true},
            e with {Cast=e.Cast with {Bound=[receive]}},e with {Cast=e.Cast with {Created=[actor==1042856?1042854:1042856]}},
            e with {Cast=e.Cast with {Created=[1042856,1042855,1042854,1042855,1042853,1042854]}}})
            No(svc.ReportShort(Op(),k,bad,answer,pick,true,true,true));
        Check(svc.GetInventorySnapshot(Op()).Gil==before,"early");
        var ack=svc.ReportShort(claim,k,e,answer,pick,true,true,true);
        Check(ack.Cleared && ack.Reward?.Gil==(home?1694:trip?0:970),"pay "+id+" "+ack.Reason);paid++;
    }
    using(var svc=Open()){
        Check(svc.ReportShort(claim,k,e,answer,pick,true,true,true).Accepted,"retry claim");
        No(svc.ReportShort(Op(),k,e,answer,pick,true,true,true));
        var inv=svc.GetInventorySnapshot(Op());
        Check(inv.Gil==before+(home?1694:trip?0:970),"balance");
        int[] options=[27891,27883,27884,27994];
        foreach(int item in options.Concat(Enumerable.Range(37078,5))){
            int qty=home && options[pick]==item?2:trip && item>=37078?1:0;
            var slots=inv.Slots.Where(s=>s.ItemId==item);
            Check(slots.All(s=>!s.Hq) && slots.Sum(s=>s.Quantity)==qty,"item "+item);
        }
    }
}
for(int i=0;i<4;i++)Test(69298,i);
foreach(int answer in new[]{1,2})foreach(bool male in new[]{true,false}){
    Test(70062,-1,"RACE_LALAFELL",male,1042856,answer);
    Test(70062,-1,"RACE_ROEGADYN",male,male?1042855:1042854,answer);
    Test(70062,-1,"RACE_JJM",male,male?1042855:1042854,answer);
    Test(70062,-1,"other-confirmed",male,male?1042853:1042854,answer);
}
Test(70424,-1);
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,run}));
