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
    off.CreateCharacter(Op(),"GLA");off.BeforeContactChain(Op(),68720,70);
    Check(off.QuestAccept(Op(),68721,1026804).Entry?.Seq==1,"off");
}
for(int run=0;run<16;run++){
    int route=run%4,flags=run/4;
    var k=new R.RouteKey("offline","10",68721,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"requiem-{run}.json"));
        r.AttachItems(items,starter);r.AttachQuests(book);r.AttachRequiemRoute(true);return r;
    }
    int[] ids=[27969];
    int[] Held(R r)=>ids.Select(id=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
    long balance;
    int[] prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),68720,70,flags);
        Check(!r.QuestAccept(Op(),68721,1026804).Accepted,"accept bypass");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    var win=new BattleTransition.Event(k,1,1026845,2,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5028,648,830,run+100,
        "confirm",Op().Id,true,true,true,false,true,true,5028,null);
    var film=new R.RequiemScene(k,Op().Id,win.Result,3,true,true,false,"1887,2123");
    var gate=new R.RequiemContact(k,Op().Id,5,route==3?9:4,1026804,7722044,621,true,true,false,2,2,win.Instance,win.Result,0,film.Id);
    var talk=new R.RequiemContact(k,Op().Id,4,8,1026845,7739239,829,true,true,false,2,2,win.Instance,win.Result,0,route>1?gate.Id:film.Id);
    var first=new R.RequiemArrival(k,Op().Id,2,3,win.Instance,win.Result,true,true,true,1,route>0,route>0?talk:null,
        route>1,route>1?gate:null,route>0?talk.Id:film.Id);
    var move=new R.RequiemScene(k,Op().Id,first.Id,7,true,true,false,"",7741252,7741251,1017682);
    var second=new R.RequiemArrival(k,Op().Id,3,255,win.Instance,win.Result,true,true,true,2,false,null,false,null,move.Id);
    R.RequiemVisit[] steps=[
        new(k,Op().Id,0,-1,1026804,7722044,621,1,"",true,false,true),
        new(k,win.Result,1,0,1026845,7739239,829,2,"",true,false,true,Win:win),
        new(k,first.Id,2,3,5020000,9940107,418,6,"1889,1890,1891",true,false,true,Back:first,Extra:film),
        new(k,second.Id,3,6,5020000,7775332,351,10,"1892,1893",true,false,true,Back:second,Arg0:flags&1,Arg1:flags>>1,StaffRoll:5,Extra:move),
        new(k,Op().Id,255,14,1026990,7746829,351,18,"",true,false,true,PaidScene:true)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        var trail=steps[..i];
        Operation Token(R.RequiemVisit z)=>new(z.Id,k.Owner,k.Actor);
        void Reject(R.RequiemVisit z,bool stale=false,R.RequiemVisit[]? prev=null){
            string t=Op().Id;
            z=z with {Id=t,Win=z.Win is {} w?w with {Result=t}:null,
                Back=z.Back is {} a?a with {Id=t}:null};
            var res=r.RequiemRoute(Token(z),[..(prev??trail),z],_=>stale?null:z,true);
            Check(!res.Accepted && res.Reward==null,"denial "+z);denied++;
        }
        if(i==0){
            r.AttachRequiemRoute();
            Check(!r.RequiemRoute(Token(e),[e],_=>throw new Exception(),true).Accepted,"disabled");
            r.AttachRequiemRoute(true);
        }
        Check(!r.RequiemRoute(Token(e),[..trail,e],_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Area=513});Reject(e with {Slot=99});
        Reject(e with {Dispatched=null});Reject(e with {Finished=false});
        if(i>0)Reject(e,prev:[trail[0] with {Id="other"},..trail[1..]]);
        if(i<4)Reject(steps[4]);
        if(i==1){
            Reject(e with {Win=win with {DirectorArgument=null}});
            Reject(e with {Win=win with {Won=false}});
            Reject(e with {Win=win with {Cfc=441}});
            Check(!r.QuestTalk(Op(),68721,1026845).Accepted,"talk bypass");
        }
        if(i==2 || i==3){
            var b=e.Back!;
            Reject(e with {Extra=null});
            foreach(var x in new[]{e.Extra! with {Finished=false},e.Extra! with {Dispatched=null},e.Extra! with {Cancelled=true},
                e.Extra! with {Previous="other"},e.Extra! with {Id=steps[0].Id}})
                Reject(e with {Extra=x});
            foreach(var bad in new[]{b with {ContactObserved=!b.ContactObserved},b with {GateObserved=!b.GateObserved},b with {ContactObserved=null},b with {GateObserved=null},b with {InOrder=false},
                b with {Arrived=null},b with {ObservedTransition=false},b with {Instance=999},b with {Order=3},
                b with {Previous="missing"},b with {Result="other"},b with {After=i}})
                Reject(e with {Back=bad});
            Reject(e with {Area=i==2?351:418});Reject(e with {Films=""});
        }
        if(i==2){
            var full=first with {GateObserved=true,Gate=gate,ContactObserved=true,Contact=talk with {Previous=gate.Id},Previous=talk.Id};
            Reject(e with {Back=full with {Gate=gate with {Previous=talk.Id},Contact=talk with {Previous=film.Id},Previous=gate.Id}});
            Reject(e with {Back=full with {Contact=talk with {Previous=film.Id}}});
            Reject(e with {Extra=film with {Films="2123,1887"}});
            foreach(var bad in new[]{talk with {Id=steps[0].Id},talk with {Area=418},talk with {Yes=false},talk with {Scene=9},
                talk with {Cancelled=true},talk with {AL=1},talk with {After=3},talk with {Key=k with {Attempt=999}}})
                Reject(e with {Back=first with {ContactObserved=true,Contact=bad,Previous=bad.Id}});
            var both=full;
            foreach(var bad in new[]{gate with {Yes=null},gate with {Id=talk.Id},gate with {AL=null},gate with {Slot=4},
                gate with {Area=829},gate with {Scene=8},gate with {Instance=1}})
                Reject(e with {Back=both with {Gate=bad}});
            Reject(e with {Back=both with {ContactObserved=false,Contact=null}});
            Reject(e with {Actor=1026845,Slot=4,Area=829,Place=7739239,Scene=8});
        }
        if(i==3){
            Reject(e with {Extra=move with {Position0=7741251}});Reject(e with {Extra=move with {Created=null}});
            Reject(e with {Arg0=1-e.Arg0});Reject(e with {Arg1=1-e.Arg1});
            Reject(e with {Arg0=null});Reject(e with {StaffRoll=4});
            Reject(e with {Back=second with {ContactObserved=true,Contact=talk}});
            Reject(e with {Back=second with {Previous=win.Result}});
        }
        if(i==4){
            Reject(e with {PaidScene=false});
            var repeated=e with {Id=film.Id};
            Check(!r.RequiemRoute(Token(repeated),[..trail,repeated],_=>repeated,true).Accepted,"reused event");
            Reject(e,prev:[..trail[..3],trail[3] with {Arg0=null}]);
            Check(!r.QuestComplete(Op(),68721,1026990,-1).Accepted,"bypass");
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r).SequenceEqual(prior),"early");
        if(i>0)for(int j=0;j<10;j++)Reject(e,true);
        var result=r.RequiemRoute(Token(e),[..trail,e],_=>e,true);
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==4){Check(result.Cleared && result.Reward?.Gil==0,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.RequiemRoute(Token(e),[..trail,e],_=>throw new Exception(),true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+0,"balance");
        var got=Held(r);
        for(int j=0;j<ids.Length;j++)Check(got[j]==prior[j]+1,"item");
        paths.Add(flags*4+route);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,paths=paths.Count}));
