using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Server;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-ranges part B (switch OF_ROOM_WARP=1, default off): one door of data/original-client/travel/room-warps.json
/// (tools/original-client/travel/build_room_warps.py): a placed EObj (or ENpc) whose handler chain ends in a TC Warp row into, out of or
/// inside an indoor room. MEASURED-static: placement, handler chain, Warp row, destination PopRange point. INFERRED: that moving the
/// character is the whole server effect (no question window, no first-visit scene). Engineering model only; never run in the client.
/// </summary>
public sealed record RoomWarpRecord(int WarpRow, string HolderKind, int BaseId, string Name, int Territory, long InstanceId, Vector3 Position,
    IReadOnlyList<int> Handlers, int DestTerritory, long PopRange, Vector3 Dest, double DestFacing, string DestSource, bool SameTerritory,
    string Role, IReadOnlyList<int> RequiredQuests, IReadOnlyList<int> RequiredQuestsEnforced);

/// <summary>What the host knows when a room-warp request arrives (all read by Bridge at that moment).</summary>
public sealed record RoomWarpState(int Territory, Vector3 Feet, bool InCombat, bool InDuty, bool DeathReturning, bool Mounted, bool ZonePending,
    IReadOnlySet<int> CompletedQuests);

public sealed record RoomWarpDecision(bool Ok, string? Reason, RoomWarpRecord? Record);

/// <summary>The Bridge's side of a room warp: the current state, the two ways to move and where to write.</summary>
public sealed record RoomWarpPorts(Func<RoomWarpState> State, Func<int, double, double, double, double, string, bool> Arrive,
    Action<RoomWarpRecord> MoveInside, Action<string> Say, Action<string> Log);

public sealed class RoomWarpHost
{
    public const string RelativePath = "data/original-client/travel/room-warps.json";
    public const string Switch = "OF_ROOM_WARP";
    public const string ConditionSwitch = "OF_ROOM_WARP_COND";
    public const string MessageType = "room-warp";
    /// <summary>implementation_choice: the player must stand this close to the holder (the client's own interaction range is shorter).</summary>
    public const float MaxDistance = 8f;

    /// <summary>The switch as the environment has it now. Read once per host instance (Bridge field), never cached in a static.</summary>
    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly List<RoomWarpRecord> records;
    public IReadOnlyList<RoomWarpRecord> Records => records;
    /// <summary>OF_ROOM_WARP_COND (default 1), read when the host is built: enforce the Warp row's required quests that are playable.</summary>
    public bool EnforceConditions { get; }
    public List<string> Issues { get; } = [];

    public RoomWarpHost(IEnumerable<RoomWarpRecord> source, bool? enforceConditions = null)
    {
        records = source.ToList();
        EnforceConditions = enforceConditions ?? Environment.GetEnvironmentVariable(ConditionSwitch) != "0";
    }

    /// <summary>Every record of the data file; an empty host when the file is missing or unreadable (the reason goes to Issues).</summary>
    public static RoomWarpHost Load(string projectRoot, bool? enforceConditions = null)
    {
        var path = Path.Combine(projectRoot, RelativePath);
        var issues = new List<string>();
        var list = new List<RoomWarpRecord>();
        void LoadRecords(string source)
        {
            var before = list.Count;
            try
            {
                using var doc = JsonDocument.Parse(File.ReadAllBytes(source));
                foreach (var r in doc.RootElement.GetProperty("records").EnumerateArray())
                {
                    Vector3 V(string name) { var a = r.GetProperty(name).EnumerateArray().Select(v => v.GetSingle()).ToArray(); return new Vector3(a[0], a[1], a[2]); }
                    List<int> L(string name) => r.GetProperty(name).EnumerateArray().Select(v => v.GetInt32()).ToList();
                    list.Add(new RoomWarpRecord(r.GetProperty("warpRow").GetInt32(), r.GetProperty("holderKind").GetString() ?? "", r.GetProperty("baseId").GetInt32(),
                        r.GetProperty("name").GetString() ?? "", r.GetProperty("territory").GetInt32(), r.GetProperty("instanceId").GetInt64(), V("position"), L("handlers"),
                        r.GetProperty("destTerritory").GetInt32(), r.GetProperty("popRange").GetInt64(), V("dest"), r.GetProperty("destYaw").GetDouble(),
                        r.GetProperty("destSource").GetString() ?? "", r.GetProperty("sameTerritory").GetBoolean(), r.GetProperty("role").GetString() ?? "",
                        L("requiredQuests"), L("requiredQuestsEnforced")));
                }
            }
            catch (Exception e) when (e is IOException or JsonException or KeyNotFoundException or InvalidOperationException or FormatException or IndexOutOfRangeException)
            {
                issues.Add($"{Path.GetFileName(source)}: {e.Message}");
                list.RemoveRange(before, list.Count - before);
            }
        }
        if (!File.Exists(path)) issues.Add($"{RelativePath} missing (run tools/original-client/travel/build_room_warps.py)");
        else
        {
            LoadRecords(path);
            if (SwitchOn && Environment.GetEnvironmentVariable("OF_WORKSHOP_TRIAL") == "1")
                LoadRecords(Path.Combine(projectRoot, "data/original-client/travel/workshop-trial.json"));
        }
        var host = new RoomWarpHost(list, enforceConditions);
        host.Issues.AddRange(issues);
        return host;
    }

    public RoomWarpRecord? Find(int warpRow, long instance) => records.FirstOrDefault(r => r.WarpRow == warpRow && r.InstanceId == instance);

    /// <summary>
    /// May the character take this door now? Checked in order: the record exists; no zone change is pending; not in a duty; not in the
    /// death return; not in combat; not mounted; the holder is in the current territory; the player is within <see cref="MaxDistance"/> of
    /// it; the enforced required quests are complete (OF_ROOM_WARP_COND); the destination is served, and when it is an open field the
    /// arrival point has standable floor (the same FieldTerritory.Stand call FieldWorlds.ArriveByClient makes, so an accepted exit
    /// cannot leave the player in a room without a walk-out exit).
    /// </summary>
    // The workshop guide is a quest interaction, never a free-standing door in the generic lookup.
    public RoomWarpDecision WorkshopEntry(RoomWarpState s, int sequence, TerritoryCatalog territories, int quest = 66540, int scene = 21)
    {
        if (!SwitchOn || Environment.GetEnvironmentVariable("OF_WORKSHOP_TRIAL") != "1" ||
            (quest,sequence,scene) is not ((66540,255,21) or (66541,0,2) or (66541,1,4) or (66541,3,8) or (66541,255,51) or (66057,0,3)) ||
            (quest == 66057 && (!s.CompletedQuests.Contains(66541) || s.CompletedQuests.Contains(66057))) ||
            (quest == 66541 && (!s.CompletedQuests.Contains(66540) || s.CompletedQuests.Contains(66541))))
            return new(false, "workshop-unavailable", null);
        if (Find(131137,4321649) is not { BaseId:2002502, Territory:156, DestTerritory:156, PopRange:4321669 } exit ||
            !territories.FieldMaps.TryGetValue(156, out var map) || !map.Pops.TryGetValue(4321644, out var inside) ||
            !map.Pops.TryGetValue(4321669, out var outside) || Vector3.Distance(exit.Dest, outside.Position)>0.01f ||
            FieldTerritory.Stand(map.Collision, outside.Position) is null)
            return new(false, "workshop-exit-unavailable", null);
        var entry = new RoomWarpRecord(0, "ENpc", 1006530, "Workshop", 156, 4264514,
            new Vector3(21.93f,20.75f,-682.06f), [quest], 156, 4321644, inside.Position, inside.Facing,
            $"{quest} scene {scene} POPRANGE0", true, "entry", [], []);
        return Validate(s, entry, territories);
    }

    // Quest guide, not a generic Warp holder. ManFst007 scenes 5 and 22 share POPRANGE0.
    public RoomWarpDecision CommandRoomEntry(RoomWarpState s, int sequence, int scene, TerritoryCatalog territories, int quest = 65983)
    {
        bool eligible = quest switch
        {
            65983 => (sequence,scene) is (1,5) or (255,22) && !s.CompletedQuests.Contains(65983),
            65984 => sequence==0 && scene==2 && s.CompletedQuests.Contains(65983) && !s.CompletedQuests.Contains(65984),
            _ => false
        };
        if (!SwitchOn || !eligible)
            return new(false,"command-room-unavailable",null);
        if (Find(131075,3891797) is not { BaseId:2001215, Territory:204, DestTerritory:132, PopRange:3884182 } exit ||
            !territories.Maps.TryGetValue(204,out var room) || !room.Pops.TryGetValue(3884000,out var inside) ||
            // City return point 3884182 is a TC Level row, absent from f1t1 markers.
            !territories.Maps.ContainsKey(132) || exit.DestSource!="level" ||
            Vector3.Distance(exit.Dest,new Vector3(229.371f,2f,43.97f))>0.01f)
            return new(false,"command-room-route-missing",null);
        return Validate(s,new RoomWarpRecord(0,"ENpc",1000423,"Command room",132,3861082,
            new Vector3(232.0706f,1.9999f,45.6078f),[quest],204,3884000,inside.Position,inside.Facing,
            $"{quest} scene {scene} POPRANGE0",false,"entry",[],[]),territories);
    }

    // ManWil007: both guard questions use Warp 131098. Never expose it as an unconditional room door.
    public RoomWarpDecision ShadowEntry(RoomWarpState s,int sequence,int scene,TerritoryCatalog territories,int npc,long instance)
    {
        if (!SwitchOn || !s.CompletedQuests.Contains(66164) || s.CompletedQuests.Contains(66087) ||
            (sequence,scene) is not ((1,3) or (255,11)) || npc!=1004005 || instance!=4094111 ||
            !float.IsFinite(s.Feet.X) || !float.IsFinite(s.Feet.Y) || !float.IsFinite(s.Feet.Z))
            return new(false,"shadow-unavailable",null);
        if (Find(131085,4107990) is not {BaseId:2001695,Territory:210,DestTerritory:131,PopRange:4107979} exit ||
            !territories.Maps.TryGetValue(131,out var city) || !city.Pops.TryGetValue(4107979,out var outside) ||
            !territories.Maps.TryGetValue(210,out var room) || !room.Pops.TryGetValue(4087066,out var inside) ||
            !(Vector3.Distance(inside.Position,new Vector3(-.018f,-.2f,5.685f))<=.01f) ||
            !(Vector3.Distance(exit.Dest,outside.Position)<=.01f) ||
            !(Vector3.Distance(exit.Dest,new Vector3(-121.644f,40,97.232f))<=.01f))
            return new(false,"shadow-route-missing",null);
        return Validate(s,new RoomWarpRecord(131098,"ENpc",npc,"Sultansworn",131,instance,
            new Vector3(-123.859f,40,95.409f),[66087],210,4087066,inside.Position,inside.Facing,
            $"66087 scene {scene} PopRange 4087066",false,"entry",[],[]),territories);
    }

    public RoomWarpDecision AdmiralEntry(RoomWarpState s,int sequence,int scene,TerritoryCatalog territories,int quest=66081)
    {
        if (!SwitchOn || s.CompletedQuests.Contains(quest) ||
            !((quest==66081 && sequence==255 && scene==8) ||
              (quest==66082 && sequence==0 && scene==2 && s.CompletedQuests.Contains(66081))))
            return new(false,"admiral-unavailable",null);
        if (Find(131123,4179320) is not {BaseId:2001835,Territory:198,DestTerritory:129,PopRange:4169071} exit ||
            !territories.Maps.ContainsKey(129) || !territories.Maps.TryGetValue(198,out var room) ||
            !room.Pops.TryGetValue(4146949,out var inside) ||
            Vector3.Distance(inside.Position,new Vector3(-.052f,1,7.8f))>.01f ||
            Vector3.Distance(exit.Dest,new Vector3(9.848f,20.999f,-11.898f))>.01f)
            return new(false,"admiral-route-missing",null);
        return Validate(s,new RoomWarpRecord(0,"ENpc",1001029,"Admiral's Bridge",129,4054953,
            new Vector3(9.193f,20.981f,-15.184f),[quest],198,4146949,inside.Position,inside.Facing,
            $"{quest} scene {scene} PopRange 4146949",false,"entry",[],[]),territories);
    }

    // 66897 POPRANGE1 is in s1e4. Its use after ACTOR10's positive reply is an
    // inference. Neither the other admiral missions nor the exit point changes.
    private RoomWarpRecord? LeviathanDoor(TerritoryCatalog territories)
    {
        if (!SwitchOn || !QuestRules.LeviathanTrial ||
            Find(131123,4179320) is not {BaseId:2001835,Territory:198,DestTerritory:129,PopRange:4169071} exit ||
            !territories.Maps.ContainsKey(129) || !territories.Maps.TryGetValue(198,out var room) ||
            !room.Pops.TryGetValue(4628787,out var inside) ||
            !(Vector3.Distance(inside.Position,new Vector3(0,1,7))<=.01f) ||
            !(Vector3.Distance(exit.Dest,new Vector3(9.848f,20.999f,-11.898f))<=.01f)) return null;
        return new RoomWarpRecord(0,"ENpc",1001029,"Admiral's Bridge",129,4054953,
            new Vector3(9.193f,20.981f,-15.184f),[66897],198,4628787,inside.Position,inside.Facing,
            "66897 scene 17 PopRange 4628787 (INFERRED)",false,"entry",[],[]);
    }

    internal bool AdmiralRouteAvailable(TerritoryCatalog territories) => LeviathanDoor(territories)!=null;

    internal RoomWarpDecision LeviathanEntry(RoomWarpState s,QuestProgress? progress,TerritoryCatalog territories)
    {
        if (progress is not {LeviathanReturned:true} || !QuestRules.LeviathanWon(progress) ||
            s.CompletedQuests.Contains(66897) || !s.CompletedQuests.Contains(66896) ||
            LeviathanDoor(territories) is not {} door || !float.IsFinite(Vector3.Distance(door.Position,s.Feet)))
            return new(false,"leviathan-guide-unavailable",null);
        return Validate(s,door,territories);
    }

    public RoomWarpDecision LotusEntry(RoomWarpState s,int sequence,int scene,TerritoryCatalog territories,int quest=65985)
    {
        if (!SwitchOn || s.CompletedQuests.Contains(quest) ||
            !((quest==65985 && sequence==255 && scene==8) ||
              (quest==66043 && sequence==0 && scene==2 && s.CompletedQuests.Contains(65985))))
            return new(false,"lotus-unavailable",null);
        if (Find(131076,3891798) is not { BaseId:2001216,Territory:205,DestTerritory:133,PopRange:3878860 } exit ||
            !territories.Maps.ContainsKey(133) || !territories.Maps.TryGetValue(205,out var room) ||
            !room.Pops.TryGetValue(3877982,out var inside) ||
            Vector3.Distance(inside.Position,new Vector3(42.652f,5.816f,39.552f))>0.01f ||
            Vector3.Distance(exit.Dest,new Vector3(-157.534f,4f,-7.022f))>0.01f)
            return new(false,"lotus-route-missing",null);
        return Validate(s,new RoomWarpRecord(131121,"ENpc",1000460,"Lotus Stand",133,3854439,
            new Vector3(-159.3866f,4.03f,-4.0936f),[quest],205,3877982,inside.Position,inside.Facing,
            $"{quest} scene {scene} PopRange 3877982",false,"entry",[],[]),territories);
    }

    private RunService.EnvoyArrival? arrived;
    public void AttachEnvoy(RunService runs) => runs.AttachEnvoyArrivals((_,qid)=>arrived?.Flight.Quest==qid ? arrived : null,true);

    // The front supplies only the clicked placement. The current log and city determine the leg.
    public QuestOutcome? FlyEnvoy(RunService runs,Operation op,QuestProgress progress,int site,int scene,
        TerritoryCatalog territories,RoomWarpPorts ports,int quest=66043)
    {
        if (!SwitchOn || arrived!=null || quest is not (66043 or 66064 or 66082) || string.IsNullOrEmpty(progress.EnvoyAcceptance) ||
            RunService.EnvoyLeg(quest,progress.Seq) is not {} leg || site!=leg.Placement ||
            scene!=(leg.Seq==3 ? 8 : 30)) return null;
        // Reject stale boarding before moving the character, including a new acceptance of the same quest.
        var current=runs.GetCharacter(op.OwnerId,op.CharacterId).Career.ClientQuests?.Active.GetValueOrDefault(quest);
        if (current?.Seq!=leg.Seq || current.EnvoyAcceptance!=progress.EnvoyAcceptance) return null;
        Vector3 plank=site switch {
            4103454=>new(-45.336f,84.112f,-.783f),
            4103568=>new(7.179f,-21.938f,124.101f),
            4103572=>new(7.179f,-21.938f,123.765f),
            4103492 or 4103500 or 4103502=>new(-11.105f,92.043f,17.185f),
            _=>throw new InvalidDataException("unknown envoy site")
        };
        // 66064: Level 4103454 / 4103492. Infer landings from Warp 131102 / 131106, never its fare or unlock.
        (int pop,Vector3 point,double facing)=leg.To switch {
            132=>(4103382,new Vector3(35.113f,-19f,104.571f),3.133),
            128=>(4103399,new Vector3(-12.692f,91.5f,-7.603f),2.75875),
            130=>(4103339,new Vector3(-17.537f,83f,3.712f),1.71808),
            _=>throw new InvalidDataException("unknown envoy destination")
        };
        var record=new RoomWarpRecord(0,"EObj",leg.Object,"Envoy boarding",leg.From,site,
            plank,[quest],leg.To,pop,point,facing,"TC Level, landing INFERRED",false,"envoy",[],[]);
        var state=ports.State();
        var check=Validate(state,record,territories);
        if (!check.Ok || !float.IsFinite(Vector3.Distance(state.Feet,record.Position)) || !territories.Maps.ContainsKey(leg.To))
        {
            ports.Log($"{quest} boarding refused {check.Reason}");
            return null;
        }
        if (!ports.Arrive(leg.To,record.Dest.X,record.Dest.Y,record.Dest.Z,record.DestFacing,$"{quest} leg {leg.Seq}")) return null;
        // Scope this receipt to the synchronous server transfer. RunService checks persisted location and acceptance.
        arrived=new(op.OwnerId,op.CharacterId,progress.EnvoyAcceptance,leg,true);
        try { return runs.QuestEnvoyArrival(op,quest); }
        finally { arrived=null; }
    }

    public RoomWarpDecision Resolve(RoomWarpState s, int warpRow, long instance, TerritoryCatalog territories)
    {
        if (Find(warpRow, instance) is not { } r) return new(false, "unknown-door", null);
        return Validate(s, r, territories);
    }

    private RoomWarpDecision Validate(RoomWarpState s, RoomWarpRecord r, TerritoryCatalog territories)
    {
        if (s.ZonePending) return new(false, "zone-change-pending", r);
        if (s.InDuty) return new(false, "in-duty", r);
        if (s.DeathReturning) return new(false, "death-return", r);
        if (s.InCombat) return new(false, "in-combat", r);
        if (s.Mounted) return new(false, "mounted", r);
        if (r.Territory != s.Territory) return new(false, "wrong-territory", r);
        if (Vector3.Distance(r.Position, s.Feet) > MaxDistance) return new(false, "too-far", r);
        if (EnforceConditions && r.RequiredQuestsEnforced.FirstOrDefault(q => !s.CompletedQuests.Contains(q)) is var missing && missing != 0)
            return new(false, "quest-required-" + missing, r);
        if (territories.FieldMaps.TryGetValue(r.DestTerritory, out var field))
        {
            if (FieldTerritory.Stand(field.Collision, r.Dest) is null) return new(false, "no-floor-at-destination", r);
        }
        else if (!territories.Maps.ContainsKey(r.DestTerritory)) return new(false, "destination-not-served", r);
        return new(true, null, r);
    }

    /// <summary>The front's {"type":"room-warp","warpRow","instance","handler","targetType"}: decide, then move through the Bridge's own
    /// arrival path (another territory) or inside the room (same territory). A refusal only says why; nothing else is sent.</summary>
    public void Handle(JsonObject m, TerritoryCatalog territories, RoomWarpPorts ports)
    {
        var warpRow = (int?)m["warpRow"] ?? 0; var instance = (long?)m["instance"] ?? 0;
        var d = Resolve(ports.State(), warpRow, instance, territories);
        if (!d.Ok || d.Record is not { } r)
        {
            ports.Say($"room warp {warpRow} (door {instance}) refused: {d.Reason}");
            ports.Log($"ROOM WARP refused: warp {warpRow} door {instance} handler {(int?)m["handler"] ?? 0:x} reason {d.Reason}");
            return;
        }
        ports.Log($"ROOM WARP {r.Role}: {r.HolderKind} {r.BaseId} {r.Name} (door {r.InstanceId}, handler {(int?)m["handler"] ?? 0:x}, target type {(int?)m["targetType"] ?? -1}) -> territory {r.DestTerritory} PopRange {r.PopRange} ({r.Dest.X:F2},{r.Dest.Y:F2},{r.Dest.Z:F2}) [{r.DestSource}]; INFERRED effect, never run live");
        if (r.SameTerritory) { ports.MoveInside(r); return; }
        if (!ports.Arrive(r.DestTerritory, Math.Round(r.Dest.X, 3), Math.Round(r.Dest.Y, 3), Math.Round(r.Dest.Z, 3), Math.Round(r.DestFacing, 4), "room warp " + r.WarpRow))
            ports.Log($"ROOM WARP arrival refused: warp {r.WarpRow} -> {r.DestTerritory}; the character stays where it is");
    }
}
