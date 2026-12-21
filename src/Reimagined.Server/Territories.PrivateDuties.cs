using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

// Evidence for traversable positions only. The start ring is not a spawn,
// a disabled event range is not a trigger, and the exit is not a clear.
public sealed record PrivateDutyFloor(TerritoryMap Map, Vector3 Gate, Vector3 Shortcut, Vector3 Exit,
    Vector3 Ring, int SharedBackgroundWith);

public sealed partial class TerritoryCatalog
{
    private sealed record Interior(int Cfc, int Territory, int PublicZone, string Bg, int Layer, int Gate, int Shortcut,
        int Exit, int Ring, int DisabledRange, int MarkerBytes, string MarkerHash);

    // The matching public packs have already passed the pinned MSQ index. Reuse
    // just the collision source. Their story layers, exits and pops must not leak.
    private static readonly Interior[] Interiors =
    [
        new(714,898,918,"n4da",12,8241594,8241595,8241596,8241591,8241592,716263,
            "24ff26dd1768dfb7a98cb90657d8f161675b1346673c427d81c797908c5ea750"),
        new(844,1050,1056,"m5d4",16,9056886,9056885,9056884,9056888,9056889,902396,
            "6ba8a3635d4970b96308cf16f0694146b20b592ec08f4ad004e31035f0d63642"),
        new(896,1097,1119,"m5d5",15,9450506,9450520,9450564,9450503,9450513,741545,
            "960afeb37594243f8799b68e03e81a1ededba164a3392536d4ea3e039f302df6"),
        new(824,1193,0,"y6d2",16,10148599,10148596,10148643,10148587,10148590,531394,
            "4ecdd3e4ea152b75e8d482bc364e1f361a4611a9c347502fdfd4aeb737764f5b")
    ];
    private readonly Dictionary<int, Lazy<PrivateDutyFloor?>> privateDutyFloors = [];

    private void PreparePrivateDuties()
    {
        if (Environment.GetEnvironmentVariable("OF_DUTY")!="1" ||
            Environment.GetEnvironmentVariable("OF_MSQ_BATCH")!="1" ||
            Environment.GetEnvironmentVariable("OF_EXPANSION_DUTIES")!="1") return;
        foreach (var spec in Interiors)
        {
            if (!ExpansionDutyIndex.Keys.Any(k=>k.Cfc==spec.Cfc && k.Territory==spec.Territory && k.Players==4) ||
                Map(spec.Territory)!=null || instanceCandidates.ContainsKey(spec.Territory)) continue;
            Lazy<TerritoryCollision> source;
            if (spec.PublicZone>0)
            {
                if (Map(spec.PublicZone) is not {Kind:"indoor"} peer || peer.BgName!=spec.Bg ||
                    !collisions.TryGetValue(spec.Bg,out var shared)) continue;
                source=shared;
            }
            else
            {
                if (collisions.ContainsKey(spec.Bg) || spec is not {Cfc:824,Territory:1193,Bg:"y6d2"}) continue;
                source=new Lazy<TerritoryCollision>(() =>
                {
                    var path=CheckedLocalPath(ProjectRoot,ExpansionCache+"/y6d2/collision/collision.rcol");
                    using var file=VerifiedFile(path,36804952,
                        "0607aa9bd6cee7a35ceac3d7c47ca788e143b3654daaa8c97ad22c29d27f2ad3",64L<<20);
                    return TerritoryCollision.Load(path,spec.Bg);
                });
            }
            privateDutyFloors.Add(spec.Cfc,new Lazy<PrivateDutyFloor?>(() =>
            {
                try { return ReadInterior(spec,source); }
                catch (Exception error) when (InvalidPack(error))
                {
                    lock (Issues) Issues.Add($"{spec.Territory}: private terrain refused ({error.GetType().Name})");
                    return null;
                }
            }));
        }
    }

    public PrivateDutyFloor? PrivateDutyTerrain(int cfc,int territory)
    {
        if (!privateDutyFloors.TryGetValue(cfc,out var survey) ||
            !Interiors.Any(r=>r.Cfc==cfc && r.Territory==territory)) return null;
        return survey.Value;
    }

    // A query only prepares geometry. Publication, if ever requested by the
    // duty combat host at initialization, must match BOTH the territory and BG.
    private bool? RegisterPrivateDuty(int territory,string bg)
    {
        var spec=Interiors.FirstOrDefault(r=>r.Territory==territory);
        if (spec==null) return Interiors.Any(r=>r.Bg==bg) ? false : null;
        if (bg!=spec.Bg || PrivateDutyTerrain(spec.Cfc,territory) is not {} room) return false;
        if (Map(territory) is {} prior) return ReferenceEquals(prior,room.Map);
        fieldMaps.Add(territory,room.Map);
        return true;
    }

    private PrivateDutyFloor ReadInterior(Interior spec,Lazy<TerritoryCollision> source)
    {
        var path=CheckedLocalPath(ProjectRoot,$"{ExpansionCache}/{spec.Bg}/scene/markers.json");
        using var file=VerifiedFile(path,spec.MarkerBytes,spec.MarkerHash,12L<<20);
        file.Position=0;
        using var parsed=JsonDocument.Parse(file);
        var doc=parsed.RootElement;
        var bg=doc.GetProperty("bg").GetString()!;
        var zones=doc.GetProperty("territoryTypes").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
        if (!bg.EndsWith("/"+spec.Bg,StringComparison.Ordinal) ||
            !zones.SequenceEqual(spec.PublicZone==0 ? [spec.Territory] : new[]{spec.Territory,spec.PublicZone}) ||
            (spec.PublicZone>0 && Map(spec.PublicZone)?.BgPath!=bg)) throw new InvalidDataException();
        var markers=doc.GetProperty("markers");
        bool Layer(JsonElement v) => v.GetProperty("layerSets").EnumerateArray().Select(n=>n.GetInt32()).SequenceEqual([spec.Layer]) &&
            !v.GetProperty("effectiveTemporary").GetBoolean() && v.GetProperty("effectiveFestivalId").GetInt32()==0;
        bool Inside(JsonElement v) => Layer(v) && v.GetProperty("layerFile").GetString()=="planmap" &&
            v.GetProperty("layer").GetString()==(spec.Territory==1193 ? "LVD_Route00_basic" : "LVD_zone_01");
        JsonElement Item(int instance,int expected)
        {
            var found=markers.GetProperty("eventObjects").EnumerateArray().Single(x=>
                x.GetProperty("InstanceId").GetInt32()==instance);
            if (!Inside(found) || found.GetProperty("nativeData").GetProperty("ParentData").GetProperty("BaseId").GetInt32()!=expected)
                throw new InvalidDataException();
            return found;
        }
        var range=markers.GetProperty("eventRanges").EnumerateArray().Single(x=>x.GetProperty("InstanceId").GetInt32()==spec.DisabledRange);
        if (!Inside(range) || range.GetProperty("trigger").GetProperty("enabled").ValueKind!=JsonValueKind.False)
            throw new InvalidDataException();
        var ring=markers.GetProperty("vfx").EnumerateArray().Single(x=>
            x.GetProperty("id").GetString()!.Split('/')[^3]==spec.Ring.ToString(System.Globalization.CultureInfo.InvariantCulture));
        if (!Layer(ring) || ring.GetProperty("layer").GetString() is not ("sgvf_w_lvd_b0095" or "sgvf_w_lvd_b0095_fly"))
            throw new InvalidDataException();

        Vector3 Floor(JsonElement marker)
        {
            var p=marker.GetProperty("position");
            var x=p[0].GetSingle(); var y=p[1].GetSingle(); var z=p[2].GetSingle();
            var mover=source.Value.Mover;
            if (!mover.World.TryGetGround(x,z,y+.5f,y-1f,mover.Settings.MinStandNormalY,out var h,out _) ||
                !float.IsFinite(h) || !mover.CanStandAt(new Vector3(x,h,z))) throw new InvalidDataException();
            return new Vector3(x,h,z);
        }
        var map=new TerritoryMap {
            TerritoryId=spec.Territory, BgPath=bg, BgName=spec.Bg, Kind="instance",
            CollisionSource=source, Exits=[], Pops=new Dictionary<long,TerritoryPop>(),
            Defects=["ground samples only; no arrival, encounter or victory inferred"]
        };
        return new(map,Floor(Item(spec.Gate,spec.Cfc is 714 or 844 ? 2007457 : 2000182)),
            Floor(Item(spec.Shortcut,2000700)),Floor(Item(spec.Exit,2000139)),Floor(ring),spec.PublicZone);
    }
}
