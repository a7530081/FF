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
var plans=JsonSerializer.Deserialize<RangeVisitPlan[]>(File.ReadAllBytes("rangevisit.json"))!;
int high=0;
const int first=69148;
for(int run=0;run<6;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"rangevisit-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachRangeVisit(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<2?69147:69149,76);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>t.Id==(run<2?69148:69150))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.RangeVisitRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.RangeReceipt V(R.RangeVisitRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.RangeReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitRangeVisit(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.RangeReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69150)claim=claim with {Item=2002560,Qty=3};
        void Step(R.RangeReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitRangeVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Enemy!=null){Reject(r,e with {Enemy=0});Reject(r,e with {Position=e.Row.Marker});Reject(r,e with {Complete=null});Reject(r,e with {Owner=false});}
            if(e.Action!=null)Reject(r,e with {Action=null});
            if(e.Dispatch!=null)Reject(r,e with {Dispatch=null});
            if(e.Drop!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=0});Reject(r,e with {Drop=null});}
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var x in rows.Where(x=>x.Stage!=255)){
            int next=rows.First(y=>y.Stage>x.Stage).Stage;
            if(x.Kind==9){
                int[][] sizes=[[3],[1,2],[2,1],[1,1,1]];
                int count=0;
                foreach(int size in sizes[run-2]){
                    var drop=V(x) with {Item=2002560,Qty=size,Count=count,Drop=100+count};
                    count+=size;
                    Step(drop,count==3?next:2);
                    if(count<3){
                        using var r=Open();
                        Reject(r,drop with {Count=count,Qty=1});
                        Reject(r,drop with {Count=count,Qty=3,Drop=500});
                    }
                }
                continue;
            }
            var e=V(x);
            e=(p.Id,x.Stage) switch{
                (69148,2)=>e with {Enemy=11137,Position=8009712,Owner=true,Complete=true},
                (69148,3)=>e with {Enemy=11138,Position=8009714+run*2,Owner=true,Complete=true},
                (69148,4)=>e with {Dispatch=true},
                (69150,1)=>e with {Action=53},
                _=>e
            };
            Step(e,next);
        }
        using(var r=Open()){
            if(p.Id==69150)Reject(r,claim with {Qty=2});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance,"gil");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record RangeVisitPlan(int Id,int Issuer,int Gil,int[][] Rows,RangeVisitItem[] Items);
record RangeVisitItem(int Id,int Count,bool Hq);
