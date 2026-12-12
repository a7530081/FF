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
Operation Op()=>new($"travelparty-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.TravelPartyPath[]>(File.ReadAllText("travelparty.json"))!;
int serial=0,menus=0,gates=0;
void Replay(R.TravelPartyPath path,int? answer,int order=0){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.PartyProof? proof=null;
    R.TravelPartyObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"travelparty-{serial}.json"));
        svc.AttachPartyProof((x,s)=>proof);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachTravelParty((x,s)=>trace);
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
        bool end=stage==255,guard=s.HasBranch && !end;
        host=new(k,stage,null,null,null);
        int? menu=s.Menu?answer:null,choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].HasBranch?0:null,true,true,true,false);
        var good=new R.TravelPartyObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,s.Gate?true:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(s.Friend!=null){
                No(svc.TravelPartyVisit(Op(),k,stage,v,menu,choice,true));
                var people=s.Team.ToArray();
                if(people.Length==3){
                    int a=order/4,b=(a+1+(order/2)%2)%3;
                    people=[s.Team[a],s.Team[b],s.Team[3-a-b]];
                }
                if(people.Length==2 && order%2==1)Array.Reverse(people);
                var okProof=new R.PartyProof(k,stage,s.Friend,true,true,true,k.Quest==69946 && stage==4?8951545:null,
                    people,Enumerable.Range(1,people.Length).ToArray());
                foreach(var x in new[]{okProof with {Key=k with {Attempt=1234}},okProof with {Stage=99},
                   okProof with {Active=false},okProof with {Present=null},okProof with {Finished=false},
                   okProof with {Friend=s.Friend with {Slot=99}},okProof with {AreaEvent=8951555},
                   okProof with {Totals=[44]},okProof with {People=[s.Friend]}}){
                    proof=x;No(svc.TravelPartyVisit(Op(),k,stage,v,menu,choice,true));
                }
                if(people.Length>0){
                    proof=okProof with {People=people.Skip(1).ToArray()};
                    No(svc.TravelPartyVisit(Op(),k,stage,v,menu,choice,true));
                    proof=okProof with {People=people.Select(_=>people[0]).ToArray()};
                    No(svc.TravelPartyVisit(Op(),k,stage,v,menu,choice,true));
                }
                proof=okProof;
            }
            No(svc.TravelPartyVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {Flag=true},good with {Yes=false},
                good with {Answer=4},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.TravelPartyVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=0};No(svc.TravelPartyVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.TravelPartyVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.TravelPartyVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.TravelPartyVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;

            if(s.Menu)menus++;
            if(s.Gate)gates++;
        }
        using(var svc=Open()){
            Check(svc.TravelPartyVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.TravelPartyVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
        }
    }
}
foreach(var p in paths){
    if(p.Id==69946){for(int i=0;i<12;i++)for(int a=1;a<=2;a++)Replay(p,a,i);}
    else Replay(p,null);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,menus,gates}));
