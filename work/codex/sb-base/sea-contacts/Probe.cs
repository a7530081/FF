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
var plans=JsonSerializer.Deserialize<SeaPlan[]>(File.ReadAllBytes("sea.json"))!;
int high=0;
for(int run=0;run<12;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"sea-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachSea(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),68014,62);
        balance=r.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.SeaRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?0:r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.SeaVisit V(R.SeaRow row,int count=0)=>new(k,Op().Id,row,613,count,row.Bit==0?null:false,true,false,
            rows.SingleOrDefault(x=>x.Stage==row.Stage && x.Kind==10)?.Level,
            p.Id==68489 && row.Stage is 2 or 3?2002385+row.Stage:null);
        QuestOutcome Send(R r,R.SeaVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitSea(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.SeaVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick,Menu=p.Id==68489?null:run/6+1,
            MovieA=p.Id==68015?1611:null,MovieB=p.Id==68015?1410:null};
        void Step(R.SeaVisit e,int next){
            using var r=Open();
            Check(!r.VisitSea(new(e.Event,k.Owner,k.Actor),e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Count=e.Count+1});Reject(r,e with {Row=e.Row with {Level=0}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Range!=null)Reject(r,e with {Range=null});
            if(e.Item!=null)Reject(r,e with {Item=9});
            if(e.Other!=null){Reject(r,e with {Other=null});Reject(r,e with {Remaining=1});}
            if(e.Row.Stage>1)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");
            Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        int rank=run;
        foreach(var group in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            var points=group.Where(x=>x.Kind!=10).ToList();
            if(group.Any(x=>x.Kind==10)){
                using(var r=Open())Reject(r,V(points[0]));
                Step(V(group.First()),group.Key);
            }
            for(int i=0;points.Count>0;i++){
                int j=rank%points.Count;rank/=points.Count;
                var x=points[j];points.RemoveAt(j);
                Step(V(x,i),points.Count>0?group.Key:rows.First(z=>z.Stage>group.Key).Stage);
            }
        }
        if(p.Id==68489)Step(V(rows.Last() with {Scene=19}) with {Item=2002387,Other=2002388,Remaining=0},255);
        using(var r=Open()){
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});
            if(claim.Menu!=null)Reject(r,claim with {Menu=3});
            if(claim.MovieA!=null){Reject(r,claim with {MovieA=null});Reject(r,claim with {MovieB=null});}
            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(r.GetInventorySnapshot(Op()).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(r.GetInventorySnapshot(Op()).Gil==balance,"gil");
            if(pick>=0){Check(Qty(r)==prior+p.Items[pick].Count,"qty");if(p.Items[pick].Hq)high++;}
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record SeaPlan(int Id,int Issuer,int Gil,int[][] Rows,SeaItem[] Items);
record SeaItem(int Id,int Count,bool Hq);
