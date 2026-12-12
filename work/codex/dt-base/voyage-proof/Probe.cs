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
var plans=JsonSerializer.Deserialize<VoyageProofPlan[]>(File.ReadAllBytes("voyageproof.json"))!;
int high=0,bridges=0;
var previous=JsonSerializer.Deserialize<VoyageProofPlan>(File.ReadAllBytes("previous.json"))!;
const int first=70396;
for(int run=0;run<120;run++){
    {const int firstId=first;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"voyageproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachSatchelProof(true);svc.AttachVoyageProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,70288,90);return true;});
        var early=Op();
        Check(!Retry(()=>r.QuestAccept(early,first,plans[0].Issuer)).Accepted,"skip 70289");denied++;
        var a=Op();Check(Retry(()=>r.QuestAccept(a,70289,previous.Issuer)).Accepted,"prior accept");
        var priorKey=new R.RouteKey("offline","10",70289,run+1);
        foreach(var row in previous.Rows){
            var op=Op();
            var x=new R.SatchelProofRow(70289,row[0],row[1],row[2],row[3],row[4],row[5],row[6],row[7],row[8]);
            bool claim=x.Stage==255;
            var e=new R.SatchelProofReceipt(priorKey,op.Id,x,x.Territory,x.Stage==1?x.Slot:0,x.Bit==0?null:false,true,false,
                x.Stage!=1 || x.Slot==3,Source: x.Stage==5?962:claim?987:null,Scene: claim?1:null,
                Menu: claim?run%2+1:null,Film: claim?"3185,3186":null,Choice: claim?-1:null);
            var outcome=Retry(()=>r.VisitSatchelProof(op,e,_=>e,true));
            Check(outcome.Accepted && outcome.Cleared==claim,"prior "+x.Stage+" "+outcome.Reason);
        }
        Check(Snapshot(r).Slots.Any(x=>x.ItemId==41469 && x.Quantity==1),"backpack");bridges++;
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.VoyageProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        bool hq=pick>=0 && p.Items[pick].Hq;
        int item=pick<0?43476:p.Items[pick].Id;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.VoyageProofReceipt V(R.VoyageProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.VoyageProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitVoyageProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.VoyageProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Film=p.Id==70396?"3265,3266,3267,3268,3269":null,Menu=p.Id==70397?run%3+1:null};
        void Step(R.VoyageProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitVoyageProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Source!=null)Reject(r,e with {Source=null});
            if(e.Phase!=null)Reject(r,e with {Phase=null});
            if(e.Range!=null){
                Reject(r,e with {Range=null});Reject(r,e with {Effect=0});
                foreach(var alt in p.Plan.Where(y=>y[0]==e.Row.Stage && y[2]==0))Reject(r,e with {Range=alt[1]});
            }
            if(e.Film!=null)Reject(r,e with {Film="wrong"});
            Reject(r,e with {StageComplete=!e.StageComplete});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        int combo=run;
        for(int index=0;index<groups.Count-1;index++){
            var group=groups[index].ToList();
            int total=group.Count;
            combo=run;

            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(p.Id==70396)e=e with {Source=x.Stage switch {1=>962,2=>987,3=>962,6=>1206,_=>null},Phase=x.Stage==2?true:null};
                else if(x.Stage>=2){
                    var route=p.Plan.Single(y=>y[0]==x.Stage && y[2]!=0);
                    e=e with {Range=route[1],Effect=route[2]};
                }
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Menu=0});Reject(r,claim with {Menu=4});
            if(claim.Source!=null)Reject(r,claim with {Source=0});
            Reject(r,claim with {Film="wrong"});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;if(hq)high++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+(p.Id==70397?1:0),"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries,bridges}));
record VoyageProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,VoyageProofItem[] Items);
record VoyageProofItem(int Id,int Count,bool Hq);
