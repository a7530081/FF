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

void Check(bool test,string name){if(!test)throw new Exception(name);checks++;}
int serial=0,retries=0;
void Test(bool missing,bool expired){
    var k=new R.RouteKey("offline","10",67180,++serial);
    var file=Path.GetFullPath($"watch-{serial}.json");
    Operation Op()=>new($"t{++n}",k.Owner,k.Actor);
    var first=new BattleTransition.Look(5010000,2,401,5859631,22,true,true,0,false);
    var second=first with {Slot=7,Range=5859634};
    var ev=new BattleTransition.Event(k,2,0,10,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",107,401,461,500,
        "confirm","victory",true,true,true,false,true,true,null,second);
    var back=new R.Return67180(k,500,"victory","home",401,true,true,false);
    BattleTransition.Event? current=ev;
    R.Return67180? arrival=back;
    R.Chain67180? chain=null;
    R.RouteLedger? route=null;
    R Open(){
        var r=new R(jobs,file);
        r.AttachItems(items,starter);r.AttachQuests(book);
        r.AttachRouteLedger((o,c,q)=>route);r.Attach67180(x=>x==k?chain:null,x=>current,x=>arrival);
        return r;
    }
    long balance;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),missing?67178:67179,57);
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(!r.QuestAccept(Op(),67181,1013089).Accepted,"early successor");
    }
    var start=new R.Trace67180(k,0,"accept",1013085,5858428,401,null,true,true,true,true,false,true,
        0,1,0,false,true,null,null,null,null,null,null);
    var search=new R.Trace67180(k,1,"first",5010000,5859631,401,2,true,true,true,true,false,true,
        4,4,0,false,null,null,null,first,"look-one",null,null);
    var fight=new R.Trace67180(k,2,"victory",5010000,5859634,401,7,true,true,true,true,false,true,
        10,10,0,false,true,null,null,second,"look-two",ev,null);
    var end=new R.Trace67180(k,255,"reward",1013089,5858838,401,12,true,true,true,true,false,true,
        17,17,null,null,true,true,true,null,null,null,back);
    foreach(var e in new[]{start,search,fight,end}){
        var s=e.Stage;
        R.Chain67180 Bind(R.Trace67180 x)=>new(s==0?x:start,s==1?x:s>1?search:null,s==2?x:s>2?fight:null,s==255?x:null);
        route=new(k,s,null,null,null);
        chain=Bind(e);
        var op=new Operation(e.Id,k.Owner,k.Actor);
        void No(QuestOutcome result){
            Check(!result.Accepted && !result.Cleared && result.Reward==null && result.Entry==null,"credited "+s);denied++;
        }
        using(var r=Open()){
            byte[] Before()=>File.ReadAllBytes(file);
            var before=Before();
            No(r.Visit67180(op,k,s));No(r.Visit67180(op,k with {Attempt=0},s,true));
            No(r.Visit67180(op,k with {Actor="11"},s,true));
            chain=null;No(r.Visit67180(op,k,s,true));
            void Reject(R.Trace67180 bad){chain=Bind(bad);No(r.Visit67180(op,k,s,true));chain=Bind(e);}
            foreach(var x in new[]{e with {Cancelled=true},e with {Key=k with {Attempt=9}},e with {Area=1},e with {Object=0},
                e with {Category142=null},e with {Active=null},e with {Arrived=false},e with {Success=null},e with {SceneConfirmed=false},
                e with {FirstScene=-1},e with {Level=0},e with {Slot=22},e with {LastScene=-1},e with {Flag=true}})Reject(x);
            if(s==0)Reject(e with {Confirmed=false});
            if(s is 1 or 2){
                var look=e.Look!;
                Reject(e with {Look=null});Reject(e with {ActionId=""});Reject(e with {ActionId=start.Id});
                int generic=s==1?1:6,marker=s==1?5859635:5859638;
                Reject(e with {Slot=generic,Look=look with {Slot=generic}});
                Reject(e with {Level=marker,Look=look with {Range=marker}});
                foreach(var bad in new[]{look with {Listener=5020000},look with {Slot=0},look with {Area=461},
                    look with {Range=marker},look with {Emote=1},look with {Active=null},look with {Inside=false},
                    look with {AL=null},look with {AL=1},look with {Flag=true}})Reject(e with {Look=bad});
            }
            if(s==2){
                Reject(e with {Confirmed=false});Reject(e with {ActionId="look-one"});
                Reject(e with {Battle=ev with {Trigger=first}});
                current=ev with {Instance=501};No(r.Visit67180(op,k,s,true));current=ev;
            }
            if(s==255){
                Reject(e with {Completed=null});Reject(e with {Reward=false});Reject(e with {Return=null});
                foreach(var bad in new[]{back with {Consumed=true},back with {Arrived=false},back with {AfterVictory=null},
                    back with {Instance=501},back with {WinId="old"},back with {ArrivalId="look-one"},
                    back with {Area=461},back with {Key=k with {Attempt=20}}}){
                    arrival=bad;Reject(e with {Return=bad});
                }
                arrival=null;No(r.Visit67180(op,k,s,true));arrival=back;
                current=null;No(r.Visit67180(op,k,s,true));current=ev;
            }
            chain=Bind(e);
            Check(Before().SequenceEqual(before),"off or rejected wrote");
            if(!missing && s!=0){
                var alt=Op();var changed=e with {Id=alt.Id};
                if(s==2){current=ev with {Result=alt.Id};changed=changed with {Battle=current};}
                chain=Bind(changed) with {Start=start with {Id="absent"}};
                No(r.Visit67180(alt,k,s,true));current=ev;chain=Bind(e);
            }
            if(s==2){
                foreach(var invalid in new[]{ev with {Cancelled=true},ev with {Won=false},ev with {Completed=null},
                    ev with {Content=106},ev with {Instance=0},ev with {Area=401},ev with {Cfc=400},
                    ev with {Confirmed=null},ev with {Scene=4}}){
                    var alt=Op();current=invalid with {Result=alt.Id};
                    chain=Bind(e with {Id=alt.Id,Battle=current});No(r.Visit67180(alt,k,s,true));
                }
                current=ev;chain=Bind(e);
            }
            if(s==255){
                var alt=Op();current=ev with {Instance=999};arrival=back with {Instance=999};
                chain=Bind(e with {Id=alt.Id,Return=arrival}) with {Fight=fight with {Battle=current}};
                No(r.Visit67180(alt,k,s,true));current=ev;arrival=back;chain=Bind(e);
            }
            if(s==255 && expired){
                for(int j=0;j<10;j++)r.GetInventorySnapshot(Op());
                var stale=r.Visit67180(op,k,s,true);No(stale);
                Check(stale.Reason=="missing-receipt" && r.GetInventorySnapshot(Op()).Gil==balance,"expired trail");
                return;
            }
            var ok=r.Visit67180(op,k,s,true);
            if(missing){No(ok);return;}
            Check(ok.Accepted && (s==255?ok.Cleared && ok.Reward?.Gil==595 && ok.Reward.Exp>0:
                ok.Entry?.Seq==(s==0?1:s==1?2:255)),$"failed {s} {ok.Reason}");
            if(s==255)paid++;
        }
        using(var r=Open()){
            Check(r.Visit67180(op,k,s,true).Accepted,"retry");
            No(r.Visit67180(Op(),k,s,true));
            if(s==255){
                var again=Op();chain=Bind(e with {Id=again.Id});No(r.Visit67180(again,k,s,true));
            }
            Check(r.GetInventorySnapshot(Op()).Gil==balance+(s==255?595:0),"balance");
            if(s==255)Check(r.QuestAccept(Op(),67181,1013089).Accepted,"next");
        }
    }
}
foreach(var (missing,expired) in new[]{(true,false),(false,true),(false,false)}){
    for(int i=0;;i++){
        var save=(checks,denied,paid);
        try{Test(missing,expired);break;}
        catch(IOException ex) when(i<2 && OperatingSystem.IsWindows() && (ex.HResult&65535)==1175 &&
              ex.StackTrace?.Contains("WriteEnvelope")==true){(checks,denied,paid)=save;retries++;}
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries,next=67181,expiredRejected=true}));
