using System.Numerics;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Part of the active quest only. Discarded by abandon and by the normal reward transaction.</summary>
public sealed record ExpansionFieldProof(int Sites, int Defeated, string[] Deaths);

/// <summary>
/// Two reviewed field objectives. Never credit a name-only kill, a retired actor, a search circle,
/// a dialogue in place of a site, or a client-supplied kill count. Static provenance and estimates
/// are documented in work/codex/integration/{expansion-sites,supply-field}.
/// </summary>
internal static class ExpansionField
{
    internal const int Supply = 67121, Patrol = 67128;
    private static readonly ExpansionFieldProof Empty = new(0,0,[]);
    private static bool On(string name) => Environment.GetEnvironmentVariable(name)=="1";

    internal static bool Configured(int id) => QuestVars.On && On("OF_SCENES_NEW") &&
        On("OF_E27_EXPANSION_NPCS") && (id switch
        {
            Supply => On("OF_HW_SUPPLY_397") && QuestVars.SeedOn && On("OF_QUEST_ITEM_RECEIPTS") &&
                On(TradeMulti.HandOverSwitch),
            Patrol => On("OF_HW_PATROL_401") && QuestVars.CompleteAll && On("OF_QUEST_EOBJ") &&
                On("OF_QUEST_EOBJ_SPAWN") && On("OF_QUEST_EVENT_ENEMIES"),
            _ => false
        });

    internal static bool Ready(QuestDef q) => Configured(q.Id) && q.IsTrial && q.Level==50 && q.Trade==null &&
        q.Steps is [{Seq:0,Type:"accept"},{Seq:1,Type:"talk"},{Seq:2},{Seq:255,Type:"report"}] &&
        q.Vars is {KeepSafe:false,IntroOwned:false} rules && rules.QuestId==q.Id &&
        (q.Id switch
        {
            Supply => q.Previous is [67120] && q.Capabilities is ["event-enemies","hand-over"] &&
                q.IssuerNpc==1011236 && q.ReceiverNpc==1011241 && q.IssuerTerritory==397 && q.ReceiverTerritory==397 &&
                q.Steps[1].TargetNpcs is [1011241] &&
                q.Steps[2] is {Type:"kill",Kills:[{BNpcNameId:3471,Qty:3,Counter:"UI8BH",IsEventEnemy:false}]} &&
                rules.At(2)?.Items is [{EventItemId:2001572,Var:"UI8BH",Seed:0,PerCredit:1}],
            Patrol => q.Previous is [67127] && q.Capabilities is ["eobj-interact","event-enemies"] &&
                q.IssuerNpc==1011952 && q.ReceiverNpc==1012060 && q.IssuerTerritory==401 && q.ReceiverTerritory==401 &&
                q.Steps[1].TargetNpcs is [1012060] &&
                q.Steps[2] is {Type:"interact-eobj",Qty:3,TodoCounter:"UI8AH",Kills.Count:0,
                    TargetEobjs:[2005409,2005410,2005411]} step &&
                step.TargetEobjPlacements.SetEquals([(2005409,5857517),(2005410,5857520),(2005411,5857522)]) &&
                rules.At(2)?.Todo is [{Index:0,Var:"UI8AH",Max:3}],
            _ => false
        });

    internal static QvQuest? Variables(int id) => id switch
    {
        Supply => new(id,false,false,[new(2,"single","ok",[],[],[new(2001572,"UI8BH",0,1)])]),
        Patrol => new(id,false,false,[new(2,"per-target","ok",[
            new("EOBJ1","eobj",2005409,"UI8BL",2,null,0),
            new("EOBJ2","eobj",2005410,"UI8BH",2,null,0),
            new("EOBJ3","eobj",2005411,"UI8AL",1,null,0)
        ],[new(0,"UI8AH",3)],[])]),
        _ => null
    };

    internal static bool IsSite(ExpansionQuestSite site, JsonElement table)
    {
        if (site is not {Seq:2,Op:"interact-eobj",Territory:401,Scenes:[var scene]} ||
            (site.Npc,site.Instance,scene) is not ((2005409,5857517,5) or (2005410,5857520,11) or (2005411,5857522,17)))
            return false;
        var entry = table.GetProperty("eobjs").EnumerateArray().Concat(table.GetProperty("levelOnlyEobjs").EnumerateArray())
            .Single(e=>e.GetProperty("instanceId").GetInt32()==site.Instance);
        var p = entry.GetProperty("position");
        return table.GetProperty("territory").GetInt32()==401 && entry.GetProperty("eobjBaseId").GetInt32()==site.Npc &&
            entry.GetProperty("layer").GetString()=="QST_HeaVna113" && p.GetArrayLength()==3 &&
            Vector3.Distance(site.Position,new(p[0].GetSingle(),p[1].GetSingle(),p[2].GetSingle()))<0.002f;
    }

    // Bit 1 and 2 are the two combat sites. Bit 4 has no enemy. The four enemy bits identify
    // placement rows, including the two independent occurrences of the same BNpcName.
    private sealed record Enemy(int Site, int Bit, StoryQuestSpawn Spawn);
    private static readonly Enemy[] Enemies = [
        Row(1,1,5857532,4381,3895,-258.412,-187.948,646.113,0.239125),
        Row(1,2,5857533,4382,3897,-262.124,-187.580,641.389,0.322886),
        Row(2,4,5857535,4380,3896,-83.6221,-136.98,458.704,0.262426),
        Row(2,8,5857536,4382,3897,-90.1895,-136.98,460.449,0.710024)
    ];
    private static Enemy Row(int site,int bit,long instance,int basis,int name,double x,double y,double z,double yaw) =>
        new(site,bit,new(Patrol,2,instance,name,$"巡邏兵 {name}",basis,50,401,x,y,z,yaw,null,
            "reviewed layout row, name and combat level inferred"));

    // Bind the compiled rows to the signed, locally reproducible site index. This supplements
    // exactly two unresolved object joins and three unverified names in this one XDEF.
    internal static bool CheckPatrol(JsonElement root, JsonElement definition)
    {
        if (definition.GetProperty("complete").GetBoolean() || definition.GetProperty("openCount").GetInt32()!=5 ||
            !definition.GetProperty("open").EnumerateArray().Select(x=>x.GetProperty("kind").GetString()).Order()
               .SequenceEqual(["eobj-not-placed","eobj-not-placed","kill-name-open","kill-name-open","kill-name-open"])) return false;
        var route = root.GetProperty("quests").EnumerateArray().Single(x=>x.GetProperty("quest").GetInt32()==Patrol);
        var groups = route.GetProperty("sites");
        if (route.GetProperty("seq").GetInt32()!=2 || route.GetProperty("territory").GetInt32()!=401 ||
            groups.GetArrayLength()!=3) return false;
        for (int i=0; i<3; ++i)
        {
            var group = groups[i];
            var rows = group.GetProperty("enemies");
            if (group.GetProperty("object").GetInt32()!=2005409+i || group.GetProperty("scene").GetInt32()!=5+i*6 ||
                rows.GetArrayLength()!=(i==2 ? 0 : 2)) return false;
            for (int j=0; j<rows.GetArrayLength(); ++j)
            {
                var row = rows[j];
                var position = row.GetProperty("position");
                var spawn = Enemies[i*2+j].Spawn;
                if (spawn.LayoutInstanceId!=row.GetProperty("instance").GetInt64() ||
                    spawn.BNpcBaseId!=row.GetProperty("base").GetInt32() || spawn.BNpcNameId!=row.GetProperty("name").GetInt32() ||
                    spawn.Level!=row.GetProperty("level").GetInt32() || spawn.Yaw!=row.GetProperty("yaw").GetDouble() ||
                    position.GetArrayLength()!=3 || spawn.X!=position[0].GetDouble() ||
                    spawn.Y!=position[1].GetDouble() || spawn.Z!=position[2].GetDouble()) return false;
            }
        }
        return true;
    }

    private static int Count(int bits) => BitOperations.PopCount((uint)bits);
    private static int Finished(ExpansionFieldProof v) =>
        ((v.Defeated&3)==3 ? 1 : 0) + ((v.Defeated&12)==12 ? 1 : 0) + ((v.Sites&4)!=0 ? 1 : 0);
    private static bool Valid(int id, QuestProgress p, ExpansionFieldProof v)
    {
        if (p.Seq is not (2 or 255) || v.Deaths is not { Length:<=4 } ||
            v.Deaths.Any(x=>!Guid.TryParseExact(x,"N",out _)) ||
            v.Deaths.Distinct(StringComparer.OrdinalIgnoreCase).Count()!=v.Deaths.Length) return false;
        int Counter(string key) => p.Counters.GetValueOrDefault(key);
        if (id==Supply)
            return v.Sites==0 && v.Defeated==0 && v.Deaths.Length<=3 && (p.Seq==255)==(v.Deaths.Length==3) &&
                Counter("UI8BH")==v.Deaths.Length;
        if (id!=Patrol || (v.Sites&~7)!=0 || (v.Defeated&~15)!=0 || Count(v.Defeated)!=v.Deaths.Length ||
            Enemies.Any(e=>(e.Bit&v.Defeated)!=0 && (e.Site&v.Sites)==0) || (p.Seq==255)!=(Finished(v)==3)) return false;
        return p.Seq==255 ? p.Counters.Count==0 :
            Counter("UI8AH")==Finished(v) && Counter("UI8BL")==Count(v.Defeated&3) &&
            Counter("UI8BH")==Count(v.Defeated&12) && Counter("UI8AL")==Count(v.Sites&4);
    }

    internal static bool CanReport(QuestDef q,QuestProgress p,int npc) =>
        Ready(q) && p.Seq==255 && npc==q.ReceiverNpc && p.FieldProof is {} v && Valid(q.Id,p,v);

    internal static void AddPending(QuestCatalog catalog, ClientQuestLog log, List<StoryQuestSpawn> result)
    {
        if (log.Active.GetValueOrDefault(Patrol) is not {Seq:2,FieldProof:{} v} p ||
            catalog.Find(Patrol) is not {} q || !Ready(q) || !Valid(Patrol,p,v)) return;
        foreach (var e in Enemies)
            if ((v.Sites&e.Site)!=0 && (v.Defeated&e.Bit)==0) result.Add(e.Spawn);
    }

    internal static QuestEntry? Trigger(QuestDef q, QuestProgress p, int eobj, int instance)
    {
        int bit = (eobj,instance) switch { (2005409,5857517)=>1, (2005410,5857520)=>2, (2005411,5857522)=>4, _=>0 };
        var v = p.FieldProof ?? Empty;
        if (bit==0 || q.Id!=Patrol || p.Seq!=2 || !Ready(q) || !Valid(Patrol,p,v) || (v.Sites&bit)!=0) return null;
        return ApplyPatrol(q,p,v with {Sites=v.Sites|bit});
    }

    private static QuestEntry ApplyPatrol(QuestDef q,QuestProgress p,ExpansionFieldProof v)
    {
        p.FieldProof = v;
        p.Counters["UI8AL"] = Count(v.Sites&4);
        p.Counters["UI8BL"] = Count(v.Defeated&3);
        p.Counters["UI8BH"] = Count(v.Defeated&12);
        p.Counters["UI8AH"] = Finished(v);
        if (Finished(v)==3) QuestRules.Advance(q,p);
        return QuestRules.View(q.Id,p);
    }

    internal static QuestEntry? Record(QuestDef q, QuestProgress p, int zone, long row, int basis, int name, string receipt)
    {
        var v = p.FieldProof ?? Empty;
        if (p.Seq!=2 || !Ready(q) || !Valid(q.Id,p,v) || !Guid.TryParseExact(receipt,"N",out _) ||
            v.Deaths.Contains(receipt,StringComparer.OrdinalIgnoreCase)) return null;
        if (q.Id==Supply)
        {
            if (zone!=397 || row is <2039700483 or >2039700496 || basis!=4803 || name!=3471) return null;
            // One quest item per confirmed death is an explicit approximation. It never creates an inventory slot.
            p.FieldProof = v with {Deaths=[..v.Deaths,receipt]};
            int count = p.FieldProof.Deaths.Length;
            if (count==3) QuestRules.Advance(q,p);
            p.Counters["UI8BH"] = count;
            return QuestRules.View(q.Id,p);
        }
        if (zone!=401 || q.Id!=Patrol ||
            Enemies.SingleOrDefault(e=>e.Spawn.LayoutInstanceId==row && e.Spawn.BNpcNameId==name &&
                e.Spawn.BNpcBaseId==basis) is not {} match ||
            (v.Sites&match.Site)==0 || (v.Defeated&match.Bit)!=0) return null;
        return ApplyPatrol(q,p,v with {Defeated=v.Defeated|match.Bit,Deaths=[..v.Deaths,receipt]});
    }
}

public sealed partial class RunService
{
    // Called only by the server's field bridge after consuming a placement-bound, one-use death.
    public QuestOutcome ExpansionDefeat(Operation operation,int zone,long row,int basis,int name,string receipt) =>
        store.Mutate(operation,new {kind="expansion-defeat",operation.CharacterId,zone,row,basis,name,receipt},state =>
    {
        int quest = zone==397 ? ExpansionField.Supply : ExpansionField.Patrol;
        var career = Own(state,operation);
        RequireOutsideRunOrField(state,career);
        var log = LogOf(career);
        if (QRules().Catalog.Find(quest) is not {} q || !log.Active.TryGetValue(quest,out var p) ||
            log.Completed.Contains(quest) || !q.Previous.All(log.Completed.Contains) ||
            Level(career,career.SelectedJobId)<q.Level ||
            ExpansionField.Record(q,p,zone,row,basis,name,receipt) is not {} entry)
            return Refuse("field-kill",quest,"unmatched-expansion-death");
        return new QuestOutcome("field-kill",quest,true,null,entry,false,false,null,[],entry.Slot);
    });

    public QuestOutcome ExpansionPatrolSite(Operation operation,int eobj,int instance) =>
        store.Mutate(operation,new {kind="expansion-site",operation.CharacterId,eobj,instance},state =>
    {
        const int quest = ExpansionField.Patrol;
        var career = Own(state,operation);
        RequireOutsideRunOrField(state,career);
        var log = LogOf(career);
        if (QRules().Catalog.Find(quest) is not {} q || !log.Active.TryGetValue(quest,out var p) ||
            log.Completed.Contains(quest) || !q.Previous.All(log.Completed.Contains) ||
            Level(career,career.SelectedJobId)<q.Level ||
            ExpansionField.Trigger(q,p,eobj,instance) is not {} entry)
            return Refuse("interact",quest,"invalid-patrol-site");
        return new QuestOutcome("interact",quest,true,null,entry,false,false,null,[],entry.Slot);
    });

    public QuestOutcome ExpansionSupplyReport(Operation operation,int npc,int choice,QuestRules.EventItemReceipt receipt) =>
        QuestCompleteCore(operation,ExpansionField.Supply,npc,choice,false,parcel:receipt);
}
