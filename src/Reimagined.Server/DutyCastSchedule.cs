using System.Text.Json;
using System.Text.Json.Serialization;
using Reimagined.Combat;

namespace Reimagined.Server;

// The schedule is data, never a script or a user-supplied file path. Geometry
// and actor identity must also pass the independent local evidence adapter.
internal static class DutyCastSchedule
{
    internal const string FileName = "duty-cast-rules.json";
    internal sealed record Pack(string Schema, string Status, string Notes, Duty[] Duties);
    internal sealed record Duty(int Territory, string Bg, int Cfc, string Adapter, int GroupSize,
        string Kind, int Level, int Sync, Actor[] Actors);
    internal sealed record Actor(long Instance, int Base, int Name, int Level, string Role,
        double[] Position, int Auto, Move[] Casts, string DamageKind = "physical", Shelter? Cover = null,
        int? CasterBase = null, long? ArenaAnchor = null);
    internal sealed record Shelter(int Name, int Base, int Level, double Radius, long[] Instances);
    internal sealed record Move(int Action, int Type, double Seconds, double Range, double Radius,
        double Angle = 0, double Width = 0, double Inner = 0, bool Target = false, string? Key = null,
        bool Once = false, string? After = null, double Below = 0, double Damage = 8,
        double? First = null, double? Cooldown = null, bool Cover = false,
        bool Avoidable = true, bool? Interruptible = null,
        bool Instant = false, double Push = 0)
    {
        [JsonIgnore]
        internal string Shape => Type switch { 3 or 13 => "cone", 4 => "line", 10 => "donut", _ => "circle" };
    }

    private static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        MaxDepth = 16
    };

    internal static void Require(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException(reason);
    }

    private static void UniqueKeys(JsonElement token)
    {
        if (token.ValueKind == JsonValueKind.Object)
        {
            var keys = new HashSet<string>(StringComparer.Ordinal);
            foreach (var property in token.EnumerateObject())
            {
                Require(keys.Add(property.Name), "duplicate key " + property.Name);
                UniqueKeys(property.Value);
            }
        }
        else if (token.ValueKind == JsonValueKind.Array)
            foreach (var child in token.EnumerateArray()) UniqueKeys(child);
    }

    internal static Duty? Read(JsonElement doc, int territory, string bg)
    {
        UniqueKeys(doc);
        var rules = doc.Deserialize<Pack>(Options) ?? throw new InvalidDataException("no cast rules");
        Require(rules.Schema=="duty-cast-rules-v1" && rules.Status=="offline-trial" &&
            !string.IsNullOrWhiteSpace(rules.Notes) && rules.Duties is {Length: >0 and <=256} &&
            rules.Duties.All(d=>d is not null) &&
            rules.Duties.DistinctBy(d=>d.Territory).Count()==rules.Duties.Length &&
            rules.Duties.DistinctBy(d=>d.Cfc).Count()==rules.Duties.Length, "invalid or duplicate duty");
        var area=rules.Duties.SingleOrDefault(d=>d.Territory==territory);
        if (area is null) return null;
        Require(area.Territory>0 && area.Bg==bg && !string.IsNullOrWhiteSpace(bg) && area.Cfc>0 &&
            area.Adapter is "d1" or "d2" or "d3" or "d4" && area.Kind is "dungeon" or "trial" &&
            area.GroupSize==4 && area.Level>0 && area.Sync>=area.Level && (area.Adapter=="d4" ? area.Sync==50 : area.Sync<50) &&
            area.Actors is {Length: >0 and <=32} && area.Actors.All(x=>x is not null) &&
            area.Actors.DistinctBy(x=>x.Instance).Count()==area.Actors.Length &&
            area.Actors.DistinctBy(x=>x.Name).Count()==area.Actors.Length, "unreviewed group or arena");
        foreach (var actor in area.Actors)
        {
            Require(actor.Instance>0 && actor.Base>0 && actor.Name>0 && actor.Level==area.Level &&
                actor.Auto>0 && actor.Role is "mid" or "final" or "boss" &&
                (actor.CasterBase==null || (area.Adapter is "d1" or "d4") && actor.CasterBase>0 && actor.CasterBase!=actor.Base) &&
                (actor.ArenaAnchor==null || actor.ArenaAnchor>0 && actor.CasterBase!=null) &&
                actor.DamageKind is "physical" or "magical" &&
                actor.Position is {Length:3} && actor.Position.All(double.IsFinite) &&
                actor.Casts is {Length: >0 and <=64} && actor.Casts.All(c=>c is not null) &&
                actor.Casts.Any(c=>c.Cover)==(actor.Cover!=null), "invalid actor or empty kit");
            if (actor.Cover is { } cover)
                Require(cover.Name>0 && cover.Base>0 && cover.Level>0 && cover.Radius is >= .01 and <= 20 &&
                    cover.Instances is {Length: >0 and <=64} &&
                    cover.Instances.Distinct().Count()==cover.Instances.Length &&
                    cover.Instances.All(i=>i>0 && !area.Actors.Any(a=>a.Instance==i)), "invalid shelter");
        }
        return area;
    }

    internal static EnemyAttackDefinition[] Compile(Actor actor, CombatCover[]? cover,
        Func<Move,(double Radius, double Recast)> verifyShape)
    {
        var kit = new List<EnemyAttackDefinition>
        {
            new($"duty-{actor.Instance}-auto", "single", .01, 3, Damage:0, RecoverySeconds:MonsterSkillTable.AutoSeconds,
                TargetsPlayerPosition:false, AvoidableGroundWarning:false, ActionId:actor.Auto, IsAuto:true,
                DamagePercent:MonsterSkillTable.AutoPercent)
        };
        var issued = new HashSet<string>(StringComparer.Ordinal) { kit[0].Id };
        var once = new Dictionary<string,double>(StringComparer.Ordinal);
        var lastUse = new Dictionary<int,string>();
        foreach (var step in actor.Casts)
        {
            string key=step.Key ?? $"duty-{actor.Instance}-{step.Action}";
            Require(!string.IsNullOrWhiteSpace(key) && key.Length<=80 && issued.Add(key) &&
                step.Action>0 && step.Action!=actor.Auto && step.Type is 2 or 3 or 4 or 5 or 6 or 10 or 13 &&
                (!lastUse.TryGetValue(step.Action,out var earlier) || step.After==earlier) &&
                (step.Type==10 ? step.Inner>0 && step.Inner<step.Radius : step.Inner==0) &&
                (step.Instant ? step.Seconds==0 && !step.Avoidable && step.Interruptible==false &&
                    !step.Target && step.Type is 2 or 3 or 5 : step.Seconds is >= .01 and <= 300) &&
                step.Push is >= 0 and <= 20 && step.Range is > 0 and <= 200 &&
                step.Radius is > 0 and <= 250 && (step.Type==2 ? step.Target || !step.Avoidable : !step.Target) &&
                (step.Type is 3 or 13 ? step.Angle is > 0 and <= 360 : step.Angle==0) &&
                (step.Type==4 ? step.Width>0 && step.Width/2<step.Radius : step.Width==0) &&
                step.Below is >= 0 and < 1 && step.Damage is > 0 and <= 100 &&
                (!step.Cover || step.Avoidable && step.Type==5 && cover is { Length: >0 }) &&
                (step.After==null || once.TryGetValue(step.After,out double prior) &&
                    (prior==0 || step.Below>0 && step.Below<=prior)), $"invalid cast sequence {key}");
            var (radius,recast)=verifyShape(step);
            double first=step.First ?? 4+3*(kit.Count-1);
            double cooldown=step.Cooldown ?? (recast==0 ? 15 : Math.Max(6,recast));
            Require(radius is > 0 and <= 250 && recast is >= 0 and <= 3600 && first is >= 0 and <= 3600 &&
                cooldown is >= .1 and <= 3600 && (step.Cooldown==null || recast==0),
                $"invalid timing or radius {key}");
            lastUse[step.Action]=key;
            if (step.Once) once.Add(key,step.Below);
            // Verify the real zero first. Only the engine uses the minimum
            // step for instant hits, exactly as it does for native mob autos.
            kit.Add(new EnemyAttackDefinition(key,step.Shape,step.Instant ? .01 : step.Seconds,radius,
                InnerRadius:step.Type==10 ? step.Inner : step.Width/2, AngleDegrees:step.Angle==0 ? 70 : step.Angle,
                Damage:0, RecoverySeconds:MonsterSkillTable.SkillRecovery, TargetsPlayerPosition:step.Target,
                DamageKind:actor.DamageKind, AvoidableGroundWarning:step.Avoidable,
                KnockbackMeters:step.Push,
                Interruptible:step.Interruptible, ActionId:step.Action, CooldownSeconds:cooldown,
                FirstUseSeconds:first, HealthBelow:step.Below, DamagePercent:step.Damage)
                { Once=step.Once, AfterResolved=step.After, Cover=step.Cover ? cover : null });
        }
        return kit.ToArray();
    }
}
