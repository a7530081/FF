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
var plans=JsonSerializer.Deserialize<Plan[]>(File.ReadAllBytes("branch.json"))!;
foreach(bool reverse in new[]{false,true})
foreach(string order in new[]{"012","021","102","120","201","210"}){
    int pick=serial++%5;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"branch-{serial}.json"));
        svc.AttachItems(items,starter);svc.AttachQuests(book);svc.AttachBranchContacts(true);return svc;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),67154,60);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(!r.QuestAccept(Op(),67157,1012080).Accepted,"missing prerequisite");
    }
    foreach(var id in reverse?new[]{67155,67158,67157}:new[]{67155,67157,67158}){
        var p=plans.Single(x=>x.Id==id);
        var k=new R.RouteKey("offline","10",id,serial);
        R.BranchVisit V(int s,int a,int l,int slot,int count=0,bool? prior=null)=>new(k,Op().Id,s,
            id==67155 && s<=3?133:400,a,l,slot,count,prior,true,false);
        var claim=V(255,p.Npc,p.Level,p.Slot) with {Scene=p.Scene,Choice=pick};
        void Reject(R r,R.BranchVisit e,bool stale=false){
            var o=Op();
            var v=e with {Event=o.Id};
            Check(!r.VisitBranch(o,v,_=>stale?e:v,true).Accepted,"denial "+v);denied++;
        }
        void Credit(R r,R.BranchVisit e,int next){
            var o=new Operation(e.Event,k.Owner,k.Actor);
            Reject(r,e with {Area=398});Reject(r,e with {Cancelled=true});Reject(r,e,true);
            Reject(r,e with {Level=0});Reject(r,e with {Key=k with {Actor="11"}});
            Check(!r.VisitBranch(o,e,_=>throw new Exception()).Accepted,"off");
            var got=r.VisitBranch(o,e,_=>e,true);
            Check(got.Entry?.Seq==next,"credit "+e);
            Check(r.VisitBranch(o,e,_=>throw new Exception(),true).Accepted,"retry");
            Reject(r,e);
        }
        using(var r=Open()){
            Check(r.QuestAccept(Op(),id,p.Issuer).Accepted,"accept "+id);
            Reject(r,claim);
            if(id==67155){
                var talk=V(1,1012846,5858242,0,0,false);
                Check(!r.QuestTalk(Op(),id,talk.Actor).Accepted,"talk bypass");
                r.AttachBranchContacts();
                Reject(r,talk);
                r.AttachBranchContacts(true);
                Credit(r,talk,2);
                var prompt=V(2,1000460,3854439,2,0,false) with {Scene=4,Yes=true};
                var movie=V(2,1000460,3854439,2,0,false) with {Scene=5,Movie=821};
                Reject(r,movie);Reject(r,prompt with {Yes=false});Reject(r,prompt with {Level=5908664});
                Credit(r,prompt,2);
            }else if(id==67157){
                var start=V(1,5000000,5864420,0,0,false);
                Reject(r,V(1,4483,5864425,1));Reject(r,start with {Prior=true});
                Credit(r,start,1);
                Check(!r.QuestEventEnemyKill(Op(),id,5864425,0).Accepted,"event bypass");
            }
        }
        if(id==67155){
            using var r=Open();
            var movie=V(2,1000460,3854439,2,0,false) with {Scene=5,Movie=821};
            Reject(r,movie with {Movie=822});Reject(r,movie with {Key=k with {Attempt=999}});
            Credit(r,movie,3);
            Credit(r,V(3,1012846,5858242,5,0,false),4);
            Credit(r,V(4,1012667,5858228,8,0,false),255);
        }else{
            (int,int)[] points=id==67157?[(4483,5864425),(4483,5864426),(5053,5937954)]:
                [(1015174,5939787),(1012079,5814709),(1012081,5814711)];
            for(int i=0;i<3;i++){
                using var r=Open();
                int j=order[i]-'0';
                var t=V(1,points[j].Item1,points[j].Item2,j+1,i,id==67158 && j==0?false:null);
                Reject(r,t with {Level=points[(j+1)%3].Item2});Reject(r,t with {Before=i+1});
                Credit(r,t,i<2?1:id==67157?255:2);
                Reject(r,t with {Before=i+1});
            }
            if(id==67158){
                using var r=Open();
                Credit(r,V(2,1012083,5814718,5,0,false),3);
                var search=V(3,2005456,5858373,8,0,false) with {Item=2001583,After=1,Action=1};
                Check(!r.QuestInteract(Op(),id,2005456,5858373,1).Accepted,"search bypass");
                Reject(r,search with {Action=0});Reject(r,search with {After=0});Reject(r,search with {Item=2001579});
                Credit(r,search,255);Reject(r,claim);
            }
        }
        using(var r=Open()){
            if(id==67158){
                var trade=V(255,1012083,5814718,12,1) with {Scene=17,Item=2001583,After=0};
                Reject(r,trade with {Before=0});Reject(r,trade with {After=1});
                Credit(r,trade,255);
            }
            Reject(r,claim with {Choice=5});Reject(r,claim with {Scene=0});
            Check(!r.QuestComplete(Op(),id,p.Npc,pick).Accepted,"claim bypass");
            Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
            var o=new Operation(claim.Event,k.Owner,k.Actor);
            var done=r.VisitBranch(o,claim,_=>claim,true);
            Check(done.Cleared && done.Reward?.Gil==p.Gil,"pay "+id);
            Check(r.VisitBranch(o,claim,_=>throw new Exception(),true).Cleared,"retry");
            paid++;balance+=p.Gil;if(p.Items[pick].Hq)high++;
        }
        using(var r=Open()){
            Reject(r,claim);
            var inv=r.GetInventorySnapshot(Op());var item=p.Items[pick];
            Check(inv.Gil==balance,"gil");
            Check(inv.Slots.Where(s=>s.ItemId==item.Id && s.Hq==item.Hq).Sum(s=>s.Quantity)==item.Count,"item");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,denied,paid,high,chains=serial}));
record Plan(int Id,int Issuer,int Npc,int Level,int Slot,int Scene,int Gil,Item[] Items);
record Item(int Id,int Count,bool Hq);
