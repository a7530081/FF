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
Operation Op()=>new($"villagerescue-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.VillageRescuePath[]>(File.ReadAllText("villagerescue.json"))!;
int serial=0,rescues=0;
void Replay(R.VillageRescuePath path,int pick,int[] order){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.VillageReceipt[]? evidence=null;
    R.VillageRescueObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"villagerescue-{serial}.json"));
        svc.AttachVillageEvidence(_=>evidence);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachVillageRescue((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior,path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        if(i==1){
            host=new(k,1,null,null,null);
            var receiptOp=Op();
            int bh=0,al=0;
            var rows=order.Select(j=>{
                if(j==2)al++;else bh++;
                return new R.VillageReceipt(k,1,path.Team[j],true,false,bh,al);
            }).ToArray();
            using(var svc=Open()){
                No(svc.ConfirmVillage(Op(),k,true));
                evidence=rows;
                No(svc.ConfirmVillage(Op(),k));
                foreach(int j in order){
                    evidence=rows.Take(j).ToArray();
                    No(svc.ConfirmVillage(Op(),k,true));
                    var x=rows[j];
                    foreach(var bad in new[]{x with {Key=k with {Attempt=1234}},x with {Stage=0},
                        x with {Actor=rows[(j+1)%3].Actor},x with {Actor=x.Actor with {Level=6843215}},
                        x with {Actor=x.Actor with {Slot=14}},x with {Finished=null},x with {Cancelled=true},
                        x with {BH=x.BH+1},x with {AL=x.AL+1}}){
                        evidence=rows.ToArray();evidence[j]=bad;
                        No(svc.ConfirmVillage(Op(),k,true));
                    }
                }
                evidence=rows;
                var result=svc.ConfirmVillage(receiptOp,k,true);
                Check(result.Accepted && result.Entry?.Seq==255,"rescue "+result.Reason);
                rescues++;
            }
            using(var svc=Open()){
                Check(svc.ConfirmVillage(receiptOp,k,true).Accepted,"rescue retry");
                No(svc.ConfirmVillage(Op(),k,true));
            }
        }
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end;
        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            0,true,true,true,false);
        var good=new R.VillageRescueObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            No(svc.VillageRescueVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.VillageRescueVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=2};No(svc.VillageRescueVisit(Op(),k,stage,v,2,choice,true));
            trace=good with {Answer=0};No(svc.VillageRescueVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.VillageRescueVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.VillageRescueVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.VillageRescueVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==1),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;

        }
        using(var svc=Open()){
            Check(svc.VillageRescueVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.VillageRescueVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    for(int i=0;i<p.Options.Length;i++)
        for(int a=0;a<3;a++)for(int b=0;b<3;b++)if(a!=b)Replay(p,i,[a,b,3-a-b]);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,rescues}));
