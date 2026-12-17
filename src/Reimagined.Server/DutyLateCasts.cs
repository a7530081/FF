using System.Text.Json;
using static Reimagined.Server.DutyCastSchedule;

namespace Reimagined.Server;

// D4 keeps the legacy spawn and its observed caster separate. Only these two
// single-body encounters have an independently checked, ordinary self cone.
internal static class DutyLateCasts
{
    private static int I(JsonElement row,string key) => row.GetProperty(key).GetInt32();
    private static double D(JsonElement row,string key) => row.GetProperty(key).GetDouble();
    private static string? S(JsonElement row,string key) => row.GetProperty(key).GetString();
    private static IEnumerable<int> Numbers(JsonElement row,string key) =>
        row.GetProperty(key).EnumerateArray().Select(v=>v.GetInt32());

    internal static void CheckSource(JsonElement data,Duty area)
    {
        var duty=data.GetProperty("duty");
        Require(area is { Adapter:"d4", GroupSize:4, Kind:"dungeon", Level:50, Sync:50, Actors.Length:1 } &&
            (area.Cfc,area.Territory,area.Bg) is (15,1043,"w1d4") or (16,1044,"w1d5") &&
            I(data,"schemaVersion")==1 && S(data,"lane")=="enc-arr-d4" &&
            S(data,"tool")=="e28-arr-d4/2026-12-12.1" &&
            !data.GetProperty("registered").GetBoolean() && !data.GetProperty("enabled").GetBoolean() &&
            I(duty,"cfc")==area.Cfc && I(duty,"territoryType")==area.Territory &&
            S(duty,"dutyClass")==area.Kind && I(duty,"totalPlayers")==area.GroupSize &&
            I(duty,"levelRequired")==area.Level && I(duty,"levelSync")==area.Sync,
            "unreviewed D4 encounter");
    }

    private static void Placement(JsonElement placement,Actor actor)
    {
        var point=placement.GetProperty("points").EnumerateArray().Single();
        Require(Numbers(placement,"level").SequenceEqual([50,50]) &&
            point.GetProperty("instanceId").GetInt64()==actor.Instance &&
            point.GetProperty("position").EnumerateArray().Select(v=>v.GetDouble()).SequenceEqual(actor.Position),
            $"D4 position changed {actor.Instance}");
    }

    // These duty catalogs have no bosses[] rows. Check the corresponding
    // monsterGroups[] entry instead, excluding the shared helper base.
    internal static void CheckCatalog(JsonElement catalog,Actor actor,FieldSpawn host)
    {
        var group=catalog.GetProperty("monsterGroups").EnumerateArray().Single(g=>
            I(g.GetProperty("placement"),"bnpcNameId")==actor.Name);
        var placement=group.GetProperty("placement");
        var model=group.GetProperty("model");
        Placement(placement,actor);
        Require(S(group,"groupKey")==host.GroupId && S(placement,"tcName")==host.Name &&
            I(placement,"count")==1 && I(model,"bnpcBase")==actor.Base &&
            Numbers(model,"observedBasesForThisName").Where(n=>n!=9020).Single()==actor.CasterBase &&
            S(placement.GetProperty("points")[0],"layer")==
                (actor.Name==2116 ? "LVD_bnpc_mboss_03" : "LVD_bnpc_mboss_01"),
            "D4 catalog mismatch");
    }

    internal static JsonElement CheckActor(JsonElement data,Duty area,Actor actor,FieldSpawn host)
    {
        Require((area.Cfc,actor.Instance,actor.Base,actor.Name,actor.CasterBase,actor.Auto) is
                (15,4248840,1883,2116,14541,870) or (16,4305469,1437,2135,14451,872) &&
            actor is { Role:"mid",Level:50,Cover:null,ArenaAnchor:null,Casts.Length:1 } &&
            host.InstanceId==actor.Instance && host.BNpcBaseId==actor.Base &&
            host.BNpcNameId==actor.Name && host.Level==actor.Level,
            "unreviewed D4 actor");
        var boss=data.GetProperty("bosses").EnumerateArray().Single(b=>I(b,"bnpcNameId")==actor.Name);
        var credit=boss.GetProperty("creditBases").EnumerateArray().Single();
        var placement=boss.GetProperty("placements").EnumerateArray().Single();
        Placement(placement,actor);
        Require(I(boss,"order")==2 && S(boss,"role")==actor.Role && S(boss,"tcName")==host.Name &&
            boss.GetProperty("phaseBodies").ValueKind==JsonValueKind.Null &&
            I(credit,"bnpcBase")==actor.CasterBase && I(credit,"rank")==6 &&
            I(placement,"legacyBnpcBase")==actor.Base && S(placement,"groupKey")==host.GroupId &&
            Numbers(placement,"observedBases").Where(n=>n!=9020).Single()==actor.CasterBase,
            $"D4 caster mismatch {actor.Instance}");
        var auto=Ability(boss,actor,actor.Auto);
        var tc=auto.GetProperty("tc");
        Require(S(auto,"use")=="auto-attack" && S(auto,"targetKind")=="player" &&
            auto.GetProperty("shape").ValueKind==JsonValueKind.Null &&
            I(tc,"actionCategory")==1 && I(tc,"castType")==1 && D(tc,"castSec")==0 &&
            D(tc,"effectRange")==0, "D4 auto changed");
        return boss;
    }

    private static JsonElement Ability(JsonElement boss,Actor actor,int id)
    {
        var a=boss.GetProperty("abilities").EnumerateArray().Single(v=>I(v,"actionId")==id);
        var tc=a.GetProperty("tc");
        Require(S(a,"caster")=="Boss" && a.GetProperty("casterIsBoss").GetBoolean() &&
            !a.GetProperty("casterIsHelper").GetBoolean() && Numbers(a,"casterOids").Single()==actor.CasterBase &&
            a.GetProperty("flags").GetArrayLength()==0 && I(tc,"actionId")==id &&
            tc.GetProperty("tcRow").GetBoolean() && S(tc,"evidence")=="MEASURED" &&
            a.GetProperty("castMatchesTc").GetBoolean() && D(a,"castSecBossMod")==D(tc,"castSec") &&
            D(tc,"recastSec")==0 && I(tc,"xAxisModifier")==0, $"D4 ability changed {id}");
        return a;
    }

    internal static (double Radius,double Recast) Shape(Duty area,Actor actor,JsonElement boss,Move step)
    {
        Require((area.Cfc,actor.Name,step.Action,step.Seconds,step.Radius,step.Angle) is
            (15,2116,29146,3,11,120) or (16,2135,28478,7,45,90) &&
            step is { Type:13,Target:false,Cover:false,Avoidable:true,Width:0,Inner:0 } &&
            step.Range==step.Radius, "unreviewed D4 cast");
        var a=Ability(boss,actor,step.Action);
        var tc=a.GetProperty("tc");
        var shape=a.GetProperty("shape");
        Require(S(a,"use")=="cast" && S(a,"targetKind")=="self" &&
            I(tc,"actionCategory")==3 && I(tc,"castType")==step.Type && D(tc,"castSec")==step.Seconds &&
            D(tc,"effectRange")==step.Range && S(shape,"kind")=="cone" &&
            D(shape,"radius")==step.Radius && D(shape,"angleDeg")==step.Angle,
            $"D4 cone changed {step.Action}");
        return (step.Radius,D(tc,"recastSec"));
    }
}
