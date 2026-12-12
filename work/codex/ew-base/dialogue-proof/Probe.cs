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
var plans=JsonSerializer.Deserialize<DialogueProofPlan[]>(File.ReadAllBytes("dialogueproof.json"))!;
int high=0;
const int first=69965;
for(int run=0;run<64;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"dialogueproof-{first}-{run}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachDialogueProof(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,69964,87);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.DialogueProofRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        int Qty(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==35697 && !x.Hq).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.DialogueProofReceipt V(R.DialogueProofRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.DialogueProofReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitDialogueProof(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.DialogueProofReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        string answers=new string(Enumerable.Range(0,p.Id==69966?6:1).Select(i=>((run>>i)&1)==0?'1':'2').ToArray());
        claim=claim with {Film=2675+p.Id-69965,Answers=answers};
        if(p.Id==69965)claim=claim with {Item=2003235,Qty=1};
        void Step(R.DialogueProofReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitDialogueProof(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Collected!=null){
                Reject(r,e with {Collected=false});
                Reject(r,e with {Row=e.Row with {Actor=2012147,Slot=10,Level=8962108}});
            }
            Reject(r,e with {Answers="1"});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=0});}
            Reject(r,e with {StageComplete=!e.StageComplete});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        for(int i=0;i<groups.Count-1;i++){
            var e=V(groups[i].Single());
            if(p.Id==69965 && e.Row.Stage==4)e=e with {Collected=true};
            Step(e,groups[i+1].Key);
        }
        using(var r=Open()){
            if(p.Id==69965){Reject(r,claim with {Item=null});Reject(r,claim with {Qty=2});}
            Reject(r,claim with {Answers=answers+"1"});Reject(r,claim with {Answers=answers[1..]});
            Reject(r,claim with {Answers="3"+answers[1..]});Reject(r,claim with {Film=0});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(p.Id==69967?1:0),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,retries}));
record DialogueProofPlan(int Id,int Issuer,int Gil,int[][] Rows,DialogueProofItem[] Items);
record DialogueProofItem(int Id,int Count,bool Hq);
