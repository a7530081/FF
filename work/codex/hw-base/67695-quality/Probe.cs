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
var plans=JsonSerializer.Deserialize<CavePlan[]>(File.ReadAllBytes("cave.json"))!;
int[] qualities=new int[4];
for(int mode=0;mode<4;mode++)
foreach(bool chain in mode==0?new[]{true,false}:new[]{true})
for(int run=0;run<(chain?12:18);run++){
    serial++;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"cave-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachCaveContacts(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),chain?67694:67697,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
    }
    foreach(int id in chain?new[]{67695,67696}:new[]{67698}){
        var p=plans.Single(x=>x.Id==id);
        int pick=id==67698?run/6:-1;
        var k=new R.RouteKey("offline","10",id,serial);
        R.CaveProof V(R.CavePoint x)=>new(k,Op().Id,x,0,x.Bit==0?null:false,true,false,
            x.Stage==255?pick:null,x.Actor==5020000?0:null,Waited:x.Action!=0?true:null);
        var claim=V(p.Rows.Last());
        bool Hq(int item)=>id==67695 && (item==13637?(mode&1)!=0:(mode&2)!=0);
        FixedQualityReview.Delta Measure(int item)=>new(item,2,Hq(item)?2:5,7,Hq(item)?10:7);
        if(id==67695)claim=claim with {Quality=new(k.Actor,claim.Token,k.Attempt,true,false,true,Measure(13638),Measure(13637))};
        void Reject(R r,R.CaveProof e,bool stale=false){
            var o=Op();var v=e with {Token=o.Id};
            Check(!Retry(()=>r.CaveContact(o,v,_=>stale?null:v,true)).Accepted,"reject "+v);denied++;
        }
        void Credit(R r,R.CaveProof e,int next){
            var o=new Operation(e.Token,k.Owner,k.Actor);
            Reject(r,e with {Point=e.Point with {Level=0}});Reject(r,e,true);Reject(r,e with {Cancelled=true});
            Reject(r,e with {Before=e.Before+1});Reject(r,e with {Prior=true});
            if(e.Point.Stage!=1)Reject(r,e with {Key=k with {Attempt=999}});
            Check(!r.CaveContact(o,e,_=>throw new Exception()).Accepted,"off");
            Check(Retry(()=>r.CaveContact(o,e,_=>e,true)).Entry?.Seq==next,"credit "+e);
            Check(r.CaveContact(o,e,_=>throw new Exception(),true).Accepted,"retry");
            Reject(r,e);
        }
        using(var r=Open()){
            Check(r.QuestAccept(Op(),id,p.Issuer).Accepted,"accept");
            Reject(r,claim);
        }
        foreach(var g in p.Rows.Where(x=>x.Stage!=255).GroupBy(x=>x.Stage)){
            phases++;
            var list=g.ToList();
            int rank=run;
            bool battle=id==67696 && g.Key==2;
            if(battle){
                using var r=Open();
                Reject(r,V(list[1]));Credit(r,V(list[0]),2);list.RemoveAt(0);
            }
            int held=run<6?1:3;
            for(int i=0;list.Count>0;i++){
                using var r=Open();
                int j=rank%list.Count;rank/=list.Count;
                var x=list[j];list.RemoveAt(j);
                var e=V(x);
                if(battle)e=e with {Before=i};
                if(x.Actor==5020000)Reject(r,e with {Zero=null});
                if(id==67695 && x.Stage==3){
                    e=e with {Item=2001899,Held=held,Remaining=run<6?held:held-1,TradeOk=true};
                    Reject(r,e with {Item=0});Reject(r,e with {TradeOk=null});Reject(r,e with {Held=0});
                    Reject(r,e with {Remaining=held+1});
                    if(i>0)Reject(r,e with {Held=held+1,Remaining=held+1});
                    held=e.Remaining!.Value;
                }
                if(x.Action!=0)Reject(r,e with {Waited=false});
                if(id==67698 && x.Stage==4)Reject(r,e with {Point=x with {Level=6085181}});
                Credit(r,e,list.Count==0?p.Rows.First(t=>t.Stage>g.Key).Stage:g.Key);
            }
        }
        using(var r=Open()){
            if(id==67695){
                Reject(r,claim with {Waited=false});Reject(r,claim with {Point=claim.Point with {Level=6081163}});
            }
            Reject(r,claim with {Choice=9});Reject(r,claim with {Key=k with {Attempt=999}});
            Check(!r.QuestComplete(Op(),id,claim.Point.Actor,pick).Accepted,"claim bypass");
            Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
            var o=new Operation(claim.Token,k.Owner,k.Actor);
            if(claim.Quality is {} a){
                foreach(var bad in new R.CaveQuality?[]{null,a with {Actor="other"},a with {Attempt=0},a with {Operation="old"},
                    a with {First=a.Second},a with {Isolated=null},a with {Cancelled=true},a with {Settled=false},
                    a with {Second=a.Second with {After=3,HighAfter=9}},a with {First=a.First with {After=2,HighAfter=7}}}){
                    var negative=Op();
                    var test=claim with {Token=negative.Id,Quality=bad?.Operation==claim.Token?bad with {Operation=negative.Id}:bad};
                    Check(!r.CaveContact(negative,test,_=>test,true).Accepted,"bad quality");denied++;
                }
                qualities[mode]++;
            }
            var done=Retry(()=>r.CaveContact(o,claim,_=>claim,true));
            Check(done.Cleared && done.Reward?.Gil==p.Gil,"pay "+id);
            Check(r.CaveContact(o,claim,_=>throw new Exception(),true).Cleared,"retry");
            paid++;balance+=p.Gil;
        }
        using(var r=Open()){
            Reject(r,claim);
            var inv=r.GetInventorySnapshot(Op());
            Check(inv.Gil==balance,"gil");
            foreach(var item in p.Items.Where((x,i)=>pick<0 || i==pick))
                Check(inv.Slots.Where(s=>s.ItemId==item.Id && s.Hq==Hq(item.Id)).Sum(s=>s.Quantity)==item.Count &&
                    !inv.Slots.Any(s=>s.ItemId==item.Id && s.Hq!=Hq(item.Id)),"item");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,phases,retries,qualities}));
record CavePlan(int Id,int Issuer,int Gil,CaveItem[] Items,R.CavePoint[] Rows);
record CaveItem(int Id,int Count);
