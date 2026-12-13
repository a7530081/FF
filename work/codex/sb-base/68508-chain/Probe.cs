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
    off.CreateCharacter(Op(),"GLA");off.BeforeContactChain(Op(),68507,70);
    Check(off.QuestAccept(Op(),68508,1024063).Entry?.Seq==1,"off");
}
for(int run=0;run<8;run++){
    int scene=new[]{0,14,16,18}[run%4],answer=run/4+1;
    var k=new R.RouteKey("offline","10",68508,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"palace-{run}.json"));
        r.AttachItems(items,starter);r.AttachQuests(book);r.AttachPalaceRoute(true);return r;
    }
    int[] ids=[21066];
    int[] Held(R r)=>ids.Select(id=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
    long balance;
    int[] prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),68507,70);
        Check(!r.QuestAccept(Op(),68508,1024063).Accepted,"accept bypass");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    var win=new BattleTransition.Event(k,3,1024066,11,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5024,282,403,run+100,
        "confirm",Op().Id,true,true,true,false,true,true,5024,null);
    var contact=new R.PalaceContact(k,Op().Id,11,scene,1024065,7074874,621,true,true,false,4,4,win.Instance,win.Result);
    var l=new R.PalaceArrival(k,Op().Id,4,5,win.Instance,win.Result,true,true,true,0,scene!=0,scene==0?null:contact);
    R.PalaceVisit[] steps=[
        new(k,Op().Id,0,-1,1024063,7074872,621,1,"",true,false,true,Answer:answer),
        new(k,Op().Id,1,1,2009048,7074922,621,4,"",true,false,true),
        new(k,Op().Id,2,2,1024065,7074874,621,5,"1628",true,false,true,Yes:true),
        new(k,win.Result,3,7,1024066,7081665,737,11,"",true,false,true,Win:win),
        new(k,l.Id,4,10,5020000,7081922,737,15,"1630,1631,1632",true,false,true,Back:l),
        new(k,Op().Id,5,12,1024206,7081796,737,17,"1633",true,false,true,AL:0,Flag:false),
        new(k,Op().Id,6,14,1024068,7074875,621,19,"1634",true,false,true,AL:0,Flag:false),
        new(k,Op().Id,7,17,1024068,7074875,621,22,"",true,false,true,AL:0,Flag:false,Transition:true),
        new(k,Op().Id,255,23,1019468,6865805,635,28,"",true,false,true,PaidScene:true)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        var trail=steps[..i];
        Operation Token(R.PalaceVisit z)=>new(z.Id,k.Owner,k.Actor);
        void Reject(R.PalaceVisit z,bool stale=false,R.PalaceVisit[]? prev=null){
            string t=Op().Id;
            z=z with {Id=t,Win=z.Win is {} w?w with {Result=t}:null,
                Back=z.Back is {} a?a with {Id=t}:null};
            var res=r.PalaceRoute(Token(z),[..(prev??trail),z],_=>stale?null:z,true);
            Check(!res.Accepted && res.Reward==null,"denial "+z);denied++;
        }
        if(i==0){
            r.AttachPalaceRoute();
            Check(!r.PalaceRoute(Token(e),[e],_=>throw new Exception(),true).Accepted,"disabled");
            r.AttachPalaceRoute(true);
        }
        Check(!r.PalaceRoute(Token(e),[..trail,e],_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Area=513});Reject(e with {Slot=0});
        Reject(e with {Dispatched=null});Reject(e with {Finished=false});
        if(i>0)Reject(e,prev:[trail[0] with {Id="other"},..trail[1..]]);
        if(i<8)Reject(steps[8]);
        if(i==0)Reject(e with {Answer=3});
        if(i==1)Reject(e with {Place=7074874});
        if(i==2)Reject(e with {Yes=false});
        if(i==3){
            Reject(e with {Win=win with {DirectorArgument=null}});
            Reject(e with {Win=win with {Won=false}});
            Reject(e with {Win=win with {Cfc=441}});
            Check(!r.QuestTalk(Op(),68508,1024066).Accepted,"talk bypass");
        }
        if(i==4){
            foreach(var b in new[]{l with {ContactObserved=null},l with {ContactObserved=scene==0},l with {InOrder=false},l with {Arrived=null},l with {ObservedTransition=null},
                l with {SeqZero=null},l with {After=4},l with {Instance=888},l with {Result="forged"}})
                Reject(e with {Back=b});
            var x=contact with {Scene=16};
            foreach(var bad in new[]{x with {Id=steps[0].Id},x with {Area=737},x with {Actor=1024066},x with {Slot=9},
                x with {Yes=false},x with {Scene=22},x with {After=3},x with {Result="other"},
                x with {Cancelled=true},x with {Instance=1111},x with {Key=k with {Attempt=11}}})
                Reject(e with {Back=l with {ContactObserved=true,Contact=bad}});
            Reject(e with {Films="1631,1630,1632"});
            Reject(e with {Slot=11,Actor=1024065,Area=621,Place=7074874,Scene=16});
            Check(!r.QuestTalk(Op(),68508,1024065).Accepted,"contact bypass");
        }
        if(i is 5 or 6 or 7){
            Reject(e with {AL=1});Reject(e with {Flag=true});
            Check(!r.QuestTalk(Op(),68508,e.Actor).Accepted,"direct talk");
        }
        if(i==7){Reject(e with {Slot=14});Reject(e with {Transition=null});}
        if(i==8){
            Reject(e with {PaidScene=false});
            Reject(e,prev:[..trail[..7],trail[7] with {Transition=false}]);
            Check(!r.QuestComplete(Op(),68508,1019468,-1).Accepted,"bypass");
        }
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r).SequenceEqual(prior),"early");
        if(i>0)for(int j=0;j<10;j++)Reject(e,true);
        var result=r.PalaceRoute(Token(e),[..trail,e],_=>e,true);
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==8){Check(result.Cleared && result.Reward?.Gil==3481,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.PalaceRoute(Token(e),[..trail,e],_=>throw new Exception(),true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+3481,"balance");
        var got=Held(r);
        for(int j=0;j<ids.Length;j++)Check(got[j]==prior[j]+1,"item");
        paths.Add(answer*100+scene);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,paths=paths.Count}));
