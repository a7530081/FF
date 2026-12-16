using static Reimagined.Runs.StationObjectives;

namespace Reimagined.Runs;

public sealed partial class QuestRules
{
    public static bool ForkEnabled(int id) => id is >=65957 and <=65960 &&
        QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_FORK65956")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        (id is 65957 or 65960 || Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1") &&
        QuestBattlePrompt.TrialSelected(id.ToString());

    internal static bool ForkReady(QuestDef q) =>
        q is {IsTrial:true,Level:50,Trade:null,InstanceCfcIds:[],QuestBattleIds:[]} &&
        ForkEnabled(q.Id) && q.Capabilities.Contains("eobj-interact") && (q.Id switch
        {
            65957 => q is {Previous:[65956],IssuerNpc:1010897,ReceiverNpc:1000909,
                Rewards:{Gil:961,ExpFactor:20,Items:[],OptionalItems:[]},
                Steps:[
                    {Seq:0,Type:"accept",TargetNpcs:[1010897],Kills:[]},
                    {Seq:1,Type:"talk",TargetNpcs:[1010980],Kills:[]},
                    {Seq:2,Type:"talk",TargetNpcs:[1000909],Kills:[]},
                    {Seq:3,Type:"interact-eobj",TargetEobjs:[2005073],Kills:[]},
                    {Seq:4,Type:"talk",TargetNpcs:[1010981],Kills:[]},
                    {Seq:255,Type:"report",TargetNpcs:[1000909],Kills:[]}]} &&
                q.Steps[3].TargetEobjPlacements.SetEquals([(2005073,5583562)]),
            65958 => q is {Previous:[65957],IssuerNpc:1011020,ReceiverNpc:1010897,
                Rewards:{Gil:1343,ExpFactor:20,Items:[],OptionalItems:[]},
                Steps:[
                    {Seq:0,Type:"accept",TargetNpcs:[1011020],Kills:[]},
                    {Seq:1,Type:"talk",TargetNpcs:[1010982],Kills:[]},
                    {Seq:2,Type:"talk",TargetNpcs:[1010983],Kills:[]},
                    {Seq:3,Type:"station-proof",TargetEobjs:[2005064],Kills:[]},
                    {Seq:4,Type:"talk",TargetNpcs:[1010983],Kills:[]},
                    {Seq:255,Type:"report",TargetNpcs:[1010897],Kills:[]}]} &&
                q.Steps[3].TargetEobjPlacements.SetEquals([(2005064,5584487)]),
            65959 => q is {Previous:[65956],IssuerNpc:1010897,ReceiverNpc:1010984,
                Rewards:{Gil:1351,ExpFactor:20,Items:[],OptionalItems:[]},
                Steps:[
                    {Seq:0,Type:"accept",TargetNpcs:[1010897],Kills:[]},
                    {Seq:1,Type:"talk",TargetNpcs:[1011615],Kills:[]},
                    {Seq:2,Type:"talk",TargetNpcs:[1010984],Kills:[]},
                    {Seq:3,Type:"talk",TargetNpcs:[1010985],Kills:[]},
                    {Seq:4,Type:"station-proof",TargetEobjs:[2005065],Kills:[]},
                    {Seq:5,Type:"talk",TargetNpcs:[1010985],Kills:[]},
                    {Seq:6,Type:"talk",TargetNpcs:[1010986],Kills:[]},
                    {Seq:7,Type:"station-proof",TargetEobjs:[2005066],Kills:[]},
                    {Seq:8,Type:"talk",TargetNpcs:[1010986],Kills:[]},
                    {Seq:9,Type:"talk",TargetNpcs:[1010987],Kills:[]},
                    {Seq:10,Type:"station-proof",TargetEobjs:[2005067],Kills:[]},
                    {Seq:11,Type:"talk",TargetNpcs:[1010987],Kills:[]},
                    {Seq:255,Type:"report",TargetNpcs:[1010984],Kills:[]}]} &&
                q.Steps[4].TargetEobjPlacements.SetEquals([(2005065,5607524)]) &&
                q.Steps[7].TargetEobjPlacements.SetEquals([(2005066,5607529)]) &&
                q.Steps[10].TargetEobjPlacements.SetEquals([(2005067,5607536)]),
            65960 => q is {Previous:[65959],IssuerNpc:1010984,ReceiverNpc:1010897,
                Rewards:{Gil:930,ExpFactor:20,Items:[],OptionalItems:[{ItemId:7060,Count:2},{ItemId:7059,Count:2},{ItemId:5825,Count:1}]},
                Steps:[
                    {Seq:0,Type:"accept",TargetNpcs:[1010984],Kills:[]},
                    {Seq:1,Type:"talk",TargetNpcs:[1010988],Kills:[]},
                    {Seq:2,Type:"interact-eobj",TargetEobjs:[2005068],Kills:[]},
                    {Seq:255,Type:"report",TargetNpcs:[1010897],Kills:[]}]} &&
                q.Steps[2].TargetEobjPlacements.SetEquals([(2005068,5607547)]),
            _=>false
        });
}

public sealed partial class RunService
{
    // Each watch has its own trigger and placements. Two talks separate the three 65959 watches.
    private static readonly FieldTrail[] ForkRoutes =
    [
        new(65958,3,
        [
            new(65958,3,5584488,3340,"莫高海蛇",3660,50,137,630.595,8.9875,551.736,-1.1564,null,"TC Level, candidate name")
        ],"interact",QuestRules.ForkReady,(seq,n)=>new(new Stage(1,1,65958,seq,137),n,true,ActionKind.Search,0,2005064,5584487),FirstStage:3),
        new(65959,10,
        [
            new(65959,4,5607525,23,"飛虻陷阱草",23,50,153,-226.148,13.7227,67.5437,2.97837,null,"TC Level, candidate name"),
            new(65959,4,5607526,23,"飛虻陷阱草",23,50,153,-234.184,12.4699,56.1825,1.39895,null,"TC Level, candidate name"),
            new(65959,4,5607527,23,"飛虻陷阱草",23,50,153,-217.01,11.8437,65.1093,-2.3223,null,"TC Level, candidate name"),
            new(65959,7,5607530,3342,"蛻皮蝙蝠",130,50,153,93.2263,22.1408,178.035,1.82941,null,"TC Level, candidate name"),
            new(65959,7,5607531,3342,"蛻皮蝙蝠",130,50,153,95.1168,23.2338,166.06,0.955797,null,"TC Level, candidate name"),
            new(65959,7,5607534,24,"樹妖",24,50,153,90.2666,22.2636,171.56,1.45134,null,"TC Level, candidate name"),
            new(65959,10,5607537,236,"亡魂",305,50,153,-335.773,0.6092,446.503,-0.344489,null,"TC Level, candidate name"),
            new(65959,10,5607538,236,"亡魂",305,50,153,-329.457,-0.4,458.836,-1.87773,null,"TC Level, candidate name"),
            new(65959,10,5607540,236,"亡魂",305,50,153,-338.136,-0.1262,444.516,0.0491324,null,"TC Level, candidate name"),
            new(65959,10,5607541,236,"亡魂",305,50,153,-332.691,-0.4,462.522,-2.61834,null,"TC Level, candidate name"),
            new(65959,10,5607542,236,"亡魂",305,50,153,-328.781,-0.4,452.274,-1.43984,null,"TC Level, candidate name")
        ],"interact",QuestRules.ForkReady,(seq,n)=>new(new Stage(1,1,65959,seq,153),n,true,ActionKind.Search,0,
            seq switch {4=>2005065,7=>2005066,10=>2005067,_=>0},
            seq switch {4=>5607524,7=>5607529,10=>5607536,_=>0}),FirstStage:4,StageStride:3)
    ];

    internal static bool ForkProgress(int id,QuestProgress p)
    {
        if (id==65957) return p.ForkObjectRow==(p.Seq>3?5583562:0);
        if (id==65960) return p.ForkObjectRow==(p.Seq>2?5607547:0);
        if (p.Station is not {History:{} history}) return false;
        var route=ForkRoutes.Single(r=>r.Quest==id);
        int next=id==65958 ? (p.Seq<=3?3:4) : p.Seq switch {<=4=>4,<=7=>7,<=10=>10,_=>13};
        return TrailProgress(route,history,next,out var started,out _) && !started;
    }

    internal static void ForkCounters(int id,QuestProgress p,SortedDictionary<string,int> counters)
    {
        if (p.Station is not {History:{} log}) return;
        var route=ForkRoutes.Single(r=>r.Quest==id);
        if (p.Seq>route.LastStage || !TrailProgress(route,log,p.Seq,out var started,out var kills)) return;
        counters["forkStarted"]=started?1:0;
        counters["forkKills"]=kills.Count;
    }

    public QuestOutcome ForkScene(Operation op,int id,int obj,int instance,int action,int previous,int scene)
    {
        if (id is 65958 or 65959)
        {
            if ((action,previous,scene)!=(56,-1,-1) ||
                (id,obj,instance) is not ((65958,2005064,5584487) or (65959,2005065,5607524) or
                    (65959,2005066,5607529) or (65959,2005067,5607536)))
                return Refuse("interact",id,"invalid-fork-watch");
            return FieldTrailEvent(ForkRoutes.Single(r=>r.Quest==id),op,"interact",instance,0,0);
        }
        return store.Mutate(op,new {kind="fork-scene",op.CharacterId,id,obj,instance,action,previous,scene},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var log=LogOf(career);
            if (QRules().Catalog.Find(id) is not {} q || !QuestRules.ForkReady(q) ||
                log.Completed.Contains(id) || log.Active.GetValueOrDefault(id) is not {ForkObjectRow:0} p ||
                (id,p.Seq,obj,instance,action,previous,scene) is not
                    ((65957,3,2005073,5583562,41,5,6) or (65960,2,2005068,5607547,56,3,4)))
                return Refuse("interact",id,"invalid-fork-scene");
            p.ForkObjectRow=instance;
            QuestRules.Advance(q,p);
            return new QuestOutcome("interact",id,true,null,QuestRules.View(id,p),false,false,null,[],p.Slot);
        });
    }

    public QuestOutcome ForkKill(Operation op,int id,int row,int name,long life) =>
        id is 65958 or 65959
            ? FieldTrailEvent(ForkRoutes.Single(r=>r.Quest==id),op,"event-enemy-kill",row,name,life)
            : Refuse("event-enemy-kill",id,"invalid-fork-quest");
}
