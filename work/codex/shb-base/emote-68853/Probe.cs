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
var plans=JsonSerializer.Deserialize<EmoteRoutePlan[]>(File.ReadAllBytes("emoteroute.json"))!;
int high=0;
const int first=68853;
for(int run=0;run<18;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"emoteroute-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachEmoteRoute(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,68852,73);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.EmoteRouteRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.EmoteReceipt V(R.EmoteRouteRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.EmoteReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitEmoteRoute(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.EmoteReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Menu=p.Id==68853?run%3+1:run/9+1,Menu2=p.Id==68853?null:run/3%3+1};
        void Step(R.EmoteReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitEmoteRoute(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Gesture!=null){Reject(r,e with {Gesture=null});Reject(r,e with {Gesture=104});Reject(r,e with {Row=e.Row with {Kind=1}});}
            if(e.Encounter is {} enemy){
                Reject(r,e with {Encounter=enemy with {Level=0}});Reject(r,e with {Owner=false});
                Reject(r,e with {Finished=null});Reject(r,e with {Encounter=null});Reject(r,e with {Row=enemy,Prior=null});
            }
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        foreach(var x in rows.Where(x=>x.Stage!=255)){
            var e=V(x);
            if(x.Kind==2)e=e with {Gesture=105};
            if(p.Id==68854 && x.Stage==3){
                int i=run%7;
                int[] pos=[7948094,7948095,7948096,7948097,7948100,7948101,7948105];
                e=e with {Owner=true,Finished=true,Encounter=new R.EmoteRouteRow(p.Id,3,11+i,5,i<4?10841:i<6?10842:10843,pos[i],8010851,0,13+i,816)};
            }
            Step(e,rows.First(y=>y.Stage>x.Stage).Stage);
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=null});Reject(r,claim with {Menu2=4});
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
record EmoteRoutePlan(int Id,int Issuer,int Gil,int[][] Rows,EmoteRouteItem[] Items);
record EmoteRouteItem(int Id,int Count,bool Hq);
