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
var plans=JsonSerializer.Deserialize<TrailEvidencePlan[]>(File.ReadAllBytes("trailevidence.json"))!;
int high=0,mealCount=0;
const int first=69938;
foreach(bool mealHq in new[]{false,true})for(int run=0;run<15;run++){
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"trailevidence-{first}-{run}-{mealHq}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachTrailEvidence(true);return svc;
    }
    long balance;
    using(var r=Open()){
        var create=Op();Retry(()=>r.CreateCharacter(create,"GLA"));
        var seed=Op();Retry(()=>{r.BeforeContactChain(seed,69937,84);return true;});
        balance=Snapshot(r).Gil;
    }
    foreach(var p in plans){
        var k=new R.RouteKey("offline","10",p.Id,run+1);
        var rows=p.Rows.Select(a=>new R.TrailEvidenceRow(p.Id,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8])).ToList();
        int pick=-1;
        int Qty(R r)=>Snapshot(r).Slots.Where(x=>x.ItemId==(p.Id==69938?27854:35690) && x.Hq==(p.Id==69938 && mealHq)).Sum(x=>x.Quantity);
        int prior;

        using(var r=Open()){
            var a=Op();var res=Retry(()=>r.QuestAccept(a,p.Id,p.Issuer));
            prior=Qty(r);Check(res.Accepted,"accept "+p.Id+" "+res.Reason);
        }
        R.TrailEvidenceReceipt V(R.TrailEvidenceRow x)=>new(k,Op().Id,x,x.Territory,0,x.Bit==0?null:false,true,false,true);
        QuestOutcome Send(R r,R.TrailEvidenceReceipt e,bool stale=false){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            return Retry(()=>r.VisitTrailEvidence(o,e,_=>stale?null:e,true));
        }
        void Reject(R r,R.TrailEvidenceReceipt e,bool stale=false){
            Check(!Send(r,e with {Event=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        var claim=V(rows.Last()) with {Choice=pick};
        if(p.Id==69938)claim=claim with {Quality=new(new(k.Quest,k.Attempt,k.Actor,claim.Event,-1),new(27854,1,mealHq?1:3,2,mealHq?4:2),true,false,true)};
        claim=claim with {Film=p.Id==69939?2649:null,First=run%(p.Id==69938?5:3)+1,
            Second=p.Id==69940?null:p.Id==69938?run/5+1:run/3%3+1};
        void Step(R.TrailEvidenceReceipt e,int next){
            using var r=Open();
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Check(!r.VisitTrailEvidence(o,e,_=>throw new Exception()).Accepted,"off");
            Reject(r,claim);Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
            Reject(r,e with {Row=e.Row with {Marker=0}});Reject(r,e with {Row=e.Row with {Level=-1}});
            Reject(r,e with {Prior=true});Reject(r,e with {Row=e.Row with {Slot=-1}});
            if(e.Item!=null){Reject(r,e with {Item=0});Reject(r,e with {Qty=0});}
            if(e.Used!=null)Reject(r,e with {Used=false});
            if(e.Emote!=null)Reject(r,e with {Emote=0});
            if(e.Escort!=null){
                Reject(r,e with {Escort=false});
                Reject(r,e with {Row=e.Row with {Level=9040757,Slot=e.Row.Slot+3}});
            }
            if(e.Film!=null)Reject(r,e with {Film=null});
            Reject(r,e with {StageComplete=false});Reject(r,e with {StageComplete=null});
            Reject(r,e with {Row=e.Row with {Actor=-1}});
            if(e.Row.Stage>1 || e.Count>0)Reject(r,e with {Key=k with {Attempt=999}});
            Check(Send(r,e).Entry?.Seq==next,"step "+e);
            Check(Send(r,e,true).Accepted,"retry");Reject(r,e);Reject(r,e with {Count=e.Count+1});
        }
        var groups=rows.GroupBy(x=>x.Stage).ToList();
        int combo=run;
        for(int index=0;index<groups.Count-1;index++){
            var group=groups[index].ToList();
            var x=group[combo%group.Count];combo/=group.Count;
            var e=V(x);
            if(p.Id==69938 && x.Stage is 3 or 4)e=e with {Item=2003236,Qty=1};
            if(x.Kind==8)e=e with {Used=true};
            if(x.Kind==2)e=e with {Emote=37};
            if(x.Kind==10)e=e with {Escort=true};
            Step(e,groups[index+1].Key);
        }
        using(var r=Open()){
            Reject(r,claim with {Film=0});Reject(r,claim with {StageComplete=false});
            Reject(r,claim with {First=0});Reject(r,claim with {First=p.Id==69938?6:4});
            Reject(r,claim with {Second=4});Reject(r,claim with {Second=0});
            Reject(r,claim with {Cancelled=true});
            Reject(r,claim with {Choice=99});Reject(r,claim with {Key=k with {Attempt=999}});

            var op=Op();Check(!Retry(()=>r.QuestComplete(op,p.Id,claim.Row.Actor,pick)).Accepted,"bypass");
            Check(Snapshot(r).Gil==balance && Qty(r)==prior,"early");
            if(claim.Quality is {} quality){
                foreach(var wrong in new R.Meal69938?[]{null,quality with {Settled=false},quality with {Cancelled=null},
                    quality with {Inventory=new(27854,1,2,2,3)},quality with {Inventory=new(27854,1,1,2,2)},
                    quality with {Isolated=false},quality with {Context=quality.Context with {Choice=0}}}){
                    var ticket=Op();
                    var bad=wrong==null?null:wrong with {Context=wrong.Context with {Operation=ticket.Id}};
                    Check(!Send(r,claim with {Event=ticket.Id,Quality=bad}).Accepted,"invalid proof");denied++;
                }
                if(mealHq)mealCount++;
            }
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+p.Id+" "+result.Reason);
            Check(Send(r,claim,true).Cleared,"receipt");paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            if(p.Id==69938)Check(!Snapshot(r).Slots.Any(t=>t.ItemId==27854 && t.Hq!=mealHq),"wrong quality");
            Reject(r,claim);Check(Snapshot(r).Gil==balance && Qty(r)==prior+(p.Id==69938?2:p.Id==69939?1:0),"gil and item");

        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{mealCount,checks,denied,paid,high,retries}));
record TrailEvidencePlan(int Id,int Issuer,int Gil,int[][] Rows,TrailEvidenceItem[] Items);
record TrailEvidenceItem(int Id,int Count,bool Hq);
