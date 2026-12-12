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
int arrivalDenied=0,bindingDenied=0,n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"lunarproof-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.LunarProofPath[]>(File.ReadAllText("lunarproof.json"))!;
int serial=0,menus=0,gates=0;
void Replay(R.LunarProofPath path,int? answer,int pick=-1,int order=0){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.LunarProofEvent? proof=null;
    R.LunarProofArrival? arrival=null;
    R.LunarProofObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"lunarproof-{serial}.json"));
        svc.AttachLunarProofArrival(x=>arrival);
        svc.AttachLunarProofEvent((x,s)=>proof);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachLunarProof((x,s)=>trace);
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
        int? menu=s.Menu?answer:null,choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].HasBranch?0:null,true,true,true,false);
        var good=new R.LunarProofObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,s.Gate?true:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(s.Kind is "interact-eobj" or "unresolved"){
                No(svc.LunarProofVisit(Op(),k,stage,v,menu,choice,true));
                var people=s.Team.ToList();
                int code=order;
                for(int j=people.Count;j>1;j--){
                    int a=code%j;code/=j;
                    (people[a],people[j-1])=(people[j-1],people[a]);
                }
                int[] eventItems=stage switch {
                    2=>[2003445,1],3=>[2003445,0,2003446,1],4=>[2003446,0],_=>[]
                };
                var done=new R.LunarProofEvent(k,stage,s.Actor,true,false,people.ToArray(),1,0,null,eventItems);
                foreach(var x in new[]{done with {Key=k with {Attempt=100}},done with {Stage=0},done with {Done=null},
                    done with {Cancelled=true},done with {Target=s.Actor with {Level=9563587,Npc=2013236}},
                    done with {Range=9329927},done with {AL=7},done with {AH=2},done with {Items=[2003446,1]},
                    done with {People=[s.Actor]}}){
                    proof=x;No(svc.LunarProofVisit(Op(),k,stage,v,menu,choice,true));
                }
                if(people.Count>0){
                    proof=done with {People=people.Select(_=>people[0]).ToArray()};
                    No(svc.LunarProofVisit(Op(),k,stage,v,menu,choice,true));
                }
                if(eventItems.Length>0){
                    proof=done with {Items=[]};
                    var wrongItems=svc.LunarProofVisit(Op(),k,stage,v,menu,choice,true);
                    No(wrongItems);Check(wrongItems.Reason=="unconfirmed-items","event item gate");
                }
                proof=done;
            }
            if(end){
                var arrived=arrival!;
                foreach(var wrong in new R.LunarProofArrival?[]{null,arrived with {From=958},arrived with {To=1119},
                    arrived with {Key=k with {Attempt=k.Attempt+1}},arrived with {Entered=false},arrived with {Cancelled=true},
                    arrived with {Departure="unknown"},arrived with {Departure=""}}){
                    arrival=wrong;
                    var refused=svc.LunarProofVisit(Op(),k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason=="unconfirmed-arrival","arrival gate");
                    arrivalDenied++;
                }
                arrival=arrived;
            }
            if(stage is 1 or 255){
                No(svc.LunarProofVisit(Op(),k,stage,v with {Cast=v.Cast with {Created=[]}},menu,choice,true));
                bindingDenied++;
            }
            if(stage is 3 or 255){
                var oldBound=s.Bound.Where(x=>x.Level!=9563975 && x.Level!=9553520).ToArray();
                Check(oldBound.Length==s.Bound.Length-1,"native binding");
                No(svc.LunarProofVisit(Op(),k,stage,v with {Cast=v.Cast with {Bound=oldBound}},menu,choice,true));
                bindingDenied++;
            }
            No(svc.LunarProofVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {Flag=true},good with {Yes=false},
                good with {Answer=4},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.LunarProofVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=0};No(svc.LunarProofVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.LunarProofVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.LunarProofVisit(Op(),k,stage,bad,menu,choice,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.LunarProofVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(stage==5)arrival=new(k,op.Id,1119,958,true,false);
            if(end)paid++;

            if(s.Menu)menus++;
            if(s.Gate)gates++;
        }
        using(var svc=Open()){
            Check(svc.LunarProofVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.LunarProofVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Options.Length;j++){
                var selected=inv.Slots.Where(a=>a.ItemId==path.Options[j]);
                Check(selected.All(a=>!a.Hq) && selected.Sum(a=>a.Quantity)==(end && j==pick?path.Counts[j]:0),"optional");
            }
            for(int j=0;j<path.Fixed.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Fixed[j]);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    for(int i=0;i<p.Options.Length;i++)Replay(p,null,i);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,menus,gates,arrivalDenied,bindingDenied}));
