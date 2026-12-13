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
Operation Op()=>new($"dawntrail-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.DawnTrailPath[]>(File.ReadAllText("dawntrail.json"))!;
int serial=0,menus=0,gates=0;
void Replay(R.DawnTrailPath path,int? answer,int order=0,bool quality=false){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.LayerContact? contact=null;
    R.ObjectEvent? proof=null;
    R.DawnTrailProof? reward=null;
    R.ResolvedCast? cast=null;
    R.DawnTrailObservation? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"dawntrail-{serial}.json"));
        svc.AttachCastEvidence((x,s)=>cast);
        svc.AttachLayerContact(_=>contact);
        svc.AttachObjectEvent((x,s)=>proof);
        svc.AttachDawnTrailProof(_=>reward);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachDawnTrail((x,s)=>trace);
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
        var good=new R.DawnTrailObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,guard?false:null,s.Gate?true:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            cast=s.Missing.Length==0?null:new(k,stage,s.Missing,true);
            if(s.Team.Length>0 || s.Kind is "interact-eobj" or "unresolved"){
                No(svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true));
                var people=s.Team.ToList();
                int code=order;
                for(int j=people.Count;j>1;j--){
                    int a=code%j;code/=j;
                    (people[a],people[j-1])=(people[j-1],people[a]);
                }
                int[] eventItems=k.Quest==70783 && stage is 2 or 3?[2003709,1]:[];
                bool key=k.Quest==70783 && stage==2;
                var done=new R.ObjectEvent(k,stage,s.Actor,true,false,people.ToArray(),key?0:Math.Max(1,people.Count),
                    key?1:0,k.Quest==70908 && stage==3?11860973:null,eventItems);
                foreach(var x in new[]{done with {Key=k with {Attempt=100}},done with {Stage=0},done with {Done=null},
                    done with {Cancelled=true},done with {Target=s.Actor with {Level=11041635,Npc=2014474}},
                    done with {Range=11860975},done with {AL=7},done with {AH=2},done with {Items=[2003709,0]},
                    done with {People=[s.Actor]}}){
                    proof=x;No(svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true));
                }
                if(people.Count>0){
                    proof=done with {People=people.Select(_=>people[0]).ToArray()};
                    No(svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true));
                }
                if(eventItems.Length>0){
                    proof=done with {Items=[]};
                    var wrongItems=svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true);
                    No(wrongItems);Check(wrongItems.Reason=="unconfirmed-items","event item gate");
                }
                proof=done;
            }
            if(s.Missing.Length!=0){
                cast=null;
                var refused=svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true);
                No(refused);Check(refused.Reason=="unresolved-actors","missing actors");
                cast=new(k,stage,[],true);
                No(svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true));
                cast=new(k,stage,s.Missing,true);
            }
            No(svc.DawnTrailVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {Flag=true},good with {Yes=false},
                good with {Answer=4},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                No(svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=0};No(svc.DawnTrailVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};No(svc.DawnTrailVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.DawnTrailVisit(Op(),k,stage,bad,menu,choice,true));
            if(end && path.Fixed.Length!=0){
                var expected=new R.DawnTrailProof(k,path.Fixed.Single(),2,quality,op.Id,s.Actor,3,quality?3:5,4,quality?6:4,true,false);
                foreach(var bad in new R.DawnTrailProof?[]{null,expected with {Hq=null},expected with {Hq=!quality},
                    expected with {Operation="old"},expected with {Receiver=s.Actor with {Area=0}},
                    expected with {Settled=null},expected with {Cancelled=true},expected with {NormalBefore=-1},
                    expected with {NormalAfter=4,HighAfter=5},expected with {HighAfter=7},expected with {NormalAfter=2},expected with {Key=k with {Attempt=77}},expected with {Count=1},expected with {Item=1}}){
                    reward=bad;
                    var refused=svc.DawnTrailVisit(op,k,stage,v,menu,choice,true);
                    No(refused);Check(refused.Reason=="missing-fixed-quality","fixed quality");
                }
                int reads=0;var gate=Op();
                svc.AttachDawnTrailProof(_=>++reads==1?expected with {Operation=gate.Id}:null);
                var staleQuality=svc.DawnTrailVisit(gate,k,stage,v,menu,choice,true);
                No(staleQuality);Check(staleQuality.Reason=="expired-quality","changed receipt");
                svc.AttachDawnTrailProof(_=>reward);
                reward=expected;
            }
            if(k.Quest==70908 && stage==3){
                var seen=new R.LayerContact(k,op.Id,11860975,11860973,15,15,1,1,true,true,true);
                foreach(var bad in new R.LayerContact?[]{null,seen with {Key=k with {Attempt=0}},seen with {Operation="old"},
                    seen with {Marker=11860973},seen with {Placement=11860975},seen with {Visible=false},seen with {Active=null},
                    seen with {Interacted=false},seen with {Source=91},seen with {Current=2}}){
                    contact=bad;var refusal=svc.DawnTrailVisit(op,k,stage,v,menu,choice,true);
                    No(refusal);Check(refusal.Reason=="missing-layer-contact","wrong layer gate "+refusal.Reason);
                }
                int calls=0;var staleOp=Op();
                svc.AttachLayerContact(_=>++calls==1?seen with {Operation=staleOp.Id}:null);
                var expired=svc.DawnTrailVisit(staleOp,k,stage,v,menu,choice,true);
                No(expired);Check(expired.Reason=="expired-layer-contact","layer changed");
                contact=seen;svc.AttachLayerContact(_=>contact);
            }
            var before=svc.GetInventorySnapshot(Op());
            Check(before.Gil==balance && !before.Slots.Any(a=>path.Fixed.Contains(a.ItemId)),"early");
            var ok=svc.DawnTrailVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;

            if(s.Menu)menus++;
            if(s.Gate)gates++;
        }
        using(var svc=Open()){
            Check(svc.DawnTrailVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.DawnTrailVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            for(int j=0;j<path.Fixed.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Fixed[j]);
                Check(slots.All(a=>a.Hq==quality) && slots.Sum(a=>a.Quantity)==(end?2:0),"choice");
            }
        }
    }
}
foreach(var p in paths){
    for(int i=0;i<(p.Steps.Any(s=>s.Team.Length==3)?6:1);i++)
        foreach(bool hq in p.Fixed.Length>0?new[]{true,false}:new[]{false})
            if(p.Id==70482){Replay(p,1,i,hq);Replay(p,2,i,hq);}
            else Replay(p,null,i,hq);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,menus,gates}));
