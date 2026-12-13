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
    off.CreateCharacter(Op(),"GLA");off.BeforeContactChain(Op(),69166,77);
    Check(off.QuestAccept(Op(),69167,1030172).Entry?.Seq==1,"off");
}
for(int run=0;run<6;run++){
    var k=new R.RouteKey("offline","10",69167,run+1);
    R Open(){
        var r=new R(jobs,Path.GetFullPath($"bubble-{run}.json"));
        r.AttachItems(items,starter);r.AttachQuests(book);r.AttachBubbleRoute(true);return r;
    }
    int[] ids=[];
    int[] Held(R r)=>ids.Select(id=>r.GetInventorySnapshot(Op()).Slots.Where(s=>s.ItemId==id && !s.Hq).Sum(s=>s.Quantity)).ToArray();
    long balance;
    int[] prior;
    using(var r=Open()){
        r.CreateCharacter(Op(),"GLA");r.BeforeContactChain(Op(),69166,77);
        Check(!r.QuestAccept(Op(),69167,1030172).Accepted,"accept bypass");
        balance=r.GetInventorySnapshot(Op()).Gil;prior=Held(r);
    }
    string token=Op().Id;
    var win=new BattleTransition.Event(k,1,1030179,14,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",191,664,863,run+100,
        "confirm",Op().Id,true,true,true,false,true,true,null,null);
    var npc=new R.BubbleContact("npc",32,814,7942275,1030179,0,1,true,true,true,false);
    var area=new R.BubbleContact("area",31,820,7944334,5020000,0,1,true,true,true,false);
    var active=new R.BubblePass(k,token,win.Instance,win.Result,0,area,null,true,820);
    active=run switch {
        0=>active,
        1=>active with {First=npc,Second=area with {AL=1}},
        2=>active with {First=npc with {After=0,Todo=false},Second=area},
        3=>active with {First=area with {After=0,Todo=false},Second=npc},
        4=>active with {Initial=1,First=area with {AL=1}},
        _=>active with {Initial=255,First=area with {AL=255,After=255}}
    };
    R.BubbleVisit[] steps=[
        new(k,Op().Id,0,1030172,7934836,814,true,false,true,null),
        new(k,win.Result,1,1030179,7942275,814,true,false,true,14,win),
        new(k,token,2,0,0,820,true,false,true,null,Proof:active),
        new(k,Op().Id,255,1030184,7942194,820,true,false,true,37)];
    for(int i=0;i<steps.Length;i++){
        using var r=Open();
        var e=steps[i];
        var trail=steps[..i];
        Operation Token(R.BubbleVisit z)=>new(z.Id,k.Owner,k.Actor);
        void Reject(R.BubbleVisit z,bool stale=false,R.BubbleVisit[]? prev=null){
            string t=Op().Id;
            z=z with {Id=t,Win=z.Win is {} w?w with {Result=t}:null,Proof=z.Proof is {} f?f with {Token=t}:null};
            var res=r.BubbleRoute(Token(z),[..(prev??trail),z],_=>stale?null:z,_=>z.Proof,true);
            Check(!res.Accepted && res.Reward==null,"denial "+z);denied++;
        }
        Check(!r.BubbleRoute(Token(e),[..trail,e],_=>throw new Exception()).Accepted,"off");
        Reject(e,true);Reject(e with {Cancelled=true});Reject(e with {Dispatched=null});
        Reject(e with {Scene=17});Reject(e with {Area=0});
        if(i==1)Reject(e with {Win=win with {Won=false}});
        if(i==2){
            Reject(e with {Proof=null});
            foreach(var bad in new[]{active with {Instance=999},active with {Won=""},active with {Transition=null},
                active with {EndArea=814},active with {Initial=-1},active with {Initial=256},
                active with {First=active.First with {Active=false}},active with {First=active.First with {Cancelled=true}},
                active with {First=active.First with {Todo=null}},active with {First=active.First with {Place=8019499}},
                active with {Initial=0,First=area,Second=npc with {AL=1}},
                active with {Initial=0,First=npc,Second=area},
                active with {Initial=0,First=area with {After=0,Todo=false},Second=null},
                active with {Initial=0,First=area,Second=area with {AL=1,Id="dup"}}})
                Reject(e with {Proof=bad});
            for(int al=1;al<=255;al++)
                Reject(e with {Proof=active with {Initial=al,First=npc with {AL=al},Second=area with {AL=1}}});
            Reject(e,prev:[trail[0],trail[1] with {Scene=0}]);
            var a=Op();var z=e with {Id=a.Id,Proof=active with {Token=a.Id}};
            Check(!r.BubbleRoute(a,[..trail,z],_=>z,_=>active,true).Accepted,"stale proof");denied++;
        }
        if(i==3)Check(!r.QuestComplete(Op(),69167,1030184,-1).Accepted,"bypass");
        Check(r.GetInventorySnapshot(Op()).Gil==balance && Held(r).SequenceEqual(prior),"early");
        if(i>0)for(int j=0;j<10;j++)Reject(e,true);
        var result=r.BubbleRoute(Token(e),[..trail,e],_=>e,_=>active,true);
        Check(result.Accepted,"advance "+i+" "+result.Reason);
        if(i==3){Check(result.Cleared && result.Reward?.Gil==2474,"reward");paid++;}
        else Check(result.Entry?.Seq==steps[i+1].Stage,"stage");
        Check(r.BubbleRoute(Token(e),[..trail,e],_=>throw new Exception(),enabled:true).Accepted,"retry");
        Reject(e);
    }
    using(var r=Open()){
        Check(r.GetInventorySnapshot(Op()).Gil==balance+2474,"balance");
        var got=Held(r);
        for(int j=0;j<ids.Length;j++)Check(got[j]==prior[j]+1,"item");
        paths.Add(run);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,paths=paths.Count}));
