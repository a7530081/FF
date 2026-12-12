#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"shared-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
int retries=0;
T Retry<T>(Func<T> f){
    for(int i=0;;i++)try{return f();}catch(IOException ex) when(i<3 && (ex.HResult&65535) is 1175 or 32 or 33){retries++;Thread.Sleep(75*(i+1));}
}
var plan=JsonSerializer.Deserialize<PortPlan[]>(File.ReadAllBytes("port.json"))!.Single();
var rows=plan.Rows.Select(a=>new R.PortRow(a[0],a[1],a[2],a[3],a[4])).ToList();
for(int run=0;run<12;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"port-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachPort(true);return svc;
    }
    int Qty(R r)=>r.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==20306 && !x.Hq).Sum(x=>x.Quantity);
    int prior;long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),68008,61);
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Qty(r);
        Check(r.QuestAccept(Op(),plan.Id,plan.Issuer).Accepted,"accept");
    }
    var k=new R.RouteKey("offline","10",plan.Id,run+1);
    R.PortEvent V(R.PortRow row,int before,int after,int count)=>new(k,Op().Id,row,628,2002099,before,after,count,
        row.Stage is 5 or 255?null:false,true,false,row.Stage==2?7005899:null);
    QuestOutcome Send(R r,R.PortEvent e,bool stale=false){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        return Retry(()=>r.PortVisit(o,e,_=>stale?null:e,true));
    }
    void Reject(R r,R.PortEvent e,bool stale=false){
        Check(!Send(r,e with {Token=Op().Id},stale).Accepted,"denial "+e);denied++;
    }
    var claim=V(rows.Last(),0,0,0);
    int held=0,rank=run%6;
    foreach(var group in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
        var points=group.ToList();
        for(int i=0;points.Count>0;i++){
            using var r=Open();
            int j=rank%points.Count;rank/=points.Count;
            var x=points[j];points.RemoveAt(j);
            int after=x.Stage==1?5+run/6:x.Stage==2?5:held-1;
            var e=V(x,held,after,i);
            Check(!r.PortVisit(new(e.Token,k.Owner,k.Actor),e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Before=held+1});Reject(r,e with {After=9});Reject(r,e with {Item=0});
            Reject(r,e with {Count=i+1});Reject(r,e with {Row=x with {Level=0}});Reject(r,e with {Prior=true});
            if(x.Stage==2)Reject(r,e with {Range=null});
            if(x.Stage>1)Reject(r,e with {Key=k with {Attempt=999}});
            if(x.Scene>0)Reject(r,e with {Row=x with {Scene=0}});
            int next=points.Count>0?group.Key:rows.First(t=>t.Stage>group.Key).Stage;
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");
            Reject(r,e);if(points.Count>0)Reject(r,V(x,after,after-1,i+1));
            held=after;
        }
    }
    using(var r=Open()){
        Reject(r,claim with {Before=1});Reject(r,claim with {Key=k with {Attempt=999}});
        Check(!r.QuestComplete(Op(),plan.Id,claim.Row.Actor,-1).Accepted,"bypass");
        Check(Qty(r)==prior && r.GetInventorySnapshot(Op()).Gil==balance,"early");
        var result=Send(r,claim);
        Check(result.Cleared && result.Reward?.Gil==plan.Gil,"pay "+result.Reason);
        Check(Send(r,claim,true).Cleared,"retry");paid++;
    }
    using(var r=Open()){
        Reject(r,claim);
        Check(r.GetInventorySnapshot(Op()).Gil==balance+plan.Gil && Qty(r)==prior+1,"persist");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries}));
record PortPlan(int Id,int Issuer,int Gil,int[][] Rows);
