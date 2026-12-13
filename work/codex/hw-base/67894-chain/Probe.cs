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
var paths=new SortedSet<int>();
using(var off=new R(jobs,Path.GetFullPath("default.json"))){
    off.AttachItems(items,starter);off.AttachQuests(book);
    off.CreateCharacter(Op(),"GLA");off.BeforeContactChain(Op(),67893,60);
    Check(off.QuestAccept(Op(),67894,1018043).Entry?.Seq==1,"off");
}
for(int run=0;run<3;run++){
    int scene=new[]{0,21,25}[run];
    var k=new R.RouteKey("offline","10",67894,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"omega-{run}.json"));
        r.AttachItems(items,starter);r.AttachQuests(book);r.AttachOmegaRoute(true);return r;
    }
    int[] ids=[17627,17628];
    int[] Held(R r)=>ids.Select(id=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
    long balance;
    int[] prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),67893,60);
        Check(!r.QuestAccept(Op(),67894,1018043).Accepted,"accept bypass");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    var win=new BattleTransition.Event(k,1,1018044,9,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5004,222,633,run+100,
        "confirm",Op().Id,true,true,true,false,true,true,5004,null);
    var contact=new R.OmegaContact(k,Op().Id,18,scene,1018044,6493836,156,true,true,false,2,2,win.Instance,win.Result);
    var l=new R.OmegaArrival(k,Op().Id,2,3,win.Instance,win.Result,true,true,true,0,scene!=0,scene==0?null:contact);
    R.OmegaVisit[] steps=[
        new(k,Op().Id,0,-1,1018043,6532740,351,1,"",true,false,true),
        new(k,win.Result,1,7,1018044,6493836,156,9,"",true,false,true,Win:win),
        new(k,l.Id,2,15,5020000,6685358,636,18,"1310,1311,1298",true,false,true,Back:l),
        new(k,Op().Id,3,19,1018045,6685062,636,22,"",true,false,true,AL:0,Flag:false,Yes:true),
        new(k,Op().Id,255,23,1018046,6532518,132,26,"",true,false,true,PaidScene:true)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        var trail=steps[..i];
        Operation Token(R.OmegaVisit z)=>new(z.Id,k.Owner,k.Actor);
        void Reject(R.OmegaVisit z,bool stale=false,R.OmegaVisit[]? prev=null){
            string t=Op().Id;
            z=z with {Id=t,Win=z.Win is {} w?w with {Result=t}:null,
                Back=z.Back is {} a?a with {Id=t}:null};
            var res=r.OmegaRoute(Token(z),[..(prev??trail),z],_=>stale?null:z,true);
            Check(!res.Accepted && res.Reward==null,"denial "+z);denied++;
        }
        if(i==0){
            r.AttachOmegaRoute();
            Check(!r.OmegaRoute(Token(e),[e],_=>throw new Exception(),true).Accepted,"disabled");
            r.AttachOmegaRoute(true);
        }
        Check(!r.OmegaRoute(Token(e),[..trail,e],_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Area=513});Reject(e with {Slot=0});
        Reject(e with {Dispatched=null});Reject(e with {Finished=false});
        if(i>0)Reject(e,prev:[trail[0] with {Id="other"},..trail[1..]]);
        if(i<4)Reject(steps[4]);
        if(i==1){
            Reject(e with {Win=win with {DirectorArgument=null}});
            Reject(e with {Win=win with {Won=false}});
            Reject(e with {Win=win with {Cfc=441}});
            Check(!r.QuestTalk(Op(),67894,1018044).Accepted,"talk bypass");
        }
        if(i==2){
            foreach(var b in new[]{l with {ContactObserved=null},l with {ContactObserved=scene==0},l with {InOrder=false},l with {Arrived=null},l with {ObservedTransition=null},
                l with {SeqZero=null},l with {After=2},l with {Instance=888},l with {Result="forged"}})
                Reject(e with {Back=b});
            var x=contact with {Scene=21};
            foreach(var bad in new[]{x with {Id=steps[0].Id},x with {Area=636},x with {Actor=1018045},x with {Slot=22},
                x with {Yes=false},x with {Scene=22},x with {After=3},x with {Result="other"},
                x with {Cancelled=true},x with {Instance=1111},x with {Key=k with {Attempt=11}}})
                Reject(e with {Back=l with {ContactObserved=true,Contact=bad}});
            Reject(e with {Films="1311,1310,1298"});
            Reject(e with {Slot=18,Actor=1018044,Area=156,Place=6493836,Scene=21});
            Check(!r.QuestTalk(Op(),67894,1018044).Accepted,"contact bypass");
        }
        if(i==3){
            Reject(e with {Yes=false});Reject(e with {Flag=true});Reject(e with {AL=1});
            Reject(e with {Actor=1018044,Slot=22,Area=156,Place=6493836,Scene=25});
            Check(!r.QuestTalk(Op(),67894,1018045).Accepted,"direct talk");
        }
        if(i==4){
            Reject(e with {PaidScene=false});
            Reject(e,prev:[..trail[..3],trail[3] with {Yes=false}]);
            Check(!r.QuestComplete(Op(),67894,1018046,-1).Accepted,"bypass");
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r).SequenceEqual(prior),"early");
        if(i>0)for(int j=0;j<10;j++)Reject(e,true);
        var result=r.OmegaRoute(Token(e),[..trail,e],_=>e,true);
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==4){Check(result.Cleared && result.Reward?.Gil==615,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.OmegaRoute(Token(e),[..trail,e],_=>throw new Exception(),true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+615,"balance");
        var got=Held(r);
        for(int j=0;j<ids.Length;j++)Check(got[j]==prior[j]+1,"item");
        paths.Add(scene);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,paths}));
