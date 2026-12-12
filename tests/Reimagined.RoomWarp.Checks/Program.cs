// E26-ranges part B engineering checks (switch OF_ROOM_WARP, default off): RoomWarpHost.cs (data, Resolve, Handle) against the served
// territory catalog. Read-only: project data and the baked collision packs; nothing is written. Nothing here was run in the original
// client. The Bridge wiring (message case, arrival path, relog) is checked by the OriginalFront self-test (RangeRoomChecks.cs).
using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Server;

var project = args.Length > 0 ? args[0] : FindUp("docs/MASTER-SPEC-V3.1.md");
var catalog = TerritoryCatalog.Load(project);
var host = RoomWarpHost.Load(project, enforceConditions: true);
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

RoomWarpRecord Rec(int warpRow) => host.Records.Single(r => r.WarpRow == warpRow);
RoomWarpState At(RoomWarpRecord r, Vector3? feet = null, int? territory = null, bool combat = false, bool duty = false, bool death = false, bool mounted = false,
    bool pending = false, params int[] completed) =>
    new(territory ?? r.Territory, feet ?? r.Position + new Vector3(1.5f, 0, 0), combat, duty, death, mounted, pending, new HashSet<int>(completed));
TerritoryMap? MapOf(int t) => catalog.Map(t);

// ------------------------------------------------------------------------------------------------------ data
Check("table_lists_16_doors_of_8_rooms_with_the_measured_handler_chains", () =>
{
    Eq(0, host.Issues.Count, "issues: " + string.Join("|", host.Issues));
    Eq(16, host.Records.Count, "records");
    Eq(15, host.Records.Count(r => r.HolderKind == "EObj"), "EObj doors");
    Eq(3, host.Records.Count(r => r.Role == "entry"), "entries"); Eq(6, host.Records.Count(r => r.Role == "inner"), "inner doors"); Eq(7, host.Records.Count(r => r.Role == "exit"), "exits");
    True(Rec(131088) is { BaseId: 2001711, Territory: 140, InstanceId: 4148333, DestTerritory: 212, PopRange: 4107477, Name: "進入砂之家" } a && a.Handlers.SequenceEqual(new[] { 852117, 1703937, 131088 }), "進入砂之家");
    True(Rec(131144) is { BaseId: 2002881, Territory: 156, InstanceId: 4498853, DestTerritory: 351, PopRange: 4498659 } b && b.Handlers.SequenceEqual(new[] { 852392, 1703951, 1703938, 131144 }), "進入石之家");
    True(Rec(131090) is { BaseId: 2001715, Territory: 212, SameTerritory: true } c && c.Handlers.SequenceEqual(new[] { 852119, 1703937, 131090 }) &&
        c.RequiredQuests.SequenceEqual(new[] { 66045, 65879 }) && c.RequiredQuestsEnforced.SequenceEqual(new[] { 66045 }), "進入拂曉之間 (ArrayEventHandler 852119 holds Warp 131090; condition 21)");
    True(Rec(131142).SameTerritory && Rec(131143).SameTerritory && Rec(131091).SameTerritory, "inner doors stay in their territory");
    True(Rec(131166) is { HolderKind: "ENpc", BaseId: 1009973, Territory: 155, DestTerritory: 395 } n && n.Handlers.SequenceEqual(new[] { 131166 }), "接待室 entry is an ENpc with the Warp handler");
    True(Rec(131076) is { DestSource: "level", DestTerritory: 133 } && Rec(131123) is { DestSource: "markers", DestTerritory: 129 }, "205 -> 133 from the Level row, 198 -> 129 from the markers");
    True(host.Records.Where(r => r.Role != "inner").All(r => !r.SameTerritory) && host.Records.Where(r => r.Role == "inner").All(r => r.SameTerritory), "role matches sameTerritory");
});

Check("rooms_file_names_every_indoor_room_with_its_entry_or_OPEN", () =>
{
    var doc = JsonNode.Parse(File.ReadAllText(Path.Combine(project, RoomWarpHost.RelativePath)))!.AsObject();
    var rooms = doc["rooms"]!.AsObject();
    var indoor = catalog.Maps.Values.Where(m => m.Kind == "indoor").Select(m => m.TerritoryId).Order().ToArray();
    True(rooms.Select(kv => int.Parse(kv.Key)).Order().SequenceEqual(indoor), "rooms = the served indoor territories: " + string.Join(",", indoor));
    string Entry(int t) => rooms[t.ToString()]!["entry"] is JsonArray arr ? string.Join(",", arr.Select(x => (int)x!)) : (string)rooms[t.ToString()]!["entry"]!;
    Eq("131088", Entry(212)); Eq("131144", Entry(351)); Eq("131166", Entry(395));
    foreach (var open in new[] { 198, 204, 205, 210 }) Eq("OPEN", Entry(open), "entry of " + open);
    foreach (var t in new[] { 198, 204, 205, 210, 212, 351, 395 })
        True(rooms[t.ToString()]!["exit"]!.AsArray().Count == 1, $"room {t} has one exit record");
    True(rooms["198"]!["otherWarpRowsToThisRoom"]!.AsArray().Any(x => (int)x!["warpRow"]! == 131122) && rooms["205"]!["otherWarpRowsToThisRoom"]!.AsArray().Any(x => (int)x!["warpRow"]! == 131121),
        "the OPEN rooms carry their quest-script Warp rows as clues (131122 -> 198, 131121 -> 205)");
});

// ------------------------------------------------------------------------------------------------------ destinations
Check("every_destination_is_served_and_stands_on_the_collision_of_its_map", () =>
{
    foreach (var r in host.Records)
    {
        var map = MapOf(r.DestTerritory);
        True(map is not null, $"warp {r.WarpRow}: destination {r.DestTerritory} is served");
        var floor = FieldTerritory.Stand(map!.Collision, r.Dest);
        True(floor is { } f && Vector3.Distance(f, r.Dest) < 3.5f, $"warp {r.WarpRow} -> {r.DestTerritory} PopRange {r.PopRange} ({r.Dest}) [{r.DestSource}]: floor {floor}");
        Console.WriteLine($"  MEASURED (collision): warp {r.WarpRow} {r.Name} -> {r.DestTerritory} ({map.Kind}) PopRange {r.PopRange} at {r.Dest} [{r.DestSource}] stands at {floor}");
    }
    // the three exits into an open field are the ones FieldWorlds.ArriveByClient grounds with the same call (a miss would strand the player)
    True(new[] { 131089, 131145, 131167 }.All(w => catalog.FieldMaps.ContainsKey(Rec(w).DestTerritory)), "212->140, 351->156, 395->155 arrive in field worlds");
});

Check("holders_stand_in_served_territories", () =>
{
    foreach (var r in host.Records) True(MapOf(r.Territory) is not null, $"warp {r.WarpRow}: holder territory {r.Territory}");
});

// ------------------------------------------------------------------------------------------------------ Resolve
Check("round_trips_resolve_140_212_156_351_155_395", () =>
{
    foreach (var (inRow, outRow) in new[] { (131088, 131089), (131144, 131145), (131166, 131167) })
    {
        var enter = Rec(inRow); var leave = Rec(outRow);
        var a = host.Resolve(At(enter), enter.WarpRow, enter.InstanceId, catalog);
        True(a.Ok && a.Record == enter, $"enter {inRow}: {a.Reason}");
        Eq(leave.Territory, enter.DestTerritory, "the exit door stands in the room the entry leads to");
        var b = host.Resolve(At(leave), leave.WarpRow, leave.InstanceId, catalog);
        True(b.Ok && b.Record == leave, $"leave {outRow}: {b.Reason}");
        Eq(enter.Territory, leave.DestTerritory, "the exit leads back to the entry's territory");
    }
});

Check("exits_whose_pop_is_missing_from_one_source_still_resolve", () =>
{
    foreach (var w in new[] { 131076, 131123, 131075, 131085 })
    {
        var r = Rec(w);
        var d = host.Resolve(At(r), r.WarpRow, r.InstanceId, catalog);
        True(d.Ok, $"exit {w} ({r.Territory} -> {r.DestTerritory}, source {r.DestSource}): {d.Reason}");
    }
});

Check("refusals_in_order", () =>
{
    var r = Rec(131088);
    string? Why(RoomWarpState s, int? row = null, long? inst = null) => host.Resolve(s, row ?? r.WarpRow, inst ?? r.InstanceId, catalog).Reason;
    Eq("unknown-door", Why(At(r), 1)); Eq("unknown-door", Why(At(r), inst: 1)); Eq("unknown-door", Why(At(r), 131089));       // a Warp row of another door
    Eq("zone-change-pending", Why(At(r, pending: true, duty: true, combat: true)));
    Eq("in-duty", Why(At(r, duty: true, death: true)));
    Eq("death-return", Why(At(r, death: true, combat: true)));
    Eq("in-combat", Why(At(r, combat: true, mounted: true)));
    Eq("mounted", Why(At(r, mounted: true, territory: 130)));
    Eq("wrong-territory", Why(At(r, territory: 130)));
    Eq("too-far", Why(At(r, feet: r.Position + new Vector3(RoomWarpHost.MaxDistance + 0.5f, 0, 0))));
    True(host.Resolve(At(r, feet: r.Position + new Vector3(RoomWarpHost.MaxDistance - 0.5f, 0, 0)), r.WarpRow, r.InstanceId, catalog).Ok, "just inside the distance");
});

Check("quest_condition_enforces_only_the_playable_ids_and_the_switch_turns_it_off", () =>
{
    var r = Rec(131090);
    Eq("quest-required-66045", host.Resolve(At(r), r.WarpRow, r.InstanceId, catalog).Reason);
    True(host.Resolve(At(r, completed: 66045), r.WarpRow, r.InstanceId, catalog).Ok, "66045 done is enough (65879 is not playable: implementation_choice)");
    var open = RoomWarpHost.Load(project, enforceConditions: false);
    True(open.Resolve(At(r), r.WarpRow, r.InstanceId, catalog).Ok, "conditions off");
    var before = Environment.GetEnvironmentVariable(RoomWarpHost.ConditionSwitch);
    try
    {
        Environment.SetEnvironmentVariable(RoomWarpHost.ConditionSwitch, null); True(RoomWarpHost.Load(project).EnforceConditions, "default on");
        Environment.SetEnvironmentVariable(RoomWarpHost.ConditionSwitch, "0"); True(!RoomWarpHost.Load(project).EnforceConditions, "0 = off");
        Environment.SetEnvironmentVariable(RoomWarpHost.ConditionSwitch, "1"); True(RoomWarpHost.Load(project).EnforceConditions, "1 = on");
    }
    finally { Environment.SetEnvironmentVariable(RoomWarpHost.ConditionSwitch, before); }
});

Check("destination_checks_unserved_territory_and_missing_field_floor", () =>
{
    var r = Rec(131089);
    var unserved = new RoomWarpHost([r with { DestTerritory = 99999 }], true);
    Eq("destination-not-served", unserved.Resolve(At(r), r.WarpRow, r.InstanceId, catalog).Reason);
    var noFloor = new RoomWarpHost([r with { Dest = new Vector3(r.Dest.X, r.Dest.Y + 5000, r.Dest.Z) }], true);
    Eq("no-floor-at-destination", noFloor.Resolve(At(r), r.WarpRow, r.InstanceId, catalog).Reason);
});

// ------------------------------------------------------------------------------------------------------ Handle
Check("handle_moves_through_the_right_port_and_a_refusal_only_says_why", () =>
{
    var arrivals = new List<(int T, double X, double Y, double Z, double Rot, string Why)>(); var inside = new List<RoomWarpRecord>(); var said = new List<string>(); var log = new List<string>();
    RoomWarpState state = At(Rec(131088));
    var ports = new RoomWarpPorts(() => state, (t, x, y, z, rot, why) => { arrivals.Add((t, x, y, z, rot, why)); return true; }, inside.Add, said.Add, log.Add);
    JsonObject M(RoomWarpRecord r) => new() { ["type"] = RoomWarpHost.MessageType, ["warpRow"] = r.WarpRow, ["instance"] = r.InstanceId, ["handler"] = r.Handlers[0], ["targetType"] = 1 };
    host.Handle(M(Rec(131088)), catalog, ports);
    True(arrivals.Count == 1 && arrivals[0].T == 212 && Math.Abs(arrivals[0].X + 11.656) < 0.01 && Math.Abs(arrivals[0].Rot - 1.5705) < 0.001 && arrivals[0].Why == "room warp 131088" && inside.Count == 0 && said.Count == 0,
        "entry -> the arrival port, once, at the PopRange");
    state = At(Rec(131091));
    host.Handle(M(Rec(131091)), catalog, ports);
    True(arrivals.Count == 1 && inside.Count == 1 && inside[0].WarpRow == 131091 && said.Count == 0, "inner door -> the inside port, no arrival");
    state = At(Rec(131090));
    host.Handle(M(Rec(131090)), catalog, ports);
    True(arrivals.Count == 1 && inside.Count == 1 && said.Count == 1 && said[0] == $"room warp 131090 (door {Rec(131090).InstanceId}) refused: quest-required-66045", string.Join("|", said));
    host.Handle(new JsonObject { ["type"] = RoomWarpHost.MessageType }, catalog, ports);
    True(arrivals.Count == 1 && inside.Count == 1 && said.Count == 2 && said[1].EndsWith("refused: unknown-door", StringComparison.Ordinal), "a message without ids is an unknown door");
    var refusing = ports with { Arrive = (_, _, _, _, _, _) => false };
    state = At(Rec(131088));
    host.Handle(M(Rec(131088)), catalog, refusing);
    True(log.Any(l => l.StartsWith("ROOM WARP arrival refused", StringComparison.Ordinal)) && said.Count == 2, "a refused arrival is logged (the Bridge's arrival path says why itself)");
});

Check("switch_is_read_from_the_environment_on_every_call_and_missing_data_is_empty", () =>
{
    var before = Environment.GetEnvironmentVariable(RoomWarpHost.Switch);
    try
    {
        Environment.SetEnvironmentVariable(RoomWarpHost.Switch, null); True(!RoomWarpHost.SwitchOn, "unset = off");
        Environment.SetEnvironmentVariable(RoomWarpHost.Switch, "1"); True(RoomWarpHost.SwitchOn, "1 = on");
        Environment.SetEnvironmentVariable(RoomWarpHost.Switch, "0"); True(!RoomWarpHost.SwitchOn, "0 = off");
    }
    finally { Environment.SetEnvironmentVariable(RoomWarpHost.Switch, before); }
    var empty = RoomWarpHost.Load(Path.Combine(Path.GetTempPath(), "no-such-project-" + Guid.NewGuid().ToString("N")));
    True(empty.Records.Count == 0 && empty.Issues.Count == 1, "missing file: empty host with one issue");
    Eq("unknown-door", empty.Resolve(At(Rec(131088)), 131088, Rec(131088).InstanceId, catalog).Reason);
});

Console.WriteLine($"ROOM WARP CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string marker)
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d is not null && !File.Exists(Path.Combine(d.FullName, marker))) d = d.Parent;
    return d?.FullName ?? throw new InvalidOperationException("project root not found");
}
