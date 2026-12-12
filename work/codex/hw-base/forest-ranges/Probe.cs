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
var plans=JsonSerializer.Deserialize<ForestPlan[]>(File.ReadAllBytes("forest.json"))!;
for(int run=0;run<36;run++){
    bool chain=run<12;
    serial++;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"forest-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachForestContacts(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),chain?67160:67163,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        if(chain)Check(!r.QuestAccept(Op(),67162,1013202).Accepted,"early accept");
    }
    foreach(var id in chain?new[]{67161,67162}:new[]{67164}){
        int priorQty=0;
        var p=plans.Single(x=>x.Id==id);
        var k=new R.RouteKey("offline","10",id,serial);
        int pick=run%p.Items.Length;
        var claim=new R.ForestEvent(k,Op().Id,400,255,p.Slot,p.Npc,p.Level,0,0,0,null,true,false,p.Scene,pick);
        void Reject(R r,R.ForestEvent e,bool stale=false){
            var o=Op();var v=e with {Token=o.Id};
            Check(!Retry(()=>r.ForestVisit(o,v,_=>stale?e:v,true)).Accepted,"reject "+v);denied++;
        }
        void Credit(R r,R.ForestEvent e,int next){
            var o=new Operation(e.Token,k.Owner,k.Actor);
            Reject(r,e with {Area=398});Reject(r,e,true);Reject(r,e with {Cancelled=true});
            Reject(r,e with {Bit=3});Reject(r,e with {Level=0});
            Check(!r.ForestVisit(o,e,_=>throw new Exception()).Accepted,"off");
            Check(Retry(()=>r.ForestVisit(o,e,_=>e,true)).Entry?.Seq==next,"credit "+e);
            Check(r.ForestVisit(o,e,_=>throw new Exception(),true).Accepted,"retry");
            Reject(r,e);
        }
        using(var r=Open()){
            priorQty=r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==p.Items[pick].Id && s.Hq==p.Items[pick].Hq).Sum(s=>s.Quantity);
            Check(r.QuestAccept(Op(),id,p.Issuer).Accepted,"accept");
            if(id==67162){
                Check(!r.QuestTalk(Op(),id,1012759).Accepted,"talk bypass");
                Credit(r,new(k,Op().Id,400,1,3,1012759,5862292,0,0,1,false,true,false),2);
            }
        }
        R.ForestEvent Start(Group g)=>new(k,Op().Id,400,g.Stage,g.Slot,5000000,g.Range,g.Range,0,g.Bit,false,true,false);
        R.ForestEvent Hit(Group g,int j,int count)=>Start(g) with {
            Actor=g.Points[j][0],Level=g.Points[j][1],Slot=g.Slot+j+1,Before=count,PriorFlag=null};
        if(id==67162){
            var pattern=new[]{"aAbB","baAB","abAB","abBA","bBaA","baBA"}[run%6];
            int hits=0;
            foreach(char symbol in pattern){
                using var r=Open();
                var g=p.Groups[char.ToLowerInvariant(symbol)=='a'?0:1];
                var other=p.Groups[g.Bit==1?1:0];
                Reject(r,claim);
                if(char.IsLower(symbol)){
                    Reject(r,Hit(g,0,0));Reject(r,Start(g) with {PriorFlag=true});
                    Credit(r,Start(g),2);
                }else{
                    var h=Hit(g,0,0);
                    Reject(r,h with {Level=other.Points[0][1]});Reject(r,h with {Bit=other.Bit});
                    Reject(r,h with {Range=other.Range});Reject(r,h with {Key=k with {Attempt=999}});
                    Credit(r,h,++hits==2?255:2);
                }
            }
            phases++;
        }else{
            int rank=chain?run:run-12;
            foreach(var g in p.Groups){
                using(var r=Open()){
                    Reject(r,Hit(g,0,0));Reject(r,Start(g) with {PriorFlag=true});
                    Credit(r,Start(g),g.Stage);
                }
                var left=Enumerable.Range(0,g.Points.Length).ToList();
                for(int i=0;left.Count>0;i++){
                    using var r=Open();
                    int j=left[rank%left.Count];rank/=left.Count;left.Remove(j);
                    var h=Hit(g,j,i);
                    Reject(r,claim);Reject(r,h with {Level=g.Points[(j+1)%g.Points.Length][1]});
                    Reject(r,h with {Key=k with {Attempt=999}});Reject(r,h with {Before=i+1});
                    Credit(r,h,left.Count>0?g.Stage:g.Stage==p.Groups.Length?255:g.Stage+1);
                    Reject(r,h with {Before=i+1});
                }
                phases++;
            }
        }
        using(var r=Open()){
            Reject(r,claim with {Scene=0});Reject(r,claim with {Choice=9});
            Reject(r,claim with {Key=k with {Attempt=999}});
            Check(!r.QuestComplete(Op(),id,p.Npc,pick).Accepted,"claim bypass");
            Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
            var o=new Operation(claim.Token,k.Owner,k.Actor);
            var done=Retry(()=>r.ForestVisit(o,claim,_=>claim,true));
            Check(done.Cleared && done.Reward?.Gil==p.Gil,"pay");
            Check(r.ForestVisit(o,claim,_=>throw new Exception(),true).Cleared,"retry");
            paid++;balance+=p.Gil;if(p.Items[pick].Hq)high++;
        }
        using(var r=Open()){
            Reject(r,claim);
            var inv=r.GetInventorySnapshot(Op());var item=p.Items[pick];
            Check(inv.Gil==balance,"gil");
            Check(inv.Slots.Where(s=>s.ItemId==item.Id && s.Hq==item.Hq).Sum(s=>s.Quantity)==priorQty+item.Count,"item");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,high,phases,retries}));
record ForestPlan(int Id,int Issuer,int Npc,int Level,int Slot,int Scene,int Gil,ForestItem[] Items,Group[] Groups);
record Group(int Stage,int Slot,int Range,int Bit,int[][] Points);
record ForestItem(int Id,int Count,bool Hq);
