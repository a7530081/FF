#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0;
Operation Op()=>new($"shared-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
int retries=0;
T Retry<T>(Func<T> f){
    for(int i=0;;i++)try{return f();}catch(IOException ex) when(i<3 && (ex.HResult&65535) is 1175 or 32 or 33){retries++;Thread.Sleep(75*(i+1));}
}
int serial=0,paidRuns=0;
var plans=JsonSerializer.Deserialize<SpirePlan[]>(File.ReadAllBytes("spire.json"))!;
foreach(var p in plans)
for(int run=0;run<(p.Id==68490?2:12);run++){
    serial++;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"spire-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachSpire(true);return svc;
    }
    bool drops=p.Id==68490;
    var k=new R.RouteKey("offline","10",p.Id,serial);
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),drops?67992:67993,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),p.Id,p.Issuer).Accepted,"accept "+p.Id);
    }
    var rows=p.Rows.Select(a=>new R.SpireRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6])).ToList();
    R.SpireVisit V(R.SpireRow row,int count=0,int scene=0)=>new(k,Op().Id,row,620,count,scene,true,false,
        rows.SingleOrDefault(x=>x.Stage==row.Stage && x.Kind==10)?.Level,row.Kind==9?1:null);
    QuestOutcome Send(R r,R.SpireVisit e,bool stale=false){
        var o=new Operation(e.Event,k.Owner,k.Actor);
        return Retry(()=>r.VisitSpire(o,e,_=>stale?null:e,true));
    }
    void Reject(R r,R.SpireVisit e,bool stale=false){
        Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
    }
    void Step(R.SpireVisit e,int next){
        using var r=Open();
        Check(!r.VisitSpire(new(e.Event,k.Owner,k.Actor),e,_=>throw new Exception()).Accepted,"off");
        Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
        Reject(r,e with {Before=e.Before+1});Reject(r,e with {Row=e.Row with {Level=0}});
        Reject(r,e with {Row=e.Row with {Condition=-1}});Reject(r,e with {Row=e.Row with {Slot=-1}});
        if(e.Range!=null)Reject(r,e with {Range=null});
        if(e.After!=null)Reject(r,e with {After=9});
        if(e.Other!=null)Reject(r,e with {Other=0});
        if(e.Row.Stage>1)Reject(r,e with {Key=k with {Attempt=999}});
        Check(Send(r,e).Entry?.Seq==next,"step "+e);
        Check(Send(r,e,true).Accepted,"retry");
        Reject(r,e);Reject(r,e with {Before=e.Before+1});
    }
    var claim=V(rows.Last(),0,drops?4:49);
    int rank=run;
    foreach(var group in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
        var points=group.Where(x=>x.Kind!=10).ToList();
        using(var r=Open()){Reject(r,claim);if(group.Any(x=>x.Kind==10))Reject(r,V(points[0]));}
        if(group.Any(x=>x.Kind==10))Step(V(group.First()),group.Key);
        for(int i=0;points.Count>0;i++){
            int j=rank%points.Count;rank/=points.Count;
            var x=points[j];points.RemoveAt(j);
            Step(V(x,drops?0:i),points.Count>0?group.Key:rows.First(z=>z.Stage>group.Key).Stage);
        }
    }
    if(drops){
        using(var r=Open())Reject(r,claim);
        Step(V(rows.Last(),1,3) with {Other=1,After=0},255);
    }
    using(var r=Open()){
        Reject(r,claim with {Scene=0});Reject(r,claim with {Key=k with {Attempt=999}});
        Check(!r.QuestComplete(Op(),p.Id,claim.Row.Actor,-1).Accepted,"bypass");
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
        var result=Send(r,claim);
        Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id);
        Check(Send(r,claim,true).Cleared,"receipt");paidRuns++;
    }
    using(var r=Open()){
        Reject(r,claim);Check(r.GetInventorySnapshot(Op()).Gil==balance+p.Gil,"gil");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid=paidRuns,retries}));
record SpirePlan(int Id,int Issuer,int Gil,int[][] Rows);
