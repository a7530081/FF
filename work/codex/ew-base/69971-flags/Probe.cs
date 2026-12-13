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
Operation Op()=>new($"orbitobject-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
var paths=JsonSerializer.Deserialize<R.OrbitObjectPath[]>(File.ReadAllText("orbitobject.json"))!;
int mode=0;int serial=0,proofChecks=0,retries=0;
void Replay(R.OrbitObjectPath path,int pick,int answer,int order){
    for(int attempt=0;;attempt++){
        var prior=(checks,denied,paid,proofChecks);
        try{Run(path,pick,answer,order);return;}
        catch(IOException ex) when(attempt<2 && OperatingSystem.IsWindows() &&
            (ex.HResult & 65535)==1175 && ex.StackTrace?.Contains("WriteEnvelope")==true){
            (checks,denied,paid,proofChecks)=prior;
            retries++;
            System.Threading.Thread.Sleep(150);
        }
    }
}
void Run(R.OrbitObjectPath path,int pick,int answer,int order,int missing=0){
    var steps=path.Steps.ToArray();
    if(path.Id==69971){
        int selector=order;
        steps=steps.GroupBy(s=>s.Stage).Select(g=>{
            int i=selector%g.Count();selector/=g.Count();return g.ElementAt(i);
        }).ToArray();
    }
    path=path with {Steps=steps};
    var k=new R.RouteKey("offline","10",path.Id,++serial);
    R.RouteLedger? host=null;
    R.OrbitObjectObservation? trace=null;
    R.SearchProof? ledger=null,capture=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"orbitobject-{serial}.json"));
        svc.AttachSearchProof((x,y)=>ledger,(x,y)=>capture);
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachOrbitObject((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),path.Prior.Where(x=>x!=missing).ToArray(),path.Level);
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=s.Kind=="interact-eobj",end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        var (id,qty)=path.Id switch {69926=>(2003228,1),_=>(0,0)};
        bool trade=end && id!=0;

        host=new(k,stage,null,null,null);
        var answers=s.Menu.Select(width=>{int a=answer%width+1;answer/=width;return a;}).ToArray();
        int? menu=answers.Length==0?null:answers[0],choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        bool alt=path.Id==69971 && obj || path.Id==69926 && stage==4;
        var good=new R.OrbitObjectObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(obj?count:0):null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            trade?id:null,trade?qty:null,trade?true:null,trade?qty:null,answers,alt?s.Actor.Level:null,alt?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            if(obj){
                int target=s.Actor.Npc-2012155-3*(stage-1);
                int selected=1<<target,other=1<<((target+1)%3);
                int bits=(mode%2==1?other:0) | (mode>=2?1<<((target+2)%3):0);
                var p=new R.SearchProof(k,op.Id,1000L+n,stage,s.Actor,s.Scenes.Single(),
                    s.Actor.Npc-2012155-3*(stage-1)+1,0,1,true,stage<4?true:null,stage<4?true:null,stage==4?true:null,bits,bits|selected);
                void Reject(R.SearchProof? record,R.SearchProof? seen){
                    ledger=record;capture=seen;
                    No(svc.OrbitObjectVisit(op,k,stage,v,menu,choice,true));proofChecks++;
                }
                Reject(null,p);Reject(p,null);Reject(p,p with {Event=p.Event-1});
                foreach(var bad in new[]{p with {Key=k with {Attempt=0}},p with {OperationId="old"},p with {Stage=0},
                    p with {Actor=s.Actor with {Level=1}},p with {Scene=5},p with {Bit=0},p with {AfterAL=0},
                    p with {BeforeMask=null},p with {AfterMask=null},p with {BeforeMask=-1},p with {AfterMask=8},
                    p with {BeforeMask=bits|selected},p with {AfterMask=bits},p with {AfterMask=(bits|selected)^other},
                    p with {GoalSelected=false},stage<4?p with {Synced=false}:p with {TerminalCredit=null}})
                    Reject(bad,bad);
                ledger=p;capture=p with {};
            }
            No(svc.OrbitObjectVisit(op,k,stage,v,menu,choice));
            Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.OrbitObjectVisit(op,k,stage,v,menu,choice,true);
            Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
            if(end)paid++;


        }
        using(var svc=Open()){
            Check(svc.OrbitObjectVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                No(svc.OrbitObjectVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            foreach(int item in path.Fixed){
                var slots=inv.Slots.Where(a=>a.ItemId==item);
                Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"fixed");
            }
            for(int j=0;j<path.Options.Length;j++){
                var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
            }
        }
    }
}
for(mode=0;mode<4;mode++)foreach(var p in paths){
    int combinations=p.Steps.SelectMany(s=>s.Menu).Aggregate(1,(n,width)=>n*width);
    int orders=p.Id switch {69971=>81,69926=>24,69928=>2,_=>1};
    for(int a=0;a<Math.Max(combinations,orders);a++)
        Replay(p,-1,a%combinations,a%orders);
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,proofChecks,retries,routes=paths.Length}));
