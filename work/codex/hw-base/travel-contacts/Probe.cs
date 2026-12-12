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
int serial=0,high=0,phases=0;
var plans=JsonSerializer.Deserialize<TravelPlan[]>(File.ReadAllBytes("travel.json"))!;
foreach(int first in new[]{67165,67168,67173,67182,67191})
for(int run=0;run<(first switch{67165=>6,67168=>1,67173=>5,67182=>1,_=>10});run++){
    serial++;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"travel-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachTravelContacts(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),first-1,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
    }
    foreach(int id in first is 67165 or 67191 ?new[]{first,first+1}:new[]{first}){
        var p=plans.Single(x=>x.Id==id);
        int pick=p.Items.Length==0?-1:run%p.Items.Length;
        var k=new R.RouteKey("offline","10",id,serial);
        R.TravelProof V(Point x,int count)=>new(k,Op().Id,x.Stage,x.Npc,x.Level,x.Area,x.Slot,
            x.Marker,x.Origin,x.Bit,x.Action,x.Scene,count,x.Bit==0?null:false,true,false,
            x.Npc==5020000 && id!=67168?0:null,x.Stage==255?pick:null);
        var claim=V(p.Rows.Last(),0);
        QuestOutcome Send(R r,R.TravelProof e,bool stale=false){
            var o=new Operation(e.Token,k.Owner,k.Actor);
            return Retry(()=>r.TravelContact(o,e,_=>stale?null:e,true,e.Action==23?"say":null,e.Action==23?"真理已死":null));
        }
        void Reject(R r,R.TravelProof e,bool stale=false){
            Check(!Send(r,e with {Token=Op().Id},stale).Accepted,"denial "+e);denied++;
        }
        int priorQty=0;
        using(var r=Open()){
            Check(r.QuestAccept(Op(),id,p.Issuer).Accepted,"accept "+id);
            if(pick>=0)priorQty=r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
            Reject(r,claim);
        }
        foreach(var group in p.Rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            phases++;
            var points=group.ToList();
            int rank=run;
            for(int i=0;points.Count>0;i++){
                using var r=Open();
                int j=rank%points.Count;rank/=points.Count;
                var x=points[j];points.RemoveAt(j);
                var e=V(x,i);
                var o=new Operation(e.Token,k.Owner,k.Actor);
                Check(!r.TravelContact(o,e,_=>throw new Exception()).Accepted,"off");
                Reject(r,e,true);Reject(r,e with {Area=0});Reject(r,e with {Cancelled=true});
                Reject(r,e with {Before=i+1});Reject(r,e with {Slot=e.Slot-1});Reject(r,e with {Prior=true});
                if(i>0 || group.Key>1)Reject(r,e with {Key=k with {Attempt=999}});
                if(x.Marker!=0)Reject(r,e with {Marker=0});
                if(x.Npc==5020000){
                    Reject(r,e with {Origin=0});Reject(r,e with {Zero=id==67168?0:null});
                    Reject(r,e with {Zero=x.Stage});
                }else{
                    Reject(r,e with {Level=x.Marker});
                    Check(!r.QuestTalk(Op(),id,x.Npc).Accepted,"talk bypass");
                }
                if(x.Action==5)Reject(r,e with {Action=0});
                if(x.Action==23){
                    Check(!r.TravelContact(o,e,_=>e,true,"party","真理已死").Accepted,"channel");
                    Check(!r.TravelContact(o,e,_=>e,true,"say","真理已死 ").Accepted,"text");
                }
                int next=points.Count>0?group.Key:p.Rows.First(t=>t.Stage>group.Key).Stage;
                Check(Send(r,e).Entry?.Seq==next,"step "+e);
                Check(Send(r,e,true).Accepted,"retry");
                Reject(r,e);Reject(r,e with {Before=i+1});
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Scene=0});Reject(r,claim with {Choice=9});
            Reject(r,claim with {Key=k with {Attempt=999}});
            Check(!r.QuestComplete(Op(),id,claim.Npc,pick).Accepted,"bypass");
            Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
            var result=Send(r,claim);
            Check(result.Cleared && result.Reward?.Gil==p.Gil,"pay "+id);
            Check(Send(r,claim,true).Cleared,"retry");
            balance+=p.Gil;paid++;
        }
        using(var r=Open()){
            Reject(r,claim);
            var inv=r.GetInventorySnapshot(Op());
            Check(inv.Gil==balance,"gil");
            if(pick>=0){
                var item=p.Items[pick];if(item.Hq)high++;
                Check(inv.Slots.Where(s=>s.ItemId==item.Id && s.Hq==item.Hq).Sum(s=>s.Quantity)==priorQty+item.Count,"item");
            }
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,high,phases,retries}));
record TravelPlan(int Id,int Issuer,int Gil,TravelItem[] Items,Point[] Rows);
record TravelItem(int Id,int Count,bool Hq);
record Point(int Stage,int Npc,int Level,int Area,int Slot,int Marker,int Origin,int Bit,int Action,int Scene);
