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
Operation Op()=>new($"change67177-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
int?[] answers=[1,2,3,0,null];
for(int i=0;i<answers.Length;i++){
    R.RouteLedger? host=null;
    R.ChangeProof? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"change67177-{i}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachChangeProof(k=>trace);
        return svc;
    }
    long start;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),67176,57);
        start=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(bool a in new[]{true,false}){
        var k=new R.RouteKey("offline","10",a?67177:67178,i+1);
        R.SceneActor who=a?new(1013227,5865011,419,null):new(1013384,5877112,418,null);
        R.SceneActor companion=a?new(1012580,5852706,419,0):new(1013076,5877111,418,0);
        var v=new R.SceneVisit(k,who,new(1,[companion],[],[]),0,true,true,true,false);
        host=new(k,0,null,null,null);
        var offer=new R.ChangeProof(k,0,true,true,true,false,[0,1],a?[5852706]:[5877111,5877111],[],[],null,null,null);
        using(var svc=Open()){
            trace=offer with {Bound=[5877111]};
            No(svc.TakeChange(Op(),k,v,0,false,true));
            trace=offer;
            No(svc.TakeChange(Op(),k,v,0,false));
            No(svc.TakeChange(Op(),k,v,1,false,true));
            No(svc.TakeChange(Op(),k,v,0,true,true));
            foreach(var bad in new[]{v with {Target=companion},v with {Cancelled=true},v with {SeqZero=null},
                v with {Cast=v.Cast with {Bound=[]}},v with {Cast=v.Cast with {Bound=[companion with {Slot=3}]}}})
                No(svc.TakeChange(Op(),k,bad,0,false,true));
            var op=Op();
            Check(svc.TakeChange(op,k,v,0,false,true).Entry?.Seq==255,"take");
            Check(svc.TakeChange(op,k,v,0,false,true).Accepted,"retry");
            No(svc.TakeChange(Op(),k,v,0,false,true));
        }
        int? input=a?answers[i]:null;
        var good=new R.ChangeProof(k,255,true,true,true,false,a?[3,4,5]:[4],[],
            a?[1011887,1012111,1008193]:[],a?[858,859,861,862]:[863],input,a?i==4:null,a?Math.Min(i+1,3):null);
        R.SceneActor person=a?new(1013183,5861241,428,1):new(1013261,5895763,418,2);
        var r=new R.SceneVisit(k,person,new(a?5:4,[],[],a?[]:[863]),0,true,true,true,false);
        var pay=Op();
        using(var svc=Open()){
            trace=good;
            No(svc.PayChange(Op(),k,r,input,true,true,true));
            host=new(k,255,null,null,null);
            No(svc.PayChange(Op(),k,r,input,true,true));
            No(svc.PayChange(Op(),k,r,input,false,true,true));
            No(svc.PayChange(Op(),k,r,input,true,null,true));
            foreach(var bad in new[]{good with {Allowed=null},good with {Ended=false},good with {Confirmed=false},
                good with {Aborted=true},good with {Key=k with {Attempt=99}},good with {Scenes=[9]},
                good with {Branch=4},good with {Films=[858,859,860,861,862]},good with {Created=[1011887]},
                good with {MenuCancel=a?null:false},good with {Answer=7}}){
                trace=bad;No(svc.PayChange(Op(),k,r,input,true,true,true));
            }
            trace=good;
            foreach(var bad in new[]{r with {Cancelled=true},r with {Target=person with {Slot=3}},
                r with {Target=who},r with {Cast=r.Cast with {Scene=9}},r with {Target=person with {Area=419}}})
                No(svc.PayChange(Op(),k,bad,input,true,true,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==start+(a?0:752),"before");
            var ack=svc.PayChange(pay,k,r,input,true,true,true);
            Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==(a?752:470),"pay "+ack.Reason);
            paid++;
        }
        using(var svc=Open()){
            Check(svc.PayChange(pay,k,r,input,true,true,true).Accepted,"retry pay");
            No(svc.PayChange(Op(),k,r,input,true,true,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==start+(a?752:1222),"double");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,answers}));
