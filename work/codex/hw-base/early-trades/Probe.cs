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
foreach(bool first in new[]{true,false})
foreach(bool batch in new[]{false,true})
for(int pick=first?0:-1;pick<(first?4:0);pick++){
    var (id,item,need,enemy,cond,npc,level,scene)=first
        ?(67121,2001572,3,4803,3471,1011241,5787644,5)
        :(67144,2001584,2,3988,3479,1012670,5856207,7);
    var k=new R.RouteKey("offline","10",id,++serial);
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"parcel-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);return svc;
    }
    long balance;
    var ticket=Op();
    var trade=new R.Parcel(k,ticket.Id,397,item,need,0,true,false,0,0,0,npc,level,scene,pick);
    void Reject(R r,R.Parcel e,bool stale=false){
        var o=Op();
        var v=e with {Event=o.Id};
        Check(!r.ObserveParcel(o,v,_=>stale?e:v,true).Accepted,"denial "+v);denied++;
    }
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),id-1,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),id,first?1011236:1012764).Accepted,"accept");
        if(first)Check(r.QuestTalk(Op(),id,npc).Accepted,"talk");
    }
    for(int i=0;i<need;i+=batch?need:1){
        using var r=Open();
        var o=Op();
        int after=batch?need:i+1;
        var e=new R.Parcel(k,o.Id,397,item,i,after,true,false,101+i,enemy,cond,0,0,0,null);
        Reject(r,trade);Reject(r,e with {Base=0});Reject(r,e with {Condition=0});Reject(r,e with {Area=401});
        Reject(r,e with {Item=item+1});Reject(r,e with {Before=i+1});Reject(r,e with {After=i});
        Reject(r,e with {After=need+1});Reject(r,e with {Confirmed=null});Reject(r,e with {Cancelled=true});
        Reject(r,e with {Key=k with {Actor="11"}});Reject(r,e,true);
        if(i>0){Reject(r,e with {Grant=101});Reject(r,e with {Key=k with {Attempt=99}});}
        Check(!r.ObserveParcel(o,e,_=>throw new Exception()).Accepted,"off");
        var result=r.ObserveParcel(o,e,_=>e,true);
        Check(result.Accepted && result.Entry?.Seq==(after==need?255:first?2:1),"grant "+id);
        Check(r.ObserveParcel(o,e,_=>throw new Exception(),true).Accepted,"retry");
    }
    using(var r=Open()){
        Check(!r.QuestComplete(Op(),id,npc,pick).Accepted,"trade bypass");
        Reject(r,trade with {Before=need-1});Reject(r,trade with {After=1});Reject(r,trade with {Npc=0});
        Reject(r,trade with {Level=0});Reject(r,trade with {Scene=0});Reject(r,trade with {Choice=9});
        Reject(r,trade with {Key=k with {Attempt=99}});Reject(r,trade,true);
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
        var done=r.ObserveParcel(ticket,trade,_=>trade,true);
        Check(done.Cleared && done.Reward?.Gil==(first?545:867),"pay "+id);
        Check(r.ObserveParcel(ticket,trade,_=>throw new Exception(),true).Cleared,"retry payment");
        paid++;if(first && pick<3)high++;
    }
    using(var r=Open()){
        Reject(r,trade);
        var inv=r.GetInventorySnapshot(Op());
        Check(inv.Gil==balance+(first?545:867),"gil");
        Check(!inv.Slots.Any(s=>s.ItemId==item),"event item in inventory");
        if(first){
            int reward=new[]{10803,10887,10929,5825}[pick];
            Check(inv.Slots.Where(s=>s.ItemId==reward && s.Hq==(pick<3)).Sum(s=>s.Quantity)==(pick<3?1:5),"item");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,high}));
