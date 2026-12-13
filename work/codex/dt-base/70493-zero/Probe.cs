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
var plans=JsonSerializer.Deserialize<EscortGiftsProofPlan[]>(File.ReadAllBytes("escortgiftsproof.json"))!;
int high=0,blocked=0;
var permutations=new HashSet<string>();
string Goods(R r)=>JsonSerializer.Serialize(Snapshot(r).Slots.Where(x=>x.ItemId is 41759 or 41769 or 41757 or 41761)
    .Select(x=>new{x.ItemId,x.Hq,x.Quantity,x.Container,x.Slot}).OrderBy(x=>x.Container).ThenBy(x=>x.Slot));

const int first=70493;
for(int run=0;run<120;run++){
    foreach(var firstId in new[]{first,70784,70837}){
    if(firstId==70837 && run>=24 || firstId==70784 && run>=96)continue;

    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"escortgiftsproof-{firstId}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachEscortGiftsProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,firstId-1,100);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans.Where(p=>p.Id==firstId)){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.EscortGiftsProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=p.Id switch {70493=>run%3,70784=>run/24,_=>run/6};
        bool hq=false;
        int item=p.Items[pick].Id;
        int Contents(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq==hq).Sum(x=>x.Quantity);
        int Other(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==item && x.Hq!=hq).Sum(x=>x.Quantity);
        int prior,other;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Contents(r);other=Other(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.EscortGiftsProofReceipt V(R.EscortGiftsProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.EscortGiftsProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitEscortGiftsProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.EscortGiftsProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        claim=claim with {Answers=run%(p.Id==70493?9:p.Id==70784?24:6)};
        if(p.Id==70837)claim=claim with {Lead=1053839,Partner=1053840,Item=2003739,Qty=1};
        void Step(R.EscortGiftsProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitEscortGiftsProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=3});}
            if(e.Emote!=null){
                Reject(r,e with {Emote=33});Reject(r,e with {Emote=null,Row=e.Row with {Slot=8,Kind=1}});
            }
            if(e.Lead!=null){Reject(r,e with {Lead=null});Reject(r,e with {Partner=null});}
            if(e.Item is 2003710 or 2003711)Reject(r,e with {Item=e.Item==2003710?2003711:2003710});
            if(e.Source!=null)Reject(r,e with {Source=0});
            if(e.Film!=null)Reject(r,e with {Film="wrong"});
            Reject(r,e with {StageComplete=!e.StageComplete});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        var observed=new List<int>();
        int combo=run;
        for(int index=0;index<groups.Count-1;index++){
            var group=groups[index].ToList();
            int total=group.Count;
            combo=run;
            for(int j=0;j<total;j++){
                int idx=combo%group.Count;
                combo/=group.Count;
                var x=group[idx];group.RemoveAt(idx);
                if(p.Id==70493 && index==0)observed.Add(x.Actor);
                bool done=group.Count==0;
                var e=V(x) with {Count=j,StageComplete=done};
                if(x.Kind==2)e=e with {Emote=34};
                if(p.Id==70784 && x.Stage==1)e=e with {Source=1207};
                if(x.Actor is 1052239 or 1052245)e=e with {Item=x.Actor==1052239?2003711:2003710,Qty=1};
                if(p.Id==70837 && x.Stage==4)e=e with {Lead=1053839,Partner=1053840,Item=2003739,Qty=1};
                Step(e,done?groups[index+1].Key:x.Stage);
                if(!done){using var r=Open();Reject(r,e with {Count=j+1,StageComplete=j+2==total});}
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Source=0});
            if(p.Id==70837){Reject(r,claim with {Lead=null});Reject(r,claim with {Partner=null});Reject(r,claim with {Qty=2});Reject(r,claim with {Item=null});}
            Reject(r,claim with {Answers=24});Reject(r,claim with {Answers=-1});
            Reject(r,claim with {Film="wrong"});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Contents(r)==prior,"early");
            var result=Send(r,claim);
            if(p.Id==70493){
                Check(!result.Accepted && result.Reason=="missing-fixed-reward-count","quantity unresolved");
                Check(observed.Count==5 && permutations.Add(string.Join(",",observed)),"repeated order");
                string unchanged=Goods(r);
                Check(unchanged=="[]","unexpected starting stack");
                foreach(int invalid in new[]{-1,3,99}){
                    var bad=Send(r,claim with {Event=Op().Id,Choice=invalid});
                    Check(!bad.Accepted && bad.Reason=="missing-proof","unknown option");
                }
                for(int answer=0;answer<9;answer++)for(int choice=0;choice<3;choice++){
                    var trial=claim with {Event=Op().Id,Answers=answer,Choice=choice};
                    var held=Send(r,trial);
                    Check(!held.Accepted && !held.Cleared && held.Reward==null && held.Reason=="missing-fixed-reward-count","unproven payout");
                    blocked++;
                }
                Check(Snapshot(r).Gil==balance && Goods(r)==unchanged,"unpaid");
                using var loaded=Open();
                Check(Snapshot(loaded).Gil==balance && Goods(loaded)==unchanged,"reloaded");
                Check(Send(loaded,claim with {Event=Op().Id}).Reason=="missing-fixed-reward-count","still pending");
                continue;
            }
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;if(hq)high++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Other(r)==other,"quality");Check(Snapshot(r).Gil==balance && Contents(r)==prior+p.Items[pick].Count,"gil and item");

        }
    }
}
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries,blocked,orders=permutations.Count}));
record EscortGiftsProofPlan(int Id,int Issuer,int Gil,int[][] Rows,int[][] Plan,EscortGiftsProofItem[] Items);
record EscortGiftsProofItem(int Id,int Count,bool Hq);
