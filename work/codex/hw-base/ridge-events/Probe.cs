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
int serial=0,high=0,phases=0;
var cases=JsonSerializer.Deserialize<Plan[]>(File.ReadAllBytes("plans.json"))!;
foreach(var p in cases)
for(int run=0;run<(p.Id==67146?16:p.Id==67147?24:5);run++){
    int pick=run%p.Items.Length;
    int? menu=p.Id==67146?run/4+1:null;
    var k=new R.RouteKey("offline","10",p.Id,++serial);
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"ridge-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);return svc;
    }
    long balance;
    var ticket=Op();
    var last=p.Waves.LastOrDefault();
    var claim=new R.RidgeEvent(k,ticket.Id,398,last==null?2:3,last?.Range??5856636,-1,p.Npc,p.Level,
        last?.Targets.Length??0,null,true,false,pick,p.Scene,true,menu);
    void Reject(R r,R.RidgeEvent e,bool stale=false){
        var o=Op();
        var v=e with {Token=o.Id};
        Check(!r.Ridge(o,v,_=>stale?e:v,true).Accepted,"denial "+v);denied++;
    }
    void Credit(R r,R.RidgeEvent e,int next){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        Reject(r,e with {Area=397});Reject(r,e with {Cancelled=true});Reject(r,e,true);
        Check(!r.Ridge(o,e,_=>throw new Exception()).Accepted,"off");
        var result=r.Ridge(o,e,_=>e,true);
        Check(result.Accepted && result.Entry?.Seq==next,"credit "+e);
        Check(r.Ridge(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e);
    }
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),p.Id-1,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),p.Id,p.Issuer).Accepted,"accept");
        if(p.Id==67145){
            var a=new R.RidgeEvent(k,Op().Id,398,1,5856636,2,5020000,5856636,0,false,true,false,Zero:0);
            Reject(r,a with {Zero=1});Reject(r,a with {Zero=null});Reject(r,a with {Level=5912488});
            Credit(r,a,2);
            Check(!r.QuestTalk(Op(),p.Id,p.Talk).Accepted,"bypass talk");
            Reject(r,claim);
            var t=new R.RidgeEvent(k,Op().Id,398,2,5856636,3,p.Talk,5856209,0,false,true,false);
            Reject(r,t with {PriorFlag=true});Credit(r,t,2);
        }else Check(r.QuestTalk(Op(),p.Id,p.Talk).Accepted,"talk");
    }
    foreach(var w in p.Waves){
        var start=new R.RidgeEvent(k,Op().Id,398,w.Stage,w.Range,w.Slot,5000000,w.Range,0,false,true,false);
        using(var r=Open()){
            Reject(r,start with {PriorFlag=true});Reject(r,start with {Range=w.Range+1});
            if(w.Stage==3)Reject(r,start with {Key=k with {Attempt=999}});
            Reject(r,start with {Slot=w.Slot+1,Actor=w.Targets[0][0],Level=w.Targets[0][1],PriorFlag=null});
            Credit(r,start,w.Stage);
        }
        var rest=Enumerable.Range(0,w.Targets.Length).ToList();
        int rank=w.Stage==2?run:(p.Id==67146?run/6:23-run);
        for(int i=0;rest.Count>0;i++){
            using var r=Open();
            int j=rest[rank%rest.Count];rank/=rest.Count;rest.Remove(j);
            var x=w.Targets[j];
            var death=start with {Token=Op().Id,Slot=w.Slot+1+j,Actor=x[0],Level=x[1],AL=i,PriorFlag=null};
            Reject(r,claim);Reject(r,death with {Level=w.Targets[(j+1)%w.Targets.Length][1]});
            Reject(r,death with {Key=k with {Attempt=999}});Reject(r,death with {AL=i+1});
            Credit(r,death,rest.Count==0?3:w.Stage);
            Reject(r,death with {AL=i+1});
        }
        phases++;
    }
    using(var r=Open()){
        Check(!r.QuestComplete(Op(),p.Id,p.Npc,pick).Accepted,"bypass");
        Reject(r,claim with {ReportReady=null});Reject(r,claim with {Scene=0});
        Reject(r,claim with {Choice=9});Reject(r,claim with {Key=k with {Attempt=999}});
        if(p.Id==67146){
            Reject(r,claim with {Level=5856591});Reject(r,claim with {Level=5895238});
            Reject(r,claim with {Menu=null});Reject(r,claim with {Menu=5});
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
        var done=r.Ridge(ticket,claim,_=>claim,true);
        Check(done.Cleared && done.Reward?.Gil==p.Gil,"pay "+p.Id);
        Check(r.Ridge(ticket,claim,_=>throw new Exception(),true).Cleared,"retry payment");
        paid++;if(p.Items[pick].Hq)high++;
    }
    using(var r=Open()){
        Reject(r,claim);
        var inv=r.GetInventorySnapshot(Op());var item=p.Items[pick];
        Check(inv.Gil==balance+p.Gil,"gil");
        Check(inv.Slots.Where(s=>s.ItemId==item.Id && s.Hq==item.Hq).Sum(s=>s.Quantity)==item.Count,"item");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,high,phases}));
record Plan(int Id,int Issuer,int Talk,int Npc,int Level,int Scene,int Gil,Item[] Items,Wave[] Waves);
record Wave(int Range,int Stage,int Slot,int[][] Targets);
record Item(int Id,int Count,bool Hq);
