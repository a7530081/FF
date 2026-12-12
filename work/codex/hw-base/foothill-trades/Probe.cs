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
int serial=0,high=0;
foreach(bool early in new[]{true,false})
foreach(string order in early?new[]{"012","210","021","102"}:new[]{"012","021","102","120","201","210"}){
    int id=early?67148:67150,at=early?2:3,item=early?2001580:2001579,need=early?3:1;
    int pick=early?serial:-1;
    var k=new R.RouteKey("offline","10",id,++serial);
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"foothill-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);return svc;
    }
    long balance;
    var ticket=Op();
    var claim=new R.FoothillVisit(k,ticket.Id,398,255,early?1012629:1013582,early?5856606:5887779,
        0,0,0,early?7:35,true,false,Choice:pick);
    var trade=new R.FoothillVisit(k,Op().Id,398,early?2:4,early?1012629:1011931,early?5856606:5802670,
        need,0,item,early?6:27,true,false,PriorFlag:early?null:false);
    void Reject(R r,R.FoothillVisit e,bool stale=false){
        var o=Op();
        var v=e with {Token=o.Id};
        Check(!r.Foothill(o,v,_=>stale?e:v,true).Accepted,"denial "+v);denied++;
    }
    void Credit(R r,R.FoothillVisit e,int next){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        Reject(r,e with {Area=397});Reject(r,e with {Cancelled=true});Reject(r,e,true);
        Check(!r.Foothill(o,e,_=>throw new Exception()).Accepted,"off");
        Check(r.Foothill(o,e,_=>e,true).Entry?.Seq==next,"credit "+e);
        Check(r.Foothill(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e);
    }
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),id-1,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),id,early?1012628:1012636).Accepted,"accept");
        if(!early){
            int[] positions=[5802613,5802616,5802668];
            for(int i=0;i<3;i++){
                int j=order[i]-'0';
                var e=new R.FoothillVisit(k,Op().Id,398,1,1011928+j,positions[j],i,i+1,0,0,true,false);
                Reject(r,e with {Npc=1014195});
                Credit(r,e,i==2?2:1);
                Reject(r,e with {Before=i+1,After=i+2});
            }
        }
        var t=new R.FoothillVisit(k,Op().Id,398,at-1,early?1011916:1011931,early?5796581:5802670,0,1,0,0,true,false,PriorFlag:early?null:false);
        Reject(r,t with {PriorFlag=true});
        Credit(r,t,at);
    }
    for(int i=0;i<need;i++){
        using var r=Open();
        var e=new R.FoothillVisit(k,Op().Id,398,at,4467,5856638,i,i+1,item,0,true,false,100+i);
        Reject(r,trade);Reject(r,e with {Item=early?2001579:2001580});
        Reject(r,e with {Grant=0});Reject(r,e with {Before=i+1});Reject(r,e with {After=need+1});
        Reject(r,e with {Key=k with {Attempt=999}});
        if(i>0)Reject(r,e with {Grant=100});
        Credit(r,e,early?2:4);
    }
    using(var r=Open()){
        Reject(r,claim);Reject(r,trade with {Scene=early?7:35});Reject(r,trade with {After=1});
        Reject(r,trade with {Before=need-1});Reject(r,trade with {Item=item+1});
        Reject(r,trade with {Key=k with {Attempt=998}});
        Credit(r,trade,255);
    }
    using(var r=Open()){
        Check(!r.QuestComplete(Op(),id,claim.Npc,pick).Accepted,"bypass");
        Reject(r,claim with {Scene=trade.Scene});Reject(r,claim with {Choice=8});Reject(r,claim with {Key=k with {Attempt=998}});
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
        var done=r.Foothill(ticket,claim,_=>claim,true);
        Check(done.Cleared && done.Reward?.Gil==(early?560:479),"pay");
        Check(r.Foothill(ticket,claim,_=>throw new Exception(),true).Cleared,"retry");
        paid++;if(early && pick<3)high++;
    }
    using(var r=Open()){
        Reject(r,claim);
        var inv=r.GetInventorySnapshot(Op());
        Check(inv.Gil==balance+(early?560:479),"gil");
        if(early){
            int reward=new[]{10825,10909,10951,5825}[pick];
            Check(inv.Slots.Where(s=>s.ItemId==reward && s.Hq==(pick<3)).Sum(s=>s.Quantity)==(pick==3?5:1),"item");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,high}));
