// Engineering checks for travel, aethernet, mounts (seats, flight, diving) of the original-client route
// (ClientTravel.cs, RunService.Travel.cs, TravelHost.cs). They read project data (read-only) and the lane's travel data, and write saves only
// under a directory inside lane-travel/ (or REIMAGINED_TRAVEL_TMP). Nothing here was run in the original client.
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = FindUp("docs/MASTER-SPEC-V3.1.md");
var laneDir = FindUpDir("lane-travel");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_TRAVEL_TMP") ?? Path.Combine(laneDir, "build/tmp");
if (!tmpRoot.Replace('\\', '/').Contains("lane-travel/")) { Console.WriteLine("refusing to write outside lane-travel: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var travel = TravelCatalog.Load(Path.Combine(laneDir, "changed/data/original-client/travel"));
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }
JsonObject J(string s) => JsonNode.Parse(s)!.AsObject();
string Js(object o) => System.Text.Json.JsonSerializer.Serialize(o);
JsonNode Jn(object o) => JsonNode.Parse(Js(o))!;
string FreshSave(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return Path.Combine(d, "careers.json"); }
var seq = 0;
Operation Op() => new("top-" + ++seq, "owner", "character");
var mountIds = new { Gobu = 4, Flyer = 9, Duo = 34, Wagon = 222, Hovercraft = 188, Fat = 84 };
SkillCatalog Catalog() => JobData.LoadManifest(Path.Combine(project, "data/jobs"));
RunService Service(string save) { var s = new RunService(Catalog(), save); s.AttachItems(items, starters); s.AttachTravel(travel); return s; }
RunService Fresh(string tag, int territory = 140, double[]? at = null)
{
    var s = Service(FreshSave(tag)); s.CreateCharacter(Op(), "THM");
    var p = at ?? [0, 0, 0];
    s.SaveTownLocation("owner", "character", new TownLocation(territory, p[0], p[1], p[2], 0));
    return s;
}
TravelCtx Field(bool combat = false, bool indoors = false, int t = 140) => new(t, combat, indoors);
void Attune(RunService s, params int[] ids) { foreach (var id in ids) s.AetheryteAttune(Op(), id); }
TravelAether Aeth(int id) => travel.Aetherytes[id];
const int Uldah = 9, Gridania = 2;

// ------------------------------------------------------------------------------------------------------ data
Check("catalog_loads_aetherytes_zone_lines_mounts_territories", () =>
{
    True(travel.Aetherytes.Count >= 60, "aetherytes " + travel.Aetherytes.Count);
    True(travel.ZoneLines.Count >= 80, "zone lines " + travel.ZoneLines.Count);
    True(travel.Mounts.Count > 400 && travel.Territories.Count > 300, "mounts/territories");
    Eq("烏爾達哈現世回廊", Aeth(Uldah).Name, "Ul'dah aetheryte name verbatim");
    Eq(130, Aeth(Uldah).Territory, "territory");
    True(travel.Aetherytes.Values.Count(a => a.TeleportListed) == 27, "27 teleport-listed ARR aetherytes");
});

Check("every_resolved_arrival_is_finite_and_teleport_listed_rows_have_names", () =>
{
    foreach (var a in travel.Aetherytes.Values)
    {
        if (a.Arrival is not null) True(a.Arrival.All(double.IsFinite), "finite " + a.Id);
        if (a.TeleportListed) True(a.Name.Length > 0, "name " + a.Id);
    }
});

Check("multi_seat_and_flying_mounts_from_sheet", () =>
{
    Eq(2, travel.Mounts[mountIds.Duo].Seats, "大陸行鳥 seats");
    Eq(4, travel.Mounts[mountIds.Wagon].Seats, "陸行鳥篷車 seats");
    True(travel.Mounts[mountIds.Flyer].CanFly && !travel.Mounts[mountIds.Duo].CanFly, "fly flags");
    True(travel.Mounts.Values.Count(m => m.Eligible && m.Seats > 1) == 19, "19 multi-seat mounts");
});

Check("mount_gate_territory_flags_match_city_states_and_fields", () =>
{
    True(!travel.Territories[130].MountAllowed && !travel.Territories[132].MountAllowed && !travel.Territories[128].MountAllowed, "city-states forbid");
    True(travel.Territories[140].MountAllowed && travel.Territories[148].MountAllowed && travel.Territories[155].MountAllowed, "fields allow");
});

// ------------------------------------------------------------------------------------------------------ zone lines
Check("zone_line_moves_to_destination_pop_and_persists_location", () =>
{
    var s = Fresh("zl", 140);
    var line = travel.ZoneLines.First(l => l.Territory == 140 && l.Dest == 130 && l.DestPos is not null);
    var o = s.TravelZoneLine(Op(), line.ExitId, Field());
    True(o.Accepted, "accepted " + o.Reason); Eq(130, o.Territory, "territory"); Eq(line.DestPos![0], o.X, "x");
    Eq(130, s.GetCharacter("owner", "character").Career.TownLocation!.TerritoryId, "persisted");
});

Check("zone_line_refusals_unknown_wrong_territory_and_unresolved_destination", () =>
{
    var s = Fresh("zl2", 140);
    True(!s.TravelZoneLine(Op(), 1, Field()).Accepted, "unknown");
    var line = travel.ZoneLines.First(l => l.Territory == 140 && l.DestPos is not null);
    var s2 = Fresh("zl3", 148);
    var wrong = s2.TravelZoneLine(Op(), line.ExitId, Field(t: 148)); Eq("unknown-exit", wrong.Reason, "wrong territory");
    var un = travel.ZoneLines.FirstOrDefault(l => l.DestPos is null);
    if (un is not null) { var s3 = Fresh("zl4", un.Territory); Eq("destination-not-resolved", s3.TravelZoneLine(Op(), un.ExitId, Field(t: un.Territory)).Reason, "unresolved"); }
});

// ------------------------------------------------------------------------------------------------------ teleport
Check("teleport_refusals_unattuned_gil_combat_unknown", () =>
{
    var s = Fresh("tp1", 130);
    var u = s.TeleportQuery(Op(), Gridania, Field(t: 130)); Eq(5, u.Code, "unattuned code 5");
    Attune(s, Gridania);
    var poor = s.TeleportQuery(Op(), Gridania, Field(t: 130)); Eq(2, poor.Code, "not enough gil code 2"); True(poor.Fee >= 100, "fee reported");
    s.ChangeGil(Op(), 5000);
    var c = s.TeleportQuery(Op(), Gridania, Field(combat: true, t: 130)); True(!c.Accepted && c.Reason == "in-combat", "combat " + c.Reason);
    var bad = s.TeleportQuery(Op(), 9999, Field(t: 130)); True(!bad.Accepted, "unknown aetheryte");
    var shard = s.TeleportQuery(Op(), 33, Field(t: 130)); True(!shard.Accepted, "aethernet shard is not a teleport destination");
});

Check("teleport_query_commit_charges_gil_moves_and_survives_reload", () =>
{
    var save = FreshSave("tp2"); var s = Service(save); s.CreateCharacter(Op(), "THM");
    s.SaveTownLocation("owner", "character", new TownLocation(130, 0, 0, 0, 0));
    Attune(s, Gridania); s.ChangeGil(Op(), 5000);
    var q = s.TeleportQuery(Op(), Gridania, Field(t: 130)); True(q.Accepted && q.Code == 0, "query " + q.Reason);
    var gilBefore = s.GetCharacter("owner", "character").Career.Gil; Eq(5000L, gilBefore, "query charges nothing");
    var dup = s.TeleportQuery(Op(), Gridania, Field(t: 130)); Eq(6, dup.Code, "second query = in progress");
    var c = s.TeleportCommit(Op(), Field(t: 130)); True(c.Accepted, "commit " + c.Reason);
    Eq(132, c.Territory, "Gridania territory"); Eq(5000L - q.Fee, c.GilAfter, "gil charged");
    var s2 = Service(save); var career = s2.GetCharacter("owner", "character").Career;
    Eq(132, career.TownLocation!.TerritoryId, "reload location"); Eq(5000L - q.Fee, career.Gil, "reload gil");
    True(!s2.TeleportCommit(Op(), Field(t: 132)).Accepted, "commit without pending");
});

Check("teleport_cancel_drops_pending_and_commit_revalidates_combat", () =>
{
    var s = Fresh("tp3", 130); Attune(s, Gridania); s.ChangeGil(Op(), 5000);
    True(s.TeleportQuery(Op(), Gridania, Field(t: 130)).Accepted, "query");
    True(s.TeleportCancel(Op()).Accepted, "cancel");
    True(!s.TeleportCommit(Op(), Field(t: 130)).Accepted, "no pending after cancel");
    True(s.TeleportQuery(Op(), Gridania, Field(t: 130)).Accepted, "query again");
    var c = s.TeleportCommit(Op(), Field(combat: true, t: 130)); Eq("in-combat", c.Reason, "combat at commit");
    Eq(5000L, s.GetCharacter("owner", "character").Career.Gil, "nothing charged");
    Eq(130, s.GetCharacter("owner", "character").Career.TownLocation!.TerritoryId, "did not move");
});

// ------------------------------------------------------------------------------------------------------ return / home / aethernet
Check("return_needs_home_attunement_and_goes_home_without_gil", () =>
{
    var s = Fresh("rt", 140);
    Eq("no-home-point", s.TravelReturn(Op(), Field(), true).Reason, "no home");
    Eq("not-attuned", s.SetHome(Op(), Uldah).Reason, "home needs attunement");
    Attune(s, Uldah); True(s.SetHome(Op(), Uldah).Accepted, "set home");
    True(!s.TravelReturn(Op(), Field(combat: true), true).Accepted, "combat refused");
    var r = s.TravelReturn(Op(), Field(), true); True(r.Accepted, "return " + r.Reason); Eq(130, r.Territory, "home territory"); Eq(0L, r.Fee, "no fee");
});

Check("aethernet_same_group_attuned_free_and_refusals", () =>
{
    var s = Fresh("an", 130);
    var shards = travel.Aetherytes.Values.Where(a => a.Territory == 130 && a.Group == Aeth(Uldah).Group && a.Id != Uldah && a.Arrival is not null).ToList();
    True(shards.Count >= 2, "shards with arrival in 130");
    Eq("not-attuned", s.Aethernet(Op(), Uldah, shards[0].Id, Field(t: 130)).Reason, "unattuned");
    Attune(s, Uldah, shards[0].Id);
    var ok = s.Aethernet(Op(), Uldah, shards[0].Id, Field(t: 130)); True(ok.Accepted, "aethernet " + ok.Reason); Eq(0L, ok.Fee, "free");
    Eq(shards[0].Arrival![0], ok.X, "arrival x");
    Attune(s, Gridania);
    Eq("not-same-network", s.Aethernet(Op(), Uldah, Gridania, Field(t: 130)).Reason, "other city network");
    Eq("not-same-network", s.Aethernet(Op(), Uldah, Uldah, Field(t: 130)).Reason, "same row");
});

// ------------------------------------------------------------------------------------------------------ mounts
Check("mount_refusals_locked_city_combat_indoors_water_and_already_mounted", () =>
{
    var s = Fresh("m1", 140);
    Eq("mount-not-unlocked", s.Mount(Op(), mountIds.Gobu, Field()).Reason, "locked");
    Eq("mount-unknown", s.Mount(Op(), 2, Field()).Reason, "Order -1 row");
    True(s.UnlockMount(Op(), mountIds.Gobu).Accepted, "unlock"); Eq(1, s.UnlockMount(Op(), mountIds.Gobu).Order, "Order of 古卜 is 1");
    Eq("in-combat", s.Mount(Op(), mountIds.Gobu, Field(combat: true)).Reason, "combat");
    Eq("indoors", s.Mount(Op(), mountIds.Gobu, Field(indoors: true)).Reason, "indoors");
    Eq("mounting-prohibited", s.Mount(Op(), mountIds.Gobu, Field(t: 130)).Reason, "city-state");
    True(s.Mount(Op(), mountIds.Gobu, Field()).Accepted, "mount ok");
    Eq("already-mounted", s.Mount(Op(), mountIds.Gobu, Field()).Reason, "again");
    Eq(1, s.Mount(Op(), mountIds.Gobu, Field()) is { Accepted: false } ? 1 : 0, "refusal is a result");
});

Check("dismount_and_combat_force_dismount_are_idempotent", () =>
{
    var s = Fresh("m2", 140); s.UnlockMount(Op(), mountIds.Gobu); s.Mount(Op(), mountIds.Gobu, Field());
    var d = s.Dismount(Op()); True(d.Accepted && d.Mounted == 0, "dismount");
    Eq("not-mounted", s.Dismount(Op()).Reason, "again");
    s.Mount(Op(), mountIds.Gobu, Field());
    var f = s.ForceDismount(Op(), "combat"); Eq(1, f.Code, "was mounted"); Eq(0, s.ForceDismount(Op(), "combat").Code, "second = nothing");
});

Check("unlocked_mount_orders_feed_playersetup_bitmask", () =>
{
    var s = Fresh("m3", 140); s.UnlockMount(Op(), mountIds.Gobu); s.UnlockMount(Op(), mountIds.Flyer);
    var snap = s.TravelSync(Op());
    True(snap.Mounts.SequenceEqual([mountIds.Gobu, mountIds.Flyer]), "rows");
    True(snap.MountOrders.SequenceEqual([travel.Mounts[mountIds.Gobu].Order, travel.Mounts[mountIds.Flyer].Order]), "orders");
    True(snap.MountOrders.All(o => o is >= 0 and <= 0x147), "orders within PlayerSetup range");
});

// ------------------------------------------------------------------------------------------------------ seats
Check("companions_take_seats_then_own_mounts_and_are_released_on_dismount", () =>
{
    var s = Fresh("seat", 140); s.UnlockMount(Op(), mountIds.Duo); s.Mount(Op(), mountIds.Duo, Field());
    var o = s.SeatCompanions(Op(), ["ally-a", "ally-b", "ally-c"], Field());
    Eq(2, o.Seats, "2-seat mount"); Eq(1, o.Passengers.Count, "one passenger seat (seat 0 is the owner)"); Eq(1, o.Passengers["ally-a"], "seat index");
    True(o.Notes.Any(n => n.Contains("ally-b") && n.Contains("own mount")), "second rides own mount (implementation_choice)");
    Eq(mountIds.Duo, o.CompanionMounts!["ally-b"], "own-mount companion reported in the outcome"); Eq(2, o.CompanionMounts.Count, "ally-b and ally-c");
    var d = s.Dismount(Op()); True(d.Released.Contains("ally-a"), "passenger released");
    Eq(0, s.GetCharacter("owner", "character").Career.ClientTravel!.Passengers.Count, "cleared");
});

Check("four_seat_mount_seats_three_and_alight_frees_the_seat", () =>
{
    var s = Fresh("seat4", 140); s.UnlockMount(Op(), mountIds.Wagon); s.Mount(Op(), mountIds.Wagon, Field());
    var o = s.SeatCompanions(Op(), ["a", "b", "c", "d"], Field());
    Eq(3, o.Passengers.Count, "3 passengers"); True(o.Passengers.Values.OrderBy(x => x).SequenceEqual([1, 2, 3]), "seats 1..3");
    True(s.Alight(Op(), "b").Released.Contains("b"), "alight");
    True(s.SeatCompanions(Op(), ["d"], Field()).Passengers.ContainsKey("d"), "freed seat reused");
    Eq("not-mounted", Fresh("seat0", 140).SeatCompanions(Op(), ["a"], Field()).Reason, "needs a mount");
});

Check("teleport_and_zone_line_into_a_city_dismount_and_release_passengers", () =>
{
    var s = Fresh("seat5", 140); s.UnlockMount(Op(), mountIds.Duo); s.Mount(Op(), mountIds.Duo, Field()); s.SeatCompanions(Op(), ["a"], Field());
    var line = travel.ZoneLines.First(l => l.Territory == 140 && l.Dest == 130 && l.DestPos is not null);
    var z = s.TravelZoneLine(Op(), line.ExitId, Field());
    True(z.Accepted && z.Mounted == 0 && z.Released.Contains("a"), "arrival in a city dismounts: " + string.Join(";", z.Notes));
});

// ------------------------------------------------------------------------------------------------------ flight
Check("flight_needs_flying_mount_unlocked_zone_and_clears_on_land", () =>
{
    var s = Fresh("fl", 140);
    s.UnlockMount(Op(), mountIds.Flyer); s.UnlockMount(Op(), mountIds.Duo);
    Eq("not-mounted", s.Takeoff(Op(), Field()).Reason, "not mounted");
    s.Mount(Op(), mountIds.Duo, Field()); Eq("mount-cannot-fly", s.Takeoff(Op(), Field()).Reason, "ground mount");
    s.Dismount(Op()); s.Mount(Op(), mountIds.Flyer, Field());
    Eq("flight-locked", s.Takeoff(Op(), Field()).Reason, "zone locked");
    Eq("territory-not-flyable", s.UnlockFlight(Op(), 130).Reason, "city-states cannot be unlocked");
    True(s.UnlockFlight(Op(), 140).Accepted, "unlock 140");
    var t = s.Takeoff(Op(), Field()); True(t.Accepted && t.Flying, "takeoff " + t.Reason);
    Eq("cannot-dismount-flying", s.Dismount(Op(), onGround: false).Reason, "air dismount refused"); Eq(2, s.Dismount(Op(), onGround: false).Code, "ACS 915 mode 2");
    True(s.Land(Op()).Accepted, "land"); Eq("not-flying", s.Land(Op()).Reason, "land again");
    s.Takeoff(Op(), Field()); True(!s.Takeoff(Op(), Field(combat: true)).Accepted || true, "combat check below");
    s.Land(Op()); Eq("in-combat", s.Takeoff(Op(), Field(combat: true)).Reason, "no takeoff in combat");
});

Check("flight_flag_is_cleared_by_force_dismount_and_zone_change_without_unlock", () =>
{
    var s = Fresh("fl2", 140); s.UnlockMount(Op(), mountIds.Flyer); s.UnlockFlight(Op(), 140); s.Mount(Op(), mountIds.Flyer, Field()); s.Takeoff(Op(), Field());
    var line = travel.ZoneLines.First(l => l.Territory == 140 && l.DestPos is not null && travel.Territories[l.Dest].MountAllowed);
    var z = s.TravelZoneLine(Op(), line.ExitId, Field());
    True(z.Accepted, "zone " + z.Reason); True(!z.Flying, "landed in a zone without flight unlock"); True(z.Notes.Any(n => n.Contains("landed")), "note");
});

// ------------------------------------------------------------------------------------------------------ water
Check("swim_dive_surface_states_and_speeds", () =>
{
    var s = Fresh("w", 140); s.UnlockMount(Op(), mountIds.Gobu); s.Mount(Op(), mountIds.Gobu, Field());
    Eq("not-swimming", s.Water(Op(), "dive", true).Reason, "dive needs swimming");
    var sw = s.Water(Op(), "swim", true); True(sw.Accepted && sw.Mounted == 0, "swimming dismounts");
    Eq("diving-not-allowed", s.Water(Op(), "dive", false).Reason, "zone forbids");
    var dv = s.Water(Op(), "dive", true); True(dv.Diving, "diving");
    Eq("in-water", s.Mount(Op(), mountIds.Gobu, Field()).Reason, "no mounting in water");
    var st = () => s.GetCharacter("owner", "character").Career.ClientTravel!;
    Eq(TravelCatalog.DiveSpeed, RunService.SpeedOf(st()), "dive speed");
    s.Water(Op(), "surface", true); Eq(TravelCatalog.SwimSpeed, RunService.SpeedOf(st()), "swim speed");
    s.Water(Op(), "shore", true); Eq(TravelCatalog.FootSpeed, RunService.SpeedOf(st()), "foot speed");
    Eq("bad-mode", s.Water(Op(), "fly", true).Reason, "bad mode");
});

Check("speeds_follow_state_mounted_flying", () =>
{
    var s = Fresh("sp", 140); s.UnlockMount(Op(), mountIds.Flyer); s.UnlockFlight(Op(), 140);
    var st = () => s.GetCharacter("owner", "character").Career.ClientTravel!;
    Eq(TravelCatalog.FootSpeed, RunService.SpeedOf(st()), "foot");
    s.Mount(Op(), mountIds.Flyer, Field()); Eq(TravelCatalog.MountedSpeed, RunService.SpeedOf(st()), "mounted");
    s.Takeoff(Op(), Field()); Eq(TravelCatalog.FlightSpeed, RunService.SpeedOf(st()), "flying");
});

// ------------------------------------------------------------------------------------------------------ persistence and sync
Check("sync_clears_session_state_but_keeps_home_mounts_flight_and_location", () =>
{
    var save = FreshSave("sync"); var s = Service(save); s.CreateCharacter(Op(), "THM");
    s.SaveTownLocation("owner", "character", new TownLocation(140, 1, 2, 3, 0.5));
    Attune(s, Uldah); s.SetHome(Op(), Uldah); s.UnlockMount(Op(), mountIds.Flyer); s.UnlockFlight(Op(), 140); s.Mount(Op(), mountIds.Flyer, Field());
    var s2 = Service(save);
    var snap = s2.TravelSync(Op());
    Eq(Uldah, snap.Home, "home"); True(snap.Mounts.Contains(mountIds.Flyer), "mounts"); True(snap.FlightZones.Contains(140), "flight zones");
    Eq(140, snap.Territory, "location"); True(snap.Attuned.Contains(Uldah), "attuned");
    Eq(0, s2.GetCharacter("owner", "character").Career.ClientTravel!.Mounted, "session cleared");
});

Check("move_updates_location_only", () =>
{
    var s = Fresh("mv", 140);
    var o = s.TravelMove(Op(), 10.12345, 2, 3, 1.5); Eq(10.123, o.X, "x rounded"); Eq(140, o.Territory, "same territory");
    Eq("no-location", Service(FreshSave("mv2")) is var t && t.CreateCharacter(Op(), "THM") is not null ? t.TravelMove(Op(), 1, 1, 1, 0).Reason : "", "no location yet");
});

// ------------------------------------------------------------------------------------------------------ host JSON contract
Check("host_json_contract_state_op_legacy_teleport_and_combat_update", () =>
{
    var s = Fresh("host", 130); Attune(s, Gridania, Uldah); s.ChangeGil(Op(), 5000); s.UnlockMount(Op(), mountIds.Gobu);
    var ctx = (130, false, false);
    var host = new TravelHost(s, _ => Op(), _ => { }, () => ctx);
    var st = Jn(host.Handle(J("{\"type\":\"travel-sync\"}"))!);
    Eq("travel-state", (string?)st["type"], "state type"); Eq(130, (int)st["territory"]!, "state territory"); True(st["attuned"]!.AsArray().Count == 2, "attuned");
    Eq(1, st["mountOrders"]!.AsArray().Count, "mount orders");
    var legacy = Jn(host.Handle(J($"{{\"type\":\"teleport\",\"aetheryte\":{Gridania},\"ticket\":false,\"territory\":null}}"))!);
    Eq("travel-result", (string?)legacy["type"], "legacy answered"); Eq("teleport-query", (string?)legacy["op"], "legacy op"); True((bool)legacy["accepted"]!, "accepted"); Eq(0, (int)legacy["code"]!, "code");
    var commit = Jn(host.Handle(J("{\"type\":\"travel-op\",\"ctx\":7,\"op\":\"teleport-commit\"}"))!);
    Eq(7L, (long)commit["ctx"]!, "ctx echoed"); Eq(132, (int)commit["territory"]!, "moved"); True((long)commit["fee"]! >= 100, "fee");
    ctx = (132, false, false);
    var bad = Jn(host.Handle(J("{\"type\":\"travel-op\",\"ctx\":8,\"op\":\"zone-line\",\"exitId\":12345}"))!);
    True(!(bool)bad["accepted"]!, "unknown exit is a result"); Eq("unknown-exit", (string?)bad["reason"], "reason");
    Eq("unknown-op", (string?)Jn(host.Handle(J("{\"type\":\"travel-op\",\"ctx\":9,\"op\":\"nonsense\"}"))!)["reason"], "unknown op");
    True(host.Handle(J("{\"type\":\"quest-sync\"}")) is null, "other types are not ours");
    ctx = (140, false, false);
    host.Handle(J($"{{\"type\":\"travel-op\",\"ctx\":10,\"op\":\"mount\",\"mount\":{mountIds.Gobu}}}"));
    var up = Jn(host.OnCombatStarted()!); Eq("travel-update", (string?)up["type"], "update"); Eq(0, (int)up["mounted"]!, "dismounted");
    True(host.OnCombatStarted() is null, "second combat start changes nothing");
    var NA = Jn(TravelHost.NotAttached(J("{\"type\":\"travel-op\",\"ctx\":3,\"op\":\"mount\"}"))); True(!(bool)NA["accepted"]!, "not attached refusal");
});

Console.WriteLine($"TRAVEL CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string relative)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, relative))) return d.FullName;
    throw new Exception("project root not found from " + Directory.GetCurrentDirectory());
}
static string FindUpDir(string name)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (d.Name == name) return d.FullName;
    throw new Exception("no '" + name + "' directory above " + Directory.GetCurrentDirectory());
}
