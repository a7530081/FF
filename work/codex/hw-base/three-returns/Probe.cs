#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"ridge-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
int run=0,looks=0;
void Replay(int id,string order){
    int serial=++run;
    var key=new R.RouteKey("offline","10",id,serial);
    R.RouteLedger? host=null;
    R.RidgeTrace? trace=null;
    R.Lookout? seen=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"ridge-{serial}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachRidge((k,s)=>trace);
        svc.AttachLookout((k,op)=>seen);
        return svc;
    }
    long initial;
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),id-1,id==67154?53:id==67184?57:59);
        initial=svc.GetInventorySnapshot(Op()).Gil;
    }
    void Visit(int stage,R.SceneActor target,int[] scenes,R.SceneActor[] bound,int[] made,int[] films,int next){
        bool final=stage==255;
        host=new(key,stage,null,null,null);
        var v=new R.SceneVisit(key,target,new(scenes.Last(),bound,made,id==67197 && final?[887]:[]),0,true,true,true,false);
        var good=new R.RidgeTrace(key,stage,scenes,films,true,true,false,final?null:0,final?null:false,final?true:null,final?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            No(svc.RidgeContact(Op(),key,stage,v));
            foreach(var bad in new[]{v with {Target=target with {Level=5858220}},v with {Target=target with {Slot=23}},
                v with {Target=target with {Area=403}},v with {Cancelled=true},v with {Dispatched=false},
                v with {Cast=v.Cast with {Bound=[target]}},v with {Cast=v.Cast with {Created=[1]}}})
                No(svc.RidgeContact(Op(),key,stage,bad,true));
            foreach(var bad in new[]{good with {Key=key with {Attempt=90}},good with {Scenes=[]},good with {Movies=[1]},
                good with {Reward=false},good with {Cleared=false},good with {Dispatched=null},good with {Success=false}}){
                trace=bad;No(svc.RidgeContact(Op(),key,stage,v,true));
            }
            trace=good;
            Check(svc.GetInventorySnapshot(Op()).Gil==initial,"early gil");
            var ack=svc.RidgeContact(op,key,stage,v,true);
            Check(ack.Accepted && (final?ack.Cleared && ack.Reward?.Gil==(id==67154?449:id==67184?658:737):ack.Entry?.Seq==next),"visit "+id+"/"+stage+" "+ack.Reason);
            if(final)paid++;
        }
        using(var svc=Open()){
            Check(svc.RidgeContact(op,key,stage,v,true).Accepted,"retry");
            No(svc.RidgeContact(Op(),key,stage,v,true));
        }
    }
    if(id==67154){
        Visit(0,new(1012661,5857905,400,null),[0,1],[new(1012662,5857906,400,0),new(1012663,5857907,400,1)],[1012446,1012446],[],1);
        Visit(1,new(1013195,5864414,400,2),[4],[],[],[],2);
        host=new(key,2,null,null,null);
        for(int j=0;j<3;j++){
            int i=order[j]-'0';
            var good=new R.Lookout(key,2005450+i,5858214+i,400,5+i,50,new[]{"UI8BL","UI8AL","UI8BH"}[i],i+1,false,0,1,j,j+1,true,false);
            var op=Op();
            using(var svc=Open()){
                seen=null;
                No(svc.RidgeLook(Op(),key,good,true));
                foreach(var bad in new[]{good with {Level=5858220},good with {Field="UI8AH"},good with {Bit=0},
                    good with {Area=401},good with {Slot=8},good with {Action=0},good with {PriorFlag=true},good with {After=0},
                    good with {AHAfter=0},good with {Confirmed=null},good with {Cancelled=true}}){
                    seen=bad;No(svc.RidgeLook(Op(),key,bad,true));
                }
                seen=good;
                No(svc.RidgeLook(Op(),key,good));
                var ack=svc.RidgeLook(op,key,good,true);
                Check(ack.Entry?.Seq==(j==2?255:2),"look "+ack.Reason);
                looks++;
            }
            using(var svc=Open()){
                Check(svc.RidgeLook(op,key,good,true).Accepted,"look retry");
                No(svc.RidgeLook(Op(),key,good,true));
                if(j<2){
                    seen=good with {AHBefore=j+1,AHAfter=j+2};
                    No(svc.RidgeLook(Op(),key,seen,true));
                }
            }
        }
        Visit(255,new(1012664,5858217,400,11),[16],[],[],[],0);
    }else if(id==67184){
        Visit(0,new(1014575,5932917,401,null),[0,1],[],[],[],1);
        Visit(1,new(1013100,5859449,401,3),[2,6],[],[],[871],255);
        Visit(255,new(1012195,5938118,401,10),[13],[new(1014573,5931576,401,11),new(1014564,5920875,401,12)],[1011887,1008193,1012494],[],0);
    }else{
        Visit(0,new(1012138,5851082,463,null),[0,1,2],[],[],[886],1);
        Visit(1,new(1012422,5860123,399,2),[5],[new(1012423,5860124,399,3)],[],[],2);
        Visit(2,new(1012380,5853388,418,4),[7],[new(1013167,5860710,418,5)],[1011887,1011889],[],255);
        Visit(255,new(1013163,5860592,419,6),[9],[],[],[887],0);
    }
    using(var svc=Open()){
        var inv=svc.GetInventorySnapshot(Op());
        Check(inv.Gil-initial==(id==67154?449:id==67184?658:737),"once");
        Check(inv.Slots.Where(s=>s.ItemId==12048 && !s.Hq).Sum(s=>s.Quantity)==(id==67184?1:0),"minion");
    }
}
foreach(var order in new[]{"012","021","102","120","201","210"})Replay(67154,order);
Replay(67184,"");Replay(67197,"");
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,looks,run}));
