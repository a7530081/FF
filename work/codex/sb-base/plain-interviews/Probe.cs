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
InventorySnapshot Snapshot(R r){var op=Op();return Retry(()=>r.GetInventorySnapshot(op));}
T Retry<T>(Func<T> f){
    for(int i=0;;i++)try{return f();}catch(IOException ex) when(i<5 && (ex.HResult&65535) is 1175 or 32 or 33){retries++;Thread.Sleep(75*(i+1));}
}
var plans=JsonSerializer.Deserialize<PlainPlan[]>(File.ReadAllBytes("plain.json"))!;
int high=0;
const int first=68166;
for(int run=0;run<12;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"plain-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachPlain(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,68035,65);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.PlainRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?Snapshot(r).Slots.Where(s=>s.ItemId==5718 && !s.Hq).Sum(s=>s.Quantity):Snapshot(r).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.PlainVisit V(R.PlainRow x)=>new(k,Op().Id,x,x.Area,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.PlainVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitPlain(o,e,_=>stale?null:e,true,e.Row.Kind==23?"say":null,e.Row.Kind==23?"你是模兒族的嗎":null));
        }
        void Reject(R r,R.PlainVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick,Movie=p.Id switch{68166=>1435,68037=>1436,68038=>1437,_=>(int?)null}};
        void Step(R.PlainVisit e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitPlain(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=null});Reject(r,e with {After=0-1});}
            if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
            if(e.Zero!=null){Reject(r,e with {Zero=null});Reject(r,e with {Zero=2});Reject(r,e with {Area=613});}
            if(e.KillReceipt!=null){Reject(r,e with {Dropped=false});Reject(r,e with {KillReceipt=null});}
            if(e.Matched!=null){
                Reject(r,e with {Matched=false});
                foreach(var other in rows.Where(y=>y.Kind==23 && y.Actor!=1020281))Reject(r,e with {Row=other});
                Check(!r.VisitPlain(o,e,_=>e,true,"party","你是模兒族的嗎").Accepted,"channel");
                Check(!r.VisitPlain(o,e,_=>e,true,"say","你是模兒族的嗎 ").Accepted,"text");
            }
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1,After=e.After+1});
        }
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            var points=g.Where(x=>x.Kind!=23 || x.Actor==1020281).ToList();
            var next=rows.First(x=>x.Stage>g.Key).Stage;
            if(points[0].Kind==9){
                for(int j=0;j<2;j++)Step(V(points[0]) with {Count=j,Item=2002204,After=j+1,KillReceipt=100+j,Dropped=true},j==0?g.Key:next);
                continue;
            }
            int rank=run;
            for(int j=0;points.Count>0;j++){
                int idx=rank%points.Count;rank/=points.Count;
                var x=points[idx];points.RemoveAt(idx);
                Step(V(x) with {Count=j,Matched=x.Kind==23?true:null,Zero=x.Kind==15?0:null,Dispatched=p.Id==68038?true:null},points.Count==0?next:g.Key);
            }
        }
        if(p.Id==68037)Step(V(rows.Last() with {Scene=2}) with {Count=2,Item=2002204,After=0},255);
        using(var r=Open()){
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});
            if(claim.Movie!=null)Reject(r,claim with {Movie=null});
            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");
            if(pick<0)Check(Qty(r)==prior+3,"fixed");else{Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record PlainPlan(int Id,int Issuer,int Gil,int[][] Rows,PlainItem[] Items);
record PlainItem(int Id,int Count,bool Hq);
