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
Operation Op()=>new($"hospitality-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.HospitalityPath[]>(File.ReadAllText("hospitality.json"))!;
int serial=0,missingQuality=0,menus=0;
void Replay(R.HospitalityPath path,int pick,int answer,bool quality){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.HospitalityProof? proof=null;
    R.HospitalityObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"hospitality-{serial}.json"));
        svc.AttachHospitalityProof(_=>proof);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachHospitality((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu?answer:null,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            0,true,true,true,false);
        var good=new R.HospitalityObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            No(svc.HospitalityVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.HospitalityVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=4};No(svc.HospitalityVisit(Op(),k,stage,v,4,choice,true));
            trace=good with {Answer=0};No(svc.HospitalityVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.HospitalityVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.HospitalityVisit(Op(),k,stage,bad,menu,choice,true));
            if(end){
                var confirmed=new R.HospitalityProof(k,19817,1,quality);
                var absent=svc.HospitalityVisit(Op(),k,stage,v,menu,choice,true);
                No(absent);
                Check(absent.Reason=="missing-fixed-quality","quality gate");
                missingQuality++;
                foreach(var x in new[]{confirmed with {Hq=null},confirmed with {Key=k with {Attempt=99}},
                    confirmed with {Item=5678},confirmed with {Count=2}}){
                    proof=x;No(svc.HospitalityVisit(Op(),k,stage,v,menu,choice,true));
                }
                proof=confirmed;
            }
            if(stage is 2 or 3)
                No(svc.HospitalityVisit(Op(),k,stage,v with {Target=s.Actor with {Slot=stage==2?13:8}},menu,choice,true));
            var before=svc.GetInventorySnapshot(Op());
            Check(before.Gil==balance && !before.Slots.Any(x=>x.ItemId==19817 || path.Options.Any(o=>o.Id==x.ItemId)),"early");
            var ok=svc.HospitalityVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;

            if(s.Menu)menus++;

        }
        using(var svc=Open()){
            Check(svc.HospitalityVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.HospitalityVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            var meals=inv.Slots.Where(x=>x.ItemId==19817);
            Check(meals.All(x=>x.Hq==quality) && meals.Sum(x=>x.Quantity)==(end?1:0),"meal");
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    for(int i=0;i<p.Options.Length;i++)for(int answer=1;answer<=3;answer++)
        foreach(bool quality in new[]{true,false})Replay(p,i,answer,quality);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,missingQuality,menus}));
