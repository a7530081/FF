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
var plans=JsonSerializer.Deserialize<JourneyProofPlan[]>(File.ReadAllBytes("journeyproof.json"))!;
int high=0;
const int first=69954;
for(int run=0;run<42;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"journeyproof-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachJourneyProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,run<18?69953:69955,86);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(t=>(t.Id==69954)==(run<18))){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.JourneyProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        int[] Qty(R r){
            var bag=Snapshot(r);
            return new[]{35852,36160,36161}.Select(id=>bag.Slots.Where(x=>x.ItemId==id && !x.Hq).Sum(x=>x.Quantity)).ToArray();
        }
        int[] prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.JourneyProofReceipt V(R.JourneyProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.JourneyProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitJourneyProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.JourneyProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69954)claim=claim with {A=run%3+1,B=run/3%2+1,C=run/6+1,Films="2664"};
        if(p.Id==69956)claim=claim with {Films="2665,2666,2667,2668"};
        if(p.Id==69957)claim=claim with {A=run/6%2+1,Item=2003233,Qty=2};
        void Step(R.JourneyProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitJourneyProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Arrived!=null){Reject(r,e with {Arrived=false});Reject(r,e with {Source=844});}
            if(e.Captured!=null){Reject(r,e with {Captured=false});Reject(r,e with {Condition=0});}
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=0});}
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
            bool catchPair=group[0].Kind==8;
            int total=catchPair?2:group.Count;
            combo=run;
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                bool done=j+1==total;
                var e=V(x) with {Count=j,StageComplete=done};
                if(catchPair)e=e with {Item=2003232,Qty=1,Captured=true,Condition=new[]{10613,10612,10614}[x.Slot-3]};
                if(x.Kind==15)e=e with {Source=x.Stage==2?819:1031,Arrived=true};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Films="0"});Reject(r,claim with {A=0});Reject(r,claim with {B=3});Reject(r,claim with {C=4});
            if(p.Id==69957){Reject(r,claim with {Qty=1});Reject(r,claim with {Item=2003232});}Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r).SequenceEqual(prior),"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r).SequenceEqual(prior.Select(v=>v+(p.Id==69957?1:0))),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record JourneyProofPlan(int Id,int Issuer,int Gil,int[][] Rows,JourneyProofItem[] Items);
record JourneyProofItem(int Id,int Count,bool Hq);
