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
Operation Op()=>new($"quality70468-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.Quality70468Path[]>(File.ReadAllText("quality70468.json"))!;
int serial=0,nq=0,hq=0,missing=0;
void Replay(R.Quality70468Path path,bool quality,int answer){
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.Quality70468Observation? trace=null;
    R.Quality70468Proof? proof=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"quality70468-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachQuality70468((x,s)=>trace);
        svc.AttachQuality70468Proof(_=>proof);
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
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?-1:null;
        if(s.Menu!=0)answer/=s.Menu;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.Quality70468Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(end){
                var expected=new R.Quality70468Proof(k,44089,2,quality,op.Id,s.Actor,3,quality?3:5,4,quality?6:4,true,false);
                foreach(var bad in new R.Quality70468Proof?[]{null, expected with {Hq=null},expected with {Hq=!quality},
                    expected with {Operation="old"},expected with {Receiver=s.Actor with {Area=0}},
                    expected with {Settled=null},expected with {Cancelled=true},expected with {NormalBefore=-1},
                    expected with {NormalAfter=4,HighAfter=5},expected with {HighAfter=7},expected with {NormalAfter=2},expected with {Count=1},
                    expected with {Item=44086},expected with {Key=k with {Attempt=serial+1}}}){
                    proof=bad;
                    var deniedProof=svc.Quality70468Visit(op,k,stage,v,menu,choice,true);
                    No(deniedProof);
                    Check(deniedProof.Reason=="missing-fixed-quality","wrong proof failure");
                    if(bad is {Hq:null})missing++;
                }
                int reads=0;var gate=Op();
                svc.AttachQuality70468Proof(_=>++reads==1?expected with {Operation=gate.Id}:null);
                var staleQuality=svc.Quality70468Visit(gate,k,stage,v,menu,choice,true);
                No(staleQuality);Check(staleQuality.Reason=="expired-quality","changed receipt");
                svc.AttachQuality70468Proof(_=>proof);
                proof=expected;
            }
            No(svc.Quality70468Visit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=serial+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {Counter=5},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Check(bad!=good,"invalid negative fixture");trace=bad;
                No(svc.Quality70468Visit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=5};No(svc.Quality70468Visit(Op(),k,stage,v,5,choice,true));
            trace=good with {Answer=0};No(svc.Quality70468Visit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=0};No(svc.Quality70468Visit(Op(),k,stage,v,menu,0,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                No(svc.Quality70468Visit(Op(),k,stage,bad,menu,choice,true));
            var before=svc.GetInventorySnapshot(Op());
            Check(before.Gil==balance && !before.Slots.Any(a=>a.ItemId==44089),"early");
            var ok=svc.Quality70468Visit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end){paid++;if(quality)hq++;else nq++;}


        }
        using(var svc=Open()){
            Check(svc.Quality70468Visit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.Quality70468Visit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>a.Hq==quality) && slots.Sum(a=>a.Quantity)==(end?2:0),"fixed");
            }
        }
    }
}
foreach(bool quality in new[]{false,true})
    for(int answer=0;answer<2;answer++)Replay(paths.Single(),quality,answer);
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,nq,hq,missing,routes=paths.Length}));
