#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

using V=Reimagined.Runs.Vanguard67203;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;

void Check(bool test,string name){if(!test)throw new Exception(name);checks++;}
int serial=0,retries=0;
void No(QuestOutcome o){Check(!o.Accepted && o.Entry==null && !o.Cleared && o.Reward==null,"credited");denied++;}
void Test(bool missing,bool expired)
{
    var k=new R.RouteKey("offline","10",67203,++serial);
    var sky=new R.RouteKey(k.Owner,k.Actor,67204,serial+100);
    var file=Path.GetFullPath($"payment-{serial}.json");
    Operation Op()=>new($"op{++n}",k.Owner,k.Actor);
    var giver=new R.SkyContact(sky,0,8,1012834,5868094,402,null,true,true,true,true,false,null,null,null);
    var receiver=new R.SkyContact(sky,255,45,2005465,5854603,402,0,true,true,true,true,false,null,null,null);
    var take=new R.SkyOpening(giver,0,1,true,[1012464]);
    var claim=new R.SkyEnding(receiver,3,[897,898,899],2,3,true,true,true,-1);
    var ev=new BattleTransition.Event(k,3,1012827,15,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",110,399,459,
        800,"confirm","won",true,true,true,false,true,true,null,null);
    var back=new R.Return67203(k,800,"won","arrived",402,true,true,true,false,true,true);
    BattleTransition.Event? current=ev;
    R.Return67203? home=back;
    R.Chain67203? chain=null;
    R.RouteLedger? route=null;
    R.SkyContact? contact=null;
    R Open(){
        var r=new R(jobs,file);
        r.AttachItems(items,starter);r.AttachQuests(book);
        r.AttachRouteLedger((o,c,q)=>route);r.AttachSkyHost((a,b)=>contact);
        r.Attach67203(x=>x==k?chain:null,x=>current,x=>home);
        return r;
    }
    long baseline;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");
        r.BeforeContactChain(Op(),missing?67201:67202,59);
        baseline=r.GetInventorySnapshot(Op()).Gil;
        route=new(sky,0,null,null,null);contact=giver;No(r.TakeSky(Op(),sky,take,true));
    }
    var evidence=new List<V.Host>();
    int mask=0,al=0;
    bool guide=false;
    void Add(V.Event e){
        bool npc=e.Type==V.Kind.GuideTalk, kill=e.Type==V.Kind.Defeat;
        bool done=e.Type is V.Kind.FirstTalk or V.Kind.Close;
        evidence.Add(new(e,evidence.LastOrDefault()?.Current.Id,mask,guide,true,true,true,true,false,false,
            kill?true:null,kill?true:null,done,done?0:null,npc?false:null,npc?false:null,npc?6:null));
        if(kill){mask|=1<<(e.Slot-4);al++;}
        if(npc)guide=true;
    }
    Add(new(k,1,"meet",V.Kind.FirstTalk,402,5867829,0,1012829,5867829,101,0,1,false));
    int[] bases=[4391,4392,4393,4393,4394,4395,4396];
    int[] levels=[5867945,5867947,5867948,5867949,5867950,5867951,5867952];
    foreach(int i in new[]{3,5,0,7,1,2,4,6}){
        if(i==7)Add(new(k,2,"guide",V.Kind.GuideTalk,402,5934974,3,1012827,5867837,102,al,al,false));
        else Add(new(k,2,"kill"+i,V.Kind.Defeat,402,5934974,i+4,bases[i],levels[i],200+i,al,al+1,null));
    }
    Add(new(k,2,"close",V.Kind.Close,402,5934974,-1,0,0,0,7,7,null));
    var proof=evidence.ToArray();
    var start=new R.Trace67203(k,0,"offer",1014850,5918536,402,null,0,null,null,true,true,true,true,true,true,false);
    var field=new R.Trace67203(k,1,"field",1012829,5867829,402,0,3,0,false,true,true,true,true,true,true,false);
    var fight=new R.Trace67203(k,3,"won",1012827,5867837,402,12,15,0,false,true,true,true,true,true,true,false);
    var end=new R.Trace67203(k,255,"pay",1012834,5868094,402,14,17,null,null,true,true,true,true,true,true,false);
    foreach(var e in new[]{start,field,fight,end}){
        int stage=e.Stage;
        route=new(k,stage,null,null,null);
        var op=new Operation(e.Id,k.Owner,k.Actor);
        var good=new R.Chain67203(start,stage>=1?field:null,stage>=1?894:null,stage>=1?proof:null,
            stage>=3?fight:null,stage>=3?ev:null,stage==255?end:null,stage==255?back:null);
        chain=good;
        using(var r=Open()){
            var before=File.ReadAllBytes(file);
            void Reject(R.Chain67203? bad){chain=bad;No(r.Visit67203(op,k,stage,true));chain=good;}
            No(r.Visit67203(op,k,stage));No(r.Visit67203(op,k with {Attempt=0},stage,true));
            No(r.Visit67203(op,k with {Actor="unbound"},stage,true));Reject(null);
            foreach(var bad in new[]{e with {Area=459},e with {Npc=0},e with {Level=0},e with {Key=k with {Attempt=900}},
                e with {Stage=2},e with {Cancelled=true},e with {AL=5},e with {Flag=true},e with {Category142=false},
                e with {Active=null},e with {Accepted=false},e with {Arrived=null},e with {Finished=null},
                e with {Dispatched=false},e with {Scene=16},e with {Slot=3}})
                Reject(stage switch {0=>good with {Start=bad},1=>good with {Field=bad},3=>good with {Fight=bad},_=>good with {End=bad}});
            if(stage>=1){
                Reject(good with {Proof=null});Reject(good with {Proof=proof[..9]});Reject(good with {Film=895});
                foreach(int i in Enumerable.Range(0,10)){
                    var bad=proof.ToArray();bad[i]=bad[i] with {Consumed=true};Reject(good with {Proof=bad});
                }
                foreach(var bad in new[]{proof[6] with {Current=proof[6].Current with {Level=5867949}},
                    proof[6] with {Current=proof[6].Current with {Entity=203}},proof[6] with {Previous="old"},
                    proof[6] with {PriorMask=127},proof[6] with {Owned=false},proof[6] with {Died=false}}){
                    var wrong=proof.ToArray();wrong[6]=bad;Reject(good with {Proof=wrong});
                }
            }
            if(stage>=3){
                current=null;Reject(good);
                foreach(var bad in new[]{ev with {Confirmed=false},ev with {Cancelled=true},ev with {Won=false},
                    ev with {Completed=null},ev with {Instance=0},ev with {Area=402},ev with {Target=2005764},
                    ev with {Cfc=400},ev with {Content=107},ev with {Scene=16},ev with {Confirmation="guide"}}){
                    current=bad;Reject(good with {Win=bad});
                }
                current=ev;
            }
            if(stage==255){
                home=null;Reject(good);
                foreach(var bad in new[]{back with {Area=459},back with {Instance=801},back with {AfterVictory=false},
                    back with {RecordedWin=null},back with {Arrival="won"},back with {Reward=false},
                    back with {Completed=null},back with {Arrived=false},back with {Consumed=true}}){
                    home=bad;Reject(good with {Back=bad});
                }
                home=back;
            }
            Check(before.SequenceEqual(File.ReadAllBytes(file)),"early rejection changed file");
            if(stage==255){
                route=new(sky,0,null,null,null);contact=giver;No(r.TakeSky(Op(),sky,take,true));
                route=new(k,255,null,null,null);
                var other=Op();current=ev with {Instance=801};home=back with {Instance=801};
                chain=good with {End=end with {Id=other.Id},Win=current,Back=home};
                var mismatch=r.Visit67203(other,k,255,true);No(mismatch);
                Check(mismatch.Reason=="missing-receipt","unbound result");
                current=ev;home=back;chain=good;
                if(expired){
                    for(int j=0;j<10;j++)r.GetInventorySnapshot(Op());
                    var stale=r.Visit67203(op,k,255,true);No(stale);
                    Check(stale.Reason=="missing-receipt" && r.GetInventorySnapshot(Op()).Gil==baseline,"expired");
                    return;
                }
            }
            var ok=r.Visit67203(op,k,stage,true);
            if(missing){No(ok);return;}
            Check(ok.Accepted && (stage==255?ok.Cleared && ok.Reward?.Gil==994 && ok.Reward.Exp>0:
                  ok.Entry?.Seq==(stage==0?1:stage==1?3:255)), $"stage {stage} {ok.Reason}");
            if(stage==255)paid++;
        }
        using(var r=Open()){
            Check(r.Visit67203(op,k,stage,true).Accepted,"retry after reopen");
            No(r.Visit67203(Op(),k,stage,true));
            Check(r.GetInventorySnapshot(Op()).Gil==baseline+(stage==255?994:0),"balance");
        }
    }
    route=new(sky,0,null,null,null);contact=giver;
    var begin=Op();var finish=Op();
    using(var r=Open()){
        No(r.TakeSky(Op(),sky,take));No(r.TakeSky(Op(),sky,take with {Created=[]},true));
        Check(r.TakeSky(begin,sky,take,true).Entry?.Seq==255,"67204 prerequisite");
        Check(r.TakeSky(begin,sky,take,true).Accepted,"take retry");
        No(r.TakeSky(Op(),sky,take,true));
    }
    route=new(sky,255,null,null,null);contact=receiver;
    using(var r=Open()){
        No(r.FinishSky(Op(),sky,claim));No(r.FinishSky(Op(),sky,claim with {Movies=[897,899,898]},true));
        No(r.FinishSky(Op(),sky,claim with {Completed=null},true));No(r.FinishSky(Op(),sky,claim with {RewardAccepted=false},true));
        Check(r.GetInventorySnapshot(Op()).Gil==baseline+994,"no advance payment");
        var done=r.FinishSky(finish,sky,claim,true);
        Check(done.Cleared && done.Reward?.Gil==705 && done.Reward.Exp>0,"67204 payout");
        paid++;
    }
    using(var r=Open()){
        Check(r.FinishSky(finish,sky,claim,true).Accepted,"67204 retry");
        No(r.FinishSky(Op(),sky,claim,true));
        Check(r.GetInventorySnapshot(Op()).Gil==baseline+1699,"duplicate payment");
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
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,retries,next=67204,gil=1699,expiredRejected=true}));
