using System.Text.Json;

namespace Reimagined.Runs;

// Isolated rules replay. The older proposal puts the final enemy first and includes
// companions. Use the separate encounter plan, never an inferred live spawn point.
public sealed class Marshal101
{
    private static readonly string[] Groups=["group-C","group-E","group-I","group-M","group-R"];
    private static readonly int[] Sizes=[4,24,1,3,1];
    private readonly QuestBattleRun battle;
    private readonly QuestProgress progress;
    private readonly HashSet<string> credited=new(StringComparer.Ordinal);
    private double last;

    private Marshal101(QuestBattleDef def,QuestProgress p,double now)
    {
        battle=new(def,now);
        progress=p;
        last=now;
    }

    public static QuestBattleDef Load(string root)
    {
        var dir=Path.Combine(root,"data/original-client");
        using var raw=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"quest-battles/101.json")));
        using var source=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(dir,"encounters/e28-arr-qb/qb-101.json")));
        var sheet=raw.RootElement;
        var map=source.RootElement;
        var plan=map.GetProperty("x_encounter");
        static int I(JsonElement v,string k)=>v.GetProperty(k).GetInt32();
        static string S(JsonElement v,string k)=>v.GetProperty(k).GetString() ?? "";
        static void Check(bool ok,string label)
        {
            if(!ok) throw new InvalidDataException("QB101: "+label);
        }
        Check(I(sheet,"questBattleId")==101 && I(sheet.GetProperty("quest"),"id")==65624 &&
            I(sheet.GetProperty("sheet"),"levelSync")==50 && I(sheet.GetProperty("sheet"),"timeLimit")==30 &&
            I(sheet.GetProperty("entry"),"promptScene")==6 && I(plan,"questBattleId")==101 &&
            I(map.GetProperty("territory"),"territoryType")==410 && I(plan.GetProperty("quest"),"id")==65624,"identity");
        var layout=sheet.GetProperty("enemies").GetProperty("layout").EnumerateArray().ToDictionary(r=>I(r,"levelRow"));
        var separate=map.GetProperty("separate");
        Check(layout.Count==44 && separate.GetProperty("helpers").GetArrayLength()==11 &&
            separate.GetProperty("unboundEnemies").GetArrayLength()==0,"population");
        foreach(var helper in separate.GetProperty("helpers").EnumerateArray())
        {
            Check(layout.Remove(I(helper,"levelRow"),out var row) && S(row,"param")==S(helper,"param") &&
                S(row,"param").StartsWith("INIT_POP_COMPANION_",StringComparison.Ordinal) &&
                I(row,"bnpcBaseId")==I(helper,"bnpcBaseId"),"helper");
        }
        var enemies=new Dictionary<string,QuestBattleEnemy>(StringComparer.Ordinal);
        foreach(var group in map.GetProperty("ambient").EnumerateArray())
        {
            int basis=I(group.GetProperty("bnpcBase"),"value");
            var info=group.GetProperty("bnpcName");
            int name=I(info.GetProperty("id"),"value");
            string text=S(info.GetProperty("tcName"),"value");
            foreach(var point in group.GetProperty("points").EnumerateArray())
            {
                int id=I(point,"instanceId");
                Check(layout.Remove(id,out var row),"duplicate or unknown placement");
                int wave=Array.IndexOf(Groups,S(row,"wave"));
                string key=S(row,"param");
                Check(wave>=0 && S(point,"wave")==Groups[wave] && key==S(point,"param") &&
                    I(row,"bnpcBaseId")==basis && I(row,"territoryTypeId")==410 && I(row,"levelType")==9,"binding");
                var pos=row.GetProperty("position");
                var xyz=point.GetProperty("position");
                for(int i=0;i<3;i++) Check(Math.Abs(pos[i].GetDouble()-xyz[i].GetDouble())<.01,"position");
                enemies.Add("m410."+id,new(key,wave+1,false,basis,name,text,pos[0].GetSingle(),
                    pos[1].GetSingle(),pos[2].GetSingle(),row.GetProperty("yaw").GetSingle()));
            }
        }
        var waves=new List<IReadOnlyList<QuestBattleEnemy>>();
        foreach(var part in plan.GetProperty("wavePlan").EnumerateArray())
        {
            int n=waves.Count;
            Check(n<Groups.Length && I(part,"order")==n+1 && S(part,"waveKey")==Groups[n],"order");
            var members=new List<QuestBattleEnemy>();
            foreach(var token in part.GetProperty("members").EnumerateArray())
            {
                if(!enemies.Remove(token.GetString()!,out var enemy) || enemy.Wave!=n+1)
                    throw new InvalidDataException("QB101: invalid wave member");
                members.Add(enemy);
            }
            waves.Add(members.AsReadOnly());
        }
        var def=new QuestBattleDef(101,65624,410,1800,50,waves.AsReadOnly(),[],null);
        Check(layout.Count==0 && enemies.Count==0 && Valid(def),"incomplete waves");
        return def;
    }

    private static bool Valid(QuestBattleDef def) =>
        def is {Id:101,QuestId:65624,TerritoryTypeId:410,LevelSync:50,TimeLimitSeconds:1800,Complete:true,Start:null} &&
        def.Waves.Select(w=>w.Count).SequenceEqual(Sizes) &&
        def.Waves.Select((w,i)=>w.All(e=>e.Wave==i+1 && e.Param.StartsWith("INIT_POP_ENEMY_",StringComparison.Ordinal) &&
            e.BNpcNameId>0 && e.BNpcBaseId>0 && !string.IsNullOrEmpty(e.Name))).All(x=>x) &&
        def.Waves.SelectMany(w=>w).Select(e=>e.Param).Distinct().Count()==33 &&
        def.Waves[^1] is [{Param:"INIT_POP_ENEMY_ROAILLE",BNpcNameId:3112,BNpcBaseId:3506}];

    internal static bool Ready(QuestDef q) =>
        QuestRules.MarshalEnabled && q is {Id:65624,IsTrial:true,Previous:[65623],IssuerNpc:1008969,ReceiverNpc:1010063,
            QuestBattleIds:[101],Trade:null} &&
        q.Steps is [{Seq:0,Type:"accept"},{Seq:1,Type:"talk",TargetNpcs:[1010045]},
            {Seq:2,Type:"talk",TargetNpcs:[1010533]},{Seq:3,Type:"talk",TargetNpcs:[1010046]},
            {Seq:255,Type:"report",TargetNpcs:[1010063]}] &&
        q.Rewards is {Gil:2000,Items:[{ItemId:31701,Count:1}],OptionalItems:[]};

    internal static Marshal101? Begin(ClientQuestLog log,QuestDef q,QuestBattleDef def,double now,
        int zone,int npc,int placement,int scene,bool accepted)
    {
        if(!accepted || (zone,npc,placement,scene)!=(147,1010046,5041818,6) || !double.IsFinite(now) ||
            !Ready(q) || !Valid(def) || log.Completed.Contains(q.Id) || !log.Active.TryGetValue(q.Id,out var p) ||
            p.Seq!=3 || !p.MarshalPrompt || p.Marshal101Won || p.CurrentMarshal!=null) return null;
        return p.CurrentMarshal=new Marshal101(def,p,now);
    }

    internal QuestBattleStep Start()=>battle.Start();

    internal QuestBattleStep? Observe(ClientQuestLog log,QuestDef q,int zone,double now,bool playerDown=false,string? defeated=null)
    {
        if(zone!=410 || !double.IsFinite(now) || now<last || !Ready(q) ||
            !log.Active.TryGetValue(q.Id,out var p) || p!=progress || p.CurrentMarshal!=this || p.Seq!=3) return null;
        last=now;
        var step=battle.Tick(now);
        if(step.Phase=="running")
        {
            if(playerDown) step=battle.PlayerDown();
            else if(defeated!=null)
            {
                if(!credited.Add(defeated)) return null;
                step=battle.Defeated(defeated);
                if(step.Reason!=null) return null;
            }
        }
        if(step.Phase!="running") p.CurrentMarshal=null;
        if(step.Phase=="won")
        {
            QuestRules.Advance(q,p);
            p.Marshal101Won=true;
        }
        return step;
    }
}
