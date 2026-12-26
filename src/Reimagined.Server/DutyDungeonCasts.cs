using System.Text.Json;
using static Reimagined.Server.DutyCastSchedule;

namespace Reimagined.Server;

// Three existing on-disk formats describe the same kinds of actions. Always
// verify owner, body and geometry before the shared timing rules take effect.
internal static class DutyDungeonCasts
{
    private static int I(JsonElement row, string key) => row.GetProperty(key).GetInt32();
    private static double D(JsonElement row, string key) => row.GetProperty(key).GetDouble();
    private static string? S(JsonElement row, string key) => row.GetProperty(key).GetString();

    internal static void CheckSource(JsonElement data, Duty area)
    {
        var duty=area.Adapter=="d2" ? data : data.GetProperty("duty");
        bool source=area.Adapter switch
        {
            "d1" => S(data,"schema")=="e28/encounter/1" && S(data.GetProperty("territory"),"bg")==area.Bg,
            "d2" => I(data,"schemaVersion")==1 && S(data,"bg")==area.Bg,
            "d3" => S(data,"schema")=="e28-arr-d3-encounter/1" && S(duty,"dutyClass")==area.Kind &&
                I(duty,"levelRequired")==area.Level,
            _ => false
        };
        Require(source && I(duty,"cfc")==area.Cfc && I(duty,"territoryType")==area.Territory &&
            (area.Adapter=="d2" || I(duty,"totalPlayers")==area.GroupSize && I(duty,"levelSync")==area.Sync),
            "source duty changed");
    }

    internal static JsonElement CheckActor(JsonElement data, Duty area, Actor actor, FieldSpawn host)
    {
        bool inline=area.Adapter=="d2", nested=area.Adapter=="d3";
        var boss=data.GetProperty("bosses").EnumerateArray().Single(b=>
            I(b,inline ? "bnpcName" : "bnpcNameId")==actor.Name && S(b,"role")==actor.Role);
        var place=boss.GetProperty("placement");
        Require(host.Name==S(boss,"tcName") &&
            (nested ? I(boss.GetProperty("bossBase"),"value")==actor.Base &&
                I(boss.GetProperty("level"),"value")==actor.Level :
                boss.GetProperty("creditBases").EnumerateArray().Single().GetInt32()==(actor.CasterBase ?? actor.Base)),
            $"boss base or local name changed {actor.Instance}");
        if (inline)
            Require(S(place,"group")==host.GroupId && I(place,"count")==1 &&
                place.GetProperty("instanceIds").EnumerateArray().Single().GetInt64()==actor.Instance,
                $"group changed {actor.Instance}");
        else
        {
            var entries=(nested ? place.GetProperty("legacy") : place).EnumerateArray();
            var entry=nested ? entries.Single(p=>I(p,"base")==actor.Base && I(p,"level")==actor.Level) : entries.Single();
            Require(entry.GetProperty("instanceId").GetInt64()==actor.Instance, "wrong primary spawn");
            var pos=entry.GetProperty("position");
            Require(I(entry,"level")==actor.Level && I(entry,nested ? "base" : "bnpcBase")==actor.Base &&
                pos.EnumerateArray().Select(v=>v.GetDouble()).SequenceEqual(actor.Position) &&
                (nested || I(entry,"bnpcNameId")==actor.Name &&
                    I(boss.GetProperty("mainBodyInstanceId"),"value")==actor.Instance), $"source changed {actor.Instance}");
        }
        var auto=area.Adapter=="d1" ? boss.GetProperty("autoAttack") :
            boss.GetProperty("abilities").EnumerateArray().Single(a=>I(a,"actionId")==actor.Auto && S(a,"caster")=="Boss");
        Require(I(auto,"actionId")==actor.Auto && S(auto,"caster")=="Boss" &&
            (area.Adapter!="d1" || I(auto,"casterBase")==(actor.CasterBase ?? actor.Base)) &&
            (!inline || auto.GetProperty("isAuto").GetBoolean()) &&
            (!nested || I(boss.GetProperty("adaptedScript").GetProperty("autoAttack"),"action")==actor.Auto) &&
            I(nested ? auto.GetProperty("sheet") : auto,"castType")==1, "normal attack changed");
        return boss;
    }

    internal static (double Radius,double Recast) Shape(Duty area, Actor actor, JsonElement boss, Move step)
    {
        bool inline=area.Adapter=="d2";
        var a=boss.GetProperty("abilities").EnumerateArray().Single(v=>
            I(v,"actionId")==step.Action && S(v,"caster")=="Boss");
        var sheet=area.Adapter=="d3" ? a.GetProperty("sheet") : a;
        double radius=step.Radius;
        Require(I(sheet,"castType")==step.Type && D(sheet,"effectRange")==step.Range &&
            D(sheet,inline ? "castSeconds" : "castSec")==step.Seconds, $"action changed {step.Action}");
        if (inline)
        {
            bool add=a.TryGetProperty("hitboxAdd",out var hb) && hb.GetBoolean();
            Require(!a.GetProperty("isAuto").GetBoolean() && S(a,"shape")==step.Shape &&
                S(a,"origin")==(step.Target ? "target" : "self") && D(a,"radius")==radius &&
                add==(step.Type==5) && (step.Type!=4 || D(a,"width")==step.Width && D(a,"xAxisModifier")==step.Width) &&
                (step.Type is not (3 or 13) || D(a,"angle")==step.Angle),
                $"geometry changed {step.Action}");
            if (add) radius+=MonsterSkillTable.DefaultHitbox;
        }
        else if (area.Adapter=="d1")
        {
            // This self-centred burst has a TC radius and no separate shape
            // record. Leave visual casts and helper-owned effects unbound.
            if (area is { Cfc:56, Territory:1045 } && actor is { Name:1185, Base:207, Instance:4126276 } &&
                step is { Action:454, Type:5, Instant:true, Radius:16, Range:16 } &&
                a.GetProperty("shape").ValueKind==JsonValueKind.Null)
            {
                Require(I(a,"casterBase")==actor.Base && S(a,"target")=="self" &&
                    S(a,"castTypeLabel")=="circle around self (EffectRange)", "invalid burst");
                return (radius,D(a,"recastSec"));
            }
            var shape=a.GetProperty("shape").EnumerateArray().Single();
            var param=shape.GetProperty("parameters");
            bool geometry=step.Type switch
            {
                2 => step.Target && D(param,"radius")==radius && step.Range==radius,
                5 => D(param,"radius")==radius,
                3 or 13 => D(param,"radius")==radius && D(param,"half_angle_degrees")*2==step.Angle &&
                    D(param,"full_angle_degrees")==step.Angle,
                10 => D(param,"inner_radius")==step.Inner && D(param,"outer_radius")==radius,
                _ => false
            };
            Require(I(a,"casterBase")== (actor.CasterBase ?? actor.Base) &&
                S(a,"target")== (step.Target ? "location" : "self") &&
                S(shape,"shape")==step.Shape && geometry, $"shape changed {step.Action}");
        }
        else
        {
            bool Matches(JsonElement shape) => step.Type==4
                ? S(shape,"kind")=="rect" && D(shape,"length")==step.Radius && D(shape,"width")==step.Width &&
                    D(sheet,"xAxisModifier")==step.Width
                : S(shape,"kind")==step.Shape && D(shape,"radius")==step.Radius &&
                    (step.Angle==0 || D(shape,"halfAngleDeg")*2==step.Angle);
            var geometry=a.GetProperty("bossmodShape");
            // Cast type 2 covers both fixed ground targets and a self-centred
            // raid-wide hit. The sheet's target range and the proposal must agree.
            bool origin=step.Type switch
            {
                2 when step.Target => I(sheet,"range")>0 && step.Avoidable && step.Radius==step.Range &&
                    S(geometry,"note")?.Contains("location",StringComparison.OrdinalIgnoreCase)==true,
                2 => I(sheet,"range")==0 && !step.Avoidable && step.Radius==step.Range &&
                    S(geometry,"note")?.Contains("raidwide",StringComparison.OrdinalIgnoreCase)==true,
                3 or 4 or 5 or 6 => I(sheet,"range")==0 && !step.Target,
                _ => false
            };
            Require(origin && Matches(geometry.GetProperty("shape")), $"shape changed {step.Action}");
            if (area.Kind=="trial" || step.Type is 2 or 4)
            {
                var e=boss.GetProperty("adaptedScript").GetProperty("entries").EnumerateArray()
                    .Single(x=>I(x,"action")==step.Action);
                Require(S(e,"caster")=="Boss" && D(e,"castSec")==step.Seconds && Matches(e.GetProperty("shape")),
                    $"adapted shape changed {step.Action}");
            }
        }
        return (radius,D(sheet,inline ? "recastSeconds" : "recastSec"));
    }
}
