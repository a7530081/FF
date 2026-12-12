#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using K=Reimagined.Runs.RunService.RouteKey;
using V=Reimagined.Runs.Vanguard67203;
var rules=new QuestRules(QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json")));
var bases=new[]{4391,4392,4393,4393,4394,4395,4396};
var levels=new[]{5867945,5867947,5867948,5867949,5867950,5867951,5867952};
int checks=0,denied=0,paths=0,kills=0,contacts=0;
int[] positions=new int[8];
void Check(bool ok){if(!ok)throw new InvalidDataException($"check {checks} route {paths}");checks++;}
void Replay(int[] order){
    bool stress=paths==0;
    var key=new K("trial","10",67203,paths+1);
    var log=new ClientQuestLog();
    var progress=new QuestProgress{Seq=1,Slot=1,AcceptJob=1};
    log.Active.Add(67203,progress);
    V.Host? host=null;
    V.Host? Read(K k)=>k==key?host:null;
    if(stress){
        Check(V.Start(rules,log,key,Read)==null);
        Check(V.Start(rules,log,key,null,true)==null);
        Check(V.Start(rules,log,key with {Quest=67204},Read,true)==null);
        Check(V.Start(rules,log,key with {Attempt=0},Read,true)==null);
    }
    var session=V.Start(rules,log,key,Read,true)!;
    int al=0,mask=0;
    bool seen=false;
    string? last=null;
    V.Host Facts(V.Event e){
        bool talk=e.Type==V.Kind.GuideTalk, enemy=e.Type==V.Kind.Defeat, done=e.Type is V.Kind.FirstTalk or V.Kind.Close;
        return new(e,last,mask,seen,true,true,true,true,false,false,enemy?true:null,enemy?true:null,
            done,done?0:null,talk?false:null,talk?false:null,talk?6:null);
    }
    void Reject(V.Event e,V.Host? bad,bool enabled=true){
        var before=JsonSerializer.Serialize(log);
        host=bad;
        Check(session.Apply(e,enabled)==null && JsonSerializer.Serialize(log)==before);
        denied++;
    }
    void Common(V.Event e){
        var h=Facts(e);
        Reject(e,h,false);Reject(e,null);
        foreach(var modified in new[]{h with {Consumed=true},h with {Active=null},h with {Bound=false},
            h with {Accepted=false},h with {Finished=null},h with {Cancelled=true},h with {Previous="stale"},
            h with {GuideSeen=!seen},h with {PriorMask=mask^1},h with {Current=e with {Id="another"}}})
            Reject(e,modified);
        foreach(var bad in new[]{e with {Id=""},e with {Key=key with {Owner="wrong"}},
            e with {Key=key with {Actor="wrong"}},e with {Key=key with {Attempt=0}},e with {Stage=3},
            e with {Area=459},e with {Marker=0},e with {Slot=12},e with {Base=1},
            e with {Level=5934974},e with {Before=8},e with {After=8}})Reject(bad,Facts(bad));
    }
    V.Event Close()=>new(key,2,"close",V.Kind.Close,402,5934974,-1,0,0,0,7,7,null);
    var intro=new V.Event(key,1,"join",V.Kind.FirstTalk,402,5867829,0,1012829,5867829,101,0,1,false);
    if(stress){
        Common(intro);
        var bad=intro with {Bit1=true};Reject(bad,Facts(bad));
        Reject(intro,Facts(intro) with {NextAL=null});
    }
    host=Facts(intro);
    Check(session.Apply(intro,true)?.Seq==2 && progress.Counters["UI8AL"]==0);
    last=intro.Id;
    foreach(int i in order){
        bool guide=i==7;
        V.Event e=guide?new(key,2,"guide",V.Kind.GuideTalk,402,5934974,3,1012827,5867837,102,al,al,false)
            :new(key,2,"mob-"+i,V.Kind.Defeat,402,5934974,4+i,bases[i],levels[i],201+i,al,al+1,null);
        if(stress){
            Common(e);
            var premature=Close();Reject(premature,Facts(premature));
            if(guide){
                var h=Facts(e);
                foreach(var altered in new[]{h with {BattleOwner=true},h with {TriggerOwner=true},
                    h with {BattleOwner=null},h with {TriggerOwner=null},h with {Scene=15}})
                    Reject(e,altered);
                var bit=e with {Bit1=null};Reject(bit,Facts(bit));
            }else{
                Reject(e,Facts(e) with {Owned=false});
                Reject(e,Facts(e) with {Died=null});
                var wrong=e with {Level=levels[i==2?3:2]};Reject(wrong,Facts(wrong));
                if(i>0){
                    var reuse=e with {Entity=201};Reject(reuse,Facts(reuse));
                    var duplicate=e with {Id="mob-0"};Reject(duplicate,Facts(duplicate));
                }
            }
        }
        host=Facts(e);
        var row=session.Apply(e,true);
        last=e.Id;
        if(guide){positions[al]++;contacts++;seen=true;}
        else{mask|=1<<i;al++;kills++;}
        Check(row?.Seq==2 && row.Counters["UI8AL"]==al && (progress.Credited?.Count??0)==al);
        if(stress){
            var again=e with {Id="repeat-"+i,Entity=800+i,Before=al,After=guide?al:al+1};
            Reject(again,Facts(again));
        }
    }
    var stop=Close();
    if(stress){
        Common(stop);
        Reject(stop,Facts(stop) with {StageDone=false});
        Reject(stop,Facts(stop) with {NextAL=7});
        progress.Counters["UI8AL"]=6;
        Reject(stop,Facts(stop));
        progress.Counters["UI8AL"]=7;
    }
    host=Facts(stop);
    Check(session.Apply(stop,true)?.Seq==3 && progress.Seq==3 && progress.Credited==null &&
        progress.Counters.GetValueOrDefault("UI8AL")==0 && !log.Completed.Contains(67203));
    if(stress)Reject(stop,Facts(stop));
    paths++;
}
void Permute(int[] order,int start){
    if(start==order.Length){Replay(order);return;}
    for(int i=start;i<order.Length;i++){
        (order[start],order[i])=(order[i],order[start]);
        Permute(order,start+1);
        (order[start],order[i])=(order[i],order[start]);
    }
}
Permute(Enumerable.Range(0,8).ToArray(),0);
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paths,kills,contacts,positions}));
