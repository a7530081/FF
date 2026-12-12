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
var plans=JsonSerializer.Deserialize<WatchPlan[]>(File.ReadAllBytes("watch.json"))!;
int high=0;
const int first=68031;
for(int run=0;run<12;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"watch-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachWatch(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),first-1,64);
        balance=r.GetInventorySnapshot(Op()).Gil;
    }
    foreach(var p in plans.Where(x=>x.Id==first || x.Id==first+1)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.WatchRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7])).ToList();
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        int Qty(R r)=>pick<0?0:r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
        int prior;
        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            Check(res.Accepted,"accept "+p.Id+" "+res.Reason);prior=Qty(r);
        }
        R.WatchVisit V(R.WatchRow x)=>new(k,Op().Id,x,614,x.Bit==0?null:false,true,false);
        QuestOutcome Send(R r,R.WatchVisit e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitWatch(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.WatchVisit e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick,Movie=p.Id==68031?1426:1427,Item=p.Id==68031?2002068:null};
        foreach(var g in rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            var targets=g.ToList();
            if(targets.Count==3)targets=[targets[run%3]];
            if(targets.Count==2 && run/3%2==1)targets.Reverse();
            for(int j=0;j<targets.Count;j++){
                var x=targets[j];
                using var r=Open();
                var e=V(x) with {Count=j,Item=p.Id==68031 && x.Stage>=2?2002068:null,
                    Dispatched=p.Id==68031 && x.Stage==2?true:null,Emote=x.Kind==2?59:null};
                if(x.Scene!=0)e=e with {ResultId=x.Scene switch{12=>8,17=>9,_=>10},Success=true};
                Check(!r.VisitWatch(new(e.Event,k.Owner,k.Actor),e,_=>throw new Exception()).Accepted,"off");
                Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
                Reject(r,e with {Row=x with {Marker=0}});Reject(r,e with {Row=x with {Level=-1}});
                Reject(r,e with {Prior=true});Reject(r,e with {Row=x with {Slot=-1}});
                if(e.Item!=null)Reject(r,e with {Item=null});
                if(e.Dispatched!=null)Reject(r,e with {Dispatched=null});
                if(e.Success!=null){Reject(r,e with {Success=false});Reject(r,e with {ResultId=0});}
                if(x.Stage>1)Reject(r,e with {Key=k with {Attempt=999}});
                if(x.Kind==2){
                    if(j==0){
                        Reject(r,e);
                        int[] slots=[2,3,4,6,7];
                        for(int i=0;i<5;i++){
                            var a=Op();int item=20596+i;
                            Check(Retry(()=>r.GrantItem(a,item,1)).Result.Accepted,"grant "+item);
                        }
                        for(int i=0;i<5;i++){
                            Reject(r,e);
                            int pos=(i+run)%5,item=20596+pos;
                            var s=r.GetInventorySnapshot(Op()).Slots.First(t=>t.ItemId==item && t.Container!=InvContainers.Equipped);
                            var req=new InventoryRequest("exchange",s.Container,s.Slot,1,item,InvContainers.Equipped,slots[pos]);
                            var op=Op();var a=Retry(()=>r.InventoryOperate(op,req)).Result;
                            Check(a.Accepted && a.EquippedChanged,"wear "+item+" "+a.Reason);
                        }
                    }
                    Reject(r,e with {Emote=665});Reject(r,e with {Emote=null});
                }
                int next=j+1==targets.Count?rows.First(z=>z.Stage>x.Stage).Stage:x.Stage;
                Check(Send(r,e).Entry?.Seq==next,"step "+e);
                Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=j+1});
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});
            Reject(r,claim with {Movie=null});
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
record WatchPlan(int Id,int Issuer,int Gil,int[][] Rows,WatchItem[] Items);
record WatchItem(int Id,int Count,bool Hq);
